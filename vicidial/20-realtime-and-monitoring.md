# Module 20: Real-time, listen, barge ও whisper

[⬅ পূর্ববর্তী: Recording](19-recording.md) | [Course home](README.md) | [পরবর্তী: Report ➡](21-reports.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Real-time পাতা পড়া](images/realtime.svg)

## 20.1 Manager-এর জানালা

**Reports → Real-Time Main Report**। কোন campaign, কোন দল, কত সেকেন্ডে refresh: উপরের **Choose Report Display Options**।

![Lab-এর আসল Real-Time Main Report](images/shot-realtime.png)

## 20.2 উপরের সংখ্যাগুলো কীভাবে পড়বেন

| লেখা | মানে | কখন চিন্তা |
|---|---|---|
| **DIAL LEVEL** | এখন প্রতি agent-এ কত line | হঠাৎ লাফ |
| **DIALABLE LEADS** | কত lead এখনো dial করা যায় | আজকের জন্য কম পড়লে |
| **LEADS IN HOPPER** | সামনের তাকে কত | ⚠️ ০ হলে floor বসে যাবে |
| **DROPPED PERCENT** | আজকের drop | ৩-এর কাছে |
| **AGENT AVG WAIT** | দুই call-এর মাঝে অপেক্ষা | ৩০ সেকেন্ডের বেশি |
| **AVG CUSTTIME** | গড় কথা | হঠাৎ কমলে শব্দের সমস্যা |
| **AVG ACW** | ফল লেখার সময় | ২০ সেকেন্ডের বেশি |
| **AVG PAUSE** | গড় বিরতি | |
| **DIAL TIMEOUT**, **DL DIFF** | কত সেকেন্ড বাজে, agent-call পার্থক্য | |

## 20.3 Agent-এর সারি আর রং

| দেখলেন | মানে | কী করবেন |
|---|---|---|
| READY, অনেকক্ষণ | Call আসছে না | Hopper, level |
| INCALL, ৫ মিনিট+ | লম্বা কথা | ভালো না খারাপ? শুনুন |
| PAUSED, ১০ মিনিট+ | | Pause code দেখুন |
| DEAD | গ্রাহক চলে গেছেন | Agent-কে মনে করান |
| DISPO, ১ মিনিট+ | ফল লিখছেন | Wrap up সীমা |

Color-এর মানে পাতার নিচেই লেখা থাকে, version ভেদে একটু বদলায়।

## 20.4 তিন ভাবে কান পাতা

| | আপনি শোনেন | Agent আপনাকে শোনেন | গ্রাহক আপনাকে শোনেন |
|---|---|---|---|
| **LISTEN** | ✅ | ❌ | ❌ |
| **WHISPER** | ✅ | ✅ | ❌ |
| **BARGE** | ✅ | ✅ | ✅ |

কীভাবে:

1. Report-এর options-এ **MONITOR** = LISTEN (বা BARGE, WHISPER), আর **PHONE** ঘরে আপনার নিজের phone login (`cc199`)।
2. Agent-এর সারির পাশে **LISTEN** link।
3. আপনার ফোন বাজবে, ধরুন।

⚠️ WHISPER দেখতে না পেলে **System Settings → Enable Agent Whisper Monitoring**। User Group-এ Real-Time monitoring-এর অনুমতিও লাগে।

## 20.5 ভেতরে কী হয়

ConfBridge-এ একই ঘরে আলাদা prefix দিয়ে ঢোকা:

| Extension | কে | ক্ষমতা |
|---|---|---|
| `9600051` | গ্রাহক | কথা + শোনা |
| `29600051` | Agent | কথা + শোনা |
| `39600051` | Admin | |
| `49600051` | Monitor | শুধু শোনা |
| `59600051` | Recording | শুধু শোনা |
| `69600051` | Barge | কথা + শোনা |

ঘরে কে কে আছে:

```bash
asterisk -rx 'confbridge list'
asterisk -rx 'confbridge list 9600051'
```

⭐ তাই LISTEN-এ ফোন বাজলেও শব্দ না এলে আগে দেখুন ঘরটায় আপনার channel ঢুকেছে কিনা।

## 20.6 Coaching: শোনা মানে ধরা নয়

| করুন | করবেন না |
|---|---|
| প্রতি agent-এর সপ্তাহে ৩টা call শুনে নম্বর দিন | শুধু রাগ হলে শোনা |
| একবারে একটা জিনিস শেখান | ১০টা ভুল একসাথে |
| নতুনদের পাশে WHISPER | অভিজ্ঞের কানে কানে কথা |
| আগে ভালোটা বলুন | গ্রাহকের সামনে BARGE করে বকা |

Agent-দের প্রথম দিনই জানান যে call শোনা হতে পারে। এটা ভদ্রতা, অনেক জায়গায় আইনও।

## 20.7 দেয়ালের বড় পর্দা

`Real-Time Whiteboard Report` দলের বিক্রি বা call-এর প্রতিযোগিতা দেখায়। Agent-এর নাম লুকাতে চাইলে শুধু দলের যোগফল দিন, মানুষ লজ্জা পেয়ে নয়, উৎসাহে কাজ করুক।

## ✅ Checkpoint

- [ ] HOPPER, DROPPED PERCENT, AVG WAIT পড়তে পারি
- [ ] LISTEN, WHISPER, BARGE-এর তফাত জানি
- [ ] `confbridge list` দিয়ে ঘরের ভেতর দেখতে পারি

## 🧪 Practice

একটা call চলার সময় তিনভাবেই ঢুকে দেখুন, আর প্রতিবার `confbridge list`-এর output রাখুন। তারপর ৫টা প্রশ্নের একটা scorecard বানান (শুভেচ্ছা, প্রয়োজন বোঝা, উত্তর, disposition, শেষ কথা)।

---

[⬅ পূর্ববর্তী: Recording](19-recording.md) | [Course home](README.md) | [পরবর্তী: Report ➡](21-reports.md)
