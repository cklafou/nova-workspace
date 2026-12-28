// @nova: Accept HTTPS inside a private Tailscale network and forward only matching-owner mobile requests to the per-run loopback gateway.
package main

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/url"
	"os"
	"strings"
	"time"

	"tailscale.com/client/tailscale/apitype"
	"tailscale.com/tsnet"
)

type config struct {
	Port        int
	Secret, Dir string
}

func signal(kind, value string) {
	b, _ := json.Marshal(map[string]string{"state": kind, "value": value})
	fmt.Println(string(b))
}

func main() {
	log.SetOutput(io.Discard)
	input := bufio.NewReader(os.Stdin)
	first, err := input.ReadBytes('\n')
	var cfg config
	if err != nil || json.Unmarshal(first, &cfg) != nil || cfg.Port < 1024 || cfg.Port > 65535 || len(cfg.Secret) < 40 || cfg.Dir == "" {
		return
	}
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	go func() { input.ReadByte(); cancel() }()
	if err := start(ctx, cfg); err != nil && ctx.Err() == nil {
		signal("offline", "network")
	}
}

func start(ctx context.Context, cfg config) error {
	silent := func(string, ...any) {}
	srv := &tsnet.Server{Hostname: "observatory", Dir: cfg.Dir, UserLogf: silent, Logf: silent}
	defer srv.Close()
	lc, err := srv.LocalClient()
	if err != nil {
		return err
	}
	last := ""
	var name string
	var owner int64
	for {
		status, e := lc.Status(ctx)
		if e != nil {
			return e
		}
		if status.BackendState == "Running" && status.Self != nil && status.Self.UserID != 0 {
			if status.CurrentTailnet != nil && status.CurrentTailnet.MagicDNSEnabled && len(status.CertDomains) > 0 {
				name = strings.TrimSuffix(status.Self.DNSName, ".")
				if name != "" && name == status.CertDomains[0] {
					owner = int64(status.Self.UserID)
					break
				}
			}
			if last != "dns" {
				signal("dns", "")
				last = "dns"
			}
		} else if status.AuthURL != "" && status.AuthURL != last {
			u, e := url.Parse(status.AuthURL)
			if e == nil && u.Scheme == "https" && u.Host == "login.tailscale.com" && u.User == nil {
				signal("login", u.String())
				last = status.AuthURL
			}
		}
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-time.After(2 * time.Second):
		}
	}
	signal("certificate", "")
	certCtx, cancel := context.WithTimeout(ctx, 2*time.Minute)
	_, _, certErr := lc.CertPair(certCtx, name)
	cancel()
	if certErr != nil {
		signal("cert_failed", "")
		return nil
	}
	ln, err := srv.ListenTLS("tcp", ":443")
	if err != nil {
		return err
	}
	defer ln.Close()
	handle := privateHandler(cfg, name, owner, lc.WhoIs)
	server := http.Server{Handler: handle, ReadHeaderTimeout: 8 * time.Second, ReadTimeout: 15 * time.Second, WriteTimeout: 22 * time.Second, IdleTimeout: 45 * time.Second, MaxHeaderBytes: 16384}
	go func() { <-ctx.Done(); server.Close() }()
	go func() {
		ticker := time.NewTicker(15 * time.Second)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-ticker.C:
				s, e := lc.Status(ctx)
				if e != nil || s == nil || s.BackendState != "Running" || s.Self == nil || int64(s.Self.UserID) != owner || len(s.CertDomains) == 0 || s.CertDomains[0] != name {
					signal("disconnected", "")
					server.Close()
					return
				}
			}
		}
	}()
	signal("ready", "https://"+name)
	err = server.Serve(ln)
	if err == http.ErrServerClosed {
		return nil
	}
	return err
}

func privateHandler(cfg config, name string, owner int64, who func(context.Context, string) (*apitype.WhoIsResponse, error)) http.Handler {
	client := &http.Client{Transport: &http.Transport{MaxConnsPerHost: 8, IdleConnTimeout: 30 * time.Second}, Timeout: 16 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	target := fmt.Sprintf("http://127.0.0.1:%d", cfg.Port)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Host != name || r.TLS == nil || r.TLS.ServerName != name || r.URL.IsAbs() || r.URL.RawQuery != "" || r.URL.RawPath != "" || r.URL.ForceQuery || len(r.URL.Path) > 120 || !strings.HasPrefix(r.URL.Path, "/") || (r.Method != "GET" && r.Method != "POST") {
			http.Error(w, "Request refused", 403)
			return
		}
		remote, err := who(r.Context(), r.RemoteAddr)
		if err != nil || remote == nil || remote.Node == nil || remote.UserProfile == nil || remote.Node.StableID == "" || remote.Node.Sharer != 0 || len(remote.Node.Tags) != 0 || int64(remote.Node.User) != owner || int64(remote.UserProfile.ID) != owner {
			http.Error(w, "Owner device required", 403)
			return
		}
		limit := int64(32768)
		if r.URL.Path == "/do/nova" && r.Method == "POST" {
			limit = 1600000
		}
		data, err := io.ReadAll(http.MaxBytesReader(w, r.Body, limit))
		if err != nil {
			http.Error(w, "Too large", 413)
			return
		}
		req, err := http.NewRequestWithContext(r.Context(), r.Method, target+r.URL.EscapedPath(), bytes.NewReader(data))
		if err != nil {
			http.Error(w, "Invalid request", 400)
			return
		}
		for _, k := range []string{"Origin", "Sec-Fetch-Site", "Content-Type", "Cookie", "X-Nova-Revision", "X-Observatory"} {
			if len(r.Header.Values(k)) > 1 {
				http.Error(w, "Duplicate header", 400)
				return
			}
			if v := r.Header.Get(k); v != "" {
				req.Header.Set(k, v)
			}
		}
		req.Header.Set("X-Internal-Secret", cfg.Secret)
		req.Header.Set("X-Verified-Device", fmt.Sprintf("%d/%s", owner, remote.Node.StableID))
		res, err := client.Do(req)
		if err != nil {
			http.Error(w, "Gateway unavailable", 503)
			return
		}
		defer res.Body.Close()
		for _, k := range []string{"Content-Type", "Cache-Control", "Set-Cookie", "Content-Security-Policy", "Referrer-Policy", "X-Content-Type-Options", "X-Frame-Options", "Permissions-Policy"} {
			for _, v := range res.Header.Values(k) {
				w.Header().Add(k, v)
			}
		}
		w.Header().Set("Strict-Transport-Security", "max-age=31536000")
		w.WriteHeader(res.StatusCode)
		io.Copy(w, res.Body)
	})
}
