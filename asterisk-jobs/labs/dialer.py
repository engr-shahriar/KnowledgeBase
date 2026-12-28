#!/usr/bin/env python3
"""Opt-in dialer: শুধু অনুমতি দেওয়া মানুষকে call, ARI দিয়ে।

contacts.csv: number,name,consent_date,timezone      dnc.txt: প্রতি line-এ একটা নম্বর
Caller 1 চাপলে মানুষের কাছে, 9 চাপলে আর কখনো call নয়।  ফল: results.csv
"""
import asyncio
import base64
import csv
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import aiohttp

ARI = os.getenv("ARI_HOST", "127.0.0.1:8088")
LOGIN = base64.b64encode(f"{os.getenv('ARI_USER', 'dialer')}:{os.environ['ARI_PASS']}".encode()).decode()
HEAD = {"Authorization": f"Basic {LOGIN}"}
ENDPOINT = os.getenv("ENDPOINT", "PJSIP/{number}@trunk")   # {number}-এর জায়গায় নম্বর বসবে
CALLER_ID = os.environ["CALLER_ID"]                        # নিজের কেনা নম্বর
SOUND = os.getenv("SOUND", "sound:custom/reminder")
MAX_CALLS = int(os.getenv("MAX_CALLS", "5"))               # একসাথে কয়টা
CPS = float(os.getenv("CPS", "1"))                         # সেকেন্ডে কয়টা নতুন call
TRIES = int(os.getenv("TRIES", "2"))
RETRY_AFTER = int(os.getenv("RETRY_AFTER", "3600"))
HOURS = (int(os.getenv("FROM_HOUR", "9")), int(os.getenv("TO_HOUR", "20")))
APP = "dialer"
CAUSE = {16: "no-key", 17: "busy", 18: "no-answer", 19: "no-answer", 21: "rejected", 1: "bad-number"}
WAIT = {}                                                  # channel id -> event queue


def allowed(row, dnc):
    """call করা যাবে? না গেলে কারণ ফেরত দেয়।"""
    if not re.fullmatch(r"\+?\d{4,15}", row["number"]):
        return "bad-number"
    if not row.get("consent_date"):
        return "no-consent"
    if row["number"] in dnc:
        return "dnc"
    hour = datetime.now(ZoneInfo(row["timezone"])).hour    # যাকে call করছি তার ঘড়ি
    return None if HOURS[0] <= hour < HOURS[1] else "outside-hours"


async def ari(http, method, path, **params):
    async with http.request(method, f"http://{ARI}/ari{path}", params=params, headers=HEAD) as r:
        text = await r.text()
        if r.status >= 400 and r.status != 404:
            raise RuntimeError(f"{path}: {r.status} {text.strip()}")
        return json.loads(text) if text else None


async def call(http, row):
    cid = f"dial-{row['number'].lstrip('+')}-{int(datetime.now().timestamp() * 1000)}"
    events = WAIT[cid] = asyncio.Queue()
    answered = False
    try:
        await ari(http, "POST", "/channels", endpoint=ENDPOINT.format(number=row["number"]),
                  app=APP, callerId=CALLER_ID, timeout=30, channelId=cid)
        async with asyncio.timeout(90):
            while True:
                e = await events.get()
                if e["type"] == "StasisStart":
                    answered = True
                    await ari(http, "POST", f"/channels/{cid}/play", media=SOUND)
                elif e["type"] == "ChannelDtmfReceived" and e["digit"] == "1":
                    await ari(http, "POST", f"/channels/{cid}/continue", context="campaign-human",
                              extension="s", priority=1)
                    return "transferred"
                elif e["type"] == "ChannelDtmfReceived" and e["digit"] == "9":
                    with open("dnc.txt", "a") as f:
                        f.write(row["number"] + "\n")
                    await ari(http, "DELETE", f"/channels/{cid}")
                    return "opted-out"
                elif e["type"] == "PlaybackFinished":      # ৫ সেকেন্ড key-র অপেক্ষা, তারপর রাখি
                    asyncio.get_running_loop().call_later(
                        5, lambda: asyncio.ensure_future(ari(http, "DELETE", f"/channels/{cid}")))
                elif e["type"] == "ChannelDestroyed":
                    return "no-key" if answered else CAUSE.get(e["cause"], f"failed-{e['cause']}")
    except TimeoutError:
        await ari(http, "DELETE", f"/channels/{cid}")
        return "timeout"
    except RuntimeError as err:
        print(err, file=sys.stderr)
        return "error"
    finally:
        WAIT.pop(cid, None)


async def listen(ws):
    async for m in ws:
        e = json.loads(m.data)
        cid = e.get("channel", {}).get("id") or e.get("playback", {}).get("target_uri", "")[8:]
        if cid in WAIT:
            WAIT[cid].put_nowait(e)


async def main():
    dnc = set(Path("dnc.txt").read_text().split()) if Path("dnc.txt").exists() else set()
    rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
    slots = asyncio.Semaphore(MAX_CALLS)
    new_file = not Path("results.csv").exists()
    out = open("results.csv", "a", newline="", encoding="utf-8")
    log = csv.writer(out)
    if new_file:
        log.writerow(["time", "number", "try", "result"])

    async def work(http, row):
        for n in range(1, TRIES + 1):
            async with slots:
                result = allowed(row, dnc) or await call(http, row)
            log.writerow([datetime.now().isoformat(timespec="seconds"), row["number"], n, result])
            out.flush()
            print(row["number"], n, result, flush=True)
            if result not in ("busy", "no-answer") or n == TRIES:
                return
            await asyncio.sleep(RETRY_AFTER)

    async with aiohttp.ClientSession() as http:
        async with http.ws_connect(f"ws://{ARI}/ari/events", params={"app": APP}, headers=HEAD,
                                   heartbeat=20) as ws:
            listener = asyncio.create_task(listen(ws))
            jobs = []
            for row in rows:
                jobs.append(asyncio.create_task(work(http, row)))
                await asyncio.sleep(1 / CPS)
            await asyncio.gather(*jobs)
            listener.cancel()


asyncio.run(main())
