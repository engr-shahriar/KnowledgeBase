# Module 23: AMD, voicemail বার্তা, survey ও remote agent

[⬅ পূর্ববর্তী: DNC](22-dnc-law-drop-rate.md) | [Course home](README.md) | [পরবর্তী: ভেতরের যন্ত্রপাতি ➡](24-processes-cron-logs.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![AMD কীভাবে মানুষ আর মেশিন আলাদা করে](images/amd.svg)

## 23.1 AMD কী

**AMD (Answering Machine Detection)** call ধরার পর প্রথম কয়েক সেকেন্ড শোনে:

- মানুষ বলে "Hello?" তারপর **চুপ**। ছোট কথা, তারপর নীরবতা।
- মেশিন বলে "Hi, you have reached the Smith family, please leave..."। **একটানা লম্বা কথা**।

AMD শুধু এই সময়গুলো মাপে, কথা বোঝে না।

⚠️ **দাম আছে।** শুনতে ১ থেকে ৩ সেকেন্ড লাগে, সেই সময় গ্রাহক নীরবতা শোনেন, অনেকে কেটে দেন। আর ভুল হয়: মানুষকে মেশিন ভেবে কেটে দিলে সেটাও আইনে drop ধরা হতে পারে ([Module 22](22-dnc-law-drop-rate.md))।

| AMD দিন | AMD দেবেন না |
|---|---|
| ৪০%+ call voicemail-এ যায় আর agent-রা তাতেই ব্যস্ত | Voicemail কম |
| বাড়ির বা mobile নম্বর | Business (receptionist লম্বা নাম বলেন, AMD তাঁকে মেশিন ভাবে) |
| | দামি লিড, যেখানে একজন হারানোও ক্ষতি |

## 23.2 চালু করা

Campaign → **Routing Extension** `8368` থেকে `8369`। এটুকুই।

পেছনের dialplan (lab থেকে):

```
exten => 8369,1,AGI(agi://127.0.0.1:4577/call_log)
exten => 8369,n,Playback(sip-silence)
exten => 8369,n,AMD(2000,2000,1000,5000,120,50,4,256)
exten => 8369,n,AGI(VD_amd.agi,${EXTEN})
exten => 8369,n,AGI(agi-VDAD_ALL_outbound.agi,NORMAL-----LB-----${CONNECTEDLINE(name)})
```

| ঘর | মান | সোজা মানে |
|---|---|---|
| initialSilence | 2000 ms | ধরে এতক্ষণ চুপ থাকলে মেশিন |
| greeting | 2000 ms | একটানা এতক্ষণ কথা মানে মেশিন ⭐ |
| afterGreetingSilence | 1000 ms | কথার পর এতক্ষণ চুপ মানে **মানুষ** ⭐ |
| totalAnalysisTime | 5000 ms | এর মধ্যে না বুঝলে NOTSURE |
| miniWordLength | 120 ms | এর ছোট শব্দ কথা নয় |
| betweenWordsSilence | 50 ms | দুই শব্দের মাঝের ফাঁক |
| maximumNumberOfWords | 4 | এর বেশি শব্দ মানে মেশিন |
| silenceThreshold | 256 | কত আস্তে হলে "চুপ" |

`HUMAN` আর `NOTSURE` agent-এর কাছে যায়। `MACHINE` হলে status `AA`।

## 23.3 Lab-এর আসল ফল

আটটা call, চারজন মানুষ (শেষ অঙ্ক 1), চারটা মেশিন (শেষ অঙ্ক 8):

```
+-----------+------------------------+----------+
| AMDSTATUS | AMDCAUSE               | count(*) |
+-----------+------------------------+----------+
| HUMAN     | HUMAN-1001-1000        |        4 |
| MACHINE   | LONGGREETING-2000-2000 |        4 |
+-----------+------------------------+----------+
```

পড়ুন: `HUMAN-1001-1000` = কথার পর ১০০১ ms চুপ, সীমা ছিল ১০০০, তাই মানুষ। `LONGGREETING-2000-2000` = ২ সেকেন্ড একটানা কথা, তাই মেশিন।

৮-এ ৮ ঠিক, কারণ আমাদের নকল গ্রাহকরা পরিষ্কার। **আসল জীবনে এমন হবে না**, পেছনে TV চলে, কেউ লম্বা নাম বলেন।

নিজে মাপুন:

```sql
SELECT AMDSTATUS, AMDCAUSE, COUNT(*) FROM vicidial_amd_log
WHERE call_date >= CURDATE() GROUP BY 1,2 ORDER BY 3 DESC;
```

বা Reports → **AMD Log Report**। `AA` হওয়া ৫০টা call-এর recording শুনে গুনুন কতজন আসলে মানুষ। ৫%-এর বেশি হলে `greeting` 2000 থেকে 2500 করুন।

**AMD Agent Route Options** দিয়ে কোন ফল agent পাবে সেটাও ঠিক করা যায়, code না ছুঁয়ে।

## 23.4 মেশিনে বার্তা রেখে আসা

Campaign → **AMD send to Action** = `Y`, আর **Answering Machine Message** = আওয়াজের নাম (Audio Store থেকে)। **WaitForSilence Options** `2000,2` মানে ২ সেকেন্ডের নীরবতা দুবার পেলে তবে বলা শুরু, যাতে beep-এর আগে কথা না কাটে।

Agent-ও হাতে পারেন: TRANSFER - CONF → **ANSWERING MACHINE MESSAGE**। Agent পরের call-এ চলে যান, বার্তা নিজে বাজে।

⚠️ আমেরিকায় voicemail-এ রাখা রেকর্ড করা marketing বার্তাও অনুমতির নিয়মে পড়ে।

## 23.5 Survey: চাপ দিয়ে উত্তর

Routing Extension `8366`, তারপর campaign-এর **Survey** tab:

| ঘর | উদাহরণ | কী |
|---|---|---|
| Survey First Audio File | `my-offer` | ধরলেই বাজে |
| Survey DTMF Digits | `1238` | যেগুলো মানবে |
| Survey Not Interested Digit | `8` | "আর call দেবেন না" |
| Survey Not Interested Status | `DNC` | নিজে DNC-তে যায় ⭐ |
| Survey Wait Seconds | `10` | |
| Survey Method | `AGENT_XFER`, `CALLMENU`, `EXTENSION`, `VOICEMAIL`, `HANGUP`... | ১ চাপলে কোথায় |
| Survey No-Response Action | `OPTIN` | ⚠️ নিচে দেখুন |

⚠️ নামগুলো উল্টো মনে হয়: `OPTIN` মানে **চাপলে তবেই** এগোবে। `OPTOUT` মানে কিছু না চাপলেও agent-এর কাছে পাঠাবে। প্রায় সব সময় `OPTIN` চাই।

⚠️ রেকর্ড করা কথা দিয়ে marketing call আমেরিকা আর অনেক দেশে **আগে থেকে লিখিত অনুমতি** ছাড়া নিষেধ। ভালো ব্যবহার: নিজের গ্রাহককে appointment মনে করানো, স্কুলের নোটিশ, সেবার পর মতামত। (Survey আমরা lab-এ চালাইনি।)

## 23.6 Remote Agent

Login ছাড়া agent: call সোজা কারও mobile-এ বা অন্য PBX বা AI-তে যায় ([Module 33](33-ai-with-vicidial.md))।

Admin → **Remote Agents** → Add:

| ঘর | মান |
|---|---|
| User ID Start | `7001` (আগে এই user বানাতে হবে) |
| Number of Lines | `3` → 7001, 7002, 7003 তিন user-ই লাগবে |
| Server IP | কোন dialer |
| External Extension | পুরো dial নম্বর, prefix সহ: `912025550177` |
| Status | `ACTIVE` |
| Campaign | একটা `CLOSER` বা inbound-চালু campaign |
| On-Hook Agent | `Y` দিলে মানুষ ধরার পর তবে গ্রাহককে পাঠায় ⭐ |

⚠️ Mobile-এ দিলে মালিকের **voicemail** call ধরে নেবে, গ্রাহক সেখানে কথা বলবেন। হয় On-Hook, নয় voicemail বন্ধ।

বন্ধ করলে সাথে সাথে থামে না, ৩০ সেকেন্ড পর্যন্ত লাগে।

## ✅ Checkpoint

- [ ] মানুষ আর মেশিনের তফাত AMD কী দিয়ে বোঝে জানি
- [ ] `8368` আর `8369` জানি
- [ ] `HUMAN-1001-1000` পড়তে পারি
- [ ] `OPTIN` আর `OPTOUT` গুলাই না
- [ ] Remote agent কখন লাগে জানি

## 🧪 Practice

Lab-এ `LABOUT`-এর Routing Extension `8369` করে দুজন agent চালান। শেষ অঙ্ক 8-এর নম্বর agent পেলেন? `vicidial_log`-এ status কী? তারপর `8368`-এ ফিরে তুলনা করুন: agent-এর কত সময় বাঁচল?

---

[⬅ পূর্ববর্তী: DNC](22-dnc-law-drop-rate.md) | [Course home](README.md) | [পরবর্তী: ভেতরের যন্ত্রপাতি ➡](24-processes-cron-logs.md)
