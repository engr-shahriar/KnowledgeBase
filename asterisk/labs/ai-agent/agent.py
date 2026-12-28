#!/usr/bin/env python3
"""Asterisk ARI + AI voice agent.

একটা call-এর পথ: caller -> Stasis(ai-agent) -> bridge -> WebSocket channel -> এই program -> AI
"""
import asyncio
import base64
import json
import logging
import os
import time

import aiohttp

log = logging.getLogger("agent")

# ---------- 1. Settings (সব environment variable থেকে) ----------
ARI_HOST = os.getenv("ARI_HOST", "127.0.0.1:8088")
ARI_USER = os.getenv("ARI_USER", "ai-agent")
ARI_PASS = os.environ["ARI_PASS"]                 # না দিলে program চালুই হবে না
APP = os.getenv("ARI_APP", "ai-agent")
AI_URL = os.getenv("AI_URL", "ws://127.0.0.1:9000/v1/realtime")
AI_KEY = os.getenv("AI_KEY", "practice")
AI_MODEL = os.getenv("AI_MODEL", "gpt-realtime-2.1-mini")
AI_VOICE = os.getenv("AI_VOICE", "marin")
MAX_SECONDS = int(os.getenv("MAX_SECONDS", "600"))
SILENCE = b"\xff" * 1600                          # 0.2 সেকেন্ড ulaw নীরবতা
HUMAN = {"context": "ai-human", "extension": "s", "priority": "1"}

PROMPT = """তুমি "রূপসী স্টোর"-এর ফোন সহকারী। সবসময় বাংলায়, ছোট ছোট বাক্যে কথা বলবে।
অর্ডারের খবর জানতে চাইলে order number নিয়ে get_order_status tool ব্যবহার করবে, আন্দাজে কিছু বলবে না।
গ্রাহক মানুষ চাইলে, রেগে গেলে, বা তুমি না পারলে transfer_to_human ব্যবহার করবে।
কথা শেষ হলে বিদায় জানিয়ে end_call ব্যবহার করবে।
কখনো password, OTP বা card number চাইবে না।"""


def tool(name, description, **properties):
    return {"type": "function", "name": name, "description": description,
            "parameters": {"type": "object", "properties": properties,
                           "required": list(properties)}}


TOOLS = [
    tool("get_order_status", "একটা order এখন কোথায় আছে তা জানায়",
         order_id={"type": "string", "description": "order number, যেমন 1234"}),
    tool("transfer_to_human", "call-টা একজন মানুষের কাছে পাঠায়"),
    tool("end_call", "কথা শেষ হলে call কেটে দেয়"),
]


def get_order_status(order_id):
    """এখানে আপনার আসল database বা API বসবে।"""
    orders = {"1234": "রাস্তায় আছে, আগামীকাল পৌঁছাবে", "5678": "পৌঁছে গেছে"}
    return orders.get(order_id.strip(), "এই নম্বরে কোনো order পাওয়া যায়নি")


# ---------- 2. ARI REST: Asterisk-কে আদেশ দেওয়া ----------
class Ari:
    def __init__(self, http):
        self.http = http
        login = base64.b64encode(f"{ARI_USER}:{ARI_PASS}".encode()).decode()
        self.headers = {"Authorization": f"Basic {login}"}

    async def __call__(self, method, path, ok=(), **params):
        url = f"http://{ARI_HOST}/ari{path}"
        async with self.http.request(method, url, params=params, headers=self.headers) as r:
            text = await r.text()
            if r.status >= 400 and r.status not in ok:
                raise RuntimeError(f"ARI {method} {path}: {r.status} {text.strip()}")
            return json.loads(text) if text and r.status < 400 else None


# ---------- 3. একটা call ----------
class Call:
    def __init__(self, ari, http, channel):
        self.ari, self.http = ari, http
        self.id = channel["id"]
        self.caller = channel["caller"]["number"]
        self.bridge = self.media_id = self.media = self.ai = None
        self.media_ready = asyncio.Event()    # media channel Stasis-এ ঢুকেছে
        self.can_send = asyncio.Event()       # Asterisk-এর queue-তে জায়গা আছে
        self.can_send.set()
        self.out = asyncio.Queue()            # AI -> Asterisk
        self.item = None                      # AI-এর যে কথাটা এখন বাজছে
        self.dropped = None                   # caller থামিয়ে দিয়েছে এমন কথা
        self.sent_bytes = 0
        self.started = 0.0
        self.leaving = None                   # "transfer" বা "hangup"
        self.last_item = None                 # যাওয়ার আগের শেষ কথা
        self.gone = False                     # caller আর আমাদের হাতে নেই

    async def run(self):
        workers = []
        try:
            async with asyncio.timeout(MAX_SECONDS):
                await self.setup()
                workers = [asyncio.create_task(w()) for w in
                           (self.asterisk_to_ai, self.queue_to_asterisk, self.ai_to_asterisk)]
                done, _ = await asyncio.wait(workers, return_when=asyncio.FIRST_COMPLETED)
                for w in done:
                    w.result()                # ভেতরে error হলে এখানে উঠে আসবে
        except TimeoutError:
            log.warning("%s time limit or slow setup", self.id)
        except Exception as e:
            log.error("%s failed: %r", self.id, e)
        finally:
            for w in workers:
                w.cancel()
            await self.cleanup()

    async def setup(self):
        # ক) আগে AI: AI না পেলে caller-কে অপেক্ষা না করিয়ে মানুষের কাছে
        self.ai = await asyncio.wait_for(self.http.ws_connect(
            AI_URL, params={"model": AI_MODEL}, heartbeat=20,
            headers={"Authorization": f"Bearer {AI_KEY}"}), 5)
        # খ) bridge বানিয়ে caller-কে ঢোকানো
        self.bridge = (await self.ari("POST", "/bridges", type="mixing", name=f"ai-{self.id}"))["id"]
        await self.ari("POST", f"/bridges/{self.bridge}/addChannel", channel=self.id)
        # গ) AI-এর জন্য media channel
        self.media_id = f"media-{self.id}"
        CALLS[self.media_id] = self           # এর StasisStart চিনতে আগেই লিখে রাখা
        ch = await self.ari("POST", "/channels/externalMedia", channelId=self.media_id, app=APP,
                            external_host="INCOMING", connection_type="server",
                            transport="websocket", encapsulation="none",
                            format="ulaw", transport_data="f(json)")
        conn = ch["channelvars"]["MEDIA_WEBSOCKET_CONNECTION_ID"]
        self.media = await self.http.ws_connect(f"ws://{ARI_HOST}/media/{conn}", protocols=("media",))
        await asyncio.wait_for(self.media_ready.wait(), 5)
        await self.ari("POST", f"/bridges/{self.bridge}/addChannel", channel=self.media_id)
        # ঘ) AI-কে নিয়ম জানিয়ে প্রথম কথা বলানো
        await self.ai.send_json({"type": "session.update", "session": {
            "type": "realtime", "model": AI_MODEL, "output_modalities": ["audio"],
            "instructions": PROMPT, "tools": TOOLS, "tool_choice": "auto",
            "audio": {
                "input": {"format": {"type": "audio/pcmu"},
                          "turn_detection": {"type": "server_vad", "threshold": 0.5,
                                             "prefix_padding_ms": 300, "silence_duration_ms": 500,
                                             "create_response": True, "interrupt_response": True}},
                "output": {"format": {"type": "audio/pcmu"}, "voice": AI_VOICE}}}})
        await self.say("গ্রাহককে সালাম দিয়ে জিজ্ঞেস করো কীভাবে সাহায্য করতে পারো।")
        log.info("%s ready, caller=%s", self.id, self.caller)

    async def say(self, instructions):
        await self.ai.send_json({"type": "response.create", "response": {"instructions": instructions}})

    # ---------- 4. তিনটা কাজ একসাথে চলে ----------
    async def asterisk_to_ai(self):
        """caller-এর কথা (binary) AI-কে; Asterisk-এর event (text) নিজেরা দেখি।"""
        while True:
            try:
                m = await self.media.receive(timeout=0.2)
            except TimeoutError:                       # phone চুপ থাকলে audio পাঠায় না;
                await self.hear(SILENCE)               # তখন আমরা নীরবতা পাঠাই, না হলে AI
                continue                               # বুঝবে না যে কথা শেষ হয়েছে
            if m.type == aiohttp.WSMsgType.BINARY:
                await self.hear(m.data)
            elif m.type == aiohttp.WSMsgType.TEXT:
                e = json.loads(m.data)
                if e["event"] == "MEDIA_XOFF":
                    self.can_send.clear()
                elif e["event"] == "MEDIA_XON":
                    self.can_send.set()
                elif e["event"] == "MEDIA_BUFFERING_COMPLETED":     # কথাটা পুরো বাজা শেষ
                    if e["correlation_id"] == self.item:
                        self.item = None
                    if self.leaving and e["correlation_id"] == self.last_item:
                        return
                elif e["event"] == "ERROR":
                    log.warning("%s asterisk: %s", self.id, e)
            else:                                      # connection বন্ধ
                return

    async def hear(self, audio):
        await self.ai.send_json({"type": "input_audio_buffer.append",
                                 "audio": base64.b64encode(audio).decode()})

    async def queue_to_asterisk(self):
        """AI অনেক দ্রুত audio পাঠায়; Asterisk 'থামো' বললে এখানে অপেক্ষা হয়।"""
        while True:
            data = await self.out.get()
            await self.can_send.wait()
            if isinstance(data, bytes):
                await self.media.send_bytes(data)
            else:
                await self.media.send_json(data)

    async def ai_to_asterisk(self):
        async for m in self.ai:
            if m.type != aiohttp.WSMsgType.TEXT:
                continue
            e = json.loads(m.data)
            kind = e["type"]
            if kind == "response.output_audio.delta":
                self.play(e["item_id"], base64.b64decode(e["delta"]))
            elif kind == "response.output_audio.done":
                if e["item_id"] != self.dropped:
                    self.out.put_nowait({"command": "STOP_MEDIA_BUFFERING",
                                         "correlation_id": e["item_id"]})
            elif kind == "response.output_audio_transcript.done":
                log.info("%s AI: %s", self.id, e["transcript"])
            elif kind == "input_audio_buffer.speech_started":
                await self.barge_in()
            elif kind == "response.done":
                for item in e["response"].get("output", []):
                    if item["type"] == "function_call":
                        await self.use_tool(item)
            elif kind == "error":
                log.error("%s AI error: %s", self.id, e["error"])
        raise ConnectionError("AI connection closed")

    def play(self, item_id, audio):
        if item_id == self.dropped:
            return
        if item_id != self.item:                       # নতুন কথা শুরু
            self.item, self.sent_bytes, self.started = item_id, 0, time.monotonic()
            if self.leaving and not self.last_item:
                self.last_item = item_id
            self.out.put_nowait({"command": "START_MEDIA_BUFFERING"})
        self.sent_bytes += len(audio)
        for i in range(0, len(audio), 8000):           # এক টুকরো = বড়জোর 1 সেকেন্ড
            self.out.put_nowait(audio[i:i + 8000])

    async def barge_in(self):
        """AI কথা বলার মাঝে caller কথা বললে AI-কে সাথে সাথে থামানো।"""
        if not self.item or self.leaving:
            return
        heard = min(self.sent_bytes / 8, (time.monotonic() - self.started) * 1000)
        self.dropped, self.item = self.item, None
        while not self.out.empty():
            self.out.get_nowait()
        self.can_send.set()
        await self.media.send_json({"command": "FLUSH_MEDIA"})
        await self.ai.send_json({"type": "conversation.item.truncate", "item_id": self.dropped,
                                 "content_index": 0, "audio_end_ms": int(heard)})
        log.info("%s barge-in after %d ms", self.id, heard)

    async def use_tool(self, item):
        if self.leaving:                               # যাওয়ার সিদ্ধান্ত হয়ে গেছে
            return
        args = json.loads(item["arguments"] or "{}")
        log.info("%s tool %s %s", self.id, item["name"], args)
        then = "tool-এর ফল গ্রাহককে সহজ করে বলো।"
        if item["name"] == "get_order_status":
            result = get_order_status(args.get("order_id", ""))
        elif item["name"] == "transfer_to_human":
            self.leaving, result, then = "transfer", "ok", "বলো: একজন সহকর্মীর সাথে যুক্ত করছি, একটু ধরুন।"
        elif item["name"] == "end_call":
            self.leaving, result, then = "hangup", "ok", "এক বাক্যে বিদায় জানাও।"
        else:
            result = "এই নামে কোনো tool নেই"
        await self.ai.send_json({"type": "conversation.item.create", "item": {
            "type": "function_call_output", "call_id": item["call_id"], "output": result}})
        await self.say(then)
        if self.leaving:                               # শেষ কথা না এলেও 10 সেকেন্ডে কাজ হবে
            asyncio.get_running_loop().call_later(10, lambda: asyncio.ensure_future(self.media.close()))

    # ---------- 5. শেষে সব গুছিয়ে রাখা ----------
    async def to_human(self):
        if not self.gone:
            self.gone = True
            await self.ari("POST", f"/channels/{self.id}/continue", ok=(404, 409), **HUMAN)
            log.info("%s sent to human", self.id)

    async def cleanup(self):
        try:
            if self.leaving == "hangup" and not self.gone:
                self.gone = True
                await self.ari("DELETE", f"/channels/{self.id}", ok=(404,))
            await self.to_human()                      # অন্য সব কারণে: মানুষের কাছে
            if self.media_id:
                await self.ari("DELETE", f"/channels/{self.media_id}", ok=(404,))
            if self.bridge:
                await self.ari("DELETE", f"/bridges/{self.bridge}", ok=(404,))
        except Exception as e:
            log.error("%s cleanup: %r", self.id, e)
        finally:
            for ws in (self.media, self.ai):
                if ws:
                    await ws.close()
            CALLS.pop(self.id, None)
            CALLS.pop(self.media_id, None)
            log.info("%s closed, active calls=%d", self.id,
                     sum(1 for k, c in CALLS.items() if k == c.id))


# ---------- 6. ARI event শোনা ----------
CALLS = {}
TASKS = set()


async def on_event(e, ari, http):
    channel = e.get("channel", {})
    call = CALLS.get(channel.get("id"))
    if e["type"] == "StasisStart":
        if call:                                       # আমাদেরই বানানো media channel
            call.media_ready.set()
        elif channel["name"].startswith("WebSocket/"):
            pass
        else:
            call = CALLS[channel["id"]] = Call(ari, http, channel)
            task = call.task = asyncio.create_task(call.run())
            TASKS.add(task)
            task.add_done_callback(TASKS.discard)
    elif e["type"] == "StasisEnd" and call and channel["id"] == call.id and not call.gone:
        call.gone = True                               # caller ফোন রেখে দিয়েছে
        log.info("%s caller hung up", call.id)
        call.task.cancel()
    elif e["type"] == "ChannelDtmfReceived" and call and not call.gone and e["digit"] == "0":
        log.info("%s pressed 0", call.id)
        await call.to_human()
        call.task.cancel()


async def rescue(ari):
    """আগেরবার program হঠাৎ বন্ধ হয়ে থাকলে আটকে থাকা caller-দের মানুষের কাছে পাঠানো।"""
    left = await ari("GET", f"/applications/{APP}")
    for bid in left["bridge_ids"]:
        await ari("DELETE", f"/bridges/{bid}", ok=(404,))
    for cid in left["channel_ids"]:
        if cid.startswith("media-"):
            await ari("DELETE", f"/channels/{cid}", ok=(404,))
        else:
            await ari("POST", f"/channels/{cid}/continue", ok=(404, 409), **HUMAN)
            log.warning("rescued %s", cid)


async def listen(ari, http):
    while True:
        try:
            async with http.ws_connect(f"ws://{ARI_HOST}/ari/events", params={"app": APP},
                                       headers=ari.headers, heartbeat=20) as ws:
                log.info("connected to Asterisk, app=%s", APP)
                if not CALLS:
                    await rescue(ari)
                async for m in ws:
                    if m.type == aiohttp.WSMsgType.TEXT:
                        await on_event(json.loads(m.data), ari, http)
            log.warning("ARI connection closed")
        except (aiohttp.ClientError, OSError, RuntimeError) as e:
            log.error("ARI: %r", e)
        await asyncio.sleep(3)                         # Asterisk restart হলে আবার চেষ্টা


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    async with aiohttp.ClientSession() as http:
        try:
            await listen(Ari(http), http)
        finally:                                       # program বন্ধ হচ্ছে: সবাইকে মানুষের কাছে
            for t in TASKS:
                t.cancel()
            await asyncio.gather(*TASKS, return_exceptions=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
