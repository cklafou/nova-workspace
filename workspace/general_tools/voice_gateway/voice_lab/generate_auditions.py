# Last updated: 2026-12-28 23:34:52
# @nova: Compatibility entry for general_tools.faces.voice_gateway.voice_lab.generate_auditions; implementation lives at general_tools/faces/voice_gateway/voice_lab/generate_auditions.py.
import sys as _sys
from pathlib import Path as _Path
_ws = _Path(__file__).resolve().parents[3]
if str(_ws) not in _sys.path: _sys.path.append(str(_ws))
if __name__ == '__main__':
    import runpy as _runpy
    _runpy.run_module('general_tools.faces.voice_gateway.voice_lab.generate_auditions', run_name='__main__', alter_sys=True)
else:
    import importlib as _importlib
    _target = _importlib.import_module('general_tools.faces.voice_gateway.voice_lab.generate_auditions')
    if _sys.modules.get(__name__) is not _target and __spec__ is not None and __spec__.name == __name__: _sys.modules[__name__] = _target
    def __getattr__(name): return getattr(_target, name)
