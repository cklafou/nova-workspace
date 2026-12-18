# Last updated: 2026-10-06 03:19:20
# @nova: Nova's perception — LIVE: chronoception (clock), environmental sensing (environment), and touch (what's interacting with her). SCAFFOLDED (GUI-automation phase, not yet wired): desktop vision (eyes, vision) and UI proprioception.
"""
nova_senses -- Nova Perception Package
Import directly:
    from nova.senses.eyes import NovaEyes
    from nova.senses.proprioception import NovaExplorer
    from nova.senses.vision import NovaVision
"""
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[2]))
# No wildcard imports -- eyes.py imports from nova.senses.proprioception and
# nova.senses.vision, which causes a circular import if loaded here at
# package init time. Always import submodules directly.
