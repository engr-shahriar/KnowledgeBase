# Module 11: Agent screen: agent-এর পুরো একটা দিন

[⬅ পূর্ববর্তী: প্রথম outbound campaign](10-first-campaign.md) | [Course home](README.md) | [পরবর্তী: Status ➡](12-statuses-and-callbacks.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Agent screen-এর নকশা](images/agent-screen.svg)

এই module-টা হুবহু আপনার agent-দের training-এর জন্য ব্যবহার করতে পারেন।

## 11.1 সকাল: login

1. Headset লাগান, softphone খুলুন, সবুজ (registered) কিনা দেখুন।
2. `/agc/vicidial.php`। দুই পাতায় login: আগে **ফোনের** login (`cc101`), SUBMIT, তারপর **নিজের** user আর campaign।
   - Campaign-এ inbound চালু থাকলে **CLOSER INBOUND GROUP SELECTION** আসে: group বাছুন, outbound-ও চাইলে **BLENDED CALLING**-এ টিক ⭐, SUBMIT।
   - "Another live agent session was open" এলে আগের বার LOGOUT করেননি। **OK** চাপুন।
3. ফোন বাজলে ধরুন, **সারাদিন রাখবেন না**।
4. Pause code চাইলে `LOGIN` নিজে বসে।
5. তৈরি হলে **YOU ARE PAUSED** লেখায় চাপুন, হবে **YOU ARE ACTIVE**।

![Inbound group বাছার পাতা](images/shot-ingroup-select.png)

## 11.2 পর্দার বোতামগুলো

![Live call-এর সময় আসল পর্দা, lab থেকে](images/shot-live-call.png)

| বোতাম | কখন |
|---|---|
| **YOU ARE PAUSED / ACTIVE** | বিরতি / কাজে |
| **DIAL NEXT NUMBER** | Manual campaign-এ পরের lead |
| **HANGUP CUSTOMER** | কথা শেষ |
| **PARK CALL** | গ্রাহককে music-এ রেখে খোঁজ নেওয়া |
| **TRANSFER - CONF** | অন্য কাউকে দেওয়া বা তিনজনে কথা ([Module 17](17-transfer-3way-park.md)) |
| **WEB FORM** | CRM বা order form খোলা |
| **START RECORDING** | On-demand recording |
| **SEND DTMF** | অন্য IVR-এ সংখ্যা পাঠানো |
| **MANUAL DIAL** (নিচে) | নিজে নম্বর লিখে call (অনুমতি থাকলে) |
| **CALLBACKS** | নিজের পরে-ফোন তালিকা |

Tab: **VICIDIAL** (গ্রাহকের তথ্য), **SCRIPT** (কী বলবেন), **FORM** (বাড়তি ঘর)।

## 11.3 রঙের ভাষা (Real-Time পাতায় manager দেখেন)

| অবস্থা | মানে |
|---|---|
| READY | Call-এর অপেক্ষায় |
| INCALL | কথা বলছেন |
| QUEUE | Call আসছে, জোড়া লাগছে |
| PAUSED | বিরতি বা লেখালেখি |
| DISPO | কথা শেষ, ফল লেখা বাকি |
| DEAD | ⚠️ গ্রাহক রেখে দিয়েছেন, agent এখনো বোতাম চাপেননি |

⭐ **DEAD** বেশি হলে সময় নষ্ট হচ্ছে। Agent-কে শেখান: গ্রাহক রেখে দিলে পর্দার live call চিহ্ন বদলায়, সাথে সাথে HANG UP।

## 11.4 একটা ভালো call-এর ছন্দ

1. ০ থেকে ৩ সেকেন্ড: নিজের নাম, কোম্পানির নাম, কেন ফোন। (dialer-এর call-এ প্রথম ২ সেকেন্ড চুপ থাকলে গ্রাহক রেখে দেন।)
2. পর্দার নাম দেখে ডাকা।
3. Script tab থেকে, কিন্তু মুখস্থ রোবটের মতো নয়।
4. "আর ফোন করবেন না" শুনলে তর্ক নয়: ক্ষমা চেয়ে `DNC`।
5. Hang up → সঠিক disposition → পরের call।

## 11.5 Disposition: সৎ থাকা

| আসলে কী হলো | দিন | দেবেন না |
|---|---|---|
| Machine বলল "message রাখুন" | `A` | `NI` |
| ভুল নম্বর | `WN` (নিজে বানানো) | `NI` |
| কাল ৪টায় করতে বললেন | `CALLBK` + তারিখ | `NI` |
| চুপচাপ রেখে দিলেন | `N` বা `HU` (নিজে বানানো) | `NI` |

ভুল disposition মানে ভুল report, ভুল recycling, আর একই মানুষকে আবার বিরক্ত করা।

## 11.6 Callback

`CALLBK` দিলে calendar আসে। তারিখ, সময়, ছোট নোট। "MY CALLBACK ONLY" টিক দিলে শুধু আপনিই করবেন, না দিলে সময় হলে যে খালি থাকবে সে পাবে।

## 11.7 সমস্যা হলে agent নিজে কী করবেন

| সমস্যা | আগে নিজে |
|---|---|
| গ্রাহক শুনছেন না | Headset-এর mute? Softphone-এর mic বাছাই? |
| Call শব্দ ভাঙা | Wi-Fi ছেড়ে তার, YouTube বন্ধ |
| পর্দা আটকে গেছে | Tab বন্ধ নয়: আগে LOGOUT, না হলে page reload করে আবার login |
| "No one is in your session" | ফোন কেটে গেছে। **Call Agent Again** link চাপুন |
| Browser পেছনে ছিল, PAUSED হয়ে গেছে | VICIdial আলাদা window-তে রাখুন, minimize নয় |

## 11.8 দিনের শেষ

1. PAUSED করুন, বাকি callback-এর নোট দেখুন।
2. **LOGOUT** (শুধু tab বন্ধ করলে system ভাবে আপনি এখনো আছেন, পরে `LAGGED`/`ERI` লেখে)।
3. Softphone বন্ধ।

## 11.9 Agent-দের এক পাতার card

```
১. Headset, softphone সবুজ
২. Login, ফোন ধরুন, রাখবেন না
৩. ACTIVE
৪. "আসসালামু আলাইকুম, আমি ... বলছি ... থেকে"
৫. HANGUP CUSTOMER → সত্যি ফলটা দিন
৬. বিরতি? PAUSE + কারণ
৭. দিনের শেষে LOGOUT
```

## ✅ Checkpoint

- [ ] দশটা বোতামের কাজ জানি
- [ ] DEAD কী, কেন কমাতে হবে জানি
- [ ] ঠিক disposition কেন জরুরি বোঝাতে পারি

## 🧪 Practice

একজন বন্ধুকে গ্রাহক বানিয়ে ১০টা call-এর অভিনয় করুন: ২টা sale, ২টা callback, ১টা DNC, ১টা ভুল নম্বর, ৪টা আগ্রহ নেই। শেষে Reports-এ সংখ্যা মেলে কিনা দেখুন।

---

[⬅ পূর্ববর্তী: প্রথম outbound campaign](10-first-campaign.md) | [Course home](README.md) | [পরবর্তী: Status ➡](12-statuses-and-callbacks.md)
