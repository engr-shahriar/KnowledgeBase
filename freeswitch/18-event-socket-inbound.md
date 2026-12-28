# Module 18: Event Socket (১): বাইরে থেকে FreeSWITCH চালানো

[⬅ পূর্ববর্তী: Lua দিয়ে call চালানো](17-lua.md) | [Course home](README.md) | [পরবর্তী: Event Socket ➡](19-event-socket-outbound-dialer.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Event Socket-এর দুই দিক](images/esl.svg)

## 18.1 একটাই দরজা, সব ক্ষমতা

**Event Socket (ESL)** হলো একটা TCP port (8021)। এতে ঢুকে আপনার program:

- যেকোনো `fs_cli` command চালাতে পারে (`fs_cli` নিজেও এটাই ব্যবহার করে!)
- প্রতিটা ঘটনার খবর পায়: call এলো, ধরল, বোতাম চাপল, শেষ হলো

| ধরন | কে কাকে ডাকে | কাজ |
|---|---|---|
| **Inbound** (এই module) | আপনার program → FreeSWITCH | Dashboard, dialer, click-to-call |
| **Outbound** ([Module 19](19-event-socket-outbound-dialer.md)) | FreeSWITCH → আপনার program, প্রতি call-এ | IVR, AI |

⚠️ নাম দুটো FreeSWITCH-এর দিক থেকে। Call-এর inbound/outbound-এর সাথে মেলাবেন না।

🔴 এই দরজা মানে পুরো server। তাই `listen-ip` = `127.0.0.1` আর লম্বা password (`install.sh` করে দেয়)। Default password `ClueCon` সারা দুনিয়া জানে। অন্য server থেকে লাগলে SSH tunnel বা VPN, আর `apply-inbound-acl`।

## 18.2 হাতে কথা বলা: protocol-টা এত সহজ

```bash
nc 127.0.0.1 8021
```

```
Content-Type: auth/request

auth আপনার-password

Content-Type: command/reply
Reply-Text: +OK accepted

api status

Content-Type: api/response
Content-Length: 337

UP 0 years, 0 days, ...
```

প্রতিটা command-এর পর **একটা ফাঁকা line** (Enter দুবার)। উত্তরও header, ফাঁকা line, তারপর `Content-Length` যত বলে তত byte।

| Command | কাজ |
|---|---|
| `api X` | চালাও, ফল আসা পর্যন্ত আটকে থাকো |
| ⭐ `bgapi X` | পেছনে চালাও, এখনই `Job-UUID` দাও, ফল পরে `BACKGROUND_JOB` event-এ |
| `event plain A B` | এই event-গুলো পাঠাও |
| `filter Unique-ID x` | শুধু এই call-এর |
| `sendmsg <uuid>` | চলমান call-এ application চালাও |

🔴 `originate` কখনো `api` দিয়ে নয়: ৩০ সেকেন্ড রিং হলে আপনার program ৩০ সেকেন্ড আটকে। `bgapi`।

## 18.3 Python client

`labs/esl/esl.py` ১৫০ লাইনের ছোট asyncio client, কোনো package লাগে না। পড়লে protocol-টা পুরো পরিষ্কার হয়।

```python
import asyncio, os
from esl import connect

async def main():
    fs = await connect("127.0.0.1", 8021, os.environ["ESL_PASS"])
    print(await fs.api("status"))
    job = await fs.bgapi("originate user/1001 &echo")
    await fs.cmd("event plain BACKGROUND_JOB")
    async for e in fs:
        if e.get("Job-UUID") == job:
            print(e["_body"])
            break

asyncio.run(main())
```

```bash
cd labs/esl
. <(sudo cat /root/freeswitch-lab.txt); export ESL_PASS
python3 monitor.py
```

`monitor.py`-এর output, একটা call চলার সময়:

```
▶ শুরু   1002 -> 1001  inbound
▶ শুরু   1002 -> 1001  outbound
✔ ধরেছে  1002 -> 1001
■ শেষ    1002 -> 1001  NORMAL_CLEARING  6s
```

অন্য ভাষা: Node.js-এ `modesl`/`esl`, Go-তে `eslgo`, আর FreeSWITCH-এর নিজের `libs/esl`-এ C, PHP, Perl, Lua। বাছার আগে শেষ release কবে দেখে নিন।

## 18.4 জরুরি event

| Event | কখন |
|---|---|
| `CHANNEL_CREATE` | Leg তৈরি |
| `CHANNEL_PROGRESS` | রিং |
| `CHANNEL_ANSWER` | ধরল |
| `CHANNEL_BRIDGE` / `CHANNEL_UNBRIDGE` | জোড়া / খোলা |
| `DTMF` | বোতাম |
| `CHANNEL_EXECUTE_COMPLETE` | একটা application শেষ |
| ⭐ `CHANNEL_HANGUP_COMPLETE` | শেষ, সব হিসাব সহ (`billsec`) |
| `CUSTOM sofia::register` | ফোন login |
| `CUSTOM sofia::gateway_state` | Provider উঠল বা পড়ল |
| `CUSTOM callcenter::info` | Queue |
| `BACKGROUND_JOB` | `bgapi`-র ফল |

`CUSTOM` লিখলে তার পরের সবগুলো subclass ধরা হয়, তাই `CUSTOM` **সবার শেষে** লিখুন।

⚠️ `event plain ALL` শুধু শেখার সময়। ব্যস্ত server-এ প্রতি সেকেন্ডে হাজার event।

⚠️ `CHANNEL_HANGUP` নয়, `CHANNEL_HANGUP_COMPLETE` ধরুন। প্রথমটায় `billsec` তখনো বসেনি।

## 18.5 Click-to-call

CRM-এ নম্বরে click: আগে agent-এর ফোন বাজে, ধরলে customer-কে call।

```python
cmd = ("originate {origination_caller_id_number=09610000001,"
       "originate_timeout=20}user/1001 01711223344 XML default")
job = await fs.bgapi(cmd)
```

Web থেকে নম্বর নিলে **যাচাই**:

```python
import re
if not re.fullmatch(r"01[3-9]\d{8}", number):
    raise ValueError("নম্বর ঠিক নয়")
```

🔴 যাচাই না করলে কেউ নম্বরের ঘরে `1 &system(...)` লিখে server-এ command চালাতে পারে। `$`, `{`, `&`, নতুন line, সব এই string-এ বিপজ্জনক। Production-এ `disable_system_api_commands=true` রাখুন ([Module 24](24-security.md)), তবে সেটা যাচাইয়ের বদলে নয়।

## 18.6 চলমান call-এ হাত দেওয়া

```bash
fs_cli -x 'uuid_transfer <uuid> 1002 XML default'
fs_cli -x 'uuid_broadcast <uuid> ivr/ivr-hello.wav both'
fs_cli -x 'uuid_hold toggle <uuid>'
fs_cli -x 'uuid_audio <uuid> start read mute 1'
fs_cli -x 'uuid_dump <uuid>'
fs_cli -x 'uuid_bridge <uuid-1> <uuid-2>'
fs_cli -x 'uuid_kill <uuid> USER_BUSY'
```

`uuid_dump` একটা চলমান call-এর **সব** variable দেখায়, debug-এর সেরা বন্ধু।

## Practice

1. `nc` দিয়ে হাতে login করে `api show calls` চালান।
2. `monitor.py`-তে যোগ করুন: gateway `REGED` থেকে অন্য কিছু হলে লাল লেখা।
3. ছোট web page: একটা ঘর, একটা বোতাম, click-to-call। যাচাই সহ।

**Checkpoint:** `api` আর `bgapi`-র তফাত, আর 8021 internet-এ খুললে কী হয়।

---

[⬅ পূর্ববর্তী: Lua দিয়ে call চালানো](17-lua.md) | [Course home](README.md) | [পরবর্তী: Event Socket ➡](19-event-socket-outbound-dialer.md)
