"""7700: call-এর কণ্ঠ AI-এর কাছে, AI-এর কণ্ঠ call-এ।

FreeSWITCH-এর নিজের "unicast" দিয়ে: প্রতি ২০ms-এ এক UDP packet, কাঁচা L16।
এখানে AI-এর জায়গায় PracticeBot; আসল AI বসাতে শুধু ওই class বদলান।
"""
import array
import asyncio
import itertools
import math
from esl import serve

ports = itertools.cycle(range(40000, 40200, 2))


class PracticeBot:
    """মানুষ থামলে (০.৫ সেকেন্ড চুপ) যা বলেছেন তা ফিরিয়ে শোনায়। মাঝে কথা বললে থামে (barge-in)।"""

    def __init__(self, rate):
        self.rate, self.heard, self.quiet, self.talking = rate, bytearray(), 0, False
        self.out = bytearray(self.tone())

    def tone(self):
        n = int(self.rate * 0.3)
        return array.array("h", (int(6000 * math.sin(2 * math.pi * 660 * i / self.rate)) for i in range(n))).tobytes()

    def hear(self, pcm):
        s = array.array("h", pcm)
        loud = math.sqrt(sum(x * x for x in s) / max(len(s), 1)) > 400
        if loud:
            if self.out:
                self.out.clear()            # barge-in
            self.talking, self.quiet = True, 0
        elif self.talking:
            self.quiet += 1
        if self.talking:
            self.heard += pcm
        if self.talking and self.quiet > 25:
            self.out += self.heard
            self.heard, self.talking, self.quiet = bytearray(), False, 0

    def say(self, n):
        """পরের n byte কণ্ঠ; বলার কিছু না থাকলে নীরবতা।"""
        chunk = bytes(self.out[:n])
        del self.out[:n]
        return chunk.ljust(n, b"\0")


class Media(asyncio.DatagramProtocol):
    def __init__(self, bot, fs_addr):
        self.bot, self.fs_addr, self.packets = bot, fs_addr, 0

    def connection_made(self, tr):
        self.tr = tr

    def datagram_received(self, data, addr):
        self.packets += 1
        self.bot.hear(data)
        self.tr.sendto(self.bot.say(len(data)), self.fs_addr)   # FreeSWITCH-এর ঘড়িতেই উত্তর


async def call(fs, info):
    await fs.cmd("linger 2")
    await fs.cmd("myevents plain")
    await fs.execute("answer")
    rate = 8000
    async for e in fs:
        if e.get("Event-Name") == "CHANNEL_EXECUTE_COMPLETE" and e.get("Application") == "answer":
            rate = int(e.get("Channel-Read-Codec-Rate", 8000))
            break
        if e.get("Event-Name") == "CHANNEL_HANGUP":
            return
    p = next(ports)
    loop = asyncio.get_running_loop()
    tr, media = await loop.create_datagram_endpoint(
        lambda: Media(PracticeBot(rate), ("127.0.0.1", p)), local_addr=("127.0.0.1", p + 1))
    print("AI call", info.get("Caller-Caller-ID-Number"), rate, "Hz", flush=True)
    try:
        await fs.send("sendmsg\ncall-command: unicast\nlocal-ip: 127.0.0.1\n"
                      f"local-port: {p}\nremote-ip: 127.0.0.1\nremote-port: {p + 1}\ntransport: udp")
        async for e in fs:
            if e.get("Event-Name") == "DTMF" and e.get("DTMF-Digit") == "0":
                await fs.execute("transfer", "1001 XML default")     # মানুষের কাছে
            if e.get("Event-Name") == "CHANNEL_HANGUP":
                break
    finally:
        print("শেষ, packet:", media.packets, flush=True)
        tr.close()


asyncio.run(serve(call, port=8085))
