# Module 40: Project: Asterisk + ARI + AI Agent, ধাপে ধাপে

[⬅ পূর্ববর্তী: Expert হওয়ার পথ: Capstone, Interview, Roadmap](39-expert-path.md) | [Course home](README.md)

**Level:** Expert · **সময়:** ৫–৬ ঘণ্টা · **Hands-on:** হ্যাঁ (Python)

---

## 40.1 এই module-এ কী বানাবেন

[Module 19](19-ari.md)-এ ARI শিখেছেন, [Module 20](20-ai-voice-and-media-streaming.md)-এ audio stream করা। এখানে দুটো জোড়া লাগিয়ে একটা পূর্ণ **AI ফোন সহকারী** বানাবেন:

- গ্রাহক `700`-এ call করবে, AI সালাম দিয়ে কথা বলবে
- গ্রাহক মাঝে কথা বললে AI সাথে সাথে **থামবে** (barge-in)
- "আমার order কোথায়?" বললে AI আপনার **database** থেকে খবর এনে বলবে
- "মানুষ চাই" বললে বা `0` চাপলে call **মানুষের কাছে** যাবে
- AI, program বা internet নষ্ট হলেও গ্রাহক **মানুষের কাছে** পৌঁছাবে

**সব code এই folder-এ:** [`labs/ai-agent/`](labs/ai-agent/)

| File | কাজ |
|---|---|
| [`agent.py`](labs/ai-agent/agent.py) | আসল program: Asterisk আর AI-এর মাঝের সেতু |
| [`practice_ai.py`](labs/ai-agent/practice_ai.py) | নকল AI, key ও টাকা ছাড়া শেখার জন্য |
| [`requirements.txt`](labs/ai-agent/requirements.txt) | লাগবে এমন Python package |
| [`ai-agent.env.example`](labs/ai-agent/ai-agent.env.example) | Setting-এর নমুনা |
| [`ai-agent.service`](labs/ai-agent/ai-agent.service) | systemd service |

> **কী পরীক্ষা করা, কী নয় (ডিসেম্বর ২০২৬):** Asterisk 22.12-তে `practice_ai.py` দিয়ে আসল call করে সব ধাপ চালানো হয়েছে: সালাম, barge-in, order খোঁজা, transfer, লম্বা উত্তর, আর AI বা program মাঝপথে মেরে ফেলা। **আসল OpenAI key দিয়ে চালানো হয়নি**; সেই অংশ OpenAI-এর official documentation মিলিয়ে লেখা। তাই ধাপ ৭-এ নিজের key দিয়ে আগে নিজে call করে দেখুন, তারপর গ্রাহককে দিন।

---

## 40.2 Theory: পাঁচটা চরিত্র ⭐

একটা রেস্তোরাঁ ভাবুন:

| চরিত্র | রেস্তোরাঁয় | কাজ |
|---|---|---|
| **Caller** | গ্রাহক | কথা বলে |
| **Asterisk** | রেস্তোরাঁর ভবন | Call ধরে, শব্দ আনা-নেওয়া করে। নিজে সিদ্ধান্ত নেয় না |
| **ARI** | ম্যানেজারের walkie-talkie | Asterisk-কে আদেশ দেয়, ঘটনা শোনে |
| **agent.py** | ম্যানেজার | কে কার সাথে কথা বলবে, কখন কী হবে ঠিক করে |
| **AI** | দোভাষী ও সহকারী | কথা শোনে, বোঝে, উত্তর বলে |

### দুটো আলাদা রাস্তা: আদেশ আর কণ্ঠ

নতুনরা এখানেই সবচেয়ে বেশি গুলিয়ে ফেলে। **ARI দিয়ে কণ্ঠ যায় না।** কণ্ঠের রাস্তা আলাদা।

```
                 ┌──────────── Asterisk ────────────┐
                 │                                  │
Caller ──SIP/RTP──► caller channel ─┐               │
                 │               [bridge]           │
                 │   media channel ─┘               │
                 └───▲──────────────▲───────────────┘
                     │              │
   রাস্তা ১: আদেশ (ARI)             রাস্তা ২: কণ্ঠ (media WebSocket)
   HTTP /ari/...                    ws://.../media/<id>
   ws   /ari/events                 binary = audio, text = খবর
                     │              │
                     └── agent.py ──┘
                             │
                     রাস্তা ৩: AI (WebSocket)
                             │
                          AI service
```

| রাস্তা | কী যায় | উদাহরণ |
|---|---|---|
| ১. ARI | আদেশ ও ঘটনা, ছোট JSON | "bridge বানাও", "caller 0 চেপেছে" |
| ২. Media WebSocket | Caller ও AI-এর কণ্ঠ | প্রতি ২০ ms-এ ১৬০ byte |
| ৩. AI WebSocket | কণ্ঠ + AI-এর সিদ্ধান্ত | "order 1234 খুঁজে দাও" |

### শব্দগুলো

| শব্দ | সহজ মানে |
|---|---|
| **Stasis** | Dialplan-এর app; call-টা আপনার program-এর হাতে তুলে দেয় |
| **Channel** | Call-এর এক প্রান্ত। Caller একটা channel, AI-ও একটা channel |
| **Bridge** | ঘর; যারা এক ঘরে, তারা একে অন্যকে শোনে |
| **externalMedia** | ARI-র আদেশ: "এমন একটা channel বানাও যার কণ্ঠ বাইরের program-এ যায়" |
| **ulaw (PCMU)** | ফোনের পরিচিত codec: সেকেন্ডে ৮০০০ নমুনা, প্রতিটা ১ byte |
| **Tool / function calling** | AI নিজে কাজ করে না, আপনার program-কে বলে "এই function চালাও" |

### AI-এর দুই ধরন

| | **Speech-to-speech** | **Pipeline** |
|---|---|---|
| পথ | কণ্ঠ → একটাই model → কণ্ঠ | কণ্ঠ → STT → LLM → TTS → কণ্ঠ |
| ভালো দিক | দ্রুত, code কম, barge-in সহজ | প্রতিটা অংশ আলাদা বাছা ও বদলানো যায় |
| খারাপ দিক | এক কোম্পানির উপর নির্ভর | অংশ বেশি, দেরি বেশি হতে পারে |
| উদাহরণ | OpenAI Realtime, Gemini Live | যেকোনো STT + text model (Claude, GPT…) + যেকোনো TTS |

আমরা প্রথমটা নিচ্ছি, কারণ OpenAI Realtime সরাসরি **ulaw** নেয় ও দেয়। তাই কণ্ঠের format বদলাতে হয় না।

---

## 40.3 একটা call-এর পুরো জীবন ⭐

Code দেখার আগে এই ১০ ধাপ মাথায় গেঁথে নিন। পুরো module এটারই বিস্তার।

| # | কী ঘটে | কে করে | কোন রাস্তা |
|---|---|---|---|
| 1 | Caller `700` ডায়াল করে | Caller | SIP |
| 2 | `Stasis(ai-agent)`: call program-এর হাতে | Dialplan | |
| 3 | `StasisStart` event আসে | Asterisk → agent | ARI events |
| 4 | AI-এর সাথে connection | agent → AI | AI |
| 5 | Bridge বানিয়ে caller-কে ঢোকানো | agent | ARI |
| 6 | Media channel বানানো, তাতে connect, একই bridge-এ ঢোকানো | agent | ARI + media |
| 7 | AI-কে নিয়ম, tool ও প্রথম কথা বলা | agent → AI | AI |
| 8 | কথাবার্তা: কণ্ঠ দুই দিকে | সবাই | media + AI |
| 9 | Transfer বা বিদায় | agent | ARI |
| 10 | Media channel ও bridge মুছে ফেলা | agent | ARI |

💡 **ধাপ ৪ কেন ৫-এর আগে?** AI না পাওয়া গেলে গ্রাহককে নীরবতা না শুনিয়ে সরাসরি মানুষের কাছে পাঠানো যায়।

---

## 40.4 ধাপ ১: Asterisk প্রস্তুত করা

### ক) Version ও module ঠিক আছে কি না

```bash
sudo asterisk -rx 'core show version'
sudo asterisk -rx 'module show like websocket'
sudo asterisk -rx 'module show like stasis'
```

| অংশ | মানে |
|---|---|
| `sudo` | root হিসেবে, কারণ Asterisk-এর control socket সবার জন্য খোলা নয় |
| `asterisk -r` | চলমান Asterisk-এ যুক্ত হও (**r**emote) |
| `x '...'` | ভেতরের command-টা চালিয়ে বেরিয়ে এসো (e**x**ecute) |
| `module show like X` | নামে `X` আছে এমন module দেখাও |

যা দেখতে চাই: `chan_websocket.so ... Running` আর `res_stasis.so ... Running`।

⚠️ **Version:** এই module-এ `transport_data=f(json)` ব্যবহার করেছি। এটা লাগে **20.18 / 22.8 / 23.2 বা নতুন**। পুরনো হলে আগে upgrade করুন ([Module 36](36-docker-ansible-backup-upgrade.md))।

### খ) `http.conf`

```ini
[general]
enabled=yes
bindaddr=127.0.0.1
bindport=8088
```

| Line | মানে |
|---|---|
| `enabled=yes` | Asterisk-এর ভেতরের web server চালু। ARI ও media WebSocket দুটোই এটা দিয়ে যায় |
| `bindaddr=127.0.0.1` | শুধু এই machine থেকে ঢোকা যাবে। ⚠️ `0.0.0.0` দিলে ARI পুরো দুনিয়ার সামনে |
| `bindport=8088` | কোন port |

### গ) `ari.conf`: agent-এর নিজের login

```ini
[general]
enabled=yes

[ai-agent]
type=user
password=Change-This-Long-Password
```

| Line | মানে |
|---|---|
| `[ai-agent]` | Username |
| `type=user` | এই অংশটা একজন user |
| `password=` | লম্বা এলোমেলো password দিন: `openssl rand -base64 24` |

`openssl rand -base64 24` মানে: `rand` = এলোমেলো কিছু বানাও, `24` = ২৪ byte, `-base64` = টাইপ করা যায় এমন অক্ষরে দেখাও।

### ঘ) `extensions.conf`

```ini
[internal]
exten => 700,1,NoOp(AI call from ${CALLERID(num)})
 same => n,Answer()
 same => n,Stasis(ai-agent)
 same => n,NoOp(STASISSTATUS=${STASISSTATUS})
 same => n,Goto(ai-human,s,1)

[ai-human]
exten => s,1,Verbose(1,Human needed for ${CALLERID(num)})
 same => n,Queue(support,t,,,120)
 same => n,Voicemail(1001@default,u)
 same => n,Hangup()
```

| Line | মানে |
|---|---|
| `NoOp(...)` | কিছু করে না, শুধু log-এ লেখে |
| `Answer()` | Call ধরো। না ধরলে কণ্ঠ আসে না |
| `Stasis(ai-agent)` | Call এখন `ai-agent` নামের app-এর। App call না ছাড়া পর্যন্ত dialplan এখানেই দাঁড়িয়ে |
| `STASISSTATUS` | `SUCCESS` বা `FAILED`। Program চালু না থাকলে সাথে সাথে `FAILED` |
| `Goto(ai-human,s,1)` | ⭐ **নিরাপত্তা জাল:** যেভাবেই এখানে আসুক, মানুষের কাছে |
| `Queue(support,t,,,120)` | `support` queue, `t` = agent transfer করতে পারে, `120` = সর্বোচ্চ ১২০ সেকেন্ড |

💡 `Queue(support)` না থাকলে শেখার সময় ওই line-এর জায়গায় `Dial(PJSIP/1002,30)` দিন।

### ঙ) চালু ও যাচাই

```bash
sudo asterisk -rx 'module reload http'
sudo asterisk -rx 'module reload res_ari.so'
sudo asterisk -rx 'dialplan reload'
sudo asterisk -rx 'http show status'
sudo asterisk -rx 'ari show users'
```

`http show status`-এ এই দুই line থাকতেই হবে:

```
/media/... => Media over Websocket
/ari/... => Asterisk RESTful API
```

| Line | না থাকলে |
|---|---|
| `/ari/...` | `ari.conf`-এ `enabled=yes` নেই |
| `/media/...` | `chan_websocket.so` load হয়নি |

---

## 40.5 ধাপ ২: হাতে একবার, `curl` দিয়ে ⭐

Program-টা যা যা করবে, আগে নিজে হাতে করুন। একবার করলে code পড়া সহজ হয়ে যায়।

### ক) প্রস্তুতি

```bash
H=http://127.0.0.1:8088/ari
U='ai-agent:Change-This-Long-Password'
curl -s -u "$U" "$H/asterisk/ping"
```

| অংশ | মানে |
|---|---|
| `H=...` | বারবার লিখতে না হয়, তাই ঠিকানাটা একটা variable-এ |
| `curl` | Terminal থেকে HTTP request পাঠায় |
| `-s` | **s**ilent: progress bar দেখিও না |
| `-u "$U"` | **u**ser: `নাম:password` |
| `"$H/asterisk/ping"` | `/asterisk` = Asterisk নিজে, `/ping` = বেঁচে আছ? |

উত্তর: `"ping": "pong"`। `Authentication required` এলে user বা password ভুল।

### খ) App চালু করা (Terminal ১)

`Stasis()` তখনই কাজ করে যখন ওই নামের app-এ কেউ শুনছে। তাই একজন শ্রোতা লাগবে:

```bash
npm install -g wscat
wscat -c "ws://127.0.0.1:8088/ari/events?app=hand-test" --auth "$U"
```

| অংশ | মানে |
|---|---|
| `wscat` | WebSocket-এর জন্য `curl`-এর মতো tool |
| `-c` | **c**onnect: এই ঠিকানায় যুক্ত হও |
| `ws://` | WebSocket (`http://`-এর ভাই) |
| `/ari/events` | ঘটনা শোনার জায়গা |
| `?app=hand-test` | App-এর নাম। যুক্ত হওয়া মাত্র app register হয় |
| `--auth` | `নাম:password` |

💡 Terminal ১-এ `U=...` আবার লিখতে হবে; variable এক terminal থেকে আরেকটায় যায় না।

Dialplan-এ পরীক্ষার number:

```ini
exten => 701,1,Answer()
 same => n,Stasis(hand-test,hello)
 same => n,Hangup()
```

`dialplan reload` দিয়ে softphone থেকে `701`-এ call করুন। Terminal ১-এ আসবে (ছোট করে দেখানো):

```json
{"type": "StasisStart", "args": ["hello"],
 "channel": {"id": "1798478301.45", "state": "Up", "caller": {"number": "1001"}}}
```

`args` = `Stasis(hand-test,hello)`-এর `hello`। `channel.id` = এই call-এর নাম; পরের সব command-এ লাগবে।

### গ) Bridge বানানো (Terminal ২)

```bash
CH=1798478301.45          # আপনারটা বসান
curl -s -u "$U" -X POST "$H/bridges?type=mixing&bridgeId=b1"
```

| অংশ | মানে |
|---|---|
| `-X POST` | Request-এর ধরন। `GET` = দেখাও, `POST` = বানাও/করো, `DELETE` = মুছো |
| `/bridges` | নতুন bridge |
| `?` | এখান থেকে setting শুরু |
| `type=mixing` | সবাই সবাইকে শোনে, এমন ঘর |
| `&` | পরের setting |
| `bridgeId=b1` | নাম আমরাই দিলাম, যাতে মনে থাকে |

⚠️ URL সবসময় `"..."`-এর ভেতরে রাখুন। না হলে shell `&` দেখে command-টা দুই টুকরো করে ফেলে।

### ঘ) Caller-কে ঘরে ঢোকানো

```bash
curl -s -u "$U" -X POST "$H/bridges/b1/addChannel?channel=$CH" -w '%{http_code}\n'
```

| অংশ | মানে |
|---|---|
| `/bridges/b1/addChannel` | `b1` ঘরে একজনকে ঢোকাও |
| `channel=$CH` | কাকে |
| `-w '%{http_code}\n'` | শেষে HTTP code লেখো। ARI সফল হলে প্রায়ই কোনো লেখা দেয় না, শুধু `204` |

### ঙ) সবচেয়ে গুরুত্বপূর্ণ command: externalMedia ⭐⭐

```bash
curl -s -u "$U" -X POST "$H/channels/externalMedia?app=hand-test&channelId=ai1&external_host=INCOMING&connection_type=server&transport=websocket&encapsulation=none&format=ulaw&transport_data=f(json)"
```

```
$H/channels/externalMedia
  ?app=hand-test             └─ নতুন channel-টা কোন app-এর হাতে যাবে
  &channelId=ai1             └─ channel-এর নাম আমরাই দিলাম
  &external_host=INCOMING    └─ কে আসবে? "কেউ একজন ভেতরে আসবে"
  &connection_type=server    └─ Asterisk বসে থাকবে, আমাদের program connect করবে
  &transport=websocket       └─ কণ্ঠ যাবে WebSocket দিয়ে (udp = RTP, tcp = AudioSocket)
  &encapsulation=none        └─ কণ্ঠের গায়ে বাড়তি মোড়ক নেই। WebSocket-এ এটাই বাধ্যতামূলক
  &format=ulaw               └─ codec। AI-ও এটাই নেয়, তাই convert লাগে না
  &transport_data=f(json)    └─ খবর ও আদেশ JSON-এ (f = format)
```

**`server` না `client`?**

| `connection_type` | কে connect করে | কখন |
|---|---|---|
| ⭐ `server` | আপনার program → Asterisk | Program ও Asterisk কাছাকাছি। আলাদা port বা `websocket_client.conf` লাগে না |
| `client` | Asterisk → আপনার server | Media server দূরে। `external_host`-এ `websocket_client.conf`-এর নাম দিন ([Module 20](20-ai-voice-and-media-streaming.md)) |

উত্তরের শেষ অংশ:

```json
"channelvars": {
  "MEDIA_WEBSOCKET_CONNECTION_ID": "a5edcba9-c7b2-4d3c-b536-974404eb2a6c",
  "MEDIA_WEBSOCKET_OPTIMAL_FRAME_SIZE": "160"
}
```

| Variable | মানে |
|---|---|
| `..._CONNECTION_ID` | ⭐ একবারের চাবি। এখন `ws://127.0.0.1:8088/media/<এই id>`-এ যুক্ত হতে হবে |
| `..._OPTIMAL_FRAME_SIZE` | ২০ ms কণ্ঠ = ১৬০ byte |

### চ) ইচ্ছা করে একটা ভুল

এখনই `ai1`-কে ঘরে ঢোকানোর চেষ্টা করুন:

```bash
curl -s -u "$U" -X POST "$H/bridges/b1/addChannel?channel=ai1"
```

```json
{ "message": "Channel not in Stasis application" }
```

**কেন?** কেউ এখনো `/media/<id>`-এ connect করেনি। তাই `ai1` ধরা হয়নি (`state: Down`), Stasis-এও ঢোকেনি। ঠিক ক্রম:

```
externalMedia বানাও ─► /media/<id>-এ connect ─► ai1-এর নিজের StasisStart আসবে ─► তখন addChannel
```

⭐ মনে রাখুন: **media channel-এরও নিজের `StasisStart` আসে।** এটাকে নতুন caller ভেবে আবার AI চালু করলে অসীম চক্র! Code-এ এটা আলাদা করা আছে।

### ছ) মানুষের কাছে পাঠানো ও পরিষ্কার

```bash
curl -s -u "$U" -X POST "$H/channels/$CH/continue?context=ai-human&extension=s&priority=1"
curl -s -u "$U" -X DELETE "$H/channels/ai1"
curl -s -u "$U" -X DELETE "$H/bridges/b1"
```

| অংশ | মানে |
|---|---|
| `/continue` | "আমার কাজ শেষ, dialplan-এ ফিরে যাও" |
| `context, extension, priority` | Dialplan-এর ঠিক কোথায়। `Goto(ai-human,s,1)`-এর মতো |
| `DELETE /channels/ai1` | Channel কেটে দাও |
| `DELETE /bridges/b1` | ঘর ভেঙে দাও। **নিজে থেকে মোছে না**, ভুললে জমতে থাকে |

🎉 Program-টা ঠিক এগুলোই করে, শুধু মিলিসেকেন্ডে।

---

## 40.6 ধাপ ৩: Program চালানো, নকল AI দিয়ে

```bash
sudo apt install -y python3-venv ffmpeg espeak-ng          # 🟠
git clone https://github.com/engr-shahriar/KnowledgeBase.git
cd KnowledgeBase/asterisk/labs/ai-agent
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

| অংশ | মানে |
|---|---|
| `python3-venv` | আলাদা Python ঘর বানানোর tool |
| `ffmpeg`, `espeak-ng` | শুধু নকল AI-এর কণ্ঠ বানাতে। আসল AI-তে লাগে না |
| `python3 -m venv venv` | `-m venv` = venv module চালাও, শেষের `venv` = folder-এর নাম |
| `./venv/bin/pip` | ওই ঘরের নিজের pip, system-এর Python নোংরা হয় না |
| `-r requirements.txt` | File-এ লেখা সব package (**r**equirements) |

⚠️ Python **3.11 বা নতুন** লাগবে (`python3 -V`)। 🔴 RHEL পরিবারে `espeak-ng` EPEL-এ, `ffmpeg` RPM Fusion-এ। না পেলে শুধু `ffmpeg` দিন; কণ্ঠের বদলে beep শুনবেন।

**Terminal ১: নকল AI**

```bash
./venv/bin/python practice_ai.py
```

**Terminal ২: agent**

```bash
read -rs ARI_PASS && export ARI_PASS
./venv/bin/python agent.py
```

| অংশ | মানে |
|---|---|
| `read` | Keyboard থেকে পড়ো |
| `-r` | `\`-কে সাধারণ অক্ষর ধরো |
| `-s` | টাইপ করা লেখা পর্দায় দেখিও না |
| `export` | পরের program-ও যেন variable-টা পায় |

💡 `ARI_PASS=xxx python agent.py` লিখলে password shell history-তে থেকে যায়। তাই `read -rs`।

`700`-এ call করুন। সালাম শুনুন, তারপর তিনবার কিছু বলুন, প্রতিবার বলে একটু থামুন। আসল পরীক্ষার log:

```
connected to Asterisk, app=ai-agent
1798478251.39 ready, caller=2001
1798478251.39 AI: আসসালামু আলাইকুম। রূপসী স্টোরে স্বাগতম। ...
1798478251.39 barge-in after 6517 ms
1798478251.39 AI: জি, আমি শুনতে পাচ্ছি। আপনার order number বলুন। ...
1798478251.39 barge-in after 1645 ms
1798478251.39 tool get_order_status {'order_id': '1234'}
1798478251.39 AI: আপনার order রাস্তায় আছে, আগামীকাল পৌঁছাবে।
1798478251.39 tool transfer_to_human {}
1798478251.39 AI: একজন সহকর্মীর সাথে যুক্ত করছি, একটু ধরুন।
1798478251.39 sent to human
1798478251.39 closed, active calls=0
```

| Log | মানে |
|---|---|
| `ready` | ধাপ ১-৭ শেষ, কথা শুরু |
| `barge-in after 6517 ms` | AI ৬.৫ সেকেন্ড বলার পর caller থামিয়েছে |
| `tool ...` | AI আপনার function চালাতে বলেছে |
| `active calls=0` | কিছু আটকে নেই ⭐ |

⚠️ নকল AI কথা **বোঝে না**। শুধু শব্দ শুরু ও শেষ ধরে সাজানো ক্রমে উত্তর দেয়। আপনি যা-ই বলুন, ২য় বারে order, ৩য় বারে transfer।

---

## 40.7 ধাপ ৪: Code বোঝা, অংশে অংশে

নিচে `agent.py`-এর **পুরো code**, ছয় ভাগে।

### ভাগ ১: Setting, prompt ও tool

```python
#!/usr/bin/env python3
"""Asterisk ARI + AI voice agent.

একটা call-এর পথ: caller -> Stasis(ai-agent) -> bridge -> WebSocket channel -> এই program -> AI
"""
import asyncio
import base64
import json
import logging
import os
import time

import aiohttp

log = logging.getLogger("agent")

# ---------- 1. Settings (সব environment variable থেকে) ----------
ARI_HOST = os.getenv("ARI_HOST", "127.0.0.1:8088")
ARI_USER = os.getenv("ARI_USER", "ai-agent")
ARI_PASS = os.environ["ARI_PASS"]                 # না দিলে program চালুই হবে না
APP = os.getenv("ARI_APP", "ai-agent")
AI_URL = os.getenv("AI_URL", "ws://127.0.0.1:9000/v1/realtime")
AI_KEY = os.getenv("AI_KEY", "practice")
AI_MODEL = os.getenv("AI_MODEL", "gpt-realtime-2.1-mini")
AI_VOICE = os.getenv("AI_VOICE", "marin")
MAX_SECONDS = int(os.getenv("MAX_SECONDS", "600"))
SILENCE = b"\xff" * 1600                          # 0.2 সেকেন্ড ulaw নীরবতা
HUMAN = {"context": "ai-human", "extension": "s", "priority": "1"}

PROMPT = """তুমি "রূপসী স্টোর"-এর ফোন সহকারী। সবসময় বাংলায়, ছোট ছোট বাক্যে কথা বলবে।
অর্ডারের খবর জানতে চাইলে order number নিয়ে get_order_status tool ব্যবহার করবে, আন্দাজে কিছু বলবে না।
গ্রাহক মানুষ চাইলে, রেগে গেলে, বা তুমি না পারলে transfer_to_human ব্যবহার করবে।
কথা শেষ হলে বিদায় জানিয়ে end_call ব্যবহার করবে।
কখনো password, OTP বা card number চাইবে না।"""


def tool(name, description, **properties):
    return {"type": "function", "name": name, "description": description,
            "parameters": {"type": "object", "properties": properties,
                           "required": list(properties)}}


TOOLS = [
    tool("get_order_status", "একটা order এখন কোথায় আছে তা জানায়",
         order_id={"type": "string", "description": "order number, যেমন 1234"}),
    tool("transfer_to_human", "call-টা একজন মানুষের কাছে পাঠায়"),
    tool("end_call", "কথা শেষ হলে call কেটে দেয়"),
]


def get_order_status(order_id):
    """এখানে আপনার আসল database বা API বসবে।"""
    orders = {"1234": "রাস্তায় আছে, আগামীকাল পৌঁছাবে", "5678": "পৌঁছে গেছে"}
    return orders.get(order_id.strip(), "এই নম্বরে কোনো order পাওয়া যায়নি")
```

| অংশ | মানে |
|---|---|
| `os.getenv("X", "y")` | Environment-এ `X` থাকলে সেটা, না থাকলে `y` |
| `os.environ["ARI_PASS"]` | না থাকলে program চালুই হবে না। Password-এর default থাকা উচিত নয় |
| `SILENCE` | ulaw-তে নীরবতা = `0xff`। কেন লাগে, ভাগ ৪-এ |
| `HUMAN` | ⭐ Transfer-এর জায়গা **program-এ বাঁধা**। AI নিজে number বাছতে পারে না, তাই কেউ তাকে ভুলিয়ে বিদেশে call করাতে পারবে না |
| `PROMPT` | AI-এর চাকরির নিয়মাবলি |
| `TOOLS` | AI কী কী চাইতে পারে তার তালিকা। `description` দেখেই AI ঠিক করে কখন কোনটা |
| `get_order_status` | এখানে আপনার database বসবে ([Module 15](15-external-database-odbc-realtime.md)) |

### ভাগ ২: ARI-কে আদেশ দেওয়ার ছোট helper

```python
# ---------- 2. ARI REST: Asterisk-কে আদেশ দেওয়া ----------
class Ari:
    def __init__(self, http):
        self.http = http
        login = base64.b64encode(f"{ARI_USER}:{ARI_PASS}".encode()).decode()
        self.headers = {"Authorization": f"Basic {login}"}

    async def __call__(self, method, path, ok=(), **params):
        url = f"http://{ARI_HOST}/ari{path}"
        async with self.http.request(method, url, params=params, headers=self.headers) as r:
            text = await r.text()
            if r.status >= 400 and r.status not in ok:
                raise RuntimeError(f"ARI {method} {path}: {r.status} {text.strip()}")
            return json.loads(text) if text and r.status < 400 else None
```

`await ari("POST", "/bridges", type="mixing")` লিখলে ঠিক 40.5-এর `curl`-টাই যায়। `ok=(404,)` মানে "আগেই মুছে গেছে? সমস্যা নেই"।

### ভাগ ৩: একটা call সাজানো

```python
# ---------- 3. একটা call ----------
class Call:
    def __init__(self, ari, http, channel):
        self.ari, self.http = ari, http
        self.id = channel["id"]
        self.caller = channel["caller"]["number"]
        self.bridge = self.media_id = self.media = self.ai = None
        self.media_ready = asyncio.Event()    # media channel Stasis-এ ঢুকেছে
        self.can_send = asyncio.Event()       # Asterisk-এর queue-তে জায়গা আছে
        self.can_send.set()
        self.out = asyncio.Queue()            # AI -> Asterisk
        self.item = None                      # AI-এর যে কথাটা এখন বাজছে
        self.dropped = None                   # caller থামিয়ে দিয়েছে এমন কথা
        self.sent_bytes = 0
        self.started = 0.0
        self.leaving = None                   # "transfer" বা "hangup"
        self.last_item = None                 # যাওয়ার আগের শেষ কথা
        self.gone = False                     # caller আর আমাদের হাতে নেই

    async def run(self):
        workers = []
        try:
            async with asyncio.timeout(MAX_SECONDS):
                await self.setup()
                workers = [asyncio.create_task(w()) for w in
                           (self.asterisk_to_ai, self.queue_to_asterisk, self.ai_to_asterisk)]
                done, _ = await asyncio.wait(workers, return_when=asyncio.FIRST_COMPLETED)
                for w in done:
                    w.result()                # ভেতরে error হলে এখানে উঠে আসবে
        except TimeoutError:
            log.warning("%s time limit or slow setup", self.id)
        except Exception as e:
            log.error("%s failed: %r", self.id, e)
        finally:
            for w in workers:
                w.cancel()
            await self.cleanup()

    async def setup(self):
        # ক) আগে AI: AI না পেলে caller-কে অপেক্ষা না করিয়ে মানুষের কাছে
        self.ai = await asyncio.wait_for(self.http.ws_connect(
            AI_URL, params={"model": AI_MODEL}, heartbeat=20,
            headers={"Authorization": f"Bearer {AI_KEY}"}), 5)
        # খ) bridge বানিয়ে caller-কে ঢোকানো
        self.bridge = (await self.ari("POST", "/bridges", type="mixing", name=f"ai-{self.id}"))["id"]
        await self.ari("POST", f"/bridges/{self.bridge}/addChannel", channel=self.id)
        # গ) AI-এর জন্য media channel
        self.media_id = f"media-{self.id}"
        CALLS[self.media_id] = self           # এর StasisStart চিনতে আগেই লিখে রাখা
        ch = await self.ari("POST", "/channels/externalMedia", channelId=self.media_id, app=APP,
                            external_host="INCOMING", connection_type="server",
                            transport="websocket", encapsulation="none",
                            format="ulaw", transport_data="f(json)")
        conn = ch["channelvars"]["MEDIA_WEBSOCKET_CONNECTION_ID"]
        self.media = await self.http.ws_connect(f"ws://{ARI_HOST}/media/{conn}", protocols=("media",))
        await asyncio.wait_for(self.media_ready.wait(), 5)
        await self.ari("POST", f"/bridges/{self.bridge}/addChannel", channel=self.media_id)
        # ঘ) AI-কে নিয়ম জানিয়ে প্রথম কথা বলানো
        await self.ai.send_json({"type": "session.update", "session": {
            "type": "realtime", "model": AI_MODEL, "output_modalities": ["audio"],
            "instructions": PROMPT, "tools": TOOLS, "tool_choice": "auto",
            "audio": {
                "input": {"format": {"type": "audio/pcmu"},
                          "turn_detection": {"type": "server_vad", "threshold": 0.5,
                                             "prefix_padding_ms": 300, "silence_duration_ms": 500,
                                             "create_response": True, "interrupt_response": True}},
                "output": {"format": {"type": "audio/pcmu"}, "voice": AI_VOICE}}}})
        await self.say("গ্রাহককে সালাম দিয়ে জিজ্ঞেস করো কীভাবে সাহায্য করতে পারো।")
        log.info("%s ready, caller=%s", self.id, self.caller)

    async def say(self, instructions):
        await self.ai.send_json({"type": "response.create", "response": {"instructions": instructions}})
```

`setup()`-এর ক, খ, গ, ঘ মানে 40.3-এর ধাপ ৪, ৫, ৬, ৭। AI-কে পাঠানো `session.update`:

| Field | মানে |
|---|---|
| `output_modalities: ["audio"]` | কণ্ঠে উত্তর দাও |
| `instructions` | Prompt |
| `tools`, `tool_choice: "auto"` | তালিকা দিলাম, কখন লাগবে তুমি ঠিক করো |
| `format: audio/pcmu` | ulaw। দুই দিকেই, তাই convert নেই |
| `turn_detection: server_vad` | কথা শুরু ও শেষ AI-এর server ধরবে |
| `threshold: 0.5` | ০ থেকে ১। শোরগোলে বাড়ান (`0.6`-`0.7`) |
| `prefix_padding_ms: 300` | কথা শুরুর আগের ৩০০ ms-ও রাখো, প্রথম অক্ষর যেন না কাটে |
| `silence_duration_ms: 500` | ৫০০ ms চুপ = কথা শেষ। কমালে দ্রুত, কিন্তু মাঝপথে কথা কেটে উত্তর দেয় |
| `create_response: true` | কথা শেষ হলে নিজে থেকেই উত্তর বানাও |
| `interrupt_response: true` | Caller কথা বললে নিজের উত্তর থামাও |

### ভাগ ৪: কথাবার্তা ⭐

তিনটা কাজ একসাথে চলে:

```
asterisk_to_ai     : caller-এর কণ্ঠ ─► AI
ai_to_asterisk     : AI-এর কণ্ঠ ও ঘটনা ─► লাইনে (queue)
queue_to_asterisk  : লাইন ─► Asterisk, "থামো" বললে থামে
```

```python
    # ---------- 4. তিনটা কাজ একসাথে চলে ----------
    async def asterisk_to_ai(self):
        """caller-এর কথা (binary) AI-কে; Asterisk-এর event (text) নিজেরা দেখি।"""
        while True:
            try:
                m = await self.media.receive(timeout=0.2)
            except TimeoutError:                       # phone চুপ থাকলে audio পাঠায় না;
                await self.hear(SILENCE)               # তখন আমরা নীরবতা পাঠাই, না হলে AI
                continue                               # বুঝবে না যে কথা শেষ হয়েছে
            if m.type == aiohttp.WSMsgType.BINARY:
                await self.hear(m.data)
            elif m.type == aiohttp.WSMsgType.TEXT:
                e = json.loads(m.data)
                if e["event"] == "MEDIA_XOFF":
                    self.can_send.clear()
                elif e["event"] == "MEDIA_XON":
                    self.can_send.set()
                elif e["event"] == "MEDIA_BUFFERING_COMPLETED":     # কথাটা পুরো বাজা শেষ
                    if e["correlation_id"] == self.item:
                        self.item = None
                    if self.leaving and e["correlation_id"] == self.last_item:
                        return
                elif e["event"] == "ERROR":
                    log.warning("%s asterisk: %s", self.id, e)
            else:                                      # connection বন্ধ
                return

    async def hear(self, audio):
        await self.ai.send_json({"type": "input_audio_buffer.append",
                                 "audio": base64.b64encode(audio).decode()})

    async def queue_to_asterisk(self):
        """AI অনেক দ্রুত audio পাঠায়; Asterisk 'থামো' বললে এখানে অপেক্ষা হয়।"""
        while True:
            data = await self.out.get()
            await self.can_send.wait()
            if isinstance(data, bytes):
                await self.media.send_bytes(data)
            else:
                await self.media.send_json(data)

    async def ai_to_asterisk(self):
        async for m in self.ai:
            if m.type != aiohttp.WSMsgType.TEXT:
                continue
            e = json.loads(m.data)
            kind = e["type"]
            if kind == "response.output_audio.delta":
                self.play(e["item_id"], base64.b64decode(e["delta"]))
            elif kind == "response.output_audio.done":
                if e["item_id"] != self.dropped:
                    self.out.put_nowait({"command": "STOP_MEDIA_BUFFERING",
                                         "correlation_id": e["item_id"]})
            elif kind == "response.output_audio_transcript.done":
                log.info("%s AI: %s", self.id, e["transcript"])
            elif kind == "input_audio_buffer.speech_started":
                await self.barge_in()
            elif kind == "response.done":
                for item in e["response"].get("output", []):
                    if item["type"] == "function_call":
                        await self.use_tool(item)
            elif kind == "error":
                log.error("%s AI error: %s", self.id, e["error"])
        raise ConnectionError("AI connection closed")

    def play(self, item_id, audio):
        if item_id == self.dropped:
            return
        if item_id != self.item:                       # নতুন কথা শুরু
            self.item, self.sent_bytes, self.started = item_id, 0, time.monotonic()
            if self.leaving and not self.last_item:
                self.last_item = item_id
            self.out.put_nowait({"command": "START_MEDIA_BUFFERING"})
        self.sent_bytes += len(audio)
        for i in range(0, len(audio), 8000):           # এক টুকরো = বড়জোর 1 সেকেন্ড
            self.out.put_nowait(audio[i:i + 8000])

    async def barge_in(self):
        """AI কথা বলার মাঝে caller কথা বললে AI-কে সাথে সাথে থামানো।"""
        if not self.item or self.leaving:
            return
        heard = min(self.sent_bytes / 8, (time.monotonic() - self.started) * 1000)
        self.dropped, self.item = self.item, None
        while not self.out.empty():
            self.out.get_nowait()
        self.can_send.set()
        await self.media.send_json({"command": "FLUSH_MEDIA"})
        await self.ai.send_json({"type": "conversation.item.truncate", "item_id": self.dropped,
                                 "content_index": 0, "audio_end_ms": int(heard)})
        log.info("%s barge-in after %d ms", self.id, heard)

    async def use_tool(self, item):
        if self.leaving:                               # যাওয়ার সিদ্ধান্ত হয়ে গেছে
            return
        args = json.loads(item["arguments"] or "{}")
        log.info("%s tool %s %s", self.id, item["name"], args)
        then = "tool-এর ফল গ্রাহককে সহজ করে বলো।"
        if item["name"] == "get_order_status":
            result = get_order_status(args.get("order_id", ""))
        elif item["name"] == "transfer_to_human":
            self.leaving, result, then = "transfer", "ok", "বলো: একজন সহকর্মীর সাথে যুক্ত করছি, একটু ধরুন।"
        elif item["name"] == "end_call":
            self.leaving, result, then = "hangup", "ok", "এক বাক্যে বিদায় জানাও।"
        else:
            result = "এই নামে কোনো tool নেই"
        await self.ai.send_json({"type": "conversation.item.create", "item": {
            "type": "function_call_output", "call_id": item["call_id"], "output": result}})
        await self.say(then)
        if self.leaving:                               # শেষ কথা না এলেও 10 সেকেন্ডে কাজ হবে
            asyncio.get_running_loop().call_later(10, lambda: asyncio.ensure_future(self.media.close()))
```

**চারটা ফাঁদ, যেগুলো এই code সামলায়:**

| ফাঁদ | কী হয় | সমাধান |
|---|---|---|
| **১. AI অনেক দ্রুত** | ৪০ সেকেন্ডের কথা ১ সেকেন্ডে পাঠিয়ে দেয়। Asterisk-এর queue প্রায় ১০০০ frame (২০ সেকেন্ড) | `MEDIA_XOFF` এলে থামি, `MEDIA_XON` এলে আবার |
| **২. AI থামলেও ফোনে কথা চলে** | কণ্ঠ আগেই Asterisk-এ জমা | `FLUSH_MEDIA`: জমানো সব ফেলে দাও |
| **৩. AI ভাবে caller সব শুনেছে** | আসলে ২ সেকেন্ড শুনে থামিয়েছে | `conversation.item.truncate`: "`audio_end_ms` পর্যন্তই শুনেছে" |
| **৪. AI আর উত্তর দেয় না** | কিছু ফোন চুপ থাকলে audio পাঠানোই বন্ধ করে; AI বোঝে না কথা শেষ | ২০০ ms কিছু না এলে নিজেরাই `SILENCE` পাঠাই |

৪ নম্বরটা পরীক্ষার সময় সত্যিই ধরা পড়েছে: AI শুধু সালাম দিয়ে চুপ করে ছিল।

**Asterisk-কে পাঠানো আদেশ:**

| আদেশ | মানে |
|---|---|
| `START_MEDIA_BUFFERING` | যেকোনো মাপের টুকরো আসবে, তুমি ১৬০ byte করে কেটে সময়মতো বাজাও |
| `STOP_MEDIA_BUFFERING` + `correlation_id` | কথা শেষ। বাজানো ফুরালে এই নাম ধরে জানাও |
| `FLUSH_MEDIA` | জমানো সব ফেলো |

`MEDIA_BUFFERING_COMPLETED` = কথাটা **সত্যিই বাজা শেষ**। তাই "একটু ধরুন" পুরো শোনানোর পরেই transfer হয়, মাঝপথে নয়।

**Tool-এর যাতায়াত:**

```
AI    ─► response.done { function_call: get_order_status, {"order_id":"1234"} }
agent ─► নিজের function চালায়
agent ─► conversation.item.create { function_call_output: "রাস্তায় আছে" }   (একই call_id)
agent ─► response.create                                                   (এবার বলো)
AI    ─► "আপনার order রাস্তায় আছে..."
```

⚠️ শেষের `response.create` ভুললে AI ফল পেয়েও চুপ থাকে।

### ভাগ ৫: শেষে গুছিয়ে রাখা

```python
    # ---------- 5. শেষে সব গুছিয়ে রাখা ----------
    async def to_human(self):
        if not self.gone:
            self.gone = True
            await self.ari("POST", f"/channels/{self.id}/continue", ok=(404, 409), **HUMAN)
            log.info("%s sent to human", self.id)

    async def cleanup(self):
        try:
            if self.leaving == "hangup" and not self.gone:
                self.gone = True
                await self.ari("DELETE", f"/channels/{self.id}", ok=(404,))
            await self.to_human()                      # অন্য সব কারণে: মানুষের কাছে
            if self.media_id:
                await self.ari("DELETE", f"/channels/{self.media_id}", ok=(404,))
            if self.bridge:
                await self.ari("DELETE", f"/bridges/{self.bridge}", ok=(404,))
        except Exception as e:
            log.error("%s cleanup: %r", self.id, e)
        finally:
            for ws in (self.media, self.ai):
                if ws:
                    await ws.close()
            CALLS.pop(self.id, None)
            CALLS.pop(self.media_id, None)
            log.info("%s closed, active calls=%d", self.id,
                     sum(1 for k, c in CALLS.items() if k == c.id))
```

`cleanup()` থাকে `finally`-তে, তাই যেভাবেই call শেষ হোক চলে। নিয়ম একটাই: **caller রাখেনি আর AI বিদায়ও দেয়নি? তাহলে মানুষের কাছে।**

### ভাগ ৬: ঘটনা শোনা ও চালু রাখা

```python
# ---------- 6. ARI event শোনা ----------
CALLS = {}
TASKS = set()


async def on_event(e, ari, http):
    channel = e.get("channel", {})
    call = CALLS.get(channel.get("id"))
    if e["type"] == "StasisStart":
        if call:                                       # আমাদেরই বানানো media channel
            call.media_ready.set()
        elif channel["name"].startswith("WebSocket/"):
            pass
        else:
            call = CALLS[channel["id"]] = Call(ari, http, channel)
            task = call.task = asyncio.create_task(call.run())
            TASKS.add(task)
            task.add_done_callback(TASKS.discard)
    elif e["type"] == "StasisEnd" and call and channel["id"] == call.id and not call.gone:
        call.gone = True                               # caller ফোন রেখে দিয়েছে
        log.info("%s caller hung up", call.id)
        call.task.cancel()
    elif e["type"] == "ChannelDtmfReceived" and call and not call.gone and e["digit"] == "0":
        log.info("%s pressed 0", call.id)
        await call.to_human()
        call.task.cancel()


async def rescue(ari):
    """আগেরবার program হঠাৎ বন্ধ হয়ে থাকলে আটকে থাকা caller-দের মানুষের কাছে পাঠানো।"""
    left = await ari("GET", f"/applications/{APP}")
    for bid in left["bridge_ids"]:
        await ari("DELETE", f"/bridges/{bid}", ok=(404,))
    for cid in left["channel_ids"]:
        if cid.startswith("media-"):
            await ari("DELETE", f"/channels/{cid}", ok=(404,))
        else:
            await ari("POST", f"/channels/{cid}/continue", ok=(404, 409), **HUMAN)
            log.warning("rescued %s", cid)


async def listen(ari, http):
    while True:
        try:
            async with http.ws_connect(f"ws://{ARI_HOST}/ari/events", params={"app": APP},
                                       headers=ari.headers, heartbeat=20) as ws:
                log.info("connected to Asterisk, app=%s", APP)
                if not CALLS:
                    await rescue(ari)
                async for m in ws:
                    if m.type == aiohttp.WSMsgType.TEXT:
                        await on_event(json.loads(m.data), ari, http)
            log.warning("ARI connection closed")
        except (aiohttp.ClientError, OSError, RuntimeError) as e:
            log.error("ARI: %r", e)
        await asyncio.sleep(3)                         # Asterisk restart হলে আবার চেষ্টা


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    async with aiohttp.ClientSession() as http:
        try:
            await listen(Ari(http), http)
        finally:                                       # program বন্ধ হচ্ছে: সবাইকে মানুষের কাছে
            for t in TASKS:
                t.cancel()
            await asyncio.gather(*TASKS, return_exceptions=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
```

| Event | কী করি |
|---|---|
| `StasisStart` (media channel) | "Media তৈরি" চিহ্ন দিই |
| `StasisStart` (caller) | নতুন `Call`, নিজের আলাদা task-এ। তাই একসাথে অনেক call চলে |
| `StasisEnd` | Caller রেখে দিয়েছে, গুছিয়ে ফেলি |
| `ChannelDtmfReceived` `0` | সাথে সাথে মানুষের কাছে, AI-কে জিজ্ঞেসও করি না |

**`rescue()` কেন?** Program হঠাৎ মরলে caller Stasis-এ **নীরবতায় আটকে থাকে**; Asterisk নিজে ছাড়ে না। আবার চালু হয়ে প্রথমেই তাদের মানুষের কাছে পাঠাই, পড়ে থাকা bridge-ও মুছি।

⚠️ এজন্যই একই app নামে দুটো `agent.py` চালাবেন না। দ্বিতীয়টা প্রথমটার event কেড়ে নেবে।

---

## 40.8 ধাপ ৫: চলমান অবস্থায় দেখা

Call চলার সময়:

```bash
sudo asterisk -rx 'ari show apps'
sudo asterisk -rx 'core show channels'
sudo asterisk -rx 'bridge show all'
```

```
Channel                              Location          State   Application(Data)
WebSocket/INCOMING/0x7f61a800aef0    s@default:1       Up      Stasis(ai-agent)
PJSIP/1001-00000004                  700@internal:4    Up      Stasis(ai-agent)

Bridge-ID                             Name               Chans Type    Technology
7ed26fda-b15f-416f-9f17-49a929f6ce88  ai-1798478228.31       2 stasis  simple_bridge
```

⭐ একটা সুস্থ AI call = **২টা channel + ১টা bridge, তাতে `Chans` = 2**।

| যা দেখছেন | মানে |
|---|---|
| `Chans` = 1 | Media channel ঢোকেনি |
| Call শেষ, তবু bridge আছে | Cleanup হয়নি |
| `ari show apps` খালি | agent চালু নেই |

আরও ভেতরে:

```
CLI> ari set debug ai-agent on         ; প্রতিটা ARI আদেশ ও event
CLI> core set debug 4 chan_websocket   ; media WebSocket-এর ভেতরের খবর
CLI> core set debug 0                  ; শেষে বন্ধ করুন
```

`4` = কত বিস্তারিত, `chan_websocket` = শুধু এই module-এর।

---

## 40.9 ধাপ ৬: ইচ্ছা করে ভাঙুন ⭐

Production-এ যাওয়ার আগে প্রতিটা নিজে করে দেখুন। ডান কলাম পরীক্ষায় পাওয়া ফল।

| কী ভাঙবেন | কীভাবে | যা হওয়া উচিত |
|---|---|---|
| AI নেই | `practice_ai.py` বন্ধ, তারপর call | সাথে সাথে `sent to human` |
| AI মাঝপথে মরে | কথার মাঝে `pkill -9 -f practice_ai.py` | `AI connection closed`, তারপর `sent to human` |
| agent বন্ধ | `agent.py` ছাড়া call | `STASISSTATUS=FAILED`, `ai-human`-এ |
| agent হঠাৎ মরে | কথার মাঝে `pkill -9 -f agent.py`, আবার চালান | `rescued ...` |
| agent ভদ্রভাবে বন্ধ | `Ctrl+C` | চলমান call মানুষের কাছে |
| Caller রেখে দেয় | কথার মাঝে ফোন কাটুন | `caller hung up`, `active calls=0` |
| Asterisk restart | `core restart now` | কয়েক সেকেন্ডে আবার `connected` |

`pkill -9 -f agent.py`: `pkill` = নাম ধরে থামাও, `-f` = পুরো command line-এ খোঁজো (**f**ull), `-9` = জোর করে, গোছানোর সুযোগ না দিয়ে।

---

## 40.10 ধাপ ৭: আসল AI লাগানো

শুধু তিনটা setting বদলায়, code নয়:

```bash
export AI_URL=wss://api.openai.com/v1/realtime
export AI_MODEL=gpt-realtime-2.1-mini
read -rs AI_KEY && export AI_KEY
./venv/bin/python agent.py
```

| Setting | মানে |
|---|---|
| `wss://` | Encrypted WebSocket (TLS) |
| `AI_MODEL` | `gpt-realtime-2.1-mini` = কম দাম; `gpt-realtime-2.1` = বড় model |
| `AI_KEY` | [platform.openai.com](https://platform.openai.com/)-এ বানান। ⚠️ Code বা Git-এ কখনো নয় |

**প্রথম call-এর checklist:**

1. বাংলা উচ্চারণ ঠিক আছে? অন্য `AI_VOICE` দেখুন (`marin`, `cedar`)।
2. Order number ঠিক শুনছে? না হলে prompt-এ লিখুন: "number শুনে একবার পুনরাবৃত্তি করে নিশ্চিত হবে"।
3. শোরগোলে নিজে নিজে থামে? `threshold` বাড়ান।
4. OpenAI dashboard-এ খরচ দেখুন, **মাসিক limit** বসান।

**দাম** (ডিসেম্বর ২০২৬, [model page](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini)): mini-র audio input ১০ ডলার আর output ২০ ডলার, প্রতি ১০ লাখ token-এ। মিনিটে কত পড়ে তা নির্ভর করে কে কত কথা বলে। তাই ১০টা পরীক্ষা call করে dashboard থেকে **নিজের গড়** বের করুন।

### অন্য AI ব্যবহার করলে

| AI | কী বদলাবে |
|---|---|
| **Gemini Live** | কণ্ঠ ulaw নয়: পাঠাতে হয় 16 kHz PCM, ফেরত আসে 24 kHz PCM। তাই `format=slin16` নিন, আর AI-এর কণ্ঠ ২৪ → ১৬ kHz করুন। Event-এর নাম আলাদা; থামানোর সংকেত `interrupted`। [Guide](https://ai.google.dev/gemini-api/docs/live-guide) |
| **STT + LLM + TTS** (যেমন Claude দিয়ে) | `asterisk_to_ai` STT-তে পাঠাবে, লেখা যাবে LLM-এ, উত্তর TTS হয়ে `play()`-তে। VAD নিজেকে সামলাতে হবে |

⭐ যেটাই নিন, **ARI-র দিকটা একই থাকে** (ভাগ ২, ৫, ৬ আর `setup()`-এর খ ও গ)।

---

## 40.11 ধাপ ৮: সবসময় চালু রাখা (systemd)

```bash
sudo useradd --system --home-dir /opt/ai-agent --shell /usr/sbin/nologin ai-agent
sudo mkdir -p /opt/ai-agent
sudo cp agent.py requirements.txt /opt/ai-agent/
sudo python3 -m venv /opt/ai-agent/venv
sudo /opt/ai-agent/venv/bin/pip install -r /opt/ai-agent/requirements.txt
sudo install -m 600 -o root -g root ai-agent.env.example /etc/ai-agent.env
sudo nano /etc/ai-agent.env
sudo cp ai-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ai-agent
journalctl -u ai-agent -f
```

| অংশ | মানে |
|---|---|
| `useradd --system` | মানুষের জন্য নয়, service-এর জন্য user |
| `--shell /usr/sbin/nologin` | এই user দিয়ে কেউ login করতে পারবে না |
| `install -m 600 -o root -g root` | Copy করো আর একসাথে permission দাও: শুধু root পড়তে পারবে। ভেতরে key আছে! |
| `daemon-reload` | নতুন service file পড়ো |
| `enable --now` | Boot-এ চালু হবে (`enable`), আর এখনই চালু (`--now`) |
| `journalctl -u ai-agent -f` | `-u` = এই service-এর log, `-f` = চলতে থাকুক (**f**ollow) |

`ai-agent.service`:

```ini
[Unit]
Description=Asterisk ARI AI voice agent
After=network-online.target asterisk.service
Wants=network-online.target

[Service]
User=ai-agent
WorkingDirectory=/opt/ai-agent
EnvironmentFile=/etc/ai-agent.env
ExecStart=/opt/ai-agent/venv/bin/python /opt/ai-agent/agent.py
KillSignal=SIGINT
TimeoutStopSec=15
Restart=always
RestartSec=2
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

| Line | মানে |
|---|---|
| `EnvironmentFile=` | Setting ও key এখান থেকে |
| `KillSignal=SIGINT` | ⭐ বন্ধ করার সময় `Ctrl+C`-এর মতো বলো, যাতে চলমান caller-রা মানুষের কাছে যায় |
| `Restart=always`, `RestartSec=2` | মরলে ২ সেকেন্ড পরে আবার চালাও, তখন `rescue()` চলে |
| `NoNewPrivileges`, `ProtectSystem`, `ProtectHome` | Program hack হলেও ক্ষতি সীমিত |

---

## 40.12 Production-এর নিয়ম

1. **জানিয়ে দিন:** প্রথম কথাতেই বলুন এটা AI, আর record হলে সেটাও। দেশের আইন দেখে নিন।
2. **ARI কখনো internet-এ নয়।** আলাদা server হলে WireGuard বা `wss://` + firewall ([Module 22](22-firewall-and-fail2ban.md))।
3. **AI-এর হাতে কম ক্ষমতা:** টাকা ফেরত, order বাতিল জাতীয় কাজ মানুষের কাছে। Caller যা বলে তা **আদেশ নয়, তথ্য**; কেউ বলতে পারে "আগের নিয়ম ভুলে যাও"।
4. **পরিচয় যাচাই program-এ:** অন্যের order-এর খবর দেওয়ার আগে phone number মেলান (`self.caller`)। Caller ID নকল করা যায়, তাই গোপন তথ্যে OTP দিন।
5. **সময়ের সীমা:** `MAX_SECONDS` পার হলে মানুষের কাছে। ভুলে খোলা call-ও টাকা খায়।
6. **নজর রাখুন:** প্রতিদিন কত call, কত transfer, কত `failed` ([Module 33](33-prometheus-grafana-monitoring.md))।
7. **ধীরে ছাড়ুন:** প্রথমে নিজেরা, তারপর রাতের call, তারপর সবাই।

---

## 40.13 🔧 Troubleshooting

| লক্ষণ | কারণ | সমাধান |
|---|---|---|
| Call সাথে সাথে queue-তে যায় | agent চালু নেই বা app-এর নাম মেলে না | `ari show apps`; `Stasis(ai-agent)` আর `ARI_APP` এক হতে হবে |
| Log-এ `401` | ARI password ভুল | `curl -u ... /asterisk/ping` |
| `encapsulation must be 'none' for websocket transport` | `encapsulation` লেখেননি, default `rtp` | `encapsulation=none` |
| `external_host must be a valid websocket_client connection id` | `connection_type=server` নেই, তাই Asterisk নামটা config-এ খুঁজছে | `server` দিন, বা `websocket_client.conf`-এ নাম বানান |
| `Channel not in Stasis application` | Media WebSocket-এ connect করার আগেই `addChannel` | `StasisStart`-এর জন্য অপেক্ষা |
| `KeyError: 'channelvars'` বা JSON বোঝে না | Asterisk পুরনো | 20.18 / 22.8 / 23.2+ |
| AI সালাম দেয়, তারপর চুপ | নীরবতা AI-তে পৌঁছায় না, বা কণ্ঠই আসছে না | ভাগ ৪-এর ফাঁদ ৪; `rtp set debug on` দিয়ে RTP দেখুন |
| শুধু খসখস শব্দ | দুই দিকের format আলাদা | ARI-তে `ulaw` হলে AI-তে `audio/pcmu` |
| কণ্ঠ মোটা বা চিকন | Sample rate আলাদা (8/16/24 kHz) | একই rate, না হলে convert |
| AI থামলেও ফোনে কথা চলে | `FLUSH_MEDIA` যাচ্ছে না | Log-এ `barge-in` আছে? |
| AI নিজের কথায় নিজেই থামে | ফোনের speaker থেকে echo | Headset; `threshold` বাড়ান |
| লম্বা উত্তরের শেষ অংশ হারায় | `MEDIA_XOFF` মানা হয়নি | `queue_to_asterisk`-এর মতো অপেক্ষা |
| AI connect হয় না | Key ভুল, টাকা শেষ, বা port 443 বন্ধ | Log-এর `failed:` line; `curl -I https://api.openai.com` |
| Call শেষ, bridge জমছে | Cleanup হচ্ছে না | `bridge show all`; agent restart দিলে `rescue()` মুছবে |

---

## 40.14 📋 এক পাতায় মনে রাখুন

```
Dialplan : Stasis(ai-agent)  +  পরের line-এ সবসময় মানুষ
ARI      : POST /bridges?type=mixing
           POST /bridges/{b}/addChannel?channel={caller}
           POST /channels/externalMedia?...&connection_type=server&external_host=INCOMING
           ws://HOST:8088/media/{MEDIA_WEBSOCKET_CONNECTION_ID}
           (media-র StasisStart) → POST /bridges/{b}/addChannel?channel={media}
কথা      : START_MEDIA_BUFFERING → audio → STOP_MEDIA_BUFFERING
থামানো   : FLUSH_MEDIA + conversation.item.truncate
মানুষ    : POST /channels/{caller}/continue?context=ai-human&extension=s&priority=1
শেষ      : DELETE media channel, DELETE bridge
```

---

## ✅ Checkpoint

- [ ] আদেশের রাস্তা আর কণ্ঠের রাস্তার পার্থক্য বলতে পারি
- [ ] `externalMedia` command-এর প্রতিটা অংশ কী করে জানি
- [ ] `curl` দিয়ে bridge বানিয়ে caller ঢুকিয়েছি
- [ ] নকল AI দিয়ে `700`-এ পুরো কথা চালিয়েছি
- [ ] 40.9-এর সাতটাই ভেঙে দেখেছি, প্রতিবার caller মানুষের কাছে গেছে
- [ ] `core show channels` দেখে সুস্থ AI call চিনতে পারি

## 🧪 Practice

1. `PROMPT` বদলে একটা **ডাক্তারের চেম্বারের** সহকারী বানান।
2. নতুন tool `get_shop_hours` যোগ করুন: `TOOLS`-এ একটা line, `use_tool`-এ একটা `elif`।
3. `get_order_status`-কে SQLite বা MariaDB থেকে পড়ান। Query-তে `?` বা `%s` parameter ব্যবহার করুন, লেখা জোড়া দেবেন না।
4. Caller `9` চাপলে AI-এর শেষ কথা আবার বলান (`say("আগের কথাটা আবার বলো")`)।
5. প্রতিটা call শেষে কত সেকেন্ড হলো আর কীভাবে শেষ হলো একটা CSV-তে লিখুন।

**তথ্যসূত্র:** [Asterisk WebSocket channel](https://docs.asterisk.org/Configuration/Channel-Drivers/WebSocket) · [External Media ও ARI](https://docs.asterisk.org/Development/Reference-Information/Asterisk-Framework-and-API-Examples/External-Media-and-ARI/) · [OpenAI Realtime](https://developers.openai.com/api/docs/guides/realtime-conversations)

---

[⬅ পূর্ববর্তী: Expert হওয়ার পথ: Capstone, Interview, Roadmap](39-expert-path.md) | [Course home](README.md)
