# Module 01: FreeSWITCH কী, আর কেন শিখবেন

[Course home](README.md) | [পরবর্তী: Lab তৈরি ও Install ➡](02-lab-and-install.md)

**Level:** Beginner · **সময়:** ৪৫ মিনিট · **Hands-on:** না

---

![FreeSWITCH-এর ভেতরটা](images/architecture.svg)

## 1.1 একদম সহজ করে

আগে অফিসে ফোনের জন্য দেয়ালে একটা বড় বাক্স থাকত, নাম **PBX**। কে কাকে call করবে, কোন call কোথায় যাবে, সেই বাক্স ঠিক করত।

**FreeSWITCH** হলো সেই বাক্স, কিন্তু software। একটা সাধারণ Linux server-এ বসে, বিনা মূল্যে, আর একসাথে হাজার call সামলাতে পারে।

ভাবুন একটা বড় **ডাকঘর**:

| ডাকঘর | FreeSWITCH |
|---|---|
| দরজা, যেখানে চিঠি আসে | **Sofia profile** (SIP দরজা) |
| ঠিকানার খাতা | **Directory** (কে কে আছে, password কী) |
| বাছাইয়ের নিয়ম: "এই এলাকা হলে ওই থলে" | **Dialplan** |
| বাছাইয়ের কর্মী | **Application** (`answer`, `playback`, `bridge`) |
| অন্য শহরের ডাকঘর | **Gateway** (SIP provider) |
| ফোনে ম্যানেজারকে নির্দেশ | **Event Socket** (Python, Node দিয়ে চালানো) |

## 1.2 এটা দিয়ে কী কী হয়

- অফিসের ফোন: extension, IVR ("Sales-এর জন্য ১ চাপুন"), voicemail, recording
- Call center: queue, agent, dialer
- বড় meeting: এক room-এ অনেক মানুষ, video সহ
- Browser phone: ওয়েবসাইট থেকেই call (WebRTC)
- AI phone agent: call-এর কণ্ঠ AI-কে দেওয়া
- Carrier: দুই network-এর মাঝে call চালাচালি, SBC

BigBlueButton-এর কথা বলার অংশ, FusionPBX, আর অনেক বড় voice platform-এর ভেতরে FreeSWITCH আছে।

## 1.3 একটা call-এর জীবন

![একটা call-এর পথ](images/call-life.svg)

1. ফোন বলে: "আমি 1001, আমি 1002-কে চাই" (SIP `INVITE`)
2. Sofia দরজা জিজ্ঞেস করে: "তোমার password?" Directory দিয়ে মেলায়
3. Dialplan খোঁজে: "1002-এর জন্য কী নিয়ম?"
4. নিয়ম বলে: `bridge user/1002`
5. 1002-এর ফোন বাজে, ধরলে দুই দিকের কণ্ঠ (RTP) জোড়া লাগে
6. রাখলে হিসাব লেখা হয় (**CDR**)

⭐ **Leg** শব্দটা এখনই শিখুন। যে call করল তার অংশ **A-leg**, যাকে করা হলো তার অংশ **B-leg**। FreeSWITCH মাঝে বসে দুটোকে আলাদা রাখে, একে বলে **B2BUA**। Log পড়তে, bug খুঁজতে সবসময় এই দুটো লাগবে।

## 1.4 FreeSWITCH না Asterisk?

| | Asterisk | FreeSWITCH |
|---|---|---|
| Config | নিজস্ব `.conf` | **XML** |
| Dialplan | ধাপ গুনে গুনে (priority) | শর্ত মিললে কাজের তালিকা, **regex** দিয়ে |
| বাইরে থেকে চালানো | AMI, AGI, ARI | **Event Socket** একটাই, সব পারে |
| বড় conference | আছে | ⭐ খুব শক্তিশালী, video সহ |
| Web panel | FreePBX | FusionPBX |
| শেখার জিনিস | অনেক, সব জায়গায় | কম, তাই এই course |
| অফিসের PBX | সহজ | একটু বেশি পরিশ্রম |
| অনেক কোম্পানি এক server-এ | কঠিন | ⭐ Domain দিয়ে সহজ |

একটা ভালো, অন্যটা খারাপ, এমন নয়। ছোট অফিসে Asterisk দ্রুত হয়। অনেক কোম্পানি, বড় conference, বা program দিয়ে call চালাতে FreeSWITCH আরাম। Voice engineer-রা দুটোই জানেন। Asterisk জানা থাকলে [Module 32](32-cheatsheet.md)-এ পাশাপাশি তালিকা আছে।

## 1.5 Version: কোনটা চালাবেন

⭐ ডিসেম্বর ২০২৬-এ সর্বশেষ **1.11.5**। এই course সেটাতেই বানানো ও পরীক্ষিত।

🔴 **1.11.2 বা তার আগের version internet-এ চালাবেন না।** ২০২৬-এ একটা মারাত্মক গর্ত ধরা পড়ে (CVE-2026-116779): শুধু **একটা SIP message** পাঠিয়ে বাইরের লোক server-এ command চালাতে পারত, আর সত্যিই আক্রমণ হয়েছে। 1.11.3 থেকে ওই পথ নিজে থেকেই বন্ধ। বিস্তারিত ও বাকি সুরক্ষা: [Module 24](24-security.md)।

| 1.11-এ যা বদলেছে | আপনার জন্য মানে |
|---|---|
| Debian 13 যোগ, Debian 11 বাদ (1.11.3) | নতুন server-এ Debian 13 বা 12 |
| Regex engine PCRE2 | পুরনো জটিল regex একবার পরীক্ষা করুন |
| প্রায় ৩০টা পুরনো module বাদ (`mod_python`, `mod_rayo`, `mod_radius_cdr`...) | পুরনো tutorial-এ এগুলো দেখলে জানবেন আর নেই |
| `reloadcert` command (1.11.1) | Certificate বদলাতে restart লাগে না |

## 1.6 শব্দের তালিকা

| শব্দ | মানে |
|---|---|
| **SIP** | Call শুরু ও শেষ করার ভাষা |
| **RTP** | কণ্ঠ বহন করে, আলাদা port-এ |
| **Extension** | ভেতরের ছোট নম্বর, যেমন 1001 |
| **DID** | বাইরের আসল নম্বর, যেমন 09610000001 |
| **Trunk / Gateway** | Provider-এর সাথে সংযোগ |
| **Codec** | কণ্ঠ ছোট করার পদ্ধতি (PCMU, OPUS) |
| **DTMF** | ফোনের বোতাম চাপা |
| **Context** | Dialplan-এর আলাদা ঘর: ভেতরের লোকের `default`, বাইরের `public` |
| **UUID** | প্রতিটা call leg-এর নিজের নম্বর, যেমন `a33f482c-01c4-...` |

## Practice

1. নিজের ভাষায় লিখুন: dialplan আর directory-র তফাত কী?
2. আপনার অফিসে call এলে কী কী হয়, কাগজে আঁকুন। [Module 10](10-ivr.md)-এ এটাই বানাবেন।

**Checkpoint:** A-leg আর B-leg কী, আর call-এর কণ্ঠ কোন protocol-এ যায়, না দেখে বলতে পারলে এগোন।

---

[Course home](README.md) | [পরবর্তী: Lab তৈরি ও Install ➡](02-lab-and-install.md)
