"""Prometheus exporter: 127.0.0.1:9282/metrics।  ESL_PASS=... python3 metrics.py"""
import asyncio
import json
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "esl"))
from esl import connect


async def collect():
    fs = await connect(password=os.environ["ESL_PASS"])
    try:
        st = json.loads(await fs.api("json " + json.dumps({"command": "status", "data": ""})))["response"]
        s = st["sessions"]
        out = [
            "freeswitch_up 1",
            f'freeswitch_sessions {s["count"]["active"]}',
            f'freeswitch_sessions_total {s["count"]["total"]}',
            f'freeswitch_sessions_max {s["count"]["limit"]}',
            f'freeswitch_sessions_per_second {s["rate"]["current"]}',
            f'freeswitch_cpu_idle_percent {st["idleCPU"]["allowed"]}',   # নাম অদ্ভুত, মানটা এখনকার idle
        ]
        regs = await fs.api("show registrations count")
        out.append("freeswitch_registrations " + regs.split()[0])
        for line in (await fs.api("sofia status")).splitlines():
            p = [x.strip() for x in line.split("\t") if x.strip()]
            if len(p) >= 4 and p[1] == "gateway":
                ok = int(p[-1].split()[0] in ("REGED", "NOREG"))
                out.append('freeswitch_gateway_ok{gateway="%s"} %d' % (p[0].split("::")[-1], ok))
        return "\n".join(out) + "\n"
    finally:
        fs.close()


async def http(r, w):
    await r.readuntil(b"\r\n\r\n")
    try:
        body = await asyncio.wait_for(collect(), 5)
    except Exception as e:
        body = "freeswitch_up 0\n"
        print("ভুল:", e, flush=True)
    w.write(f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(body.encode())}\r\n"
            f"Connection: close\r\n\r\n{body}".encode())
    await w.drain()
    w.close()


async def main():
    srv = await asyncio.start_server(http, "127.0.0.1", 9282)
    async with srv:
        await srv.serve_forever()

asyncio.run(main())
