# Last updated: 2026-12-29 11:13:55
# @nova: Shared documentation-only names for Nova's canonical body areas and retained compatibility entries.
BODY_GROUPS = {
    'nova/runtime': {'label': 'Runtime', 'summary': 'Lifecycle, work ownership, conversation storage, model connections and logbook code. Historical receipts are evidence, not proof of current behavior.'},
    'nova/gateway': {'label': 'Gateway', 'summary': 'Observatory Phone pairs a private owner device with NovaChat, Workshop, activity and eligible source. Includes a separate loopback preview.'},
    'nova/settings': {'label': 'Settings', 'summary': 'Configuration loading and tunables; personal configuration stays in its existing data home. Some paths still keep independent constants.'},
    'nova/thinking': {'label': 'Thinking', 'summary': 'Reply loop, evidence rechecks, wake cycle, task board, task staging and speaker roles.'},
    'nova/context': {'label': 'Context', 'summary': 'Conversation messages, grounding, context budget and request contracts.'},
    'nova/checking': {'label': 'Checking', 'summary': 'Witness, integrity, verification, audit protocol and evaluation; dev/control cases are open and the holdout remains sealed. Model launchers are external infrastructure.'},
    'nova/memory': {'label': 'Memory', 'summary': 'Journal, goals, memory storage, embeddings and indexing code; personal records remain separate. Some overlap with router-owned journaling remains.'},
    'nova/senses': {'label': 'Senses', 'summary': 'Time, environment, presence, touch, sight, web access and proprioception.'},
    'nova/acting': {'label': 'Acting', 'summary': 'Tool execution, verified text edits and on-demand desktop observation. Guest input obeys human handoff. Windows desktop sharing is session-scoped. Both desktops check the active window, screen size and current operation. A look can measure repeated horizontal lines. Cropped and resized views share one coordinate mapping. Host commands run separately.'},
    'nova/creating': {'label': 'Creating', 'summary': 'Forge, imagination and curiosity; authored artifacts remain in Nova_Created. Imagination uses optional external ComfyUI services.'},
}
LEGACY_BODY_PACKAGES = frozenset(('nova_config','nova_cortex','nova_runtime','nova_voice','nova_senses','nova_lancedb','nova_memory','nova_logs','nova_forge','nova_computer','nova_imagination','nova_play','nova_witness'))
SUPPORT_GROUPS = {
    'body_bootstrap': {'label': 'Body bootstrap', 'summary': 'Namespace, import compatibility registry and body/workspace path resolution.'},
    'body_compatibility': {'label': 'Legacy compatibility', 'summary': 'Retained old entrypoints and facades; edit the corresponding canonical implementation.'},
}
