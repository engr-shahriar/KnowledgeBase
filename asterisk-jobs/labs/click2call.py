#!/usr/bin/env python3
"""CRM-এর বোতাম থেকে call: আগে agent-এর ফোন বাজে, ধরলে গ্রাহকের কাছে যায়।

curl -X POST http://127.0.0.1:8090/call -H "X-API-Key: KEY" \
     -H 'Content-Type: application/json' -d '{"agent":"1001","number":"01711000000"}'
"""
import base64
import hmac
import os
import re

import aiohttp
from aiohttp import web

ARI = os.getenv("ARI_HOST", "127.0.0.1:8088")
LOGIN = base64.b64encode(f"{os.getenv('ARI_USER', 'crm')}:{os.environ['ARI_PASS']}".encode()).decode()
API_KEY = os.environ["API_KEY"]
AGENTS = set(os.getenv("AGENTS", "1001,1002").split(","))       # শুধু এই extension-গুলো
NUMBER = re.compile(os.getenv("NUMBER_RE", r"01[3-9]\d{8}"))    # শুধু এই ধরনের নম্বর
CONTEXT = os.getenv("CONTEXT", "internal")


async def call(request):
    if not hmac.compare_digest(request.headers.get("X-API-Key", ""), API_KEY):
        return web.json_response({"error": "wrong key"}, status=401)
    try:
        body = await request.json()
        agent, number = str(body["agent"]), str(body["number"])
    except (ValueError, KeyError, TypeError):
        return web.json_response({"error": "need agent and number"}, status=400)
    if agent not in AGENTS or not NUMBER.fullmatch(number):
        return web.json_response({"error": "agent or number not allowed"}, status=403)
    params = {"endpoint": f"PJSIP/{agent}", "extension": number, "context": CONTEXT, "priority": "1",
              "callerId": f"CRM <{number}>", "timeout": "20"}
    async with request.app["http"].post(f"http://{ARI}/ari/channels", params=params,
                                        headers={"Authorization": f"Basic {LOGIN}"}) as r:
        data = await r.json()
        if r.status >= 400:
            return web.json_response({"error": data.get("message", "asterisk refused")}, status=502)
        return web.json_response({"ok": True, "channel": data["id"]})


async def session(app):
    app["http"] = aiohttp.ClientSession()
    yield
    await app["http"].close()


app = web.Application()
app.cleanup_ctx.append(session)
app.router.add_post("/call", call)
if __name__ == "__main__":
    web.run_app(app, host="127.0.0.1", port=8090)
