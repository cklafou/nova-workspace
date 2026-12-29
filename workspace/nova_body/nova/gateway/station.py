# Last updated: 2026-12-29 11:17:44
# @nova: Run Observatory's private phone endpoint and present a local pairing, status and revocation window.
from __future__ import annotations

import asyncio
import json
import os
import queue
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Nova" / "ObservatoryPhone"
BODY = Path(__file__).resolve().parents[2]
WORKSPACE = BODY.parent
sys.path.append(str(WORKSPACE))
sys.path.insert(0, str(HOME / "packages"))
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


import uvicorn

from .companion import Companion
from .mobile import Mobile, Pairing


class Station:
    def __init__(self):
        HOME.mkdir(exist_ok=True, parents=True)
        self.link = Pairing(HOME)
        self.events = queue.Queue()
        self.stopping = threading.Event()
        self.thread = None

    def launch(self):
        if self.thread and self.thread.is_alive():
            return
        self.stopping.clear()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        try:
            asyncio.run(self.serve())
        except Exception:  # noqa: BLE001 - show an error without echoing sign-in state
            self.events.put(("offline", ""))
        finally:
            self.link.origin = ""

    async def serve(self):
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("TS_")}
        env["TS_NO_LOGS_NO_SUPPORT"] = "true"
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        self.link.port = sock.getsockname()[1]
        child = await asyncio.create_subprocess_exec(
            str(HOME / "network.exe"),
            env=env,
            cwd=HOME,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=FLAGS,
        )
        link = self.link
        config = {
            "Port": link.port,
            "Secret": link.secret,
            "Dir": str(HOME / "private-network"),
        }
        child.stdin.write((json.dumps(config) + "\n").encode())
        await child.stdin.drain()
        adapter = Companion(HOME, WORKSPACE)
        app = Mobile(link, adapter, WORKSPACE)
        server = uvicorn.Server(
            uvicorn.Config(
                app.app(),
                access_log=False,
                log_config=None,
                proxy_headers=False,
                ws="none",
                lifespan="off",
                log_level="critical",
            )
        )
        service = asyncio.create_task(server.serve(sockets=[sock]))

        async def events():
            while raw := await child.stdout.readline():
                item = json.loads(raw)
                kind, value = item["state"], item["value"]
                if kind == "ready":
                    link.origin = value
                elif kind != "login":
                    link.origin = ""
                self.events.put((kind, value))

        reader = asyncio.create_task(events())
        try:
            while (
                not reader.done() and not service.done() and not self.stopping.is_set()
            ):
                await asyncio.sleep(0.25)
            if not self.stopping.is_set() and (
                service.done() or reader.exception() or child.returncode
            ):
                self.events.put(("offline", ""))
        finally:
            link.origin = ""
            server.should_exit = True
            child.stdin.close()
            try:
                await asyncio.wait_for(child.wait(), 6)
            except TimeoutError:
                child.terminate()
                await child.wait()
            await asyncio.gather(service, reader, return_exceptions=True)
            await adapter.close()
            sock.close()

    def window(self):
        import tkinter as tk
        from tkinter import messagebox

        import qrcode
        from PIL import ImageTk

        root = tk.Tk()
        root.title("Observatory  /  Phone")
        root.iconphoto(
            True, tk.PhotoImage(file=str(Path(__file__).with_name("192.png")))
        )
        root.configure(bg="#0a1020")
        root.resizable(False, False)
        root.tk.call("tk", "scaling", min(1.40, root.winfo_screenheight() / 610))
        panel = tk.Frame(root, bg="#0a1020", padx=26, pady=18)
        panel.pack()

        def label(text, size=11, color="#c3cee7", bold=False):
            l = tk.Label(
                panel,
                text=text,
                font=("Segoe UI", size, "bold" if bold else "normal"),
                bg="#0a1020",
                fg=color,
                wraplength=447,
                justify="left",
                anchor="w",
            )
            l.pack(fill="x", pady=4)
            return l

        def button(text, command, primary=False):
            item = tk.Button(
                panel,
                text=text,
                command=command,
                relief="flat",
                bd=0,
                padx=14,
                pady=9,
                font=("Segoe UI", 11, "bold"),
                bg="#89e7d3" if primary else "#222e49",
                fg="#091728" if primary else "white",
                cursor="hand2",
            )
            item.pack(fill="x", pady=4)
            return item

        label("O B S E R V A T O R Y     /     M O B I L E", 10, "#83e8d0", True)
        title = label("Connect your Galaxy", 21, "#ffffff", True)
        instructions = label(
            "Install Tailscale on your Galaxy. Switch from ExpressVPN to Tailscale on the phone and sign in here and there with the same Google account. Use the free Personal plan."
        )
        detail = label(
            "The private network uses Android’s VPN slot. Its HTTPS certificate lists the device and network names in public certificate logs. Your messages stay private to the connection.",
            10,
            "#a1b1cf",
        )
        canvas = tk.Label(panel, bg="#0a1020")
        canvas.pack()
        code = label("", 19, "#80ead7", True)

        def show_qr(text):
            qr = qrcode.QRCode(border=3, box_size=5)
            qr.add_data(text)
            qr.make(fit=True)
            im = qr.make_image().convert("RGB")
            photo = ImageTk.PhotoImage(im)
            canvas.configure(image=photo)
            canvas.image = photo

        def connect():
            if not (HOME / "network.exe").is_file():
                messagebox.showerror(
                    "Setup incomplete",
                    "Run Phone.cmd in Nova Body’s nova/gateway folder to install the private link.",
                )
                return
            title.configure(text="Connecting…")
            instructions.configure(
                text="Checking your private connection. Keep this panel open."
            )
            detail.configure(text="")
            primary.configure(state="disabled")
            self.launch()

        def issue():
            if self.link.origin:
                self.link.issue()
                display()

        def display():
            if not self.link.origin:
                return
            title.configure(text="Observatory is online")
            instructions.configure(
                text="On Android, turn on Tailscale, then scan this address with your camera and open it in Chrome. Install from the Chrome menu → Add to Home screen."
            )
            detail.configure(text=self.link.origin)
            show_qr(self.link.origin)
            primary.configure(text="New pairing code", state="normal", command=issue)
            digits = self.link.code
            if digits:
                code.configure(text="Pairing code    " + digits[:4] + " " + digits[4:])
            elif self.link.record:
                code.configure(text="Phone linked")
            else:
                code.configure(text="No phone linked")

        def forget():
            if messagebox.askyesno(
                "Unlink phone", "Revoke this phone’s access immediately?"
            ):
                self.link.revoke()
                display()

        primary = button("Connect privately with Tailscale", connect, True)
        button(
            "Get Tailscale for Android",
            lambda: webbrowser.open(
                "https://play.google.com/store/apps/details?id=com.tailscale.ipn"
            ),
        )
        button("Unlink phone", forget)

        def close():
            if self.thread and self.thread.is_alive():
                self.stopping.set()
                root.after(250, close)
            else:
                root.destroy()

        button("Stop phone access and exit", close)
        label(
            "Minimize to stay connected. Keep the PC awake. Closing this window ends phone access. Nova stays as she is.",
            9,
            "#acbdd9",
        )
        root.protocol("WM_DELETE_WINDOW", close)

        def tick():
            while not self.events.empty():
                kind, value = self.events.get()
                if kind == "login":
                    title.configure(text="Sign in with Google")
                    instructions.configure(
                        text="Sign in to Tailscale with your personal Google account. Approve the device named observatory. Keep the sign-in link private."
                    )
                    primary.configure(
                        text="Sign in on this PC",
                        state="normal",
                        command=lambda u=value: webbrowser.open(u),
                    )
                elif kind == "dns":
                    title.configure(text="Enable private HTTPS")
                    instructions.configure(
                        text="In your network’s DNS settings enable MagicDNS and HTTPS certificates. The phone address will appear here automatically."
                    )
                    detail.configure(
                        text="The device and network names will appear in public certificate logs. Only the paired device can use the app."
                    )
                    primary.configure(
                        text="Open Tailscale DNS settings",
                        state="normal",
                        command=lambda: webbrowser.open(
                            "https://login.tailscale.com/admin/dns"
                        ),
                    )
                elif kind == "certificate":
                    title.configure(text="Preparing your address")
                    instructions.configure(
                        text="Checking the HTTPS certificate. This can take two minutes."
                    )
                    primary.configure(text="Please wait…", state="disabled")
                elif kind == "cert_failed":
                    title.configure(text="Certificate unavailable")
                    instructions.configure(
                        text="Check HTTPS and MagicDNS in Tailscale. If a VPN blocks the request, review your PC connection. Wait a minute before retrying."
                    )
                    primary.configure(text="Retry", state="normal", command=connect)
                elif kind == "ready":
                    if self.link.record.get("until", 0) < time.time():
                        self.link.issue()
                    display()
                elif kind in ("offline", "disconnected"):
                    title.configure(text="Connection interrupted")
                    instructions.configure(
                        text="Check your internet connection and Tailscale sign-in. A VPN like ExpressVPN on the PC can interfere. Only one VPN can be active on Android."
                    )
                    detail.configure(text="")
                    canvas.configure(image="")
                    code.configure(text="")
                    primary.configure(text="Reconnect", state="normal", command=connect)
            if self.link.record and self.link.record.get("until", 0) <= time.time():
                self.link.revoke()
                display()
            if (
                self.link.origin
                and self.link.code
                and (time.monotonic() > self.link.expires or self.link.tries >= 5)
            ):
                self.link.code = None
                display()
            if (
                self.link.origin
                and not self.link.code
                and code.cget("text")
                != ("Phone linked" if self.link.record else "No phone linked")
            ):
                display()
            root.after(650, tick)

        if self.link.record.get("until", 0) > time.time():
            connect()
        tick()
        root.mainloop()


def main():
    import msvcrt
    from tkinter import messagebox

    HOME.mkdir(exist_ok=True, parents=True)
    with (HOME / "station.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            messagebox.showinfo(
                "Observatory",
                "Phone access is already open. Look for Observatory / Phone on your taskbar.",
            )
            return
        try:
            Station().window()
        except Exception:  # noqa: BLE001 - show an error without echoing sign-in state
            messagebox.showerror(
                "Observatory",
                "Phone setup could not start. Check dependencies in the mobile guide.",
            )


if __name__ == "__main__":
    main()
