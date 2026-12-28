# Last updated: 2026-12-29 03:35:04
# @nova: Give the Nova Chat page its console logs without handing the launcher's credential to a browser.
"""The page asks Nova Chat; Nova Chat asks the launcher on 8799 with the token from local_session.

Only the three calls the Console widget makes are forwarded. The token never reaches the page.
Paths outside the remote allow-list in server.py stay local, and these are not on it.
"""
import asyncio
import json
import urllib.error
import urllib.request
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from general_tools.faces import local_session
from general_tools.upkeep.nova_updater.api import LOOPBACK_CLIENTS, make_guard

HUB = "http://127.0.0.1:8799"


def hub_request(method, path):
    request = urllib.request.Request(HUB + path, data=b"{}" if method == "POST" else None, method=method,
                                     headers={"Content-Type": "application/json", **local_session.headers("launcher")})
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            return json.load(response), response.status
    except urllib.error.HTTPError as error:
        return {"ok": False, "error": "The launcher refused the console request."}, error.code


def create_router(transport=hub_request, allowed_clients=LOOPBACK_CLIENTS):
    router = APIRouter(prefix="/api/console", dependencies=[Depends(make_guard(allowed_clients))])

    async def forward(method, path):
        try:
            result, code = await asyncio.to_thread(transport, method, path)
        except (OSError, ValueError):
            result, code = {"ok": False, "error": "Console hub offline."}, 503
        return JSONResponse(result, status_code=code, headers={"Cache-Control": "no-store"})

    @router.get("/streams")
    async def streams():
        return await forward("GET", "/api/streams")

    @router.get("/log")
    async def log(stream: str = Query(max_length=64), since: int = Query(0, ge=0)):
        return await forward("GET", "/api/log?" + urlencode({"stream": stream, "since": since}))

    @router.post("/show")
    async def show():
        return await forward("POST", "/api/show")

    return router
