# Last updated: 2026-12-29 04:36:42
# @nova: Legacy semantic-memory exports, resolved lazily to preserve reload identity.
import importlib as _importlib
import nova as _nova
_EXPORTS = {'NovaMemoryStore': ('nova.memory.memory_store', 'NovaMemoryStore'), 'get_store': ('nova.memory.memory_store', 'get_store'), 'MemoryIndexer': ('nova.memory.memory_indexer', 'MemoryIndexer'), 'get_indexer': ('nova.memory.memory_indexer', 'get_indexer')}
__all__ = list(_EXPORTS)
def __getattr__(name):
    if name not in _EXPORTS: raise AttributeError(name)
    module, attr = _EXPORTS[name]
    return getattr(_importlib.import_module(module), attr)
def __dir__():
    return sorted(set(globals()) | set(__all__))
