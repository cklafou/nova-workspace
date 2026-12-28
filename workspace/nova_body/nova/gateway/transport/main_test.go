// @nova: Check the private mobile bridge with a real TLS client, synthetic device identity and isolated loopback receiver.
package main

import (
	"context"
	"crypto/tls"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"tailscale.com/client/tailscale/apitype"
	"tailscale.com/tailcfg"
	"testing"
)

func TestPrivateBridge(t *testing.T) {
	const name = "example.com"
	const origin = "https://" + name
	cfg := config{Secret: "local-test"}
	got := make(chan *http.Request, 8)
	backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		got <- r
		w.Header().Set("X-Internal-Secret", "must-not-leak")
		w.Header().Set("Set-Cookie", "sample=paired; Secure")
		w.Write([]byte("ok"))
	}))
	defer backend.Close()
	cfg.Port = backend.Listener.Addr().(*net.TCPAddr).Port
	for _, c := range []struct {
		label                 string
		user, sharer, profile tailcfg.UserID
		tagged                bool
		host                  string
		want                  int
	}{
		{"owner", 22, 0, 22, false, name, 200}, {"other", 55, 0, 55, false, name, 403},
		{"shared", 22, 55, 22, false, name, 403}, {"tagged", 22, 0, 22, true, name, 403},
		{"profile mismatch", 22, 0, 77, false, name, 403}, {"wrong host", 22, 0, 22, false, "other.example.com", 403},
	} {
		t.Run(c.label, func(t *testing.T) {
			who := func(context.Context, string) (*apitype.WhoIsResponse, error) {
				n := &tailcfg.Node{StableID: "nHandset", User: c.user, Sharer: c.sharer}
				if c.tagged {
					n.Tags = []string{"tag:test"}
				}
				return &apitype.WhoIsResponse{Node: n, UserProfile: &tailcfg.UserProfile{ID: c.profile}}, nil
			}
			outer := httptest.NewTLSServer(privateHandler(cfg, name, 22, who))
			defer outer.Close()
			client := outer.Client()
			transport := client.Transport.(*http.Transport)
			transport.TLSClientConfig = &tls.Config{ServerName: name, RootCAs: transport.TLSClientConfig.RootCAs}
			req, _ := http.NewRequest("POST", outer.URL+"/do/nova", strings.NewReader("{}"))
			req.Host = c.host
			req.Header.Set("Origin", origin)
			req.Header.Set("X-Internal-Secret", "invalid")
			req.Header.Set("X-Verified-Device", "fake")
			req.Header.Set("Authorization", "must-not-be-forwarded")
			res, err := client.Do(req)
			if err != nil {
				t.Fatal(err)
			}
			defer res.Body.Close()
			body, _ := io.ReadAll(res.Body)
			if res.StatusCode != c.want {
				t.Fatalf("response %d", res.StatusCode)
			}
			if c.want == 403 {
				if len(got) > 0 {
					t.Fatal("untrusted request reached backend")
				}
				return
			}
			r := <-got
			if r.URL.Path != "/do/nova" || r.ContentLength != 2 || r.Header.Get("Origin") != origin || r.Header.Get("X-Verified-Device") != "22/nHandset" || r.Header.Get("X-Internal-Secret") != cfg.Secret || r.Header.Get("Authorization") != "" {
				t.Error("incorrect request mapping")
			}
			if string(body) != "ok" || res.Header.Get("Set-Cookie") == "" || res.Header.Get("X-Internal-Secret") != "" {
				t.Error("incorrect response mapping")
			}
		})
	}
}
