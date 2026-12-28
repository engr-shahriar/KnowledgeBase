"""ছোট, নিয়ম মানা dialer: numbers.csv থেকে একসাথে সর্বোচ্চ N call।

  ESL_PASS=... python3 dialer.py numbers.csv --max 2 --cps 1
শুধু যারা অনুমতি দিয়েছেন তাদের নম্বর; dnc.txt-এর নম্বর বাদ যায়।
"""
import argparse
import asyncio
import csv
import os
import re
import uuid
from datetime import datetime
from esl import connect

p = argparse.ArgumentParser()
p.add_argument("csv")
p.add_argument("--max", type=int, default=2)
p.add_argument("--cps", type=float, default=1)
p.add_argument("--dial", default="sofia/gateway/provider1/{n}")
p.add_argument("--app", default="&transfer(7100 XML default)")
p.add_argument("--cid", default="09610000001")
p.add_argument("--hours", default="9-18")
a = p.parse_args()


def dnc():
    try:
        return {x.strip() for x in open("dnc.txt")}
    except FileNotFoundError:
        return set()


async def main():
    lo, hi = map(int, a.hours.split("-"))
    fs = await connect(password=os.environ.get("ESL_PASS", "ClueCon"))
    await fs.cmd("event plain CHANNEL_HANGUP_COMPLETE BACKGROUND_JOB")
    waiting, jobs = {}, {}
    slots = asyncio.Semaphore(a.max)
    out = open("result.csv", "a", newline="")
    log = csv.writer(out)

    def finish(uid, cause, sec):
        num = waiting.pop(uid, None)
        if num:
            log.writerow([datetime.now().isoformat(timespec="seconds"), num, cause, sec])
            out.flush()
            print(num, cause, sec, flush=True)
            slots.release()

    async def listen():
        async for e in fs:
            if e["Event-Name"] == "CHANNEL_HANGUP_COMPLETE":
                finish(e.get("Unique-ID"), e.get("Hangup-Cause"), e.get("variable_billsec", "0"))
            elif e["Event-Name"] == "BACKGROUND_JOB":
                uid = jobs.pop(e.get("Job-UUID"), None)
                if e["_body"].startswith("-ERR"):       # channel তৈরিই হয়নি
                    finish(uid, e["_body"].strip()[5:], "0")

    task = asyncio.create_task(listen())
    block = dnc()
    for row in csv.DictReader(open(a.csv)):
        n = row["number"].strip()
        if not re.fullmatch(r"\d{4,15}", n) or n in block:
            print(n, "SKIP", flush=True)
            continue
        if not lo <= datetime.now().hour < hi:
            print("এখন call-এর সময় নয়, থামছি", flush=True)
            break
        await slots.acquire()
        uid = str(uuid.uuid4())
        waiting[uid] = n
        opts = (f"origination_uuid={uid},origination_caller_id_number={a.cid},"
                "originate_timeout=30,ignore_early_media=true")
        jobs[await fs.bgapi(f"originate {{{opts}}}{a.dial.format(n=n)} {a.app}")] = uid
        await asyncio.sleep(1 / a.cps)
    while waiting:
        await asyncio.sleep(0.2)
    task.cancel()


asyncio.run(main())
