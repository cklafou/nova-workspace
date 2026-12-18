# @nova: Nova module at nova_body/nova/acting/computer/session.py.
# Last updated: 2026-10-06 03:19:20
"""Keep the selected WSL guest alive between tool calls, without a visible terminal.

Systemd services alone do not keep WSL running. An owned stdin pipe does: EOF on
host exit ends the guest helper. This idle helper is environment life support,
not an autonomous action, so stopping a task leaves the desktop observable.
"""
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[3]))
import atexit
import subprocess
import threading

_lock=threading.Lock()
_sessions={}


def ensure(backend):
    if getattr(backend,'name',None)!='wsl': return None
    with _lock:
        key=backend.distro
        proc=_sessions.get(key)
        if proc is None or proc.poll() is not None:
            if proc and proc.stdin: proc.stdin.close()
            proc=subprocess.Popen([backend._wsl,'-d',key,'-u','nova','--exec',
                                   'python3','-c','import sys; sys.stdin.buffer.read()'],
                                  stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL,creationflags=0x08000000)
            _sessions[key]=proc
        return {'pid':proc.pid,'running':proc.poll() is None}


def close():
    with _lock:
        for proc in _sessions.values():
            if proc.stdin: proc.stdin.close()
            try: proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.terminate()
        _sessions.clear()


atexit.register(close)
