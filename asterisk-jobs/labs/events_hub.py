#!/usr/bin/env python3
"""AMI-র খবর বাইরে পাঠায়: Telegram-এ alert, আর প্রতিটা CDR JSON হয়ে webhook-এ।

manager.conf-এর user-এ read=system,call,cdr আর cdr_manager.conf-এ enabled=yes লাগবে।
"""
import asyncio
import os

import aiohttp

HOST, PORT = os.getenv("AMI_HOST", "127.0.0.1"), int(os.getenv("AMI_PORT", "5038"))
USER, SECRET = os.getenv("AMI_USER", "hub"), os.environ["AMI_SECRET"]
TG = os.getenv("TELEGRAM_API", "https://api.telegram.org")
TOKEN, CHAT = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT")
WEBHOOK = os.getenv("CDR_WEBHOOK")
TASKS = set()


def alert(e):
    """কোন ঘটনায় কী লেখা যাবে; না লাগলে None।"""
    kind = e.get("Event")
    if kind == "ContactStatus" and e["ContactStatus"] in ("Unreachable", "Reachable", "Removed"):
        icon = "✅" if e["ContactStatus"] == "Reachable" else "🔴"
        return f"{icon} {e['AOR']}: {e['ContactStatus']}"
    if kind == "Registry" and e["Status"] in ("Rejected", "Unregistered", "Registered"):
        return f"☎️ Trunk {e['Username']}: {e['Status']}"
    if kind == "Cdr" and e["Disposition"] in ("NO ANSWER", "BUSY", "FAILED"):
        return f"📵 {e['Source'] or 'unknown'} → {e['Destination']}: {e['Disposition']}"
    return None


async def post(http, url, data):
    for wait in (0, 2, 10):                      # একবারে না গেলে আরও দুবার
        await asyncio.sleep(wait)
        try:
            async with http.post(url, json=data, timeout=aiohttp.ClientTimeout(total=10)) as r:
                if r.status < 300:
                    return
        except (aiohttp.ClientError, TimeoutError):
            pass
    print("could not deliver", data, flush=True)


def send(http, url, data):
    task = asyncio.create_task(post(http, url, data))
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)


async def packets(reader):
    e = {}
    while line := await reader.readline():
        line = line.decode(errors="replace").rstrip("\r\n")
        if line:
            key, _, value = line.partition(": ")
            e[key] = value
        elif e:
            yield e
            e = {}


async def run(http):
    reader, writer = await asyncio.open_connection(HOST, PORT)
    await reader.readline()                      # "Asterisk Call Manager/..."
    writer.write(f"Action: Login\r\nUsername: {USER}\r\nSecret: {SECRET}\r\n\r\n".encode())
    async for e in packets(reader):
        if e.get("Response") == "Error":
            raise SystemExit(f"AMI login failed: {e.get('Message')}")
        if e.get("Response") == "Success":
            print("connected to AMI", flush=True)
        if TOKEN and (text := alert(e)):
            send(http, f"{TG}/bot{TOKEN}/sendMessage", {"chat_id": CHAT, "text": text})
        if WEBHOOK and e.get("Event") == "Cdr":
            send(http, WEBHOOK, e)


async def main():
    async with aiohttp.ClientSession() as http:
        while True:
            try:
                await run(http)
            except OSError as err:
                print("AMI:", err, flush=True)
            await asyncio.sleep(5)               # Asterisk restart হলে আবার


asyncio.run(main())
