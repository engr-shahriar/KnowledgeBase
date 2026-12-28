"""FreeSWITCH Event Socket-এর ছোট asyncio client। বাড়তি package লাগে না।

  fs = await connect("127.0.0.1", 8021, "password")
  print(await fs.api("status"))
"""
import asyncio
from urllib.parse import unquote


def parse(text):
    """'Name: value' line গুলোকে dict বানায়।"""
    out = {}
    for line in text.split("\n"):
        k, sep, v = line.partition(": ")
        if sep:
            out[k] = unquote(v.strip())
    return out


class ESL:
    def __init__(self, reader, writer):
        self.r, self.w = reader, writer
        self.events = asyncio.Queue()
        self.replies = asyncio.Queue()
        self.lock = asyncio.Lock()
        self.closed = asyncio.Event()

    async def _read(self):
        """একটা পুরো বার্তা: header, ফাঁকা line, তারপর Content-Length byte body।"""
        head = (await self.r.readuntil(b"\n\n")).decode("utf-8", "replace")
        h = {}
        for line in head.strip().split("\n"):
            k, sep, v = line.partition(": ")
            if sep:
                h[k] = v
        n = int(h.get("Content-Length", 0))
        body = (await self.r.readexactly(n)).decode("utf-8", "replace") if n else ""
        return h, body

    async def _pump(self):
        try:
            while True:
                h, body = await self._read()
                kind = h.get("Content-Type", "")
                if kind == "text/event-plain":
                    head, _, extra = body.partition("\n\n")
                    ev = parse(head)
                    ev["_body"] = extra
                    await self.events.put(ev)
                elif kind in ("command/reply", "api/response"):
                    await self.replies.put((h, body))
                elif kind == "text/disconnect-notice" and h.get("Content-Disposition") != "linger":
                    break
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            self.closed.set()
            await self.events.put(None)
            await self.replies.put(({"Reply-Text": "-ERR closed"}, "-ERR closed"))

    async def send(self, text):
        async with self.lock:
            self.w.write((text.rstrip("\n") + "\n\n").encode())
            await self.w.drain()
            return await self.replies.get()

    async def cmd(self, text):
        h, _ = await self.send(text)
        return h.get("Reply-Text", "")

    async def api(self, text):
        _, body = await self.send("api " + text)
        return body.strip()

    async def bgapi(self, text):
        """Job-UUID ফেরত দেয়; ফল আসে BACKGROUND_JOB event-এ।"""
        h, _ = await self.send("bgapi " + text)
        return h.get("Job-UUID", "")

    async def execute(self, app, arg="", uuid=None, lock=True):
        msg = "sendmsg" + (f" {uuid}" if uuid else "")
        msg += f"\ncall-command: execute\nexecute-app-name: {app}"
        if lock:
            msg += "\nevent-lock: true"
        if arg:
            data = arg.encode()
            msg += f"\ncontent-type: text/plain\ncontent-length: {len(data)}\n\n{arg}"
        async with self.lock:
            self.w.write((msg + "\n\n").encode())
            await self.w.drain()
            h, _ = await self.replies.get()
            return h.get("Reply-Text", "")

    async def __aiter__(self):
        while (ev := await self.events.get()) is not None:
            yield ev

    def close(self):
        self.w.close()


async def connect(host="127.0.0.1", port=8021, password="ClueCon"):
    """Inbound mode: আমরা FreeSWITCH-এ ঢুকি।"""
    r, w = await asyncio.open_connection(host, port)
    fs = ESL(r, w)
    await fs._read()                       # Content-Type: auth/request
    w.write(f"auth {password}\n\n".encode())
    h, _ = await fs._read()
    if not h.get("Reply-Text", "").startswith("+OK"):
        raise PermissionError(h.get("Reply-Text"))
    fs.task = asyncio.create_task(fs._pump())
    return fs


async def serve(handler, host="127.0.0.1", port=8084):
    """Outbound mode: প্রতি call-এ FreeSWITCH আমাদের কাছে আসে।"""
    async def on_call(r, w):
        fs = ESL(r, w)
        w.write(b"connect\n\n")
        h, body = await fs._read()
        info = {k: unquote(v) for k, v in h.items()}
        fs.task = asyncio.create_task(fs._pump())
        try:
            await handler(fs, info)
        finally:
            fs.close()
    srv = await asyncio.start_server(on_call, host, port)
    async with srv:
        await srv.serve_forever()
