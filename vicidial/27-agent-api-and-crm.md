# Module 27: Agent API, Dispo Call URL ও CRM জোড়া

[⬅ পূর্ববর্তী: Non-Agent API](26-non-agent-api.md) | [Course home](README.md) | [পরবর্তী: নিরাপত্তা ➡](28-security.md)

**Level:** Expert · **সময়:** ২.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![CRM আর VICIdial-এর চার তার](images/crm.svg)

## 27.1 চারটা তার

CRM জোড়া মানে চারটা দিকের কথা। Client কোনটা চায় আগে জেনে নিন:

| # | দিক | কী দিয়ে |
|---|---|---|
| ১ | CRM → VICIdial, lead পাঠানো | `add_lead` ([Module 26](26-non-agent-api.md)) |
| ২ | Call এলে CRM-এর পাতা খোলা | Web Form বা Start Call URL |
| ৩ | Call শেষে CRM-কে ফল জানানো | ⭐ **Dispo Call URL** |
| ৪ | CRM-এর বোতামে call, hangup | **Agent API** |

## 27.2 Dispo Call URL

Agent disposition SUBMIT করলেই VICIdial-এর **web server** এই ঠিকানা ডাকে, agent দেখেন না। Campaign → **Dispo Call URL**:

```
VARhttps://crm.example.com/dispo?token=LAMBA_SECRET&lead_id=--A--lead_id--B--&phone=--A--phone_number--B--&dispo=--A--dispo--B--&agent=--A--user--B--&talk=--A--talk_time--B--&uid=--A--uniqueid--B--
```

| অংশ | মানে |
|---|---|
| `VAR` | "এতে বদলানোর ঘর আছে"। না দিলে `--A--` যেমন আছে তেমনই যায় ⭐ |
| `--A--dispo--B--` | `dispo` ঘরের আসল মান বসে |
| `dispo` | Agent-এর দেওয়া status |
| `talk_time` | কথার সেকেন্ড |
| `callback_datetime`, `call_notes`, `term_reason` | চাইলে |

মনে রাখুন:

- **Inbound-এর জন্য আলাদা**: in-group-এর পাতায়ও একই URL দিতে হয়। "Inbound call-গুলো CRM-এ আসে না"-র এক নম্বর কারণ।
- Agent-ই নেই এমন call (`NA`, `AB`, `DROP`) এতে আসে না। সেগুলোর জন্য **No Agent Call URL**।
- ঘরে `ALT` লিখে SUBMIT করলে একাধিক URL, status বা list ধরে আলাদা।
- পুরো ঠিকানা লাগে (`https://...`), আংশিক নয়।

## 27.3 ধরার server (তৈরি, পরীক্ষা করা)

[`labs/tools/crm_webhook.py`](labs/tools/crm_webhook.py):

```bash
CRM_TOKEN=lab-token python3 crm_webhook.py
```

Lab-এ campaign-এর Dispo Call URL-এ `http://172.30.7.1:9100/dispo?token=lab-token&...` দিন (Linux-এ `172.30.7.1` = আপনার PC। Docker Desktop-এ `host.docker.internal`)। Agent-এর দুটো disposition-এর পর আমাদের CRM-এ যা এলো:

```
('1798496444.206', 31, '2025550133', 'SALE', '1001', 7, '2026-12-28 22:20:55')
('1798496457.235', 32, '2025550134', 'NI', '1001', 6, '2026-12-28 22:21:09')
```

Code-এর তিনটা জরুরি সিদ্ধান্ত:

```python
if not hmac.compare_digest(q.get("token", "").encode(), TOKEN.encode()):
    return self.reply(403, "bad token")
...
"INSERT INTO calls (...) VALUES (?,?,?,?,?,?) ON CONFLICT(uid) DO UPDATE SET dispo=excluded.dispo, ..."
```

| সিদ্ধান্ত | না করলে |
|---|---|
| **token** মেলানো | যে কেউ URL জেনে ভুয়া SALE পাঠাবে |
| **uid** দিয়ে একবারই লেখা | একই call দুবার এলে দুবার গোনা |
| **`?`** দিয়ে SQL | নামের ভেতরে SQL ঢুকিয়ে database ভাঙবে |

**দ্রুত উত্তর দিন।** CRM যদি ১০ সেকেন্ড নেয়, web server-এর process আটকে থাকে। আগে লিখে রাখুন, `OK` দিন, ভারী কাজ পরে।

গেছে কিনা VICIdial-এর দিক থেকে:

```sql
SELECT url_date, url_type, response_sec, url_response FROM vicidial_url_log ORDER BY url_log_id DESC LIMIT 5;
```

```
url_type: dispo   response_sec: 0   url_response: Mon, 28 Dec 2026 17:20:55 -0500|OK
```

⚠️ এই table-এ পুরো URL থাকে, token-ও। তাই database-এর অনুমতি সামলে দিন।

## 27.4 Web Form ও CRM popup

Call আসামাত্র CRM-এর পাতা: Campaign → **Web Form** = `VARhttps://crm.example.com/contact?phone=--A--phone_number--B--`, আর **Get Call Launch** = `WEBFORM`। Agent-কে চাপতেও হয় না।

- Browser popup আটকালে agent-এর browser-এ VICIdial-এর ঠিকানাকে popup-এর অনুমতি দিন।
- Agent-এর পাতার ভেতরেই দেখাতে script-এ iframe ([Module 18](18-scripts-forms-fields.md))। CRM iframe মানা করলে (`X-Frame-Options`) নতুন window।

## 27.5 Agent API: CRM-এর বোতাম

`/agc/api.php`, সব সময় `agent_user=` লাগে, আর সেই agent-কে **login থাকতে হয়**।

```bash
AG="http://localhost:8080/agc/api.php"
auth="-d source=crm -d user=apiuser -d pass=LabApi2026 -d agent_user=1002"
# CRM থেকে click-to-call
curl -s "$AG" $auth -d function=external_dial -d value=2025550141 -d phone_code=1 -d search=YES -d preview=NO -d focus=YES
# ঘর বদলানো
curl -s "$AG" $auth -d function=update_fields -d first_name=Rafiq -d city=Dhaka
# কাটা, তারপর status
curl -s "$AG" $auth -d function=external_hangup -d value=1
curl -s "$AG" $auth -d function=external_status -d value=SALE
```

```
SUCCESS: external_dial function set - 2025550140|1002|1|YES|NO|YES||1798483373||||
SUCCESS: update_fields lead updated - apiuser|1001|59|1|1|city,first_name|city="Dhaka",first_name="Rafiq"|
SUCCESS: external_hangup function set - 1|1001
SUCCESS: external_status function set - SALE|1001
```

| Function | কাজ |
|---|---|
| `external_dial` | Dial (agent PAUSED থাকলে) |
| `external_pause` | `PAUSE` বা `RESUME` |
| `external_hangup`, `external_status` | কাটা, disposition |
| `transfer_conference` | `DIAL_WITH_CUSTOMER`, `LEAVE_3WAY_CALL`, `HANGUP_XFER`... |
| `park_call`, `send_dtmf`, `recording` | |
| `pause_code` | কারণ দেওয়া (PAUSED থাকলেই) |
| `st_get_agent_active_lead`, `calls_in_queue_count` | জানা |

⚠️ `SUCCESS: ... function set` মানে "হুকুম রাখা হলো", **"হয়ে গেছে" নয়**। Agent-এর পাতা প্রতি সেকেন্ডে হুকুম তোলে। তাই hangup-এর পর ২ থেকে ৩ সেকেন্ড থেমে status পাঠান, আর নিশ্চিত হতে `agent_status` দেখুন। Lab-এ আমরা call চলার মাঝে `external_pause` পাঠিয়ে তার পর `external_status` দিয়েছিলাম, agent তবু READY হয়ে গিয়েছিল। তাই pause চাইলে status-এর **পরে** পাঠিয়ে যাচাই করুন।

**3-way-র ফাঁদ** (lab-এ নিজেরা পড়েছি): `dial_override=YES` দিলে নম্বর **যেমন আছে তেমন** dial হয়, prefix ছাড়া, তাই `No such extension`। সাধারণত `dial_override=NO`, আর campaign-এ **3-Way Call Dial Prefix** ঠিক রাখুন।

## 27.6 Agent-এর সব ঘটনা চাই?

System Settings → **Agent Push Events** আর **Agent Push URL**: login, ready, paused, call_answered, agent_hangup... প্রতিটায় একটা করে URL ডাকে। Agent-এর browser থেকে যায়, তাই শুধু একই web server-এর script ডাকা যায়, বাইরে পাঠাতে `get2post.php` মাঝখানে। প্রতি agent-এ শত শত request, দরকার না হলে চালু করবেন না। (আমরা চালাইনি।)

## 27.7 Client-কে জমা দেওয়ার আগে

- [ ] Outbound, inbound, callback, transfer, চার রকম call-ই CRM-এ এসেছে
- [ ] CRM ১০ মিনিট বন্ধ রেখে দেখা: agent-এর কাজ আটকায়নি
- [ ] হারানো ফলগুলো পরে মেলানোর উপায় আছে (রাতে `vicidial_log` থেকে মিলিয়ে নেওয়া)
- [ ] Token বদলানোর নিয়ম লেখা
- [ ] দুদিকের সময় (timezone) এক

## ✅ Checkpoint

- [ ] চারটা তার আঁকতে পারি
- [ ] `VAR` আর `--A-- --B--` জানি
- [ ] নিজের webhook-এ একটা SALE এনেছি
- [ ] "function set"-এর মানে জানি

## 🧪 Practice

`crm_webhook.py`-তে `--A--call_notes--B--` যোগ করুন, আর `dispo=SALE` হলে একটা `sales.csv`-এ লাইন লেখান। তারপর lab-এ একজন agent দিয়ে তিনটা SALE করুন।

---

[⬅ পূর্ববর্তী: Non-Agent API](26-non-agent-api.md) | [Course home](README.md) | [পরবর্তী: নিরাপত্তা ➡](28-security.md)
