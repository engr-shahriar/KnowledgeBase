# Module 01: Kamailio কী, কোথায় বসে, কেন লাগে

[Course home](README.md) | [পরবর্তী: SIP ➡](02-sip-essentials.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা

---

## 1.1 এক কথায়

**Kamailio** একটা SIP server। Phone call শুরু, শেষ আর পথ ঠিক করার বার্তাগুলো (SIP message) সে দ্রুত পড়ে, বিচার করে, ঠিক জায়গায় পাঠায়।

উপমা: একটা বড় হাসপাতালের **অভ্যর্থনা ও ট্রাফিক টেবিল**। সে রোগী দেখে না, ওষুধ দেয় না। শুধু জানে কোন ডাক্তার কোথায়, কে ঢুকতে পারবে, আর ভিড় হলে কাকে কোন লাইনে দেবে। তাই এক টেবিল দিয়েই হাজার হাজার মানুষ সামলানো যায়।

![Kamailio কোথায় বসে](images/where.svg)

| Kamailio করে | Kamailio করে না |
|---|---|
| ফোনের register রাখা (registrar) | IVR, "১ চাপুন" |
| Call সঠিক জায়গায় পাঠানো (proxy, router) | Voicemail, queue, conference |
| Password যাচাই, আক্রমণ ঠেকানো | কণ্ঠ mix বা record করা |
| কয়েকটা Asterisk/FreeSWITCH-এ call ভাগ করা | কণ্ঠের packet ছোঁয়া (সেটা **rtpengine** করে) |
| TLS, WebSocket, NAT সামলানো | দুই পাশের জন্য আলাদা call বানানো (B2BUA) |

⭐ **সবচেয়ে জরুরি কথা:** Kamailio-র ভেতর দিয়ে কণ্ঠ যায় না। "Kamailio বসালাম, কিন্তু শব্দ নেই" প্রশ্নের উত্তর সবসময় media-র দিকে ([Module 12](12-rtpengine.md))।

---

## 1.2 Proxy আর B2BUA-র পার্থক্য

| | Proxy (Kamailio) | B2BUA (Asterisk, FreeSWITCH) |
|---|---|---|
| উপমা | ডাকপিয়ন: একই চিঠি হাতবদল | দোভাষী: নিজে শোনে, নিজের ভাষায় নতুন করে বলে |
| কয়টা call | একটা, এক প্রান্ত থেকে আরেক প্রান্ত | দুটো আলাদা call, মাঝে সে নিজে |
| Call-ID | দুই পাশে একই | দুই পাশে আলাদা |
| কণ্ঠ | ছোঁয় না | তার ভেতর দিয়ে যায় |
| ক্ষমতা | এক machine-এ সেকেন্ডে হাজার call শুরু | সাধারণত শত থেকে কয়েক হাজার চলমান call |

দুটো প্রতিদ্বন্দ্বী নয়। বড় ব্যবস্থায় **সামনে Kamailio, পেছনে Asterisk/FreeSWITCH**।

---

## 1.3 Kamailio দিয়ে মানুষ কী কী বানায়

| ব্যবহার | উদাহরণ | কোন module-এ শিখবেন |
|---|---|---|
| Registrar | ৫০ হাজার ফোনের login | [07](07-registrar-first-call.md), [09](09-database-auth.md) |
| Load balancer | ১০টা Asterisk-এর সামনে | [13](13-dispatcher.md) |
| Carrier router (LCR) | নম্বর দেখে সস্তা provider | [14](14-trunk-lcr.md) |
| SBC | Provider আর PBX-এর মাঝে দারোয়ান | [15](15-security.md), [29](29-sbc-project.md) |
| WebRTC gateway | Browser থেকে call | [17](17-webrtc.md) |
| Mobile app-এর পেছন | Push দিয়ে app জাগানো | [21](21-message-push.md) |
| Hosted PBX | এক server, অনেক কোম্পানি | [30](30-multitenant.md) |
| IMS / VoLTE | Mobile operator-এর core | [31](31-ims-stir-shaken.md) |

### কখন লাগবে না

- একটা অফিস, ১০০ ফোন: শুধু Asterisk বা FreePBX যথেষ্ট।
- শুধু IVR বা call center: [Asterisk](../asterisk/README.md) বা VICIdial।
- আপনার দল SIP trace পড়তে পারে না: আগে সেটা শিখুন, নইলে Kamailio রাতের ঘুম কাড়বে।

---

## 1.4 ছোট ইতিহাস, যেন পুরনো লেখা পড়ে না ঘাবড়ান

| সাল | কী হলো |
|---|---|
| ২০০১ | জার্মানির Fraunhofer FOKUS-এ **SER** (SIP Express Router) |
| ২০০৫ | আলাদা হয়ে **OpenSER** |
| ২০০৮ | নাম বদলে **Kamailio**। একই সময়ে আরেক ভাগ হলো **OpenSIPS** |
| ২০২৫ | Kamailio 6.0 |
| ২০২৬ | Kamailio 6.1। এই course-এ পরীক্ষা **6.1.6** দিয়ে (২৫ নভেম্বর ২০২৬-এর release) |

⚠️ OpenSIPS-এর config দেখতে একই রকম, কিন্তু function আলাদা। Google-এ পাওয়া code কোনটার, আগে দেখুন। `ds_select_dst("1","4")` দুই জায়গায় দুই মানে হতে পারে।

### Version নম্বর পড়া

`6.1.6` = বড় version 6.1, তার ষষ্ঠ সারাই। `6.1.5` থেকে `6.1.6`-এ গেলে config বা database বদলাতে হয় না। `6.0` থেকে `6.1`-এ গেলে upgrade guide পড়তে হয় ([Module 32](32-deploy-upgrade.md))।

---

## 1.5 ভেতরের গঠন, এক ছবিতে

| অংশ | কাজ | উপমা |
|---|---|---|
| **Core** | SIP message পড়া, network, memory | ইঞ্জিন |
| **Module** | বাড়তি ক্ষমতা। 6.1.6-এর source-এ আড়াইশোর মতো | যন্ত্রাংশ, যেটা লাগে সেটা লাগান |
| **kamailio.cfg** | প্রতিটা message নিয়ে কী করবে, আপনার লেখা নিয়ম | রেসিপি |
| **Worker process** | একসাথে কয়েকজন কাজ করে | কাউন্টারের কর্মচারী |
| **Shared memory** | সব worker-এর এক খাতা (register, চলমান call) | দেয়ালের whiteboard |

⭐ Asterisk-এ আপনি **setting** দেন, Kamailio-তে **program** লেখেন। কিছু না লিখলে সে কিছুই করে না। এটাই তার শক্তি, এটাই শুরুর কষ্ট।

---

## 1.6 এই course-এর মানচিত্র

![শেখার পথ](images/roadmap.svg)

প্রতিটা config আসল Kamailio 6.1.6-এ চালিয়ে, আসল register ও call দিয়ে পরীক্ষা করা। যা পরীক্ষা করা যায়নি, সেখানে লেখা আছে।

---

## ✅ Checkpoint

- [ ] Proxy ও B2BUA-র পার্থক্য এক মিনিটে বোঝাতে পারি
- [ ] জানি কণ্ঠ Kamailio দিয়ে যায় না
- [ ] তিনটা কাজ বলতে পারি যেখানে Kamailio লাগবে, দুটো যেখানে লাগবে না

## 🧪 Practice

1. আপনার চেনা একটা কোম্পানির ফোন ব্যবস্থা কাগজে আঁকুন। Kamailio বসালে কোথায় বসত?
2. একটা চলমান call-এ Kamailio হঠাৎ বন্ধ হলে কথা কি থেমে যাবে? আগে ভাবুন, উত্তর Module 26-এ হাতে দেখবেন।

---

[Course home](README.md) | [পরবর্তী: SIP ➡](02-sip-essentials.md)
