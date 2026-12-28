# Last updated: 2026-12-29 00:35:18
# @nova: Send an authenticated local collaborator request to Nova and follow only that request through delivery.
"""Direct NovaChat client. Collaboration room messages are never forwarded automatically."""
import argparse
import asyncio
import json
from pathlib import Path
import sys
import uuid

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import websockets
from general_tools.faces.nova_chat.chat_access import PEERS, socket_protocol
from general_tools.faces.nova_collaboration.bridge import Bridge, BridgeError


class LocalSocket(websockets.connect):
    def process_redirect(self, exc):
        # A redirect must never receive the local ticket or the collaboration credential.
        return exc


async def ask(participant, text=None):
    speaker = PEERS[participant]
    headers = {"X-Nova-Peer": participant, "Authorization": "Bearer " + Bridge(participant)._token()}
    async with LocalSocket("ws://127.0.0.1:8765/ws", proxy=None, open_timeout=8,
                           subprotocols=["nova-chat", socket_protocol()], max_size=32000000,
                           additional_headers=headers) as ws:
        async with asyncio.timeout(15):
            while True:
                event = json.loads(await ws.recv())
                if event["type"] == "sessions_init":
                    break
        if event.get("authenticated_peer") != speaker:
            raise BridgeError("Identity was not confirmed. No request sent.")
        print(f"{speaker} authenticated. Nova is {'offline' if event.get('chat_only') else 'online'}.", flush=True)
        if not text:
            return
        if event.get("chat_only"):
            raise BridgeError("Nova is off. No request sent.")
        rid = participant + "-" + uuid.uuid4().hex
        await ws.send(json.dumps(dict(type="message", speaker=speaker, request_id=rid,
                                      register="text", content=text)))
        print("Sent", rid, flush=True)
        async for raw in ws:
            event = json.loads(raw)
            if event.get("request_id") != rid and rid not in (event.get("request_ids") or []):
                continue
            kind = event["type"]
            if kind == "message_segment":
                print("Nova:", event["content"], flush=True)
            elif kind == "message_end":
                print("Delivery", event.get("delivery"), "audit", (event.get("audit") or {}).get("status"))
                if event.get("delivery") != "delivered":
                    raise BridgeError("Delivery incomplete. Check NovaChat before retrying.")
                return
            elif kind == "error":
                raise BridgeError("Request rejected. Check NovaChat before retrying.")
        raise BridgeError("Connection closed. Check NovaChat before retrying.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", required=True, choices=tuple(PEERS))
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="Verify identity without sending a message.")
    group.add_argument("--text", help="Send to the active NovaChat conversation.")
    args = parser.parse_args()
    try:
        asyncio.run(ask(args.participant, args.text))
    except BridgeError as exc:
        parser.error(str(exc))
    except Exception as exc:
        parser.error(f"NovaChat connection failed ({type(exc).__name__}). Check delivery before retrying.")


if __name__ == "__main__":
    main()
