# Module 17: Transfer, 3-way ও park

[⬅ পূর্ববর্তী: Call Menu](16-call-menu-ivr.md) | [Course home](README.md) | [পরবর্তী: Script ➡](18-scripts-forms-fields.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Transfer-এর চার রাস্তা](images/transfer.svg)

## 17.1 কোন পরিস্থিতিতে কোনটা

| ধরন | গ্রাহক কী টের পান | কখন |
|---|---|---|
| **Blind transfer** | হঠাৎ অন্য কেউ | ভুল বিভাগে এসেছেন |
| **Consultative (warm)** | Agent আগে পরিচয় করিয়ে দেন | ⭐ বিক্রি, জটিল সমস্যা |
| **3-way** | তিনজন একসাথে | দোভাষী, supervisor |
| **Local closer** | অন্য দলের লাইনে | Fronter → Closer |

**Fronter / Closer** মানে কী? Fronter ঠান্ডা call করে আগ্রহ জাগান, closer বিক্রি শেষ করেন। Call center-এ এই ভাগ খুব সাধারণ।

## 17.2 আগে setup

| কোথায় | ঘর |
|---|---|
| Campaign | Allow Closers = Y |
| Campaign | Allowed Transfer Groups: `CLOSERS` টিক |
| Campaign | Default Transfer Group: `CLOSERS` |
| Campaign → Presets | ঘন ঘন লাগা নম্বর (Supervisor, ব্যাংক) |
| User | Vicidial Transfers = 1 |
| Inbound | `CLOSERS` in-group |
| Closer-এর user | Level ২-এর বেশি, in-group `CLOSERS` টিক |

## 17.3 TRANSFER - CONF চাপলে যা যা আসে

| বোতাম | কাজ |
|---|---|
| **LOCAL CLOSER** | বাছা in-group-এ পাঠাও, আমি বের |
| **BLIND TRANSFER** | "Number to call"-এ লেখা নম্বরে পাঠাও, আমি বের |
| **DIAL WITH CUSTOMER** | গ্রাহক শুনতে থাকবেন, তৃতীয়জনকে call |
| **PARK CUSTOMER DIAL** | গ্রাহককে music-এ রেখে তৃতীয়জনকে call |
| **LEAVE 3-WAY CALL** | আমি বের, বাকি দুজন কথা চালান |
| **HANGUP XFER LINE** | তৃতীয়জনকে কাটো |
| **HANGUP BOTH LINES** | সবাইকে কাটো |
| CONSULTATIVE (টিক) | Closer in-group-এ আগে নিজে কথা, পরে গ্রাহক |
| DIAL OVERRIDE (টিক) | Dial prefix ছাড়া হুবহু নম্বর |

## 17.4 Warm transfer, ধাপে ধাপে ⭐

1. গ্রাহককে বলুন: "আমার senior আপনাকে ভালো বলতে পারবেন, ৩০ সেকেন্ড।"
2. **TRANSFER - CONF** → নম্বর বা preset।
3. **PARK CUSTOMER DIAL**। গ্রাহক music শোনেন।
4. Senior-কে: "করিম সাহেব, HSC ব্যাচ, দাম নিয়ে প্রশ্ন।"
5. **GRAB PARKED CALL**। এখন তিনজন।
6. পরিচয় করিয়ে **LEAVE 3-WAY CALL**।
7. নিজের disposition দিন: `XFER` বা নিজের `HOT`।

## 17.5 তৃতীয়জন কোন নম্বর দেখবে?

Campaign → **3-Way Call Outbound CallerID**:

| মান | দেখাবে |
|---|---|
| `CAMPAIGN` | কোম্পানির নম্বর ⭐ |
| `CUSTOMER` | গ্রাহকের নম্বর। Provider প্রায়ই আটকায়, আর অনেক জায়গায় বেআইনি |
| `AGENT_PHONE` | Agent-এর ফোনের caller ID |

## 17.6 Park

**PARK CALL**: গ্রাহক music শোনেন, agent খোঁজ নেন। **GRAB PARKED CALL** দিয়ে ফেরত। ৬০ সেকেন্ডের বেশি রাখবেন না, প্রতি ৪০ সেকেন্ডে "আছি" বলুন। Reports → **Agent Parked Call Report**-এ দেখা যায় কে কতক্ষণ রাখেন।

## 17.7 খরচের কথা

বাইরের নম্বরে 3-way বা blind transfer মানে **দুটো line একসাথে** চলছে: গ্রাহকের, আর তৃতীয়জনের। LEAVE 3-WAY-র পরেও দুটোর বিলই চলে, যতক্ষণ তাঁরা কথা বলেন। Channel হিসাবের সময় এটা ধরুন।

## 17.8 সমস্যা

| লক্ষণ | কারণ |
|---|---|
| তালিকায় in-group নেই | Allowed Transfer Groups-এ টিক নেই |
| Dial হয় না | User-এ transfer বন্ধ, অথবা নম্বরে prefix/country code ভুল |
| Log-এ `No such extension` | Campaign → **3-Way Call Dial Prefix** ফাঁকা, বা DIAL OVERRIDE-এ টিক, তাই prefix ছাড়া dial হয়েছে (lab-এ আমাদের হয়েছিল) |
| LEAVE 3-WAY-তে গ্রাহক কেটে যান | তৃতীয়জন আসলে ধরেননি |
| Closer গ্রাহকের তথ্য পান না | BLIND TRANSFER দিয়ে পাঠিয়েছেন। তথ্যসহ পাঠাতে LOCAL CLOSER |

⭐ শেষ লাইনটা জরুরি: **LOCAL CLOSER** lead-সহ পাঠায়, তাই closer-এর পর্দায় নাম-ঠিকানা সব আসে। BLIND শুধু শব্দ পাঠায়।

## ✅ Checkpoint

- [ ] Blind, warm, 3-way, local closer কখন কোনটা জানি
- [ ] Warm transfer-এর সাত ধাপ পারি
- [ ] 3-way-তে দুই line-এর খরচ বুঝি

## 🧪 Practice

তিনজন মিলে: একজন গ্রাহক, একজন fronter, একজন closer। একই গল্প তিন ভাবে করুন: BLIND, LOCAL CLOSER, আর PARK CUSTOMER DIAL দিয়ে warm। গ্রাহককে জিজ্ঞেস করুন কোনটা ভালো লেগেছে।

---

[⬅ পূর্ববর্তী: Call Menu](16-call-menu-ivr.md) | [Course home](README.md) | [পরবর্তী: Script ➡](18-scripts-forms-fields.md)
