# Module 11: VICIdial-এর উপর software (Job 58-63)

[⬅ পূর্ববর্তী: VICIdial-এর সমস্যা সারানো](10-vicidial-repair.md) | [Course home](README.md) | [পরবর্তী: GSM gateway ➡](12-gsm-gateway.md)

**Level:** Expert · **সময়:** ৭ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![VICIdial API-র দুই দরজা](images/vicidial-api.svg)

⭐ গোড়া থেকে শিখতে: [VICIdial course](../vicidial/README.md), এই বিষয়ে [VICIdial Module 26](../vicidial/26-non-agent-api.md)।

## 11.0 VICIdial-এর দুই API ⭐

| | Non-Agent API | Agent API |
|---|---|---|
| ঠিকানা | `/vicidial/non_agent_api.php` | `/agc/api.php` |
| কাজ | Lead যোগ, recording খোঁজা, user বানানো | Login করা agent-এর screen চালানো: call, pause, hangup |
| Agent login থাকা চাই? | না | **হ্যাঁ** |

**আলাদা API user:** User Level 8, View Reports ও API access: 1, আর Allowed API functions-এ শুধু যেগুলো লাগে। Admin user-এর password কখনো code-এ নয়।

**প্রথম পরীক্ষা**

```bash
curl -sG https://dial.example.com/vicidial/non_agent_api.php \
  -d source=test -d user=apiuser -d pass="$VICI_PASS" -d function=add_lead \
  -d phone_number=2025550111 -d phone_code=1 -d list_id=1001 -d first_name=Test \
  -d campaign_dnc_check=Y -d duplicate_check=DUPLIST
```

| অংশ | মানে |
|---|---|
| `-G` | `-d`-এর সব URL-এর পেছনে বসাও (GET) |
| `source` | কে ডাকছে, log-এ দেখা যায় |
| `campaign_dnc_check=Y` | না-চাওয়া তালিকায় থাকলে নিও না |
| `duplicate_check=DUPLIST` | একই নম্বর দুবার নয় |

উত্তর `SUCCESS: add_lead LEAD HAS BEEN ADDED` বা `ERROR: ...`। ⭐ HTTP code সবসময় 200, তাই **লেখা** পড়ে বুঝতে হয়।

⚠️ Password URL-এ যায়, তাই web server-এর log-এ থেকে যায়। HTTPS আর IP সীমা দিন, আর এই user দিয়ে অন্য কিছু যেন না হয়।

---

<a id="job-58"></a>

## 💼 Job 58: VICIdial-এর হিসাব Supabase dashboard-এ

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/asterisk-pbx/build-reporting-layer-for-vicidial) | গড় bid $21 | ⚪ শেষ | ⭐⭐ | VICIdial + ছোট VPS |

**ছবি:** VICIdial MariaDB → [`vicidial_report.py`](labs/vicidial_report.py) (cron) → Supabase → dashboard।

**ধাপ ১: শুধু পড়তে পারে এমন user**

```sql
CREATE USER 'report'@'10.0.0.20' IDENTIFIED BY 'LONG_RANDOM';
GRANT SELECT ON asterisk.vicidial_log TO 'report'@'10.0.0.20';
```

`'report'@'10.0.0.20'` = শুধু ওই IP থেকে। `SELECT` = শুধু পড়া।

**ধাপ ২: Supabase table**

```sql
create table daily (
  day date, campaign_id text, "user" text,
  calls int, sales int, drops int, machines int, avg_seconds int,
  primary key (day, campaign_id, "user")
);
alter table daily enable row level security;
```

⭐ `enable row level security` না দিলে public key দিয়েই যে কেউ সব পড়তে পারে।

**ধাপ ৩: চালানো**

```bash
DB_PASS=... PUSH_URL=https://xxxx.supabase.co/rest/v1/daily PUSH_KEY=... \
  venv/bin/python vicidial_report.py "$(date -d yesterday +%F)" /tmp/r.csv
```

`date -d yesterday +%F` = গতকালের তারিখ, `2026-12-27` এভাবে। Table-এর column নাম script-এর সাথে হুবহু এক, তাই বদলাবেন না। একই দিন আবার চালালে নতুন সারি নয়, আগেরটাই বদলায়। Service key শুধু server-এ থাকবে, browser-এ কখনো নয়।

**ধাপ ৪: cron:** `15 6 * * *` = প্রতিদিন ৬:১৫। দিনের বেলায় ভারী SQL নয় (Job 50)।

**প্রমাণ:** VICIdial-এর নিজের report আর dashboard-এর সংখ্যা মেলে।

---

<a id="job-59"></a>

## 💼 Job 59: বাইরের panel থেকে VICIdial click-to-call

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/api-developmet/outbound-campaign-click-call-integration) | গড় bid $151 | ⚪ শেষ | ⭐⭐ | Client-এর VICIdial |

Agent VICIdial-এ login, কিন্তু CRM থেকে নম্বরে click করবে।

```bash
curl -sG https://dial.example.com/agc/api.php \
  -d source=crm -d user=apiuser -d pass="$VICI_PASS" -d agent_user=1001 \
  -d function=external_dial -d value=2025550111 -d phone_code=1 \
  -d search=YES -d preview=NO -d focus=YES
```

| অংশ | মানে |
|---|---|
| `agent_user` | কোন agent-এর পর্দায় |
| `value` | যাকে call |
| `search=YES` | আগে থেকে lead থাকলে সেটাই খোলো |
| `preview=NO` | সরাসরি call, দেখিয়ে থেমে থেকো না |
| `focus=YES` | VICIdial-এর জানালা সামনে আনো |

**Agent PAUSED না থাকলে `external_dial` মানে না।** তাই ক্রম: `external_pause` (`value=PAUSE`) → `external_dial` → কথা → `external_hangup` (`value=1`) → `external_status` (`value=SALE`) → `external_pause` (`value=RESUME`)।

⭐ CRM-এর **browser থেকে সরাসরি ডাকবেন না**, password ফাঁস হবে। CRM server → VICIdial।

**প্রমাণ:** CRM-এ click → ২ সেকেন্ডে ফোন, ফল CRM-এ।

---

<a id="job-60"></a>

## 💼 Job 60: Agent form আর lead অন্য জায়গায় পাঠানো

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/o/jobs/browse/skill/vicidial/) | ঘণ্টা হিসাবে | ⚪ শেষ | ⭐⭐⭐ | VICIdial cluster |

"Fronter, closer": প্রথম agent যাচাই করে, form ভরে, lead অন্য cluster-এর closer-এর কাছে পাঠায়।

**ধাপ ১: form:** Campaign → **Script** বা **Web Form**-এ iframe:

```html
<iframe src="https://forms.example.com/f?lead_id=--A--lead_id--B--&phone=--A--phone_number--B--&agent=--A--user--B--" width="100%" height="450"></iframe>
```

**ধাপ ২: form save হলে lead অন্য VICIdial-এ:** `non_agent_api.php` `add_lead`, নিজের `vendor_lead_code` দিয়ে, যাতে দুদিকে একই জিনিস চেনা যায়।

**ধাপ ৩: কথাও পাঠানো:** Agent-এর screen-এ Transfer-Conf → অন্য cluster-এর DID-এ 3-way → agent বের হয়। API-তে `transfer_conference`।

**ধাপ ৪: ব্যর্থ হলে হারাবে না:**

```python
if "SUCCESS" not in reply:
    with open("/var/spool/leads/retry.jsonl", "a") as f:
        f.write(json.dumps(lead) + "\n")
```

প্রতি মিনিটে এই file আবার চেষ্টা। ⭐ Lead মানে টাকা, একটাও যেন না হারায়।

**প্রমাণ:** ওদিকের server বন্ধ রেখে form save → চালু করার ১ মিনিটে lead পৌঁছায়।

---

<a id="job-61"></a>

## 💼 Job 61: VICIdial agent screen সুন্দর ও সহজ করা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/freeswitch/change-vicidial-agent-this-one) | $24/ঘণ্টা | ⚪ শেষ | ⭐⭐⭐ | আলাদা test VICIdial |

⚠️ `vicidial.php` ২০ হাজার লাইনের বেশি code। সেটার ভেতরে হাত দিলে পরের update-এ সব মুছে যাবে।

| উপায় | কতটা বদলায় | Update-এ টেকে? |
|---|---|---|
| ১. Admin → **Screen Colors**, logo | রং | ✅ |
| ২. Campaign-এর ঘর: অদরকারি বোতাম লুকানো | কম জিনিস | ✅ |
| ৩. Apache দিয়ে নিজের CSS জোড়া | অনেকটা | ✅ |
| ৪. Agent API-র উপর নিজের screen | সব | ✅, কিন্তু অনেক কাজ |
| ৫. `vicidial.php` বদলানো | সব | ❌ |

**৩ নম্বর** (Apache `mod_substitute`):

```apache
<Location "/agc/vicidial.php">
    SetOutputFilter INFLATE;SUBSTITUTE;DEFLATE
    Substitute "s|</head>|<link rel='stylesheet' href='/custom/agent.css'></head>|i"
</Location>
```

Page যাওয়ার পথে `</head>`-এর আগে আমাদের CSS বসে যায়, মূল file অক্ষত। `apachectl configtest` দিয়ে পরীক্ষা, তারপর reload।

**ধাপ ১ সবসময়:** ৩ জন agent-এর পাশে ১ ঘণ্টা বসুন (বা screen share)। কোন বোতাম দিনে ২০০ বার চাপে, কোনটা কখনো না।

**প্রমাণ:** আলাদা test server-এ আগে, এক call শেষ করতে কয় click, আগে ও পরে।

---

<a id="job-62"></a>

## 💼 Job 62: VICIdial-এর সাথে AI call bot

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/python/powered-outbound-call-bot-platform) | গড় bid $195 | ⚪ শেষ | ⭐⭐⭐ | VICIdial + আলাদা AI server |

VICIdial-এর দিক থেকে AI হলো আরেকজন agent: **Remote Agent**।

```
VICIdial (dialer) ──► Remote Agent, extension 9999 ──► SIP trunk ──► AI server (Asterisk + ARI)
                                                                        └ AI "মানুষ চাই" ──► VICIdial in-group
```

**ধাপ ১:** AI server: [Asterisk Module 40](../asterisk/40-ari-ai-agent-step-by-step.md)-এর agent। নিজের Asterisk-এ, VICIdial-এর ভেতরে নয়।

**ধাপ ২:** VICIdial → Remote Agents → Add: Number of Lines `5` (একসাথে ৫ জন AI), External Extension `9999`, Campaign।

**ধাপ ৩: VICIdial-এর dialplan** (Custom Dialplan Entry):

```ini
exten => 9999,1,Dial(SIP/ai-server/ai,30,o)
 same => n,Hangup()
```

**ধাপ ৪: ফেরত:** AI মানুষ দিতে চাইলে VICIdial-এর in-group DID-এ transfer, সাথে lead id। কথার সারাংশ `update_lead`-এর `comments`-এ।

⚠️ আমেরিকায় AI কণ্ঠ "artificial voice" হিসেবে ধরা হয়, তাই আগে থেকে **লিখিত অনুমতি** লাগে। শুরুতেই AI যেন বলে সে AI।

**খরচ আগে লিখুন:** AI মিনিট + phone মিনিট। ৫ লাইন × দিনে ৬ ঘণ্টা = ১,৮০০ মিনিট।

**প্রমাণ:** ২০টা পরীক্ষামূলক call: কয়টা ঠিক হলো, কয়টা মানুষের কাছে, গড় দেরি।

---

<a id="job-63"></a>

## 💼 Job 63: Zoho CRM সহ predictive dialer

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/o/jobs/browse/skill/vicidial/) | ঘণ্টা হিসাবে | ⚪ শেষ | ⭐⭐⭐ | 4 core, 16 GB |

| অংশ | কে করবে |
|---|---|
| Predictive dialing | VICIdial (নতুন বানাবেন না) |
| Lead আসা | Zoho → `add_lead` |
| ফল ফেরত | VICIdial Dispo Call URL → আপনার ছোট service → Zoho |

**ধাপ ১: Zoho → VICIdial:** Zoho Workflow Rule → Webhook → আপনার service → `add_lead`, সাথে `vendor_lead_code=<Zoho ID>` ⭐। এটাই পরে ফেরার ঠিকানা।

**ধাপ ২: VICIdial → Zoho,** Campaign → Dispo Call URL:

```
VARhttps://bridge.example.com/dispo?key=SECRET&zoho=--A--vendor_lead_code--B--&status=--A--dispo--B--&talk=--A--talk_time--B--
```

**ধাপ ৩: service**

```python
STATUS = {"SALE": "Closed Won", "NI": "Not Interested", "CALLBK": "Contact in Future"}

async def dispo(request):
    q = request.query
    if not hmac.compare_digest(q.get("key", ""), KEY):
        raise web.HTTPForbidden()
    await QUEUE.put({"id": q["zoho"], "Lead_Status": STATUS.get(q["status"], "Attempted to Contact")})
    return web.Response(text="ok")
```

সাথে সাথে `ok`, আর Zoho-তে লেখা পেছনে একটা queue থেকে। ⭐ VICIdial-এর agent যেন Zoho-র জন্য দাঁড়িয়ে না থাকে।

**ধাপ ৪: Zoho-র দৈনিক API সীমা** আছে। একসাথে ১০০টা record এক request-এ পাঠান।

**প্রমাণ:** Zoho-তে lead বানালে ১ মিনিটে VICIdial-এ, আর SALE দিলে ১ মিনিটে Zoho-তে।

---

## ✅ Checkpoint

- [ ] দুই API-র পার্থক্য জানি
- [ ] API password browser-এ কেন দেব না বলতে পারি
- [ ] AI কীভাবে "Remote Agent" হয় বুঝি
- [ ] `vendor_lead_code` কেন এত জরুরি জানি

## 🧪 Practice

একটা Google Form → আপনার ছোট Python service → `add_lead`। তারপর ভুল password দিয়ে চালিয়ে দেখুন HTTP code কত আসে।

---

[⬅ পূর্ববর্তী: VICIdial-এর সমস্যা সারানো](10-vicidial-repair.md) | [Course home](README.md) | [পরবর্তী: GSM gateway ➡](12-gsm-gateway.md)
