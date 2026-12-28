# Module 12: Status, pause code, hotkey ও callback

[⬅ পূর্ববর্তী: Agent screen](11-agent-screen.md) | [Course home](README.md) | [পরবর্তী: Dial method ও predictive-এর অংক ➡](13-dial-methods-predictive.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Status তিন জায়গা থেকে আসে](images/statuses.svg)

## 12.1 Status = lead-এর বর্তমান গল্প

প্রতিটা lead-এর গায়ে একটা ছোট code লাগানো থাকে। কে লাগায় সেটা জানলে report পড়া সহজ হয়:

| কে লাগায় | উদাহরণ | মানে |
|---|---|---|
| **System** | `NEW` | এখনো call হয়নি |
| | `QUEUE`, `INCALL` | এইমাত্র dial বা কথা চলছে |
| **Dialer নিজে** | `NA` | কেউ ধরেনি |
| | `AB` | Carrier বলল ব্যস্ত |
| | `ADC` | নম্বর বন্ধ |
| | `ADCT` | Congestion, পথে জ্যাম |
| | `AA` | Machine ধরল (AMD) |
| | `DROP` | গ্রাহক ধরলেন, agent ছিল না |
| | `PDROP` | ধরার সাথে সাথে কেটে গেল |
| | `DNCL`, `DNCC` | DNC তালিকায় পাওয়া গেল |
| **Agent** | `SALE`, `NI`, `CALLBK`, `DNC`, `A`, `B`, `DC`, `N`, `NP`, `DEC` | কথা বলে ফল |

⭐ একটা অক্ষরের পার্থক্য: `B` = agent শুনেছে ব্যস্ত, `AB` = **A**uto, dialer নিজে জেনেছে। `DC` আর `ADC`-ও তেমন।

![Call শেষে disposition বাছার পাতা, lab থেকে](images/shot-dispo.png)

## 12.2 নিজের status বানানো

দুই জায়গা:

- **Admin → System Statuses**: সব campaign-এ।
- **Campaigns → আপনার campaign → Statuses**: শুধু এই campaign-এ। ⭐ সাধারণত এটাই।

| ঘর | মানে | `WN` (ভুল নম্বর)-এর জন্য |
|---|---|---|
| Status | ১ থেকে ৮ অক্ষর | `WN` |
| Description | Agent যা দেখবেন | Wrong Number |
| Selectable | Agent বাছতে পারবেন? | Y |
| **Human Answered** | ⭐ মানুষ ধরেছিল? Drop % এর হিসাবে লাগে | Y |
| Sale | বিক্রি হিসেবে গোনা হবে? | N |
| DNC | DNC-র মতো ধরা হবে? | N |
| Customer Contact | আসল গ্রাহকের সাথে কথা? | N |
| Not Interested | | N |
| Unworkable | আর call করার মানে নেই | Y |
| Scheduled Callback | Calendar খুলবে? | N |
| Completed | কাজ শেষ | Y |

⚠️ **Human Answered** ভুল দিলে drop percentage ভুল হয়, মানে আইন মানছেন কিনা সেটাই জানতে পারবেন না।

## 12.3 কতগুলো status ভালো?

৮ থেকে ১২টা। ৩০টা দিলে agent প্রথমটা চেপে দেন। একটা কোচিং-এর নমুনা:

| Status | কখন | এরপর কী |
|---|---|---|
| `SALE` | ভর্তি হবেন | CRM-এ |
| `HOT` | খুব আগ্রহী, একজন senior ফোন করবেন | `HOTLIST`-এ সরানো |
| `CALLBK` | সময় দিয়েছেন | নিজে ফিরে আসবে |
| `NI` | আগ্রহ নেই | ৯০ দিন পর |
| `WN` | ভুল নম্বর | কখনো নয় |
| `A` | Machine | Recycle |
| `N` | রেখে দিলেন | Recycle একবার |
| `DNC` | আর ফোন নয় | কখনো নয় |

এক মানুষ বহু campaign-এ একই status ব্যবহার করলে **Status Groups** (Admin menu) দিয়ে একবারে সাজান।

## 12.4 HotKey: এক চাপে শেষ

**Campaigns → HotKeys**: যেমন `1` = `NI`, `2` = `N`, `3` = `A`। Agent key চাপলে call কেটে, disposition দিয়ে, পরের call-এ চলে যায়।

- User-এর পাতায় **Hot Keys Active = 1** লাগবে।
- ⚠️ `SALE` আর `DNC`-তে hotkey দেবেন না। ভুল করে চাপ পড়ার দাম অনেক।

## 12.5 Pause code: "বিরতি" কেন

**Campaigns → Pause Codes** (কোড ৭ অক্ষরের কম, শুধু অক্ষর-সংখ্যা):

| Code | নাম | Billable |
|---|---|---|
| `LUNCH` | দুপুর | NO |
| `TEA` | চা, নামাজ | NO |
| `TRAIN` | Training | YES |
| `TECH` | কম্পিউটার সমস্যা | YES |

তারপর Detail view-তে **Agent Pause Codes Active = FORCE**, না হলে কেউ code দেবেন না। **Agent Pause Max Seconds** দিয়ে অনেকক্ষণ বিরতিতে থাকা agent-কে নিজে logout করানো যায়।

VICIdial নিজে যে code গুলো বসায়: `LOGIN` (এইমাত্র ঢুকেছেন), `LAGGED` (browser-এর যোগাযোগ ছিঁড়েছে), `ANDIAL`, `DISMX`, `PAUSMX`।

## 12.6 Callback-এর পুরো পথ

```
Agent CALLBK দিলেন + তারিখ + নোট
   ├─ MY CALLBACK ONLY ✔  → শুধু তাঁর CALLBACKS তালিকায়, সময় হলে লাল
   └─ টিক নেই             → status CBHOLD (ঘুমন্ত)
                               └─ সময় হলে hopper script → CALLBK → যে খালি সে পায়
```

| Setting | কোথায় | কাজ |
|---|---|---|
| Scheduled Callbacks = Y | Campaign | চালু |
| Dial Status-এ `CALLBK` | Campaign | ⭐ না দিলে "যে কেউ" callback কোনোদিন যাবে না |
| Agent-Only Callbacks = 1 | User | নিজের callback রাখতে পারবেন |
| Scheduled Callbacks Useronly Move Minutes | Campaign | Agent না করলে X মিনিট পরে সবার জন্য |
| Scheduled Callbacks Days Limit | Campaign | এক বছর পরের তারিখ আটকায় |

⭐ Agent চাকরি ছাড়লে তার USERONLY callback অনাথ হয়ে যায়। "Useronly Move Minutes" চালু রাখুন (যেমন ২৪ ঘণ্টা = `1440`)।

দেখা:

```sql
SELECT recipient, status, COUNT(*), MIN(callback_time)
FROM vicidial_callbacks WHERE campaign_id='EDU01' AND status IN('ACTIVE','LIVE')
GROUP BY recipient, status;
```

`ACTIVE` = সময় হয়নি, `LIVE` = সময় হয়ে গেছে, এখনো call হয়নি।

## 12.7 Disposition আটকে থাকা কমানো

| ঘর | মান | কাজ |
|---|---|---|
| Wrap Up Seconds | ৫ থেকে ১৫ | লেখার নিশ্চিত সময় |
| Dead Call Max Seconds | ১০ | গ্রাহক রেখে দিলে নিজে কাটে |
| Dispo Call Max Seconds | ৬০ | ফল না দিলে নিজে `DISMX`, agent PAUSED |

⚠️ খুব কম দিলে agent সত্যি নোট লেখার সময় পান না, আর তারা যা খুশি চাপেন।

## ✅ Checkpoint

- [ ] `B`/`AB` আর `DC`/`ADC` আলাদা করতে পারি
- [ ] Human Answered ঘর ভুল হলে কী ক্ষতি জানি
- [ ] USERONLY আর ANYONE callback-এর পথ বলতে পারি
- [ ] Dispo max আর wrap up-এর কাজ জানি

## 🧪 Practice

[Module 01](01-what-is-vicidial.md)-এ লেখা ৬টা disposition এবার বসান, সবগুলো ঘর ভেবে পূরণ করুন। তারপর দুটো callback দিন: একটা ৫ মিনিট পরের (ANYONE), একটা USERONLY। SQL-এ দেখুন `ACTIVE` কখন `LIVE` হয়।

---

[⬅ পূর্ববর্তী: Agent screen](11-agent-screen.md) | [Course home](README.md) | [পরবর্তী: Dial method ও predictive-এর অংক ➡](13-dial-methods-predictive.md)
