# Module 01: বাজারের ছবি: ১০০টা আসল job কী বলে

[Course home](README.md) | [পরবর্তী: কাজ নেওয়ার আগে ➡](02-before-you-start.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![১০০ job কোন ধরনের](images/market.svg)

## 1.1 এই course কীভাবে তৈরি

২৮ ডিসেম্বর ২০২৬-এ Upwork, Freelancer, PeoplePerHour আর Guru-র Asterisk ও voice-এর job post পড়া হয়েছে। ১৫০টার বেশি থেকে একই কাজের repost আর অবৈধ বা সন্দেহজনক কাজ বাদ দিয়ে **১০০টা আসল কাজ** বাছা হয়েছে। প্রতিটার সমাধান এই course-এ ধাপে ধাপে আছে।

⚠️ **সত্যি কথাটা আগে:** এই ১০০টার বেশিরভাগই এখন আর খোলা নেই।

| চিহ্ন | মানে | কয়টা |
|---|---|---|
| 🟢 খোলা ছিল | ২৮ ডিসেম্বরের কাছাকাছি পাতায় "days left" দেখা গেছে | ২ |
| 🔵 তালিকায় ছিল | Upwork-এর তালিকায় দেখা গেছে। তালিকাটা কত নতুন তা পাতায় লেখা নেই, তাই এখনো খোলা কি না নিশ্চিত নই | ২১ |
| ⚪ শেষ | Job বন্ধ, কিন্তু একই কাজ বারবার আসে | ৭৭ |

**তাহলে শেষ হওয়া job শিখে লাভ কী?** কারণ একই কাজ ঘুরে ঘুরে আসে। যেমন "VICIdial + Dinstar gateway" কাজটা একটা তালিকাতেই ১৫ বারের বেশি পাওয়া গেছে। আজ শিখে রাখলে কাল নতুন post এলে আপনি তৈরি।

💡 সব job-এর তালিকা, মূল link সহ: **[১০০ job-এর তালিকা](jobs-100.md)**।

---

## 1.2 Client-রা আসলে কী চায়

| দল | Job | সহজ কথায় | Module |
|---|---|---|---|
| ভাঙা জিনিস ঠিক করা | 1-10, 49-57 | "কাল চলছিল, আজ চলে না" | 04, 10 |
| Trunk ও ফোন জোড়া | 11-18 | "আমার নম্বরটা এখানে চালাও" | 05 |
| PBX বানানো | 19-26 | "অফিসের ফোন system চাই" | 06 |
| IVR | 27-34 | "১ চাপলে এটা, ২ চাপলে ওটা" | 07 |
| Dialer ও VICIdial | 35-63 | "অনেক মানুষকে call করতে হবে" | 08-11 |
| GSM gateway | 64-66 | "SIM দিয়ে call" | 12 |
| নিজের software | 67-74 | "CRM-এর সাথে জোড়া" | 13 |
| AI voice | 75-85 | "AI ফোন ধরবে" | 14, 15 |
| Cloud phone | 86-90 | Twilio, RingCentral, Teams | 16 |
| SBC, FreeSWITCH, WebRTC | 91-100 | "Asterisk-এর সামনে পাহারাদার" | 17 |

---

## 1.3 সংখ্যাগুলো থেকে শেখার চারটা কথা ⭐

1. **ভাঙা জিনিস ঠিক করার কাজ সবচেয়ে সহজে পাওয়া যায়।** Client তাড়ায় থাকে, কাজ ছোট, ফল সাথে সাথে দেখা যায়। নতুনদের শুরু এখানে।
2. **Freelancer-এর গড় bid কম** (প্রায়ই $২০ থেকে $৩০০)। "গড় bid" মানে client-এর budget নয়, freelancer-রা যা চেয়েছে তার গড়।
3. **AI + SIP জানা লোক কম।** "Vapi-তে Telnyx জোড়া" $৫০, কিন্তু "Asterisk-Gemini bridge" গড়ে $৪৩০। SIP দিকটা যে পারে তার দাম বেশি।
4. **Budget আর কাজের মাপ মেলে না।** "তিন ধাপের IVR, dashboard সহ" গড় $১৫! এমন কাজে bid করার আগে কাজটা ছোট করে নিন ("শুধু IVR, dashboard ছাড়া")।

---

## 1.4 কোনটা দিয়ে শুরু করবেন

![শেখার সিঁড়ি](images/ladder.svg)

| ধাপ | আগে শিখুন | তারপর এই job-গুলো |
|---|---|---|
| ১ | [Asterisk Module 02](../asterisk/02-lab-and-installation.md) থেকে [Asterisk Module 06](../asterisk/06-dialplan-basics.md), এই course-এর Module 02, 03 | 11, 12, 14, 17, 21, 81, 86 |
| ২ | [Asterisk Module 10](../asterisk/10-nat-codec-and-audio-quality.md), [Asterisk Module 28](../asterisk/28-sip-debugging-in-depth.md), [Asterisk Module 29](../asterisk/29-sngrep.md) | 1-10, 16, 27, 54, 55 |
| ৩ | [Asterisk Module 11](../asterisk/11-ivr-voicemail-features-confbridge.md), [Asterisk Module 17](../asterisk/17-agi-and-fastagi.md), [Asterisk Module 18](../asterisk/18-ami.md) | 28-34, 67, 68, 70 |
| ৪ | VICIdial (Module 09, 10) | 43-57 |
| ৫ | [Asterisk Module 19](../asterisk/19-ari.md), [Asterisk Module 20](../asterisk/20-ai-voice-and-media-streaming.md), [Asterisk Module 40](../asterisk/40-ari-ai-agent-step-by-step.md) | 35-41, 75-80 |
| ৬ | [Asterisk Module 23](../asterisk/23-tls-and-sips.md), [Asterisk Module 25](../asterisk/25-webrtc-and-wss.md), [Asterisk Module 35](../asterisk/35-kamailio-rtpengine-ha.md) | 90-100 |

---

## ✅ Checkpoint

- [ ] 🟢, 🔵, ⚪ তিন চিহ্নের মানে জানি
- [ ] "গড় bid" আর "budget"-এর পার্থক্য জানি
- [ ] আমার প্রথম ৫টা job বেছে লিখে রেখেছি

## 🧪 Practice

Upwork-এ `asterisk`, `freepbx`, `vicidial`, `voip` লিখে খুঁজুন। আজকের ১০টা post-এর পাশে লিখুন: এই ১০০টার কোনটার সাথে মেলে? বেশিরভাগই মিলবে।

---

[Course home](README.md) | [পরবর্তী: কাজ নেওয়ার আগে ➡](02-before-you-start.md)
