# Module 01: VICIdial কী, আর call center কীভাবে চলে

[Course home](README.md) | [পরবর্তী: ভেতরের ছবি ➡](02-life-of-a-call.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Call center-এ VICIdial-এর জায়গা](images/what-is.svg)

## 1.1 একটা গল্প দিয়ে শুরু

ধরুন রহিম একটা কোচিং center-এর হয়ে ৫,০০০ জন পুরনো ছাত্রকে ফোন করবেন। হাতে করলে কী হয়?

- একটা নম্বর টেপা: ১০ সেকেন্ড।
- Ring হওয়া: ২০ সেকেন্ড।
- ১০ জনের মধ্যে ৭ জনই ধরে না।
- খাতায় লেখা: ২০ সেকেন্ড।

মানে এক ঘণ্টায় আসল কথা হয় ১০ থেকে ১৫ মিনিট। বাকি সময় শুধু অপেক্ষা।

**VICIdial এই অপেক্ষাটা কেটে দেয়।** Computer নিজে নম্বর টেপে, যারা ধরেনি তাদের বাদ দেয়, আর কেউ "হ্যালো" বললে তাকে রহিমের কানে দেয়। সাথে পর্দায় দেখায় মানুষটা কে।

> এক কথায়: VICIdial হলো বিনা মূল্যের, open source **call center software**। এটা ফোন করে, ফোন ধরে, লাইনে দাঁড় করায়, record করে, আর হিসাব রাখে।

## 1.2 দরকারি শব্দগুলো

| শব্দ | সহজ মানে | উদাহরণ |
|---|---|---|
| **Agent** | যিনি ফোনে কথা বলেন | রহিম, করিমা |
| **Outbound** | আমরা ফোন করি | বিক্রি, মনে করানো, জরিপ |
| **Inbound** | গ্রাহক ফোন করে | Support, অভিযোগ |
| **Blended** | একই agent দুটোই করে | Inbound ফাঁকা থাকলে outbound |
| **Lead** | একজন মানুষের নম্বর ও তথ্য | নাম, ফোন, শহর |
| **List** | অনেক lead-এর তালিকা | "জানুয়ারির ছাত্র" |
| **Campaign** | একটা অভিযানের সব নিয়ম | কোন list, কত দ্রুত, কোন সময়ে |
| **Disposition** | কথা শেষে ফল লেখা | SALE, NI (আগ্রহ নেই), CALLBK |
| **Dialer** | যে program নম্বর টেপে | VICIdial-এর ভেতরের অংশ |
| **Drop** | গ্রাহক ধরল, কিন্তু কোনো agent খালি নেই | গ্রাহক চুপ শুনে রেগে যায় |

⭐ **Drop** শব্দটা মনে রাখুন। দ্রুত dial করলে agent কম বসে থাকে, কিন্তু drop বাড়ে। পুরো dialer-এর বুদ্ধি এই দুটোর ভারসাম্যে ([Module 13](13-dial-methods-predictive.md))।

## 1.3 Dialer চার রকম

| ধরন | কীভাবে | কার জন্য |
|---|---|---|
| **Manual / Preview** | Agent আগে lead দেখেন, তারপর বোতাম চাপেন | দামি গ্রাহক, জটিল কথা |
| **Progressive (RATIO 1)** | Agent খালি হলেই একটা call | ছোট দল |
| **Ratio** | প্রতি agent-এ ২টা বা ৩টা line | মাঝারি দল |
| **Predictive (ADAPT)** | Computer নিজে হিসাব করে কতটা line | ১৫+ agent |

## 1.4 VICIdial-এর ভেতরে কী কী আছে

VICIdial একা কোনো একটা program নয়। কয়েকটা পরিচিত জিনিস মিলে:

| অংশ | কাজ | তুলনা |
|---|---|---|
| **Asterisk** | আসল ফোন call | টেলিফোন exchange |
| **MariaDB** | সব তথ্য | হিসাবের খাতা |
| **Apache + PHP** | Agent আর admin-এর পর্দা | দোকানের কাউন্টার |
| **Perl script** | নম্বর টানা, dial করা, হিসাব | পেছনের কর্মচারী |

Asterisk একদম না জানলেও শুরু করা যাবে। তবে [Module 08](08-carrier-and-dialplan.md)-এর আগে [Asterisk course](../asterisk/README.md)-এর প্রথম কয়েকটা module পড়লে অনেক সহজ লাগবে।

## 1.5 VICIdial আর ViciBox: গুলিয়ে ফেলবেন না

| | VICIdial | ViciBox |
|---|---|---|
| কী | Call center software | পুরো একটা operating system-এর ISO, যাতে VICIdial আগে থেকে সাজানো |
| তুলনা | গাড়ির engine | চাবি দিলেই চলে এমন গাড়ি |
| কে বানায় | The Vicidial Group | একই দলের লোক |
| কবে লাগে | সবসময় | নতুন server বসানোর সবচেয়ে সহজ পথ |

ডিসেম্বর ২০২৬-এর অবস্থা:

- VICIdial: version 2.14, নতুন code SVN `trunk`-এ নিয়মিত আসে (এই course লেখার সময় revision 4080)।
- ViciBox: **13.1.0** (২৩ নভেম্বর ২০২৬), ভেতরে openSUSE Leap 16.1, Asterisk 18, MariaDB 12.3, PHP 8.4।

## 1.6 VICIdial কি আপনার জন্য?

| আপনার দরকার | VICIdial? | বিকল্প |
|---|---|---|
| ৫ থেকে ৫০০ agent, অনেক call | ✅ একদম | |
| শুধু অফিসের ২০টা desk phone | ❌ বেশি ভারী | FreePBX, Asterisk |
| ২ জন মানুষ, দিনে ৩০ call | ❌ | Softphone + CRM |
| Server চালানোর কেউ নেই | ⚠️ | Hosted VICIdial বা cloud call center |
| পুরো খরচ কমানো, code নিজের হাতে | ✅ | |

**খরচ কোথায় হয়?** Software বিনা মূল্যে। খরচ হয় server, call-এর মিনিট, নম্বর আর যে লোক চালাবে তার পেছনে।

## 1.7 আইন আর ভদ্রতা, প্রথম দিন থেকেই

Dialer একটা শক্তিশালী যন্ত্র। ভুলভাবে চালালে হাজার মানুষকে বিরক্ত করে, আর বড় জরিমানা হয়।

1. যাদের অনুমতি বা বৈধ কারণ আছে, শুধু তাদের call।
2. কেউ "আর ফোন করবেন না" বললে সাথে সাথে **DNC** (Do Not Call)।
3. মানুষের স্থানীয় সময় অনুযায়ী, রাতে নয়।
4. নিজের আসল নম্বর দেখানো।

বিস্তারিত [Module 22](22-dnc-law-drop-rate.md)-এ।

## 1.8 এই course কীভাবে পড়বেন

| ধাপ | Module | শেষে কী পারবেন |
|---|---|---|
| Beginner | 01 থেকে 11 | Server বসানো, প্রথম campaign, agent-এর পুরো দিন |
| Intermediate | 12 থেকে 23 | Predictive, inbound, IVR, recording, report |
| Advanced | 24 থেকে 32 | Database, API, security, backup, cluster |
| Expert | 33 থেকে 36 | AI, মেরামত, শূন্য থেকে install, capstone |

## ✅ Checkpoint

- [ ] Outbound, inbound, blended: এক লাইনে বলতে পারি
- [ ] Lead, list, campaign-এর পার্থক্য জানি
- [ ] Drop কী, কেন খারাপ, জানি
- [ ] VICIdial আর ViciBox-এর পার্থক্য জানি

## 🧪 Practice

1. কাগজে লিখুন: আপনার এলাকার কোন তিনটা ব্যবসার VICIdial লাগতে পারে? প্রতিটার পাশে inbound, outbound না blended লিখুন।
2. একটা ব্যবসার জন্য ৬টা disposition ঠিক করুন (যেমন: SALE, আগ্রহ নেই, পরে ফোন, ভুল নম্বর...)। [Module 12](12-statuses-and-callbacks.md)-এ এগুলো সত্যি বসাবেন।

---

[Course home](README.md) | [পরবর্তী: ভেতরের ছবি ➡](02-life-of-a-call.md)
