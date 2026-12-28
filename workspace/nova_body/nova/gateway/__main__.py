# Last updated: 2026-12-29 04:28:44
# @nova: Start a temporary, loopback-only Observatory phone preview without changing any Nova service.
from __future__ import annotations

import argparse
import os
import socket
import threading
import time
import webbrowser

import uvicorn

from .access import GoogleOwner, PreviewAccess
from .server import create_app


def main():
    parser = argparse.ArgumentParser(description="Loopback gateway. Defaults to a 15-minute mobile preview.")
    parser.add_argument("--google", action="store_true", help="Local API only. Requires enrolled Google identity.")
    args = parser.parse_args()
    if args.google:
        client = os.environ.get("NOVA_GATEWAY_GOOGLE_CLIENT_ID", "")
        subject = os.environ.get("NOVA_GATEWAY_GOOGLE_SUB", "")
        if not client.strip() or not subject.strip():
            parser.error("Google mode requires NOVA_GATEWAY_GOOGLE_CLIENT_ID and NOVA_GATEWAY_GOOGLE_SUB.")
        app = create_app(8768, GoogleOwner(client, subject))
        print("Google ID token API on this PC only, port 8768. Press Ctrl+C to stop.")
        uvicorn.run(app, host="127.0.0.1", port=8768, access_log=False, proxy_headers=False,
                    ws="none", lifespan="off", log_level="warning")
        return
    access = PreviewAccess()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        app = create_app(port, access)
        config = uvicorn.Config(app, host="127.0.0.1", port=port, access_log=False,
                                log_level="warning", proxy_headers=False, ws="none", lifespan="off")
        server = uvicorn.Server(config)

        def browser():
            for _ in range(100):
                if server.started:
                    webbrowser.open(f"http://127.0.0.1:{port}/#preview={access.token}")
                    break
                time.sleep(.05)
            time.sleep(max(0, access.expires - time.monotonic()))
            server.should_exit = True

        print("Observatory mobile preview on this PC only. Closes in 15 minutes. Press Ctrl+C to stop.")
        threading.Thread(target=browser, daemon=True).start()
        server.run(sockets=[sock])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
