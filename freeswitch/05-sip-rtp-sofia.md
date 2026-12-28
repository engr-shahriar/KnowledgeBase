# Module 05: SIP, RTP ও Sofia Profile

[⬅ পূর্ববর্তী: প্রথম call](04-first-call.md) | [Course home](README.md) | [পরবর্তী: Dialplan-এর ভিত্তি ➡](06-dialplan-basics.md)

**Level:** Beginner · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 5.1 SIP: call-এর ভাষা

![SIP-এর কথোপকথন](images/sip-ladder.svg)

SIP হলো লেখা চিঠি, পড়া যায়। একটা call-এ:

| Message | কথ্য বাংলা |
|---|---|
| `INVITE` | "1002-এর সাথে কথা বলব" |
| `100 Trying` | "দেখছি" |
| `407 Proxy Authentication Required` | "আগে password দাও" (ভুল নয়, স্বাভাবিক) |
| `180 Ringing` | "বাজছে" |
| `200 OK` | "ধরেছে" |
| `ACK` | "বুঝলাম" |
| `BYE` | "রাখছি" |

উত্তরের প্রথম অঙ্কই অনেক বলে:

| Code | মানে |
|---|---|
| 1xx | কাজ চলছে |
| 2xx | হয়েছে |
| 4xx | **তোমার** দিকে সমস্যা (403 নিষেধ, 404 নেই, 486 ব্যস্ত, 488 codec মেলেনি) |
| 5xx | **server-এর** সমস্যা (503 এখন পারছি না) |
| 6xx | কেউই নেবে না (603 প্রত্যাখ্যান) |

## 5.2 SDP আর RTP: কণ্ঠ কোথায় যাবে

`INVITE`-এর ভেতরে একটা ছোট কাগজ থাকে, **SDP**:

```
c=IN IP4 192.168.1.20
m=audio 40376 RTP/AVP 0 101
a=rtpmap:0 PCMU/8000
a=rtpmap:101 telephone-event/8000
```

মানে: "আমার কণ্ঠ পাঠাও `192.168.1.20`-এর `40376` port-এ, আমি PCMU বুঝি, বোতাম চাপা আসবে 101 নম্বরে।"

তারপর কণ্ঠ যায় **RTP**-তে, প্রতি ২০ ms-এ একটা packet, সেকেন্ডে ৫০টা।

⭐ **SIP আর RTP আলাদা রাস্তা।** তাই "call লাগে কিন্তু শব্দ নেই" মানে SIP ঠিক, RTP-র রাস্তা বন্ধ, অথবা SDP-তে ভুল IP।

## 5.3 Sofia profile: SIP-এর দরজা

`mod_sofia` হলো SIP-এর module। প্রতিটা **profile** একটা দরজা: নিজের IP, port আর নিয়ম।

![দুই profile](images/profiles.svg)

| | `internal` | `external` |
|---|---|---|
| Port | 5060 | 5080 |
| কার জন্য | নিজের ফোন | Provider |
| Password চায়? | ✅ সবসময় | ❌ না (provider password দেয় না) |
| Login ছাড়া call | `public` context | `public` context |
| Login করা call | User-এর `user_context` | |

🔴 **নিরাপত্তার মূল কথা:** `external`-এ যে কেউ password ছাড়া call পাঠাতে পারে, আর সেটা **`public`** context-এ ঢোকে। তাই `public`-এ কখনো বাইরে call করার নিয়ম রাখবেন না। রাখলে দুনিয়ার সবাই আপনার টাকায় call করবে।

## 5.4 Profile-এর যে setting-গুলো জানতেই হবে

`sip_profiles/internal.xml`:

| param | মানে |
|---|---|
| `sip-ip`, `rtp-ip` | কোন IP-তে শুনবে। **IP দিন, নাম নয়** |
| `ext-sip-ip`, `ext-rtp-ip` | NAT-এর পেছনে থাকলে public IP ([Module 16](16-nat-codec-media.md)) |
| `context` | Login ছাড়া আসা call কোন ঘরে |
| `auth-calls` | Password চাইবে কি না |
| `inbound-codec-prefs` | পছন্দের codec, আগেরটা আগে |
| `force-register-domain` | ফোন যে domain-ই লিখুক, এইটা ধরো |
| `rtp-timeout-sec` | এত সেকেন্ড কণ্ঠ না এলে call কাটো (300) |
| `log-auth-failures` | ⭐ ভুল password log-এ লেখো, fail2ban-এর জন্য লাগে |
| `disable-transfer` | ফোন থেকে transfer বন্ধ |

## 5.5 দেখার command

```bash
fs_cli -x 'sofia status'
fs_cli -x 'sofia status profile internal'
fs_cli -x 'sofia status profile internal reg 1001'
```

SIP চোখে দেখা ([Module 25](25-logs-and-debugging.md)-এ আরও):

```bash
fs_cli -x 'sofia profile internal siptrace on'
fs_cli
```

একটা call করুন, `INVITE` থেকে `BYE` পর্যন্ত পড়ুন। শেষে `sofia profile internal siptrace off`।

## 5.6 দুই network card থাকলে

অফিসের server-এ প্রায়ই একটা LAN আর একটা internet card থাকে। তখন `internal`-কে LAN IP-তে, `external`-কে public IP-তে বাঁধুন:

```xml
<param name="sip-ip" value="10.0.0.5"/>
<param name="rtp-ip" value="10.0.0.5"/>
```

`$${local_ip_v4}` যে card দিয়ে internet যায় তার IP নেয়, সবসময় আপনার মনের মতো নয়। দুই card থাকলে হাতে লিখুন।

## Practice

1. siptrace চালু করে ভুল password-এ login করুন। কোন code এলো?
2. একটা চলমান call-এর SDP খুঁজে বলুন: কোন codec, কোন port।

**Checkpoint:** `external` profile-এ আসা অচেনা call কোন context-এ যায়, আর কেন সেটা জরুরি?

---

[⬅ পূর্ববর্তী: প্রথম call](04-first-call.md) | [Course home](README.md) | [পরবর্তী: Dialplan-এর ভিত্তি ➡](06-dialplan-basics.md)
