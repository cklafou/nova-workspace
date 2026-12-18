_NOVA_WORKSPACE_ROOT = next((_p for _p in __import__("pathlib").Path(__file__).resolve().parents if (_p / "nova_body" / "nova_paths.py").is_file()), __import__("pathlib").Path(__file__).resolve().parents[3])
__import__("sys").path.append(str(_NOVA_WORKSPACE_ROOT)) if str(_NOVA_WORKSPACE_ROOT) not in __import__("sys").path else None
# Last updated: 2026-10-06 03:19:20
# @nova: Starts the Nova Chat server by itself (uvicorn on 127.0.0.1:8765) with nova_body and general_tools importable.
import sys
from pathlib import Path
_WS = _NOVA_WORKSPACE_ROOT
for _p in [str(_WS / "nova_body"), str(_WS / "general_tools")]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import uvicorn
from general_tools.faces.nova_chat.server import app

print()
print('=' * 52)
print('  NOVA GROUP CHAT  --  http://127.0.0.1:8765')
print('  Close this window to stop the server.')
print('=' * 52)
print()

uvicorn.run(app, host='127.0.0.1', port=8765, log_level='info')
