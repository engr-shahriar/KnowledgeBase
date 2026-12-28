#!/usr/bin/env python3
"""Practice AI: OpenAI Realtime-এর মতো একই event-এ কথা বলে, কিন্তু কোনো key বা টাকা লাগে না।

এটা আসল AI নয়: কথা বোঝে না, শুধু শব্দ শুরু ও শেষ ধরে সাজানো উত্তর দেয়।
১ম কথা -> সাধারণ উত্তর, ২য় -> order tool, ৩য় -> মানুষের কাছে transfer।
"""
import asyncio
import base64
import json
import os
import shutil
import subprocess

from aiohttp import WSMsgType, web

LOUD = int(os.getenv("LOUD", "500"))     # এর বেশি হলে "কথা"
FRAME = 160                              # 20 ms ulaw


def ulaw_to_int(b):
    b = ~b & 0xFF
    value = (((b & 0x0F) << 3) + 0x84) << ((b & 0x70) >> 4)
    return 0x84 - value if b & 0x80 else value - 0x84


TABLE = [abs(ulaw_to_int(b)) for b in range(256)]


def speak(text):
    """espeak-ng থাকলে বাংলা কণ্ঠ, না থাকলে একটা beep। ফল: 8 kHz ulaw।"""
    out = ["-ar", "8000", "-ac", "1", "-f", "mulaw", "-"]
    if shutil.which("espeak-ng"):
        wav = subprocess.run(["espeak-ng", "-v", "bn", "-s", "140", "--stdout", text],
                             capture_output=True, check=True).stdout
        cmd = ["ffmpeg", "-v", "error", "-i", "-", *out]
    else:
        wav = b""
        cmd = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=440:duration=2", *out]
    return subprocess.run(cmd, input=wav, capture_output=True, check=True).stdout


class Session:
    def __init__(self, ws):
        self.ws, self.n, self.turn = ws, 0, 0
        self.talking, self.loud, self.quiet, self.buf = False, 0, 0, b""

    async def send(self, kind, **data):
        await self.ws.send_json({"type": kind, **data})

    async def reply(self, text):
        self.n += 1
        item = f"item_{self.n}"
        audio = await asyncio.to_thread(speak, text)
        for i in range(0, len(audio), 4000):
            await self.send("response.output_audio.delta", item_id=item,
                            delta=base64.b64encode(audio[i:i + 4000]).decode())
        await self.send("response.output_audio.done", item_id=item)
        await self.send("response.output_audio_transcript.done", item_id=item, transcript=text)
        await self.send("response.done", response={"status": "completed", "output": [
            {"type": "message", "id": item}]})

    async def call_tool(self, name, **args):
        self.n += 1
        await self.send("response.done", response={"status": "completed", "output": [
            {"type": "function_call", "name": name, "call_id": f"call_{self.n}",
             "arguments": json.dumps(args)}]})

    async def heard(self):
        self.turn += 1
        if self.turn == 1:
            await self.reply("জি, আমি শুনতে পাচ্ছি। আপনার order number বলুন। আমি এখনই খুঁজে দেখছি, "
                             "একটু সময় দিন। এই ফাঁকে জানিয়ে রাখি, আমরা সারা দেশে পণ্য পৌঁছে দিই।")
        elif self.turn == 2:
            await self.call_tool("get_order_status", order_id="1234")
        else:
            await self.call_tool("transfer_to_human")

    async def audio(self, data):
        self.buf += data
        while len(self.buf) >= FRAME:
            frame, self.buf = self.buf[:FRAME], self.buf[FRAME:]
            if sum(TABLE[b] for b in frame) / FRAME > LOUD:
                self.loud, self.quiet = self.loud + 1, 0
            else:
                self.quiet += 1
                if self.quiet > 5:
                    self.loud = 0
            if not self.talking and self.loud >= 5:         # 100 ms শব্দ
                self.talking = True
                await self.send("input_audio_buffer.speech_started")
            elif self.talking and self.quiet >= 25:         # 500 ms চুপ
                self.talking = False
                await self.send("input_audio_buffer.speech_stopped")
                await self.heard()


async def handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    s, result = Session(ws), None
    print("AI: new call, model =", request.query.get("model"), flush=True)
    async for m in ws:
        if m.type != WSMsgType.TEXT:
            continue
        e = json.loads(m.data)
        if e["type"] == "input_audio_buffer.append":
            await s.audio(base64.b64decode(e["audio"]))
            continue
        print("AI got:", e["type"], flush=True)
        if e["type"] == "conversation.item.create":
            result = e["item"].get("output")
        elif e["type"] == "response.create":
            if s.n == 0:
                await s.reply("আসসালামু আলাইকুম। রূপসী স্টোরে স্বাগতম। কীভাবে সাহায্য করতে পারি?")
            elif result == "ok":
                await s.reply("একজন সহকর্মীর সাথে যুক্ত করছি, একটু ধরুন।")
            else:
                await s.reply(f"আপনার order {result}।")
    print("AI: call ended", flush=True)
    return ws


app = web.Application()
app.router.add_get("/v1/realtime", handler)
if __name__ == "__main__":
    web.run_app(app, host="127.0.0.1", port=9000, print=None)
