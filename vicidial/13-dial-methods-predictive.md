# Module 13: Dial method ও predictive-এর অংক

[⬅ পূর্ববর্তী: Status](12-statuses-and-callbacks.md) | [Course home](README.md) | [পরবর্তী: List-এর কৌশল ➡](14-list-strategy.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Busy আর drop-এর দাঁড়িপাল্লা](images/predictive-balance.svg)

## 13.1 সমস্যাটা কী

১০০ জনকে call করলে হয়তো ২৫ জন ধরে। একবারে একটা line dial করলে agent-এর বেশিরভাগ সময় ring শুনে কাটে। একসাথে ৪টা line dial করলে গড়ে একজন ধরবেন, agent ব্যস্ত থাকবেন। কিন্তু কপাল খারাপ হলে দুজন একসাথে ধরবেন, একজন **drop**।

Predictive dialer-এর পুরো কাজ: এই ঝুঁকিটা মেপে মেপে নেওয়া।

## 13.2 সবগুলো Dial Method

| Method | কীভাবে | কখন |
|---|---|---|
| `MANUAL` | Agent বোতাম চাপেন | Preview, দামি lead |
| `INBOUND_MAN` | Inbound নিজে আসে, outbound হাতে | Support দল |
| `RATIO` | প্রতি agent-এ সবসময় ধরা সংখ্যার line | ছোট বা মাঝারি দল |
| `ADAPT_HARD_LIMIT` | Predictive। Drop সীমা ছাড়ালেই level নামায় | ⭐ কড়া আইন |
| `ADAPT_AVERAGE` | Predictive। গড়ে সীমার কাছে রাখে, একটু ঢিলে | সাধারণ |
| `ADAPT_TAPERED` | দিনের শুরুতে সাহসী, শেষে কড়া | লম্বা shift |
| `SHARED_...` | এক agent কয়েক campaign-এর call পান | অনেক ছোট campaign |

## 13.3 একটা সংখ্যার হিসাব: কত line?

```
নতুন call = (গোনা হবে এমন agent × dial level) − এখন চলা call
```

কোন agent গোনা হবে, সেটা **Available Only Tally** ঠিক করে:

| Available Only Tally | ১০ agent, ৪ জন READY, level ২ | ফল |
|---|---|---|
| `N` | ১০ × ২ = ২০ line, চলমান ৬টা কথা বাদ | ১৪টা নতুন, আগ্রাসী |
| `Y` | ৪ × ২ = ৮ line | ৮টা নতুন, শান্ত |

⭐ নতুন campaign-এ `Y` দিয়ে শুরু করুন।

## 13.4 নিজের চোখে দেখুন: simulator

`vicidial/labs/tools/predictive_sim.py` একটা ছোট খেলনা model। কোনো আসল call যায় না, কোনো install লাগে না:

```bash
python3 predictive_sim.py --agents 20 --answer 0.25 --talk 120
```

আমার চালানো ফল:

```
20 agent, answer 25%, গড় কথা 120s, 4 ঘণ্টা

Method        শেষ level  কথায় ব্যস্ত  Drop     কথা হলো
RATIO 1             1          55%      0.0%     1245
RATIO 2             2          69%      0.1%     1652
RATIO 3             3          77%      1.0%     1800
RATIO 4             4          81%      3.2%     1968
ADAPT (3%)        1.1          71%      1.8%     1712
```

এবার একই জিনিস **৫ জন** agent-এ:

```
RATIO 2             2          67%      4.2%      428
RATIO 3             3          76%      9.8%      498
RATIO 4             4          79%     15.9%      560
```

⭐ এই দুটো টেবিলেই predictive-এর সবচেয়ে বড় শিক্ষা: **ছোট দলে একই level-এ drop অনেক গুণ বেশি**। ২০ জনের মধ্যে কেউ না কেউ খালি হয়, ৫ জনে হয় না। তাই ১৫ জনের কমে predictive নয়, RATIO ১ থেকে ১.৫।

`python3 predictive_sim.py --help` দিয়ে নিজের দলের সংখ্যা বসান। মনে রাখবেন এটা শেখার model, VICIdial-এর হুবহু algorithm নয়।

## 13.5 VICIdial-এর predictive কী কী দেখে

`AST_VDadapt.pl` নামের একটা script সারাক্ষণ চলে (পুরো system-এ মাত্র একটা):

| কত পর পর | কী করে |
|---|---|
| প্রতি সেকেন্ডে | কতজন agent, কতজন অপেক্ষায়, কত call agent-এর অপেক্ষায় |
| প্রতি ১৫ সেকেন্ডে | নতুন dial level হিসাব, drop সীমা যাচাই, level বদল |
| প্রতি মিনিটে | Drop % : শেষ ১, ৫, ৩০, ৬০ মিনিট আর আজকের |

ADAPT-এ level কখনো ১.০-এর নিচে নামে না।

## 13.6 ADAPT-এর knob গুলো

| ঘর | শুরু | মানে |
|---|---|---|
| **Drop Percentage Limit** | 3 | এর উপরে গেলে ধীর হবে |
| **Maximum Adapt Dial Level** | 3.0 | এর উপরে কোনোদিন যাবে না |
| **Adapt Intensity Modifier** | 0 | বেশি (+) = সাহসী, কম (−) = ভীতু |
| **Dial Level Difference Target** | 0 | `-1` = সবসময় একজন agent খালি রাখো, `1` = একজন গ্রাহক অপেক্ষায় রাখো |
| **Latest Server Time** | 2100 | শুধু TAPERED: দিন শেষ কখন |
| **Drop Call Seconds** | 5 | এত সেকেন্ডে agent না পেলে drop |

⚠️ আমেরিকার telemarketing নিয়মে মাপটা ৩% (৩০ দিনের গড়, campaign ধরে), আর গ্রাহক কথা শেষ করার **২ সেকেন্ডের** মধ্যে agent বা বার্তা চাই। দেশভেদে আলাদা, তাই নিজের দেশের নিয়ম দেখুন ([Module 22](22-dnc-law-drop-rate.md))।

## 13.7 একটা নতুন campaign-এর প্রথম দিন

| সময় | Method | Level | দেখুন |
|---|---|---|---|
| প্রথম ৩০ মিনিট | RATIO | 1.0 | Carrier ঠিক? শব্দ ঠিক? |
| পরের ১ ঘণ্টা | RATIO | 1.5 | Answer rate কত? |
| পরের ১ ঘণ্টা | RATIO | 2.0 | Drop < ২%? Agent অপেক্ষা কত সেকেন্ড? |
| তারপর (১৫+ agent) | ADAPT_HARD_LIMIT | max 3.0 | Drop সীমার নিচে থাকে? |

একসাথে দুটো setting বদলাবেন না। না হলে জানবেনই না কোনটায় কাজ হলো।

## 13.8 Drop হঠাৎ বেড়ে গেলে

| কারণ | বোঝার উপায় |
|---|---|
| দুপুরে অর্ধেক agent বিরতিতে | Real-Time-এ PAUSED |
| নতুন list-এ answer rate হঠাৎ বেশি | List Statuses |
| Agent কম, level আগের মতো | Agent কমলে level-ও কমান |
| Database ধীর, তাই জোড়া লাগতে দেরি | [Module 31](31-performance.md) |
| AMD সময় নিচ্ছে | [Module 23](23-amd-survey-remote-agents.md) |

দ্রুত নিরাপদ পদক্ষেপ: **ADAPT OVERRIDE** টিক দিয়ে level `1.0`। তারপর কারণ খোঁজা।

## ✅ Checkpoint

- [ ] Available Only Tally Y আর N-এর পার্থক্য সংখ্যা দিয়ে বলতে পারি
- [ ] ছোট দলে predictive কেন খারাপ জানি
- [ ] HARD_LIMIT, AVERAGE, TAPERED-এর পার্থক্য জানি
- [ ] Drop বাড়লে প্রথমে কী করব জানি

## 🧪 Practice

Simulator-এ এই তিনটা প্রশ্নের উত্তর বের করুন: (১) ১০ agent, answer ৪০%: drop ৩%-এর নিচে রাখতে সর্বোচ্চ RATIO কত? (২) গড় কথা ৩০ সেকেন্ড আর ৩০০ সেকেন্ডে পার্থক্য কী? (৩) Dial Timeout ২৬ থেকে ১৫ করলে কী হয়, আর আসল জীবনে তার খারাপ দিক কী?

---

[⬅ পূর্ববর্তী: Status](12-statuses-and-callbacks.md) | [Course home](README.md) | [পরবর্তী: List-এর কৌশল ➡](14-list-strategy.md)
