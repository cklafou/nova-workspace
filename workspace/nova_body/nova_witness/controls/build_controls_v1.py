# @nova: Compatibility entry for nova.checking.evaluation.controls.build_controls_v1; implementation lives at nova_body/nova/checking/evaluation/controls/build_controls_v1.py.
import sys as _sys
from pathlib import Path as _Path
_body = _Path(__file__).resolve().parents[2]
if str(_body) not in _sys.path: _sys.path.insert(0, str(_body))
if __name__ == '__main__':
    import runpy as _runpy
    _runpy.run_module('nova.checking.evaluation.controls.build_controls_v1', run_name='__main__')
else:
    import importlib as _importlib
    _canonical = _importlib.import_module('nova.checking.evaluation.controls.build_controls_v1')
    _sys.modules[__name__] = _canonical
    # File loaders may retain module_from_spec's original object after exec_module.
    def __getattr__(name):
        return getattr(_canonical, name)
    def __dir__():
        return sorted(set(globals()) | set(dir(_canonical)))
