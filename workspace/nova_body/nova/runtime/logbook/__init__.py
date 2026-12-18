# @nova: Nova module at nova_body/nova/runtime/logbook/__init__.py.
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[3]))
# Last updated: 2026-10-06 03:19:20
# @nova: Nova's unified log manager — the single logging system shared by all subsystems.
