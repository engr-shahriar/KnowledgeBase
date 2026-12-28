# Module 02: SIP: যেটুকু না জানলে Kamailio শেখা যায় না

[⬅ পূর্ববর্তী: Kamailio কী](01-what-is-kamailio.md) | [Course home](README.md) | [পরবর্তী: Lab বানানো ও Kamailio install ➡](03-lab-and-install.md)

**Level:** Beginner · **সময়:** ৪ ঘণ্টা

---

Kamailio মানে SIP message নিয়ে কাজ। তাই আগে message পড়তে শিখি। আরও গভীরে: [Asterisk Module 04](../asterisk/04-sip-and-rtp-fundamentals.md)।

## 2.1 একটা INVITE, line ধরে ধরে

```text
INVITE sip:1002@lab.test SIP/2.0
Via: SIP/2.0/UDP 172.30.0.100:41022;branch=z9hG4bK7a1;rport
Max-Forwards: 70
From: <sip:1001@lab.test>;tag=ab12
To: <sip:1002@lab.test>
Call-ID: 9f2c1d
CSeq: 1 INVITE
Contact: <sip:1001@172.30.0.100:41022>
Content-Type: application/sdp
Content-Length: 142

v=0 ...
```

| Line | মানে | Config-এ নাম |
|---|---|---|
| `INVITE sip:1002@lab.test` | কী চাই, কাকে চাই। দ্বিতীয় অংশ **Request-URI**: চিঠির আসল গন্তব্য ⭐ | `$rm`, `$ru`, `$rU` (user), `$rd` (domain) |
| `Via` | যে পথে এলো, উত্তর সেই পথে ফিরবে। `branch` = এই লেনদেনের নম্বর | |
| `Max-Forwards` | আর কতবার হাতবদল হতে পারে | |
| `From` | কে, `tag` = তার দিকের চিহ্ন | `$fu`, `$fU`, `$fd`, `$ft` |
| `To` | কাকে। প্রথম request-এ `tag` থাকে না ⭐ | `$tu`, `$tU`, `$tt` |
| `Call-ID` | পুরো call-এর নাম | `$ci` |
| `CSeq` | ক্রম | `$cs` |
| `Contact` | "সরাসরি আমাকে পেতে এই ঠিকানা" | `$ct` |

⭐ **Request-URI আর To আলাদা জিনিস।** খামের উপরের ঠিকানা (Request-URI) পথে বদলায়, চিঠির ভেতরের "প্রিয় রহিম" (To) বদলায় না। Kamailio খামের ঠিকানা দেখে চলে।

---

## 2.2 পুরো call

![Call-এর বার্তাগুলো](images/call-flow.svg)

| Method | মানে |
|---|---|
| `REGISTER` | "আমি এখন এই ঠিকানায়" |
| `INVITE` | "কথা বলবে?" |
| `ACK` | "তোমার শেষ উত্তর পেয়েছি" (শুধু INVITE-এর পরে) |
| `BYE` | "রাখলাম" |
| `CANCEL` | "ধরার আগেই বাদ দিলাম" |
| `OPTIONS` | "বেঁচে আছ?" |
| `SUBSCRIBE` / `NOTIFY` / `PUBLISH` | খবর চাওয়া / দেওয়া / জমা (BLF) |
| `MESSAGE` | লেখা বার্তা |
| `REFER` | "ওকে call করো" (transfer) |

| উত্তর | মানে | চেনা উদাহরণ |
|---|---|---|
| 1xx | চলছে | 100 Trying, 180 Ringing, 183 Session Progress |
| 2xx | হয়েছে | 200 OK |
| 3xx | অন্য জায়গায় যাও | 302 |
| 4xx | তোমার দিকের সমস্যা | 401/407 password চাই, 403 মানা, 404 নেই, 408 সময় শেষ, 480 এখন নেই, 486 ব্যস্ত, 487 বাতিল |
| 5xx | Server-এর সমস্যা | 500, 503 |
| 6xx | কোথাও হবে না | 603 Decline |

---

## 2.3 তিনটা শব্দ যা সারা course-এ আসবে ⭐

![Message, transaction, dialog](images/transaction-dialog.svg)

| শব্দ | কী | কতক্ষণ | উপমা |
|---|---|---|---|
| **Message** | একটা request বা একটা উত্তর | এক মুহূর্ত | একটা বাক্য |
| **Transaction** | একটা request ও তার সব উত্তর | কয়েক সেকেন্ড থেকে মিনিট | একটা প্রশ্ন আর তার জবাব |
| **Dialog** | পুরো call: INVITE থেকে BYE | পুরো কথার সময় | পুরো আলাপ |

| কাজের ধরন | কী মনে রাখে | Module |
|---|---|---|
| **Stateless** | কিছুই না, পেলাম আর উত্তর দিলাম | `sl` |
| **Transaction stateful** | প্রশ্ন ও তার উত্তর। Retransmission, failover সম্ভব | `tm` |
| **Dialog stateful** | চলমান call, গোনা ও কাটা সম্ভব | `dialog` |

এক call-এ transaction কয়টা? INVITE একটা, 200-এর ACK আলাদা (তার উত্তর নেই), BYE একটা।

⚠️ **ACK দুই রকম।** 200-এর ACK নতুন transaction, Route ধরে শেষ প্রান্তে যায়। 486-এর মতো ব্যর্থ উত্তরের ACK একই transaction-এর, এক ধাপ পর্যন্ত। এই জন্যই পরের module-গুলোর config-এ ACK-এর জন্য আলাদা line দেখবেন।

---

## 2.4 Record-Route: "পরের বারও আমার হাত দিয়ে যেও"

প্রথম INVITE Kamailio দিয়ে গেল। BYE-ও কি যাবে? নিজে থেকে নয়: দুই ফোন এখন একে অন্যের `Contact` জানে, সরাসরি পাঠাবে।

Kamailio মাঝে থাকতে চাইলে INVITE-এ নিজের ঠিকানা লেখে:

```text
Record-Route: <sip:172.30.0.5;lr>
```

ফোন এরপর প্রতিটা request-এ সেটা `Route` হিসেবে ফেরত দেয়।

| | কে লেখে | কখন |
|---|---|---|
| `Record-Route` | Proxy | প্রথম INVITE-এ |
| `Route` | ফোন | পরের ACK, BYE, re-INVITE-এ |

Config-এ: `record_route()` লেখে, `loose_route()` পড়ে।

⚠️ `record_route()` ভুললে lab-এ সব চলে, কিন্তু NAT-এর পেছনের ফোনে ACK পৌঁছায় না আর call ৩২ সেকেন্ডে কাটে।

---

## 2.5 `tag` দেখে চেনা: নতুন না চলমান

| To-তে `tag` আছে? | মানে | Config |
|---|---|---|
| না | নতুন আলাপের শুরু | password, পথ বাছা, সব যাচাই |
| হ্যাঁ | চলমান call-এর ভেতরের request | শুধু Route ধরে পাঠিয়ে দাও |

প্রায় প্রতিটা Kamailio config-এর প্রথম ভাগ এই একটা প্রশ্নে: `if (has_totag())`।

---

## 2.6 SDP: কণ্ঠ কোথায় পাঠাব

```text
c=IN IP4 172.30.0.100
m=audio 30012 RTP/AVP 0
a=rtpmap:0 PCMU/8000
```

মানে: "আমার কান 172.30.0.100-এর 30012 port-এ, আমি PCMU বুঝি"। Kamailio এই অংশ সাধারণত ছোঁয় না। NAT থাকলে rtpengine বদলে দেয় ([Module 12](12-rtpengine.md))।

---

## ✅ Checkpoint

- [ ] একটা INVITE দেখে কে, কাকে, কোন পথে বলতে পারি
- [ ] Request-URI ও To-র পার্থক্য জানি
- [ ] Message, transaction, dialog আলাদা করতে পারি
- [ ] Record-Route না থাকলে কী হয় বলতে পারি

## 🧪 Practice

1. [RFC 3665](https://datatracker.ietf.org/doc/html/rfc3665)-এর প্রথম সফল call-এর ছবি দেখে প্রতিটা message কোন transaction-এর, লিখুন।
2. কেউ রিং হওয়ার সময় কেটে দিল: কোন কোন message যাবে? (উত্তর: `CANCEL`, তার `200`, মূল INVITE-এর `487`, শেষে `ACK`)

---

[⬅ পূর্ববর্তী: Kamailio কী](01-what-is-kamailio.md) | [Course home](README.md) | [পরবর্তী: Lab বানানো ও Kamailio install ➡](03-lab-and-install.md)
