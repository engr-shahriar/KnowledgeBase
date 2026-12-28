# Module 10: প্রথম outbound campaign

[⬅ পূর্ববর্তী: List](09-lists-leads-hopper.md) | [Course home](README.md) | [পরবর্তী: Agent screen ➡](11-agent-screen.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Campaign-এর পাঁচটা চাকা](images/first-campaign.svg)

## 10.1 শুরু করার আগে মিলিয়ে নিন

- [ ] `cc101` register ([Module 07](07-phones.md))
- [ ] Carrier-এ একটা test call গেছে ([Module 08](08-carrier-and-dialplan.md))
- [ ] User `1001`, group `AGENTS` ([Module 06](06-users-and-groups.md))
- [ ] List `1001`-এ অন্তত ৫টা **নিজের বা বন্ধুর** নম্বর ([Module 09](09-lists-leads-hopper.md))

⚠️ প্রথম campaign কখনো আসল গ্রাহকের list দিয়ে নয়।

Lab-এর `LABOUT`-এর পাতা, এমনই দেখতে:

![Campaign-এর Detail পাতা, lab থেকে](images/shot-campaign.png)

## 10.2 Campaign বানানো

**Campaigns → Add A New Campaign**

| ঘর | মান |
|---|---|
| Campaign ID | `EDU01` (২ থেকে ৮ অক্ষর) |
| Campaign Name | Coaching January |
| Active | Y |
| Park Music-on-Hold | default |
| Allow Closers | Y |
| Minimum Hopper Level | 50 |
| Auto Dial Level | 0 (আপাতত) |
| Next Agent Call | `longest_wait_time` |
| Local Call Time | `9am-5pm` |

Submit করলেই সাধারণ setting-সহ campaign হয়। এবার **Detail** view খুলে ঠিক করুন।

## 10.3 দুই শতাধিক ঘরের মধ্যে যে ১২টা আগে জানা চাই

| ঘর | প্রথম দিনে | মানে |
|---|---|---|
| **Active** | Y | |
| **Dial Status** | `NEW`, `NA`, `B` যোগ | কোন status-এর lead dial হবে |
| **List Order** | DOWN | আগে load করা আগে |
| **Dial Method** | `MANUAL` | আজ শুধু হাতে |
| **Auto Dial Level** | 0 | MANUAL-এ 0-ই থাকে |
| **Next Agent Call** | `longest_wait_time` | যে বেশিক্ষণ বসে, সে আগে পায় |
| **Local Call Time** | `9am-5pm` | গ্রাহকের স্থানীয় সময় |
| **Dial Timeout** | 26 | কত সেকেন্ড বাজবে |
| **Dial Prefix** | 9 | কোন carrier |
| **Campaign CallerID** | আপনার নম্বর | |
| **Campaign Recording** | ALLFORCE | সব call record, বন্ধ করা যাবে না |
| **Allowed Campaigns** (User Group-এ) | টিক | না দিলে agent দেখবেই না |

## 10.4 ধাপ ১: MANUAL দিয়ে প্রথম call

1. Browser-এ `/agc/vicidial.php`।
2. Phone Login `cc101`, Phone Password (**Login Password**)।
3. User `1001`, password, Campaign `EDU01` → SUBMIT।
4. ⭐ আপনার softphone বাজবে। ধরুন: *"You are the only person in this conference"*। **রেখে দেবেন না।**
5. **DIAL NEXT NUMBER** চাপুন। পর্দায় lead-এর তথ্য, কানে ring।
6. কথা শেষে **HANGUP CUSTOMER**।
7. Disposition পাতা: `SALE` বা অন্য কিছু → SUBMIT।
8. **LOGOUT**।

## 10.5 ফল কোথায় দেখা যায়

| কোথায় | কী |
|---|---|
| Lists → Search For A Lead → নম্বর | Lead-এর status, পুরো ইতিহাস, recording-এর link |
| Reports → Real-Time | এই মুহূর্তে কে কী করছে |
| Reports → Outbound Calling Report | দিনের যোগফল |

```sql
SELECT call_date, phone_number, status, length_in_sec, user, term_reason
FROM vicidial_log WHERE campaign_id='EDU01' ORDER BY call_date DESC LIMIT 5;
```

## 10.6 ধাপ ২: RATIO 1 দিয়ে auto dial

Manual ঠিক চললে এবার dialer নিজে call করুক।

| ঘর | মান |
|---|---|
| Dial Method | `RATIO` |
| Auto Dial Level | `1` |
| Available Only Tally | `Y` |
| Drop Call Seconds | `5` |
| Drop Action | `MESSAGE` বা `AUDIO` ([Module 22](22-dnc-law-drop-rate.md)) |

List আবার **reset** করুন (Lists → 1001 → Reset Lead-Called-Status: Y), agent login করে **YOU ARE PAUSED** চেপে **YOU ARE ACTIVE** করুন। কয়েক সেকেন্ডে call আসবে, আপনি কিছু চাপেননি।

⭐ কী বদলালো? এখন **agent READY হলেই** dialer নম্বর টানে। Agent PAUSED থাকলে তার জন্য কিছু dial হয় না।

## 10.7 Call আসছে না?

| # | দেখুন | কীভাবে |
|---|---|---|
| ১ | Agent কি ACTIVE? | সবুজ বোতাম |
| ২ | Hopper-এ lead? | [Module 09](09-lists-leads-hopper.md) |
| ৩ | Dial level ০ নয় তো? | |
| ৪ | `ASTVDauto` চলছে? | `screen -ls` |
| ৫ | System Settings → Outbound Auto-Dial Active: 1? Disable Auto-Dial বন্ধ? | |
| ৬ | Server-এর Max Trunks ০ নয় তো? | Admin → Servers |
| ৭ | Carrier কী বলছে? | Carrier Log Report |

পুরো গাছ [Module 34](34-troubleshooting.md)-এ।

## 10.8 আসল list-এ যাওয়ার আগে

- [ ] Campaign CallerID নিজের নম্বর, আর সেই নম্বরে ফোন করলে কেউ ধরে
- [ ] Local Call Time ঠিক
- [ ] `use_internal_dnc` (Use Internal DNC List) = Y
- [ ] Drop হলে বার্তা বাজে, চুপ থাকে না
- [ ] Recording শোনা যায়
- [ ] ১০টা test call-এ কোনো একপাশের শব্দ নেই

## ✅ Checkpoint

- [ ] Agent login-এর ধাপ না দেখে করতে পারি
- [ ] MANUAL আর RATIO 1-এর পার্থক্য হাতে দেখেছি
- [ ] Call না এলে সাতটা জিনিস দেখতে পারি

## 🧪 Practice

৫টা নিজের নম্বরের list-এ প্রথমে MANUAL, তারপর RATIO 1 চালান। প্রতিটায় SQL দিয়ে `vicidial_log` দেখুন, `term_reason` ঘরে `AGENT` আর `CALLER` কখন আসে বের করুন।

---

[⬅ পূর্ববর্তী: List](09-lists-leads-hopper.md) | [Course home](README.md) | [পরবর্তী: Agent screen ➡](11-agent-screen.md)
