# Last updated: 2026-12-29 02:36:00
# @nova: Legacy package nova_collaboration; code lives in general_tools.faces.nova_collaboration.
import sys as _sys, importlib as _importlib
from pathlib import Path as _Path
_ws = _Path(__file__).resolve().parents[2]
if str(_ws) not in _sys.path: _sys.path.append(str(_ws))
_sys.modules[__name__] = _importlib.import_module('general_tools.faces.nova_collaboration')
