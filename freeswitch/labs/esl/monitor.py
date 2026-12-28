"""সব call-এর live খবর। চালান: ESL_PASS=... python3 monitor.py"""
import asyncio
import os
from esl import connect


async def main():
    fs = await connect(password=os.environ.get("ESL_PASS", "ClueCon"))
    print(await fs.cmd("event plain CHANNEL_CREATE CHANNEL_ANSWER CHANNEL_HANGUP_COMPLETE "
                       "CUSTOM sofia::register sofia::gateway_state callcenter::info"), flush=True)
    async for e in fs:
        name = e.get("Event-Subclass") or e.get("Event-Name")
        who = f'{e.get("Caller-Caller-ID-Number", "")} -> {e.get("Caller-Destination-Number", "")}'
        if name == "CHANNEL_HANGUP_COMPLETE":
            print(f'■ শেষ    {who}  {e.get("Hangup-Cause")}  {e.get("variable_billsec")}s', flush=True)
        elif name == "CHANNEL_CREATE":
            print(f'▶ শুরু   {who}  {e.get("Call-Direction")}', flush=True)
        elif name == "CHANNEL_ANSWER":
            print(f'✔ ধরেছে  {who}', flush=True)
        elif name == "sofia::register":
            print(f'☎ register {e.get("from-user")} {e.get("network-ip")}', flush=True)
        elif name == "sofia::gateway_state":
            print(f'⇄ gateway {e.get("Gateway")} {e.get("State")}', flush=True)
        elif name == "callcenter::info":
            print(f'☰ queue  {e.get("CC-Action")} {e.get("CC-Agent", "")}', flush=True)


asyncio.run(main())
