# Last updated: 2026-12-29 01:35:45
# @nova: Legacy package voice_gateway.voice_lab; code lives in general_tools.faces.voice_gateway.voice_lab.
import sys as _sys, importlib as _importlib
from pathlib import Path as _Path
_ws = _Path(__file__).resolve().parents[3]
if str(_ws) not in _sys.path: _sys.path.append(str(_ws))
_sys.modules[__name__] = _importlib.import_module('general_tools.faces.voice_gateway.voice_lab')
