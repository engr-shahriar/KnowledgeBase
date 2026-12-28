# Module 26: Non-Agent API: বাইরে থেকে VICIdial চালানো

[⬅ পূর্ববর্তী: Database ও দরকারি SQL](25-database-and-sql.md) | [Course home](README.md) | [পরবর্তী: Agent API ➡](27-agent-api-and-crm.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![দুই API: একটা system-এর, একটা agent-এর](images/apis.svg)

Website-এ কেউ form ভরল, ৩০ সেকেন্ডে তাঁকে call। এটা হাতে হয় না, API-তে হয়।

| API | ঠিকানা | কী নিয়ে |
|---|---|---|
| **Non-Agent API** | `/vicidial/non_agent_api.php` | Lead, list, user, DID, report. Agent login লাগে না |
| **Agent API** | `/agc/api.php` | একজন **login করা** agent-এর পাতা চালানো ([Module 27](27-agent-api-and-crm.md)) |

## 26.1 API-র জন্য আলাদা user

কখনো `6666` দিয়ে নয়। Users → Add New User:

| ঘর | মান |
|---|---|
| User Level | `8` |
| **Agent API Access** | `1` (নাম Agent হলেও দুই API-র জন্যই) |
| **API Only User** | `1` → এই user দিয়ে কোনো পাতায় login হয় না |
| **API Allowed Functions** | শুধু যেগুলো লাগে ⭐ |
| Modify Leads, Modify Lists, View Reports | কাজ অনুযায়ী |

System Settings → **Agent API Active** = `1`।

অনুমতি কম থাকলে উত্তর নিজেই বলে দেয়:

```
ERROR: call_status_stats USER DOES NOT HAVE PERMISSION TO VIEW STATS: |apiuser|0|
```

## 26.2 প্রথম তিনটা call

```bash
API="http://localhost:8080/vicidial/non_agent_api.php"
curl -s "$API" -d source=lab -d user=apiuser -d pass=LabApi2026 -d function=version
```

```
VERSION: 2.14-215|BUILD: 261214-2015|DATE: 2026-12-28 13:40:59|EPOCH: 1798483259|DST: 0|TZ: -5.00|TZNOW: -5.00|
```

`-d` মানে POST। Doc-এ সব উদাহরণ `?user=...&pass=...` (GET), কিন্তু তাতে password web server-এর log-এ লেখা হয়ে যায়। POST একই কাজ করে, log-এ password থাকে না।

**Lead যোগ, আর সাথে সাথে call-এর লাইনে**:

```bash
curl -s "$API" -d source=web -d user=apiuser -d pass=LabApi2026 -d function=add_lead \
  -d phone_number=2025550151 -d phone_code=1 -d list_id=1001 \
  -d first_name=Nadia -d last_name=Akter \
  -d duplicate_check=DUPLIST -d add_to_hopper=Y -d hopper_priority=90
```

```
SUCCESS: add_lead LEAD HAS BEEN ADDED - 2025550151|1001|58|-5|apiuser
NOTICE: add_lead ADDED TO HOPPER - 2025550151|58|51|apiuser
```

`58` হলো নতুন `lead_id`। আবার চালালে:

```
ERROR: add_lead DUPLICATE PHONE NUMBER IN LIST - 2025550151|1001|58
```

## 26.3 `add_lead`-এর যে ঘরগুলো কাজে লাগে

| ঘর | মান | কেন |
|---|---|---|
| `duplicate_check` | `DUPLIST` শুধু এই list, `DUPCAMP` campaign-এর সব list, `DUPSYS` পুরো system | ⭐ `DUPSYS30DAY`-এর মতো দিনও দেওয়া যায় |
| `campaign_dnc_check`, `dnc_check` | `Y` | DNC হলে ঢুকবেই না |
| `usacan_areacode_check` | `Y` | ভুল নম্বর আটকায় |
| `tz_method` | `POSTAL` | ঠিকানা ধরে সময় |
| `add_to_hopper` | `Y` | সাথে সাথে |
| `hopper_priority` | `-99` থেকে `99` | বড় হলে আগে |
| `hopper_local_call_time_check` | `Y` | ⚠️ **রাত ২টায় form ভরলে যেন call না যায়** |
| `custom_fields` | `Y` + `&ঘরের_নাম=মান` | Custom field |
| `callback` | `Y` + `callback_datetime`, `callback_type` | "কাল ১০টায়" |

`DUPLIST` শুধু এক list দেখে: lab-এ `2025550160` নম্বর list `1002`-তে থাকা সত্ত্বেও `1001`-এ ঢুকে গেছে, দুটো lead হয়েছে। পুরো system-এ একবার চাইলে `DUPSYS`।

## 26.4 দরকারি বাকি function

| কাজ | Function |
|---|---|
| Lead বদলানো | `update_lead` (`search_method=PHONE_NUMBER` বা `LEAD_ID`) |
| Lead খোঁজা | `lead_search`, `lead_all_info`, `lead_callback_info` |
| DNC | `add_dnc_phone`, `delete_dnc_phone` |
| List | `add_list`, `update_list` (`reset_list=Y`), `list_info` |
| User ও ফোন | `add_user`, `copy_user`, `update_user`, `add_phone` |
| DID | `add_did`, `update_did` |
| এখন কী চলছে | `logged_in_agents`, `agent_status`, `in_group_status`, `hopper_list` |
| Recording | `recording_lookup` |
| Report | `agent_stats_export`, `call_status_stats`, `phone_number_log` |
| শোনা | `blind_monitor` (`stage=MONITOR`, `BARGE`, `WHISPER`) |

Lab-এর আসল উত্তর:

```
SUCCESS: update_lead LEAD HAS BEEN UPDATED - apiuser|58|1|||
SUCCESS: blind_monitor HAS BEEN LAUNCHED - cc102|172*030*007*010*69600000|8102|9600000|117|apiuser

start_time|user|recording_id|lead_id|location
2026-12-28 13:39:43|1001|5|16|http://172.30.7.10/RECORDINGS/20261228-133943_2025550118-all.wav
```

সব function আর সব ঘর: নিজের server-এর `docs/NON-AGENT_API.txt` ⭐। Version ভেদে বদলায়, তাই Google-এর বদলে এটাই পড়ুন।

## 26.5 Python client (তৈরি)

[`labs/tools/vici_api.py`](labs/tools/vici_api.py), বাড়তি library লাগে না:

```bash
export VICI_URL=http://localhost:8080 VICI_USER=apiuser VICI_PASS=LabApi2026
python3 vici_api.py call lead_search phone_number=2025550110 header=YES
python3 vici_api.py load leads.csv --list 1001
```

```
লাইন 5: নম্বর ঠিক নয়
যোগ 2, আগে থেকেই ছিল 1, বাদ 1
```

মূল অংশ, আর কেন এমন:

```python
def call(function, **params):
    data = {"source": "pyclient", "user": os.environ["VICI_USER"], "pass": os.environ["VICI_PASS"],
            "function": function, **params}
    req = urllib.request.Request(URL, urllib.parse.urlencode(data).encode())
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.read().decode(errors="replace").strip()
        except OSError as e:
            if attempt == 2:
                raise SystemExit(f"API ধরা গেল না: {e}")
            time.sleep(2 ** attempt)
```

| লাইন | কেন |
|---|---|
| `os.environ` | Password code-এ নয় |
| `urlencode(...)` | নামে `&` বা বাংলা থাকলেও ভাঙে না |
| `timeout=15` | VICIdial ধীর হলে আপনার program চিরকাল ঝুলে থাকবে না |
| `range(3)`, `2 ** attempt` | ১, ২ সেকেন্ড অপেক্ষা করে আবার |
| `--rate 10` | সেকেন্ডে ১০টার বেশি নয়, database বাঁচে |

⚠️ **HTTP 200 মানে সফল নয়।** ভুল হলেও VICIdial `200` দেয়, শুধু লেখায় `ERROR:` থাকে। তাই সব সময় `startswith("SUCCESS")` দেখুন।

⚠️ `add_lead` timeout হলে আবার পাঠালে দুবার ঢুকতে পারে। `duplicate_check` থাকলে সেই ভয় নেই।

## 26.6 এক লাখ lead?

`add_lead` একটা করে, এক লাখে তিন ঘণ্টা। বড় file-এর জন্য Lists → Load New Leads, বা রাতের cron `VICIDIAL_IN_new_leads_file.pl` ([Module 09](09-lists-leads-hopper.md))। API শুধু চলমান, একটা দুটো lead-এর জন্য।

## 26.7 নিরাপত্তা

- HTTPS ছাড়া internet-এ নয় ([Module 32](32-ssl-and-webphone.md))।
- Firewall-এ শুধু CRM-এর IP।
- `6666` নয়, আলাদা user, আর **API Allowed Functions** কমানো।
- Website-এর JavaScript থেকে সরাসরি API **কখনো নয়**, password সবাই দেখবে। আপনার backend থেকে ডাকুন।
- API Log Report-এ সপ্তাহে একবার চোখ।

## ✅ Checkpoint

- [ ] দুই API-র পার্থক্য জানি
- [ ] আলাদা API user বানাতে পারি
- [ ] Lead ঢুকিয়ে `lead_id` পেয়েছি
- [ ] HTTP 200 কেন যথেষ্ট নয় জানি

## 🧪 Practice

১. `vici_api.py`-তে নিজের `leads.csv` চালান, ইচ্ছে করে একটা ভুল নম্বর দিন।
২. একটা lead `hopper_priority=99` দিয়ে ঢোকান, তারপর `hopper_list` দিয়ে দেখুন সবার আগে কিনা।

---

[⬅ পূর্ববর্তী: Database ও দরকারি SQL](25-database-and-sql.md) | [Course home](README.md) | [পরবর্তী: Agent API ➡](27-agent-api-and-crm.md)
