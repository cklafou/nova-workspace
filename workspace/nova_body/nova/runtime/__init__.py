# @nova: Nova module at nova_body/nova/runtime/__init__.py.
# Support direct script execution from any working directory.
if __package__ in (None, ''):
    import sys as _bootstrap_sys
    from pathlib import Path as _BootstrapPath
    _bootstrap_sys.path.insert(0, str(_BootstrapPath(__file__).resolve().parents[2]))
# Last updated: 2026-10-06 03:19:20
# @nova: nova_runtime — Nova's life-support engine (runtime / layer 2 of the three-layer
#        model). Brings up and holds what keeps her alive and thinking, independent of any
#        interaction surface: the event bus (publish-to-faces), the transcript store
#        (perceive Cole without depending on the chat server), and — as the extraction
#        proceeds — her model client, memory indexer, sense population, llama health, and
#        KoELS loadout equip. Pluck every face and this layer still runs.
from nova.runtime.event_bus import EventBus
from nova.runtime.conversation_store import TranscriptStore
from nova.runtime.runtime import NovaRuntime

__all__ = ["EventBus", "TranscriptStore", "NovaRuntime"]
