"""7500: Python-এ লেখা IVR। Order নম্বর নিয়ে অবস্থা বলে।"""
import asyncio
from esl import serve

ORDERS = {"1001": "ivr/ivr-call_answered_order_received.wav", "1002": "ivr/ivr-one_moment_please.wav"}


async def wait_app(fs, app):
    """ওই app শেষ না হওয়া পর্যন্ত অপেক্ষা; caller কেটে দিলে None।"""
    async for e in fs:
        if e.get("Event-Name") == "CHANNEL_HANGUP":
            return None
        if e.get("Event-Name") == "CHANNEL_EXECUTE_COMPLETE" and e.get("Application") == app:
            return e


async def call(fs, info):
    print("call:", info.get("Caller-Caller-ID-Number"), flush=True)
    await fs.cmd("linger 5")
    await fs.cmd("myevents plain")
    await fs.execute("answer")
    await fs.execute("play_and_get_digits",
                     "4 4 3 5000 # ivr/ivr-regarding_reference_number.wav "
                     "ivr/ivr-invalid_number_format.wav order_id \\d{4}")
    e = await wait_app(fs, "play_and_get_digits")
    if e is None:
        return
    order = e.get("variable_order_id", "")
    print("order:", order, flush=True)
    await fs.execute("playback", ORDERS.get(order, "ivr/ivr-please_check_number_try_again.wav"))
    if await wait_app(fs, "playback"):
        await fs.execute("hangup")


asyncio.run(serve(call, port=8084))
