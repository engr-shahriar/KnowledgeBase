# Module 19: Event Socket (২): Python-এ IVR ও dialer

[⬅ পূর্ববর্তী: Event Socket](18-event-socket-inbound.md) | [Course home](README.md) | [পরবর্তী: Database ➡](20-xml-curl-database.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Outbound socket: একটা call-এর গল্প](images/esl-outbound.svg)

## 19.1 Outbound socket: call নিজে আপনার program-এ আসে

```xml
<extension name="lab_socket">
  <condition field="destination_number" expression="^7500$">
    <action application="set" data="hangup_after_bridge=true"/>
    <action application="socket" data="127.0.0.1:8084 async full"/>
    <action application="log" data="ERR outbound_ivr.py চলছে না"/>
    <action application="answer"/>
    <action application="playback" data="ivr/ivr-call_cannot_be_completed_as_dialed.wav"/>
  </condition>
</extension>
```

| অংশ | মানে |
|---|---|
| `127.0.0.1:8084` | আপনার program এখানে শুনছে |
| ⭐ `async` | একটা কাজ চলার মাঝেও নতুন নির্দেশ দেওয়া যায়। না দিলে playback শেষ না হওয়া পর্যন্ত program অন্ধ |
| `full` | সব `api` command ব্যবহারের অনুমতি |

`socket`-এর পরের line গুলো চলে যখন program-এ **পৌঁছানো যায় না**। সবসময় একটা রাস্তা রাখুন, না হলে program বন্ধ মানে ফোন বন্ধ।

## 19.2 Order নম্বরের IVR

`labs/esl/outbound_ivr.py`-এর মূল অংশ:

```python
async def call(fs, info):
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
    await fs.execute("playback", ORDERS.get(order, "ivr/ivr-please_check_number_try_again.wav"))
    if await wait_app(fs, "playback"):
        await fs.execute("hangup")
```

| Command | মানে |
|---|---|
| `connect` | (`esl.py` নিজেই পাঠায়) "call-এর তথ্য দাও" |
| `myevents` | শুধু এই call-এর event |
| `linger 5` | Call শেষ হলেও ৫ সেকেন্ড সংযোগ রাখো, শেষ event যেন হারায় না |

⭐ `execute` **সাথে সাথে** ফিরে আসে, কাজ শেষ হওয়ার আগেই। শেষ হলো কি না জানতে `CHANNEL_EXECUTE_COMPLETE`-এর জন্য অপেক্ষা। এটা না বোঝাই নতুনদের এক নম্বর সমস্যা ("আমার playback আধা বেজে কেটে যায়")।

```bash
cd labs/esl
python3 outbound_ivr.py
```

`7500` ডায়াল, `1001` চাপুন।

Database বা API: `ORDERS.get(...)`-এর জায়গায় `await` করা যায় এমন library (`asyncpg`, `httpx`)। সাধারণ blocking library এক call-এ আটকে সব call আটকে দেয়।

## 19.3 Dialer: নিয়ম মেনে

![Dialer-এর গতি নিয়ন্ত্রণ](images/dialer.svg)

🔴 শুধু যারা **অনুমতি দিয়েছেন** তাদের call করুন: appointment মনে করানো, delivery-র খবর, নিজের customer। অনুমতি ছাড়া robocall অনেক দেশে বেআইনি, আর provider লাইন কেটে দেয়।

`numbers.csv`:

```
number
01711000001
01711000002
```

```bash
. <(sudo cat /root/freeswitch-lab.txt); export ESL_PASS
python3 dialer.py numbers.csv --max 2 --cps 1 --dial 'user/{n}@192.168.1.10'
```

| Option | মানে |
|---|---|
| `--max 2` | একসাথে সর্বোচ্চ ২টা |
| ⭐ `--cps 1` | সেকেন্ডে ১টার বেশি নতুন নয় (provider-এর সীমা) |
| `--dial` | কোথা দিয়ে। আসল: `sofia/gateway/provider1/88{n}` |
| `--app` | ধরলে কী হবে, default: IVR 7100 |
| `--hours 9-18` | এই সময়ের বাইরে থেমে যায় |
| `dnc.txt` | এখানকার নম্বর বাদ |

ভেতরের তিনটা ভাবনা, যেকোনো dialer-এ লাগবে:

1. **Semaphore** দিয়ে একসাথের সীমা: জায়গা খালি না হলে পরের call নয়
2. নিজে বানানো `origination_uuid`, তাই কোন event কোন নম্বরের, খুঁজতে হয় না
3. দুই পথে শেষ ধরা: `CHANNEL_HANGUP_COMPLETE`, আর `BACKGROUND_JOB`-এর `-ERR` (channel তৈরিই হয়নি)। দ্বিতীয়টা ভুললে জায়গা ফেরত আসে না, dialer আস্তে আস্তে জমে যায়

ফল `result.csv`-তে: সময়, নম্বর, cause, সেকেন্ড।

## 19.4 উত্তর দিল মানুষ, না voicemail?

| উপায় | নির্ভরযোগ্যতা |
|---|---|
| ⭐ "শুনতে ১ চাপুন" | সবচেয়ে ভালো, ভুল প্রায় নেই |
| প্রথম কথার দৈর্ঘ্য (`wait_for_silence`) | মোটামুটি: মানুষ বলে "হ্যালো?" আর থামে, মেশিন লম্বা বলে |
| `mod_avmd` (beep ধরা) | Beep-এর **পরে** বার্তা রাখতে। আলাদা build |

```xml
<action application="wait_for_silence" data="300 25 3 5000"/>
```

ক্রম: energy-র সীমা, ৩০ ms-এর কতগুলো চুপ টুকরো, কয়বার, সর্বোচ্চ ms। নিজের নম্বরে মেপে মান ঠিক করুন।

## 19.5 Agent-ওয়ালা dialer-এর ধরন

| ধরন | কীভাবে | ঝুঁকি |
|---|---|---|
| **Preview** | Agent দেখে, নিজে চাপে | নেই, ধীর |
| **Progressive** | এক agent খালি = এক call | নেই বললেই চলে |
| **Predictive** | হিসাব করে বেশি call | ধরলেন কিন্তু agent নেই (abandoned)। আইনে সীমা থাকে, অনেক দেশে ৩% |

Progressive বানাতে: `callcenter_config queue count agents support@lab Available` দেখে ততগুলো call, ধরলে `&callcenter(support@lab)`। Predictive দরকার হলে নিজে বানানোর আগে VICIdial-এর মতো তৈরি system দেখুন।

## 19.6 Production-এ নেওয়ার আগে

| করুন | কেন |
|---|---|
| `systemd` service, `Restart=always` | Program পড়লে নিজে ওঠে |
| Socket বিচ্ছিন্ন হলে আবার connect | FreeSWITCH restart হয় |
| শুরুতে `show channels as json` | চলমান call-এর অবস্থা জানা |
| প্রতিটা call-এ `try/finally` | এক call-এর ভুলে সব না পড়ে |
| Program আলাদা server-এ হলে VPN | ESL-এ encryption নেই |

`/etc/systemd/system/fs-ivr.service`:

```ini
[Unit]
After=freeswitch.service
[Service]
User=fsapp
WorkingDirectory=/opt/fsapp
ExecStart=/usr/bin/python3 outbound_ivr.py
Restart=always
RestartSec=2
[Install]
WantedBy=multi-user.target
```

## Practice

1. `outbound_ivr.py` বন্ধ রেখে `7500` ডায়াল: বিকল্প পথ কাজ করল?
2. IVR-এ যোগ করুন: ভুল order নম্বর দুবার হলে `transfer 1001 XML default`।
3. Dialer-এ যোগ করুন: `USER_BUSY` হলে ১০ মিনিট পর আবার, সর্বোচ্চ ৩ বার।

**Checkpoint:** `execute` কেন সাথে সাথে ফেরে, আর তার জন্য কোন event-এর অপেক্ষা করেন।

---

[⬅ পূর্ববর্তী: Event Socket](18-event-socket-inbound.md) | [Course home](README.md) | [পরবর্তী: Database ➡](20-xml-curl-database.md)
