# Last updated: 2026-12-28 23:14:54
# @nova: Install the private Windows transport and launch Observatory Phone for the current Windows user.
"""From nova_body, run python -B -m nova.gateway.setup_phone. Use --prepare for setup without launching."""

from __future__ import annotations

import hashlib
import importlib.util
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BODY = HERE.parents[1]
HOME = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Nova" / "ObservatoryPhone"
TOOLS = HOME / "build"
NETWORK = HOME / "network.exe"
SOURCE = HERE / "transport"
GO = "go1.27.5.windows-amd64.zip"
SHA = "d32fac0b088b92c35df5c230fd5e8a71f3b68c5196c5c53dd349cbcb989e1847"
MODULES = {
    "uvicorn": "uvicorn==0.42.0",
    "starlette": "starlette==0.52.1",
    "httpx": "httpx==0.28.1",
    "websockets.asyncio.client": "websockets>=15,<17",
    "psutil": "psutil>=6,<8",
    "qrcode": "qrcode==8.2",
    "PIL": "pillow>=11,<14",
}


def fingerprint():
    h = hashlib.sha256()
    for filename in ["go.mod", "go.sum", "main.go"]:
        h.update((SOURCE / filename).read_bytes())
    return h.hexdigest()


def build():
    tag = HOME / "network.version"
    stamp = fingerprint()
    if NETWORK.is_file() and tag.is_file() and tag.read_text().strip() == stamp:
        return
    TOOLS.mkdir(exist_ok=True, parents=True)
    go = TOOLS / "go/bin/go.exe"
    if not go.exists():
        if platform.machine().lower() not in ("amd64", "x86_64"):
            raise SystemExit("The Windows installer requires a 64-bit Intel or AMD PC.")
        archive = TOOLS / GO
        if not archive.exists():
            print("Preparing the verified Go toolchain for this Windows account…")
            with (
                tempfile.NamedTemporaryFile(dir=TOOLS, delete=False) as out,
                urllib.request.urlopen("https://go.dev/dl/" + GO, timeout=90) as remote,
            ):
                shutil.copyfileobj(remote, out)
            os.replace(out.name, archive)
        with archive.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
                archive.unlink()
                raise SystemExit(
                    "Go download verification failed. Run Phone.cmd to retry."
                )
        with zipfile.ZipFile(archive) as z:
            z.extractall(TOOLS)
    env = dict(
        os.environ,
        GOPATH=str(TOOLS / "gopath"),
        GOCACHE=str(TOOLS / "cache"),
        GOMAXPROCS="4",
        CGO_ENABLED="0",
        GOWORK="off",
        GOFLAGS="",
        GOTOOLCHAIN="local",
        GOTELEMETRY="off",
    )
    print("Checking and building the private network helper…")

    def run(*args):
        subprocess.run([str(go), *args], env=env, cwd=SOURCE, check=True)

    run("mod", "verify")
    with tempfile.TemporaryDirectory(dir=HOME) as tmp:
        dest = Path(tmp) / "network.exe"
        run(
            "build",
            "-mod=readonly",
            "-trimpath",
            "-ldflags",
            "-s -w",
            "-o",
            str(dest),
            ".",
        )
        os.replace(dest, NETWORK)
        version = Path(tmp) / "version"
        version.write_text(stamp, encoding="ascii")
        os.replace(version, tag)


def dependencies():
    packages = HOME / "packages"
    sys.path.insert(0, str(packages))
    missing = []
    for module, requirement in MODULES.items():
        try:
            found = importlib.util.find_spec(module)
        except ModuleNotFoundError:
            found = None
        if found is None:
            missing.append(requirement)
    if missing:
        print("Installing phone dependencies into this user's Observatory directory…")
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--only-binary=:all:",
                "--upgrade",
                "--target",
                str(packages),
                *missing,
            ],
            check=True,
        )
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            "import sys;sys.path.insert(0,sys.argv[1]);import tkinter, qrcode, PIL.ImageTk, psutil; from nova.gateway import station",
            str(packages),
        ],
        cwd=BODY,
        check=True,
    )


def main():
    if os.name != "nt" or sys.version_info < (3, 11):
        raise SystemExit(
            "Observatory Phone requires Windows and Python 3.11 or later with Tk."
        )
    HOME.mkdir(exist_ok=True, parents=True)
    dependencies()
    build()
    if "--prepare" in sys.argv:
        print("Observatory Phone is ready.")
        return
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    subprocess.Popen(
        [str(pythonw), "-B", "-m", "nova.gateway.station"],
        cwd=BODY,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


if __name__ == "__main__":
    main()
