# Module 13: Software জোড়া: CRM, webhook, app (Job 67-74)

[⬅ পূর্ববর্তী: GSM gateway](12-gsm-gateway.md) | [Course home](README.md) | [পরবর্তী: Asterisk-এ AI কণ্ঠ ➡](14-ai-on-asterisk.md)

**Level:** Expert · **সময়:** ৮ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Asterisk-এর তিন দরজা: AMI, AGI, ARI](images/integration-doors.svg)

## 13.0 কোন দরজা দিয়ে ঢুকব? ⭐

| চাই | দরজা | উদাহরণ |
|---|---|---|
| "কী হচ্ছে" খবর পাওয়া | **AMI** ([Asterisk Module 18](../asterisk/18-ami.md)) | Telegram alert, CDR webhook |
| Dialplan-এর মাঝখানে একটা হিসাব | **AGI** ([Asterisk Module 17](../asterisk/17-agi-and-fastagi.md)) | PIN যাচাই |
| Call পুরোটা নিজের code চালাবে | **ARI** ([Asterisk Module 19](../asterisk/19-ari.md)) | Click-to-call, AI, নিজের platform |

⚠️ তিনটাই পুরো PBX-এর চাবি। Port 5038 আর 8088 কখনো internet-এ খুলবেন না। Script একই server-এ, না হলে VPN।

---

<a id="job-67"></a>

## 💼 Job 67: AMI দিয়ে click-to-call ও IVR

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/asterisk-pbx/asterisk-telephony) | গড় bid $241 | ⚪ শেষ | ⭐⭐ | Client-এর Asterisk |

**ধাপ ১: AMI user, যতটুকু লাগে ততটুকু** (`manager.conf`):

```ini
[general]
enabled = yes
bindaddr = 127.0.0.1
[crm]
secret = LONG_RANDOM
read = call
write = originate
```

**ধাপ ২: হাতে একবার** (কী হয় বোঝার জন্য):

```bash
{ printf 'Action: Login\r\nUsername: crm\r\nSecret: LONG_RANDOM\r\n\r\n'
  printf 'Action: Originate\r\nChannel: PJSIP/1001\r\nContext: internal\r\nExten: 01711000000\r\nPriority: 1\r\nCallerID: CRM <01711000000>\r\nTimeout: 25000\r\nAsync: true\r\n\r\n'
  sleep 2; } | nc 127.0.0.1 5038
```

| অংশ | মানে |
|---|---|
| `\r\n` | AMI-তে প্রতি line-এর শেষ। দুটো পরপর = কথা শেষ |
| `Channel` | ⭐ আগে agent-এর ফোন |
| `Exten` | agent ধরলে এই নম্বরে |
| `Timeout` | মিলিসেকেন্ড: 25000 = ২৫ সেকেন্ড |
| `Async: true` | উত্তরের জন্য line আটকে রেখো না |

**ধাপ ৩: CRM-এর জন্য:** [`labs/click2call.py`](labs/click2call.py), একটা ছোট API। একই কাজ ARI দিয়ে করে, আর AMI-র চাবি CRM-কে দিতে হয় না।

```bash
curl -X POST http://127.0.0.1:8090/call -H "X-API-Key: KEY" \
  -H 'Content-Type: application/json' -d '{"agent":"1001","number":"01711000000"}'
```

| উত্তর | মানে |
|---|---|
| `200` | ফোন বাজছে |
| `400` | নম্বর বা তথ্য ভুল |
| `401` | Key ভুল |
| `403` | এই agent তালিকায় নেই |
| `502` | Asterisk call করতে পারেনি (ফোন register নেই?) |

⚠️ AMI-তে নম্বর বসানোর আগে `\r\n` আছে কি না দেখুন। না হলে কেউ নম্বরের ঘরে নিজের AMI command লিখে দিতে পারে। আমাদের script শুধু নির্দিষ্ট ধরনের নম্বর নেয়।

**ধাপ ৪: IVR অংশ:** Job 28।

---

<a id="job-68"></a>

## 💼 Job 68: PBX-এর খবর Telegram-এ

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/technology-programming/programming-coding/build-sip-monitoring-telegram-bot-using-issabel-pbx-python-4406285) | $800 | ⚪ শেষ | ⭐⭐ | Issabel/Asterisk server |

**ধাপ ১: Telegram bot:** Telegram-এ `@BotFather` → `/newbot` → token। Bot-কে group-এ যোগ করে একটা message লিখুন, তারপর:

```bash
curl -s "https://api.telegram.org/bot$TOKEN/getUpdates" | python3 -m json.tool | grep -A2 '"chat"'
```

`"id": -100...` হলো group-এর chat id (group হলে minus থাকে)।

**ধাপ ২: [`labs/events_hub.py`](labs/events_hub.py)** চালান:

```bash
AMI_USER=hub AMI_SECRET=... TELEGRAM_TOKEN=$TOKEN TELEGRAM_CHAT=-100123 venv/bin/python events_hub.py
```

AMI user `hub`-এর `read = system,call,cdr`, আর `cdr_manager.conf`-এ `enabled = yes` লাগে।

**কী কী খবর আসে**

| Telegram-এ | কখন |
|---|---|
| 🔴 1001: Unreachable | ফোন হারিয়ে গেছে |
| ☎️ Trunk ...: Rejected | ⭐ Trunk register হয়নি, সবচেয়ে জরুরি |
| 📵 0171... → 1001: NO ANSWER | Missed call |

**ধাপ ৩: সবসময় চালু** (`/etc/systemd/system/events-hub.service`):

```ini
[Unit]
After=network-online.target asterisk.service
[Service]
User=asterisk
WorkingDirectory=/opt/voice-labs
EnvironmentFile=/etc/voice-labs.env
ExecStart=/opt/voice-labs/venv/bin/python events_hub.py
Restart=always
RestartSec=5
[Install]
WantedBy=multi-user.target
```

```bash
chmod 600 /etc/voice-labs.env && systemctl daemon-reload && systemctl enable --now events-hub
```

`EnvironmentFile`-এ password, তাই `600`: শুধু root পড়ে।

⚠️ Server নিজেই মরলে এই script-ও মরে, খবর আসে না। তাই বাইরে থেকে আরেকটা পরীক্ষা (UptimeRobot বা অন্য VPS থেকে) রাখুন।

**Issabel-এ:** একই, AMI user `/etc/asterisk/manager_custom.conf`-এ। Asterisk পুরনো হলে (১৩-এর আগে) `ContactStatus`-এর বদলে `PeerStatus` event আসে।

**প্রমাণ:** একটা ফোন বন্ধ → ১ মিনিটে Telegram।

---

<a id="job-69"></a>

## 💼 Job 69: Django CRM-এর ভেতরে browser phone

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/technology-programming/programming-coding/build-voip-pbx-calling-system-and-integrate-with-django-crm-4359890) | $70 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB + domain |

**ধাপ ১: Asterisk দিকে WebRTC:** [Asterisk Module 25](../asterisk/25-webrtc-and-wss.md) পুরোটা: domain, certificate, WSS 8089, endpoint-এ `webrtc=yes`।

**ধাপ ২: Django: password template-এ সোজা লিখবেন না**

```python
@login_required
def phone_config(request):
    p = request.user.sipaccount
    return JsonResponse({"uri": f"sip:{p.extension}@pbx.example.com", "password": p.secret,
                         "wss": "wss://pbx.example.com:8089/ws"})
```

`@login_required` = login ছাড়া কেউ পাবে না। প্রতিজন শুধু নিজেরটা পায়।

**ধাপ ৩: browser** (JsSIP):

```html
<button id="call">Call</button> <button id="hang">Hang up</button>
<audio id="far" autoplay></audio>
<script src="/static/jssip.min.js"></script>
<script>
let session;
fetch("/phone/config").then(r => r.json()).then(c => {
  const ua = new JsSIP.UA({sockets: [new JsSIP.WebSocketInterface(c.wss)], uri: c.uri, password: c.password});
  ua.on("newRTCSession", e => {
    session = e.session;
    const hook = pc => pc.addEventListener("track", t => { far.srcObject = t.streams[0]; });
    session.connection ? hook(session.connection) : session.on("peerconnection", p => hook(p.peerconnection));
    if (session.direction === "incoming" && confirm("Call from " + session.remote_identity.uri.user))
      session.answer({mediaConstraints: {audio: true, video: false}});
  });
  ua.start();
  document.getElementById("call").onclick = () => ua.call("sip:" + document.body.dataset.number + "@pbx.example.com",
    {mediaConstraints: {audio: true, video: false}});
  document.getElementById("hang").onclick = () => session && session.terminate();
});
</script>
```

| অংশ | মানে |
|---|---|
| `JsSIP.UA` | Browser-এর ভেতরের softphone |
| `newRTCSession` | নতুন call, আসা বা যাওয়া |
| `track` | ওদিকের কণ্ঠ এলো, `<audio>`-তে বাজাও |

**সাধারণ ঝামেলা:** পাতা বদলালে call কেটে যায়। সমাধান: phone আলাদা ছোট window-তে, বা single-page app।

**প্রমাণ:** দুই browser-এ দুই agent, একজন আরেকজনকে call করছে, আর আসল মোবাইলেও।

---

<a id="job-70"></a>

## 💼 Job 70: প্রতিটা call-এর CDR JSON হয়ে API-তে

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/technology-programming/programming-coding/create-custom-asterisk-module-3781024) | $128 | ⚪ শেষ | ⭐⭐ | Client-এর Asterisk |

[`labs/events_hub.py`](labs/events_hub.py)-এর দ্বিতীয় কাজ এটাই। `CDR_WEBHOOK=https://api.client.com/cdr` দিলেই প্রতি call শেষে JSON যায়।

⭐ **তিনটা জিনিস client-রা পরে খেয়াল করে, আপনি আগে বলুন:**

| প্রশ্ন | উত্তর |
|---|---|
| API বন্ধ থাকলে call-এর তথ্য হারাবে? | হারাতে দেবেন না: CDR database-এও থাকবে (নিচে) |
| এক call-এ দুটো CDR আসে কেন? | Transfer বা queue-তে হয়। `linkedid` একই হলে একই কথা |
| সত্যি আমাদের server থেকে এসেছে? | গোপন header বা HMAC সই |

**হারানো ঠেকাতে: database থেকে পাঠানো** (বেশি নির্ভরযোগ্য):

```sql
ALTER TABLE cdr ADD COLUMN sent TINYINT NOT NULL DEFAULT 0, ADD INDEX (sent);
SELECT * FROM cdr WHERE sent = 0 ORDER BY calldate LIMIT 100;
```

প্রতি মিনিটে `sent = 0` গুলো পাঠান, API `200` দিলে `sent = 1`। API ৩ ঘণ্টা বন্ধ থাকলেও কিছু হারায় না।

**প্রমাণ:** API ৫ মিনিট বন্ধ, ৩টা call, API চালু: ৩টাই পৌঁছায়।

---

<a id="job-71"></a>

## 💼 Job 71: AgentCallbackLogin error (পুরনো code)

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/api-developmet/fix-asterisk-agentcallbacklogin-errors) | গড় bid $205 | ⚪ শেষ | ⭐⭐⭐ | Asterisk + Node.js |

`AgentCallbackLogin` Asterisk 1.4-এর পর **মুছে ফেলা হয়েছে**। তাই নতুন Asterisk-এ `No application 'AgentCallbackLogin'` আসে।

**নতুন পথ: agent নিজে queue-তে ঢোকে ও বের হয়**

```ini
exten => *45,1,Set(ME=PJSIP/${CALLERID(num)})
 same => n,AddQueueMember(support,${ME})
 same => n,GotoIf($["${AQMSTATUS}" = "ADDED"]?in)
 same => n,RemoveQueueMember(support,${ME})
 same => n,Playback(agent-loggedoff)
 same => n,Hangup()
 same => n(in),Playback(agent-loginok)
 same => n,Hangup()
```

| পুরনো | নতুন |
|---|---|
| `AgentCallbackLogin` | `AddQueueMember` / `RemoveQueueMember` |
| `Agent/1001` | `PJSIP/1001` |
| AMI `AgentCallbackLogin` | AMI `QueueAdd`, `QueueRemove`, `QueuePause` |

**Node.js code বদলানো:**

```javascript
ami.action({action: "QueueAdd", queue: "support", interface: "PJSIP/1001", membername: "Rahim", paused: "false"},
  (err, res) => console.log(err || res));
```

**পুরনো code-এ আর কী মরেছে, এক command-এ**

```bash
grep -rnE 'AgentCallbackLogin|SetVar\(|DeadAGI|SIP/|\|[0-9]+\|' extensions*.conf *.js
```

⚠️ শুধু একটা line বদলে "ঠিক হয়েছে" বলবেন না। পুরনো log-এ কোন কোন event-এর নাম code খোঁজে (`Agentcallbacklogin`), সেগুলোও `QueueMemberAdded` হবে।

**প্রমাণ:** `queue show support`-এ agent দেখা যায়, app-এর তালিকাও মেলে।

---

<a id="job-72"></a>

## 💼 Job 72: নিজস্ব call center platform, Asterisk-এর উপর

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/kamailio/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐⭐⭐ | ২টা 4 vCPU, 8 GB |

বড় কাজ, ঘণ্টা হিসাবে। ⭐ মূল নীতি: **Asterisk call চালায়, আপনার app সিদ্ধান্ত নেয়।**

```
Browser agents ─ WSS ─► Asterisk A, B  ─ ARI events ─► app (Python/Go) ─► PostgreSQL
                          ▲ Kamailio ভাগ করে             └► Redis: কে খালি, কে লাইনে
```

| প্রশ্ন | পরামর্শ |
|---|---|
| Queue কার? | ছোট হলে Asterisk-এর `app_queue`। নিজস্ব routing চাইলে ARI bridge + নিজের queue |
| অবস্থা কোথায় রাখব? | Redis-এ (কে খালি), PostgreSQL-এ (ইতিহাস) |
| App restart হলে call কাটবে? | ⭐ না, যদি channel bridge-এ থাকে আর app আবার উঠে `GET /ari/channels` দিয়ে মিলিয়ে নেয় |
| দ্বিতীয় Asterisk | প্রতিটার নিজের ARI app connection, call যেখানে নেমেছে সেখানেই থাকে |

**প্রথম ২ সপ্তাহের milestone:** এক queue, দুই agent, recording, আর app-কে `kill -9` দিয়ে আবার তুললে চলমান কথা কাটে না।

**মাপ:** এক Asterisk (4 vCPU) সাধারণত ১৫০-৩০০ কথা টানে, transcoding ছাড়া। অনুমান নয়, Job 100-এর মতো মেপে বলুন।

---

<a id="job-73"></a>

## 💼 Job 73: Android SIP app, FreePBX-এর জন্য

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/android/app-developer-for-sip-integration) | গড় bid $266 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU PBX + push server |

**নিজে SIP stack লিখবেন না।** তৈরি SDK:

| SDK | সুবিধা | সাবধান |
|---|---|---|
| **Linphone SDK** (liblinphone) | Push, TLS, SRTP, ভালো | GPL/AGPL: app-এর code খুলতে হবে, না হলে commercial licence কিনুন ⭐ |
| **PJSIP / PJSUA2** | ছোট, দ্রুত | GPL বা commercial, UI নিজের |

Licence-এর কথা আগেই client-কে লিখুন। Play Store-এ দেওয়ার পর জানলে বিপদ।

**সবচেয়ে কঠিন অংশ: app বন্ধ থাকলে call।** Android app-কে মেরে ফেলে, register থাকে না। সমাধান push:

```
Call এলো → FreePBX → push server (Flexisip) → Google FCM → app জাগে → register → ফোন বাজে
```

**App-এর ভিত্তি (Kotlin):**

```kotlin
val core = Factory.instance().createCore(null, null, context)
val auth = Factory.instance().createAuthInfo("1001", null, password, null, null, "pbx.example.com")
val params = core.createAccountParams().apply {
    identityAddress = Factory.instance().createAddress("sip:1001@pbx.example.com")
    serverAddress = Factory.instance().createAddress("sip:pbx.example.com;transport=tls")
    isRegisterEnabled = true
}
core.addAuthInfo(auth)
core.addAccount(core.createAccount(params))
core.defaultAccount = core.accountList.first()
core.start()
```

এটুকুতে register হয়। Android-এর Telecom (`ConnectionService` বা CallStyle notification) দিয়ে lock screen-এ আসল ফোনের মতো বাজাতে হয়।

আমি এই app বানিয়ে পরীক্ষা করিনি; শুরু করুন Linphone-এর official Android tutorial project থেকে।

**প্রমাণ:** app swipe করে বন্ধ, ফোন lock, ৩০ মিনিট পরে call: বাজে।

---

<a id="job-74"></a>

## 💼 Job 74: Call শুনে নিজে নিজে score ও coaching

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/voip/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐⭐⭐ | 4 vCPU, 8 GB |

```
Recording (stereo) → STT → লেখা, কে কখন → LLM: score + কারণ → table → সপ্তাহের coaching
```

**ধাপ ১: ⭐ দুজনের কণ্ঠ আলাদা channel-এ।** এক channel-এ মিশলে কে কী বলেছে ভুল হয়:

```ini
 same => n,MixMonitor(${UNIQUEID}.wav,br(${UNIQUEID}-in.wav)t(${UNIQUEID}-out.wav))
```

`r(file)` = গ্রাহক যা বলেছে, `t(file)` = গ্রাহক যা শুনেছে।

```bash
sox -m A-in.wav A-out.wav check.wav
sox -M A-in.wav A-out.wav stereo.wav
```

`-m` = মেশাও, `-M` = বাম-ডান আলাদা রাখো। দ্বিতীয়টাই চাই।

**ধাপ ২: score-এর খাতা, client নিজে লিখবে**

| প্রশ্ন | নম্বর |
|---|---|
| নিজের নাম ও কোম্পানি বলেছে? | ১০ |
| গ্রাহকের সমস্যা নিজের কথায় ফিরিয়ে বলেছে? | ২০ |
| Recording-এর কথা জানিয়েছে? | পাস/ফেল |
| পরের ধাপ ঠিক করেছে? | ২০ |

**ধাপ ৩: LLM-কে JSON চাইতে হবে, আর প্রমাণ-সহ:** প্রতি প্রশ্নে `{"score": 15, "quote": "...", "why": "..."}`। ⭐ `quote` সত্যি transcript-এ আছে কি না code দিয়ে মেলান। না থাকলে ফেলে দিন: AI বানিয়ে বলেছে।

**ধাপ ৪: মানুষের সাথে মেলান:** ৩০টা call দুজন supervisor নম্বর দিক, AI-ও দিক। ১০ নম্বরের বেশি তফাত ২০%-এর বেশি call-এ হলে প্রশ্ন বদলান।

⚠️ কর্মীর কণ্ঠ ও গ্রাহকের তথ্য বাইরের API-তে যাচ্ছে: client-এর লিখিত অনুমতি। Score দিয়ে কাউকে একা একা শাস্তি নয়, মানুষ দেখবে।

---

## ✅ Checkpoint

- [ ] AMI, AGI, ARI কোনটা কখন জানি
- [ ] API বন্ধ থাকলেও CDR কীভাবে বাঁচাই জানি
- [ ] মোবাইল app-এ push কেন লাগে বলতে পারি
- [ ] AI-এর score কীভাবে যাচাই করি জানি

## 🧪 Practice

`events_hub.py` নিজের lab-এ চালিয়ে softphone বন্ধ করুন। তারপর এক নতুন alert যোগ করুন: queue-তে ৫ জনের বেশি অপেক্ষায়।

---

[⬅ পূর্ববর্তী: GSM gateway](12-gsm-gateway.md) | [Course home](README.md) | [পরবর্তী: Asterisk-এ AI কণ্ঠ ➡](14-ai-on-asterisk.md)
