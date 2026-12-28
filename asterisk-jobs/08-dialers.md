# Module 08: Dialer ও voice broadcast (Job 35-42)

[⬅ পূর্ববর্তী: IVR ও inbound call](07-ivr-and-inbound.md) | [Course home](README.md) | [পরবর্তী: VICIdial বসানো ➡](09-vicidial-setup.md)

**Level:** Advanced · **সময়:** ৭ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Dialer-এর প্রতিটা call-এর পথ](images/dialer-flow.svg)

## 8.0 আগে আইন, পরে code ⭐

[Module 02](02-before-you-start.md)-এর ৩ প্রশ্ন এখানে সবচেয়ে জরুরি: **অনুমতি আছে? নম্বর নিজের? কোন দেশে call যাবে?** উত্তর না পেলে bid করবেন না।

এই module-এর dialer [`labs/dialer.py`](labs/dialer.py) ইচ্ছা করেই এভাবে বানানো:

| নিয়ম | Code কী করে |
|---|---|
| অনুমতি নেই | `consent_date` খালি হলে call-ই করে না |
| "আর call করবেন না" | গ্রাহক `9` চাপলে `dnc.txt`-এ ওঠে, আর কখনো call নয় |
| রাতে call নয় | গ্রাহকের **নিজের** timezone ধরে ৯টা থেকে ২০টা |
| Provider-কে চাপ নয় | `CPS` (সেকেন্ডে কয়টা), `MAX_CALLS` (একসাথে কয়টা) |

**চালানো:**

```bash
python3 -m venv venv && venv/bin/pip install -r requirements.txt
cat > contacts.csv <<'END'
number,name,consent_date,timezone
+8801711000000,Rahim,2026-11-02,Asia/Dhaka
END
ARI_USER=dialer ARI_PASS=secret CALLER_ID=+8809611000000 MAX_CALLS=5 CPS=1 venv/bin/python dialer.py contacts.csv
cat results.csv
```

| অংশ | মানে |
|---|---|
| `python3 -m venv venv` | আলাদা Python ঘর, server-এর Python নষ্ট হয় না |
| `ARI_USER=... python` | এই একবারের জন্য environment variable |
| `CALLER_ID` | নিজের কেনা নম্বর। অন্যের নম্বর দেওয়া বেআইনি |
| `results.csv` | প্রতি নম্বরের ফল: transferred, no-answer, busy, opted-out... |

Asterisk দিকে: `ari.conf`-এ user `dialer` ([Asterisk Module 19](../asterisk/19-ari.md)) আর `[campaign-human]` context ([`jobs-dialplan.conf`](labs/jobs-dialplan.conf))।

---

<a id="job-35"></a>

## 💼 Job 35: অসমাপ্ত ARI/Python autodialer শেষ করা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/linux/asterisk-ari-python-developer-for) | গড় bid $454 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB |

**অন্যের অসমাপ্ত code ধরার নিয়ম:** আগে চালান, পরে পড়ুন, শেষে বদলান।

**ধাপ ১: কোথায় আছে বুঝুন**

```bash
git log --oneline | head -20
grep -rnE 'TODO|FIXME|pass$' --include='*.py' . | head -40
grep -rnoE '/(channels|bridges|playbacks|recordings)[a-zA-Z/{}_]*' --include='*.py' . | sort | uniq -c
```

| Command | কী জানায় |
|---|---|
| `git log --oneline` | আগের লোক কতদূর গেছে |
| `grep TODO\|pass$` | কোন কোন জায়গা ফাঁকা |
| শেষেরটা | কোন কোন ARI অংশ ব্যবহার হয়েছে |

**ধাপ ২: ফাঁকের তালিকা।** Autodialer-এ যা থাকতেই হবে:

| জিনিস | আছে? | না থাকলে যা হয় |
|---|---|---|
| WebSocket ছিঁড়লে আবার জোড়া | | রাতে dialer চুপচাপ মরে থাকে |
| `StasisEnd` ও `ChannelDestroyed` দুটোই ধরা | | না-ধরা call-এর হিসাব মেলে না, dialer আটকে যায় |
| একসাথে সর্বোচ্চ কয়টা (`Semaphore`) | | ১০০০ call একসাথে, provider বন্ধ করে দেয় |
| কোন নম্বর শেষ হয়েছে disk-এ লেখা | | Restart-এ একই মানুষকে আবার call |
| DNC, সময়, অনুমতি | | আইনি ঝামেলা |

⭐ সবচেয়ে কমন bug: কেউ না ধরলে call **Stasis-এ ঢোকেই না**। তাই শুধু `StasisStart`-এর জন্য বসে থাকলে সারাজীবন বসে থাকবে। Originate করার সময় নিজে `channelId` দিন, আর ওই id-র `ChannelDestroyed` event শুনুন:

```python
await http.post(f"http://{ARI}/ari/channels", headers=HEAD, params={
    "endpoint": "PJSIP/+8801711000000@trunk", "app": "dialer",
    "channelId": my_id, "callerId": CALLER_ID, "timeout": "30"})
```

`cause` বলে দেয় কী হয়েছে: 17 = busy, 19 = ধরেনি, 21 = কেটে দিয়েছে, 1 = ভুল নম্বর।

**ধাপ ৩:** আমাদের `dialer.py`-এর সাথে পাশাপাশি রেখে ফাঁক ভরুন।

**প্রমাণ:** ৬টা পরীক্ষামূলক নম্বর, ৬ রকম ফল, একটা `results.csv`।

---

<a id="job-36"></a>

## 💼 Job 36: দুই-তিন দিনে outbound IVR MVP (Docker)

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/twilio/rapid-ivr-obd-call-platform) | গড় bid $92 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB, Docker |

⏱️ ২ দিনের কাজ, তাই প্রথম দিনেই **ছোট পুরো রাস্তা**: এক নম্বরে call, এক প্রশ্ন, এক ফল।

```yaml
# compose.yaml
services:
  asterisk:
    build: ./asterisk
    network_mode: host
    volumes: ["./etc:/etc/asterisk", "./sounds:/var/lib/asterisk/sounds/en/custom:ro"]
    restart: unless-stopped
  dialer:
    build: ./dialer
    network_mode: host
    env_file: .env
    volumes: ["./data:/data"]
    working_dir: /data
    command: python /app/dialer.py contacts.csv
    depends_on: [asterisk]
```

| অংশ | মানে |
|---|---|
| `network_mode: host` | ⭐ RTP-র ১০ হাজার port Docker-এ map করলে server হাঁপায়। সোজা server-এর network নিন |
| `:ro` | শুধু পড়া |
| `env_file: .env` | Password এখানে, git-এ নয় |
| `restart: unless-stopped` | মরলে নিজে ওঠে |

Dialer-এর `Dockerfile`:

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt dialer.py ./
RUN pip install --no-cache-dir -r requirements.txt
```

`asterisk/` folder-এর Dockerfile: [Asterisk Module 36](../asterisk/36-docker-ansible-backup-upgrade.md)। চালু: `docker compose up -d --build`, দেখা: `docker compose logs -f dialer`।

⚠️ `network_mode: host` Linux-এ ঠিকমতো চলে। Windows বা Mac-এর Docker Desktop-এ RTP নিয়ে ঝামেলা হয়, Linux VM নিন।

**প্রমাণ:** নতুন ফাঁকা server-এ `git clone` + `docker compose up` = চলে।

---

<a id="job-37"></a>

## 💼 Job 37: Agent login সহ custom web dialer

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/api-developmet/custom-auto-dialer-build-40350374) | গড় bid $491 | ⚪ শেষ | ⭐⭐⭐ | 4 vCPU, 8 GB |

⭐ Client-কে প্রথমেই জিজ্ঞেস করুন: **"VICIdial বিনা মূল্যে এই কাজটাই করে। কেন নতুন বানাবেন?"** ভালো কারণ থাকলে (নিজের CRM, সহজ screen) নিচেরটা।

```
Browser (agent)              আপনার API            Asterisk
 ├ JsSIP: কণ্ঠ ──────────────── WSS ─────────────► PJSIP
 └ বোতাম: Next, Pause ─────► FastAPI ───── ARI ──► call + bridge
                               └── PostgreSQL: lead, agent, ফল
```

| Milestone | কী | প্রমাণ |
|---|---|---|
| ১ | Login + browser phone ([Asterisk Module 25](../asterisk/25-webrtc-and-wss.md), Job 69) | Agent নিজের voicemail শোনে |
| ২ | **Preview dialing:** agent "Next" চাপে, lead দেখে, call যায় | [`click2call.py`](labs/click2call.py) |
| ৩ | Disposition বোতাম: Sale, Callback, No interest | Database-এ লেখা |
| ৪ | Progressive: agent খালি হলেই পরের call | Drop 0% |
| ৫ | Report | দিনের CSV |

⚠️ "Predictive" (একজন agent-এর জন্য ৩টা call) শেষে, বা একদম না। মানুষ ধরল, কিন্তু agent নেই, সেটাই **drop**। আমেরিকায় ৩%-এর বেশি drop বেআইনি।

দুজন agent যেন একই lead না পায়:

```sql
UPDATE leads SET agent_id = 7, taken_at = now()
WHERE id = (SELECT id FROM leads WHERE status = 'new' ORDER BY id FOR UPDATE SKIP LOCKED LIMIT 1)
RETURNING id, name, number;
```

`FOR UPDATE SKIP LOCKED` = যেটা অন্য কেউ ধরেছে সেটা এড়িয়ে পরেরটা দাও (PostgreSQL)।

---

<a id="job-38"></a>

## 💼 Job 38: Survey campaign: IVR, TTS, Zoho CRM

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/zoho-crm/voice-blaster-survey-campaign-setup) | গড় bid $100 | ⚪ শেষ | ⭐⭐ | 2 vCPU, 4 GB |

**ধাপ ১: প্রশ্ন TTS দিয়ে।** একবার বানিয়ে file রাখুন, প্রতি call-এ নতুন করে বানাবেন না: খরচ ও দেরি দুটোই বাঁচে।

**ধাপ ২: survey**

```ini
[survey]
exten => s,1,Answer(500)
 same => n,Set(Q=1)
 same => n(ask),Read(ANS,custom/survey-q${Q},1,,2,6)
 same => n,GotoIf($["${ANS}" = "9"]?optout)
 same => n,Set(CDR(userfield)=${CDR(userfield)}q${Q}:${ANS}\;)
 same => n,Set(Q=$[${Q} + 1])
 same => n,GotoIf($[${Q} <= 3]?ask)
 same => n,Playback(custom/survey-thanks)
 same => n,Hangup()
 same => n(optout),Set(DB(dnc/${CALLERID(num)})=1)
 same => n,Playback(custom/survey-removed)
 same => n,Hangup()
```

| অংশ | মানে |
|---|---|
| `Read(ANS,file,1,,2,6)` | File বাজাও, ১টা সংখ্যা নাও, ২ বার চেষ্টা, ৬ সেকেন্ড |
| `userfield` | `q1:3;q2:5;q3:1;` জমা হয় |
| `\;` | Asterisk-এর config-এ `;` মানে comment, তাই সামনে `\` |
| `9` | তালিকা থেকে বাদ |

⚠️ Outbound call-এ `CALLERID(num)` আপনার নিজের নম্বর হতে পারে। গ্রাহকের নম্বর originate করার সময় variable-এ (`__CUST`) পাঠিয়ে সেটাই DNC-তে লিখুন।

**ধাপ ৩: Zoho CRM-এ লেখা**

```bash
curl -s -X PUT "https://www.zohoapis.com/crm/v8/Leads/$LEAD_ID" \
  -H "Authorization: Zoho-oauthtoken $TOKEN" -H "Content-Type: application/json" \
  -d '{"data":[{"Survey_Q1":"3","Survey_Q2":"5"}]}'
```

`PUT` = আগে থেকে থাকা lead বদলাও। Token ১ ঘণ্টায় মরে, refresh token দিয়ে নতুন নিতে হয়। Client-এর Zoho কোন region-এ দেখুন: `.com`, `.eu`, `.in`। API version-ও client-এর document থেকে মিলিয়ে নিন।

**প্রমাণ:** এক call → Zoho-তে তিনটা উত্তর। আর `9` চাপলে আর call যায় না।

---

<a id="job-39"></a>

## 💼 Job 39: শুভেচ্ছা বার্তা অনেককে একসাথে

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/ai-development/auto-dialer-for-bulk-greeting) | গড় bid $255 | ⚪ শেষ | ⭐⭐ | 2 vCPU, 4 GB |

সবচেয়ে সহজ dialer job: record করা শুভেচ্ছা, নিজের গ্রাহক, দিনে।

**ধাপ ১: audio:** `ffmpeg -i eid.mp3 -ar 8000 -ac 1 -c:a pcm_s16le /var/lib/asterisk/sounds/en/custom/greeting.wav`

**ধাপ ২: হিসাব আগে দিন**

| | হিসাব |
|---|---|
| ৫,০০০ মানুষ × ৩৫ সেকেন্ড | ২,৯১৭ মিনিট |
| একসাথে ২০ call, প্রতিটা প্রায় ৫০ সেকেন্ড (ring সহ) | ৫০০০ ÷ ২০ × ৫০ = ১২,৫০০ সেকেন্ড, প্রায় **৩.৫ ঘণ্টা** |
| খরচ | ২,৯১৭ × প্রতি মিনিটের দাম |

⭐ মিনিটের billing হলে ৩৫ সেকেন্ডও ১ মিনিট। Provider-কে জিজ্ঞেস করুন pulse কত: 1/1 না 60/60।

**ধাপ ৩:** `SOUND=sound:custom/greeting MAX_CALLS=20 CPS=2` দিয়ে `dialer.py`। আগে ৫ জন, তারপর ৫০, তারপর সবাই।

⚠️ বাংলাদেশে broadcast করতে নিজের operator বা IPTSP-র অনুমতি ও নিয়ম আগে জেনে নিন।

---

<a id="job-40"></a>

## 💼 Job 40: Voice broadcast-এর bug: কথা কেটে যায়

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/technology-programming/software-testing/voice-broadcast-system-bug-fixes-4503346) | $20/ঘণ্টা | ⚪ শেষ | ⭐⭐ | Client-এর system |

**লক্ষণ:** মানুষ ধরে, কিন্তু বার্তার প্রথম ২-৩ সেকেন্ড শোনে না।

| কারণ | কীভাবে চিনবেন | সমাধান |
|---|---|---|
| Audio পথ খোলার আগেই বাজানো | সবার প্রথম ০.৫ সেকেন্ড কাটা | `Answer(1000)` বা file-এর শুরুতে ১ সেকেন্ড নীরবতা |
| ধরার আগেই বাজানো (early media) | লম্বা ring হলে বেশি কাটে | `StasisStart` নয়, channel-এর `Up` অবস্থার পরে বাজান |
| AMD ভাবতে সময় নেয় | কয়েক সেকেন্ড চুপ, তারপর বার্তা | AMD ছোট করুন বা বাদ দিন |
| Voicemail-এর beep-এর আগে বাজানো | শুধু voicemail-এ মাঝখান থেকে শোনা যায় | `WaitForSilence(1500,1,20)` |
| Network-এ packet হারায় | মাঝে মাঝে শব্দ নেই | `rtp set stats on`, Module 04-এর Job 3 |

**সহজ ও নিশ্চিত সমাধান:** file-এর শুরুতে নীরবতা বসান:

```bash
ffmpeg -i msg.wav -af "adelay=1000" -ar 8000 -ac 1 msg-fixed.wav
```

`adelay=1000` = ১০০০ মিলিসেকেন্ড পরে শুরু।

**কোনটা আসল কারণ জানতে:** `MixMonitor` দিয়ে record করে শুনুন আপনার server কী পাঠিয়েছে। Server-এর recording-এ পুরোটা আছে কিন্তু ফোনে নেই? সমস্যা পথ খোলার সময়।

**প্রমাণ:** আগে ও পরে ৫টা করে recording।

---

<a id="job-41"></a>

## 💼 Job 41: Alarm-এ নিজে call করে ঘোষণা, relay সহ

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/voice-activated-auto-dialer-integration) | গড় bid $544 | ⚪ শেষ | ⭐⭐⭐ | Raspberry Pi বা mini PC |

**Client চায়:** কারখানার sensor বাজলে system নিজে call করে "Boiler-এ তাপ বেশি" বলবে, মাইকে ঘোষণাও দেবে, relay-ও চালাবে।

```
Sensor → relay contact → Raspberry Pi GPIO → Asterisk → ১. মোবাইলে call
                                                      → ২. IP speaker-এ ঘোষণা
                                                      → ৩. siren-এর relay
```

**ধাপ ১: contact পড়া** (Raspberry Pi):

```python
import os
from signal import pause

from gpiozero import Button, OutputDevice

alarm = Button(17, pull_up=True, bounce_time=0.5)
siren = OutputDevice(27, active_high=True, initial_value=False)

def fire():
    siren.on()
    for name in ("mgr1", "mgr2", "paging"):
        tmp = f"/var/spool/asterisk/tmp/{name}.call"
        with open(tmp, "w") as f:
            f.write(f"Channel: Local/{name}@alarm-to\nMaxRetries: 5\nRetryTime: 60\n"
                    "WaitTime: 30\nContext: alarm-say\nExtension: s\nPriority: 1\n")
        os.rename(tmp, f"/var/spool/asterisk/outgoing/{name}.call")

alarm.when_pressed = fire
alarm.when_released = siren.off
pause()
```

| অংশ | মানে |
|---|---|
| `Button(17)` | GPIO pin 17-এ তার দুটো জোড়া লাগলে "চাপা" |
| `bounce_time` | তারের কাঁপুনিকে ১০ বার alarm ভেবো না |
| `.call` file | ⭐ Asterisk-কে "এই call করো" বলার সবচেয়ে সহজ উপায় |
| `MaxRetries: 5` | না ধরলে আরও ৫ বার |
| `os.rename` | আগে পুরো লিখে তারপর সরাও, নাহলে Asterisk আধা file পড়ে ফেলে |

**ধাপ ২: dialplan:** বার্তা ২ বার, আর "শুনেছি" বলার জন্য ১:

```ini
[alarm-to]
exten => mgr1,1,Dial(PJSIP/01711000000@trunk,30)
exten => mgr2,1,Dial(PJSIP/01811000000@trunk,30)
exten => paging,1,Page(PJSIP/speaker1,i,10)
[alarm-say]
exten => s,1,Answer(1000)
 same => n,Set(N=0)
 same => n(again),Read(OK,custom/boiler-hot,1,,1,5)
 same => n,GotoIf($["${OK}" = "1"]?done)
 same => n,Set(N=$[${N} + 1])
 same => n,GotoIf($[${N} < 3]?again)
 same => n,Hangup()
 same => n(done),Set(DB(alarm/ack)=${STRFTIME(,,%F %T)})
 same => n,Hangup()
```

**ধাপ ৩: ⚠️ প্রাণের ব্যাপার।** এটা সরকারি অনুমোদিত fire alarm-এর **বদলি নয়**, বাড়তি খবর মাত্র। চুক্তিতে লিখে দিন। UPS দিন, আর internet গেলেও চলার জন্য GSM gateway বা দ্বিতীয় line রাখুন।

**প্রমাণ:** তার দুটো ছোঁয়ালে কত সেকেন্ডে ফোন বাজে, video সহ। প্রতি সপ্তাহে একটা পরীক্ষামূলক alarm-এর সময় ঠিক করে দিন।

---

<a id="job-42"></a>

## 💼 Job 42: Twilio/Plivo API দিয়ে অনেক call পাঠানো

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/technology-programming/data-science-analysis/api-and-virtual-number-management-expert-needed-4301117) | $460 | ⚪ শেষ | ⭐⭐ | 1 vCPU, 2 GB |

Server-এ Asterisk লাগে না, শুধু API:

```python
import csv
import os
import time

from twilio.rest import Client

tw = Client(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"])
for row in csv.DictReader(open("contacts.csv")):
    if not row["consent_date"]:
        continue
    call = tw.calls.create(
        to=row["number"], from_=os.environ["CALLER_ID"],
        url="https://example.com/voice", status_callback="https://example.com/status")
    print(row["number"], call.sid)
    time.sleep(1)
```

| অংশ | মানে |
|---|---|
| `url` | ধরলে Twilio এখানে জিজ্ঞেস করে "কী বলব?" |
| `status_callback` | শেষ হলে এখানে ফল পাঠায় |
| `sleep(1)` | নতুন account সাধারণত সেকেন্ডে ১টা call। দ্রুত পাঠালে জমে লাইনে থাকে |

`/voice` যা ফেরত দেয় (TwiML):

```xml
<Response>
  <Gather numDigits="1" action="/key" timeout="5">
    <Play>https://example.com/msg.mp3</Play>
  </Gather>
</Response>
```

**Webhook সত্যি Twilio থেকে এসেছে?** `X-Twilio-Signature` যাচাই করুন (`twilio.request_validator.RequestValidator`)। না করলে যে কেউ নকল ফল পাঠাতে পারে।

**Plivo-তে:** একই ভাবনা, নাম আলাদা: `answer_url`, আর TwiML-এর বদলে Plivo XML।

**প্রমাণ:** ১০ নম্বরের ফল-সহ CSV, আর খরচ।

---

## ✅ Checkpoint

- [ ] অনুমতি ছাড়া dialer চালাব না, আর client-কে কারণ বলতে পারি
- [ ] না-ধরা call কেন `StasisStart` দেয় না জানি
- [ ] ৫,০০০ call-এ কত সময় ও টাকা লাগে হিসাব করতে পারি
- [ ] Preview, progressive, predictive-এর পার্থক্য জানি

## 🧪 Practice

নিজের ৩টা softphone-এর নম্বর দিয়ে `contacts.csv` বানান। একটায় ধরুন ও ১ চাপুন, একটায় ৯, একটা ধরবেন না। `results.csv` ব্যাখ্যা করুন।

---

[⬅ পূর্ববর্তী: IVR ও inbound call](07-ivr-and-inbound.md) | [Course home](README.md) | [পরবর্তী: VICIdial বসানো ➡](09-vicidial-setup.md)
