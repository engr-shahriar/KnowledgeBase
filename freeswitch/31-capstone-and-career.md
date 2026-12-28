# Module 31: Capstone, interview ও পেশার পথ

[⬅ পূর্ববর্তী: FusionPBX](30-fusionpbx-multitenant-modules.md) | [Course home](README.md) | [পরবর্তী: Cheatsheet ➡](32-cheatsheet.md)

**Level:** Expert · **সময়:** ১ সপ্তাহ · **Hands-on:** হ্যাঁ

---

![শেখার সিঁড়ি](images/roadmap.svg)

## 31.1 শেষ project: "ঢাকা ক্লিনিক"

এক ক্লিনিকের পুরো ফোন ব্যবস্থা। Module ধরে ধরে বানান, git-এ রাখুন, এটাই আপনার portfolio।

**গ্রাহকের চাওয়া:**

> আমাদের ২৫ জন কর্মী, ২ শাখা, একটা নম্বর। রোগী call করলে সময় নেওয়া, report জানা, বা মানুষের সাথে কথা। রাতে জরুরি হলে ডাক্তারের মোবাইল। সব call record। বাইরে থেকে কেউ যেন বিদেশে call করতে না পারে। সকালে জানতে চাই কাল কত call হারিয়েছি।

| ধাপ | কী | Module | প্রমাণ |
|---|---|---|---|
| ১ | Server, আলাদা password, firewall | 02, 24 | `nmap` output |
| ২ | ২৫ user, ২ শাখা (group) | 08 | `group_call` |
| ৩ | ২ provider, failover | 09 | ১ম বন্ধ করে call |
| ৪ | IVR: ১ সময়, ২ report, ০ মানুষ | 10 | |
| ৫ | অফিস সময় + ছুটি + রাতে জরুরি (group confirm) | 07, 11 | তিন সময়ে তিন call |
| ৬ | Queue, ৩ agent, recording | 13, 14 | |
| ৭ | "Report নম্বর দিন" → database | 17 বা 19 | |
| ৮ | CDR + হারানো call-এর সকালের তালিকা | 15 | SQL |
| ৯ | দ্বিতীয় শাখার ফোন TLS+SRTP-তে | 21 | `rtp_has_crypto` |
| ১০ | Reception-এ webphone | 22 | |
| ১১ | Backup, monitoring, alert | 29 | Restore-এর ছবি |
| ১২ | এক পাতার হস্তান্তর নথি | | |

**হারানো call** খোঁজার SQL:

```sql
SELECT start_stamp, caller, duration FROM cdr
WHERE direction='inbound' AND accountcode='inbound'
  AND start_stamp >= date('now','-1 day') AND billsec < 20
ORDER BY start_stamp;
```

(`accountcode=inbound` আমরা public dialplan-এ বসিয়েছি, আর IVR ধরে বলে `billsec=0` দিয়ে হারানো বোঝা যায় না।)

**সবচেয়ে শক্ত পরীক্ষা:** অন্য একজনকে শুধু নথিটা দিন। আপনাকে না জিজ্ঞেস করে সে নতুন কর্মী যোগ করতে পারলে পাস।

## 31.2 Interview-এর ২০ প্রশ্ন

| প্রশ্ন | এক লাইনের উত্তর |
|---|---|
| B2BUA কী? | দুই পাশে আলাদা call ধরে মাঝে বসে; proxy শুধু message পাঠায় |
| A-leg, B-leg? | Caller-এর অংশ, গন্তব্যের অংশ |
| `$${}` আর `${}`? | Load-এর সময় একবার, আর প্রতি call-এ |
| internal আর external profile? | 5060 password সহ, 5080 provider |
| `public` context-এর ঝুঁকি? | Login ছাড়া সবাই আসে, outbound রাখলে toll fraud |
| `transfer` আর `bridge`? | Dialplan আবার, আর অন্য leg জোড়া |
| `transfer` আর `execute_extension`? | ফেরে না, ফেরে |
| Action-এ set করা মান নিচের condition-এ কেন নেই? | আগে সব মেলানো, পরে চালানো; `inline=true` |
| `,` `\|` `:_:`? | একসাথে (প্রতি user-এর এক ফোন), একের পর এক, একসাথে সব ফোন |
| এক দিকে শব্দ? | NAT, SDP-র IP, `ext-rtp-ip`, RTP port |
| ৩০ সেকেন্ডে কাটা? | ACK হারানো |
| Early media? | ধরার আগের শব্দ, 183 |
| `api` আর `bgapi`? | আটকায়, আটকায় না |
| Inbound আর outbound ESL? | Program ঢোকে, আর FreeSWITCH program-এ যায় |
| Bypass media কখন? | CPU বাঁচাতে, recording/IVR না লাগলে, NAT নেই |
| Transcoding এড়াবেন কীভাবে? | দুই পাশে এক codec, `absolute_codec_string` |
| Multi-tenant? | Domain + context + সব নামে domain |
| চলমান call বাঁচানো? | PostgreSQL, `track-calls`, এক `switchname`, VIP, `fsctl recover` |
| ২০২৬-এর বড় CVE? | 116779, SIP MESSAGE দিয়ে command; 1.11.3+ |
| FreeSWITCH না Asterisk? | "নির্ভর করে", আর তারপর কারণ |

## 31.3 কোথায় কাজ

| কাজ | কী জানতে হয় |
|---|---|
| FusionPBX বসানো ও দেখভাল | 01-16, 24, 30 |
| SIP trunk, শব্দের সমস্যা ঠিক করা | 05, 09, 16, 25, 26 |
| Call center, dialer | 13, 15, 19 |
| AI voice agent | 19, 23 |
| WebRTC softphone | 21, 22 |
| বড় platform (Kamailio + FreeSWITCH) | 27, 28 + Kamailio |

আসল freelance job-এর উদাহরণ: [Asterisk jobs course](../asterisk-jobs/README.md)। কাজ পাওয়ার উপায়: [Upwork course](../upwork/README.md)।

যে কাজ নেবেন না: অন্যের নম্বর দেখিয়ে call (spoofing), অনুমতি ছাড়া robocall, SIM box। টাকা যা-ই দিক, আইনের ঝামেলা আপনার নামে।

## 31.4 ৯০ দিনের পরিকল্পনা

| সপ্তাহ | কাজ |
|---|---|
| ১-২ | Module 01-05, রোজ lab |
| ৩-৪ | 06-09, দুই VM-এ নকল provider |
| ৫-৬ | 10-15, একটা ছোট অফিস বানানো |
| ৭ | 16, 25, 26: ইচ্ছা করে ভেঙে ঠিক করা |
| ৮-৯ | 17-20, নিজের একটা program |
| ১০ | 21, 22, 24 |
| ১১ | 23 বা 28, যেটা আপনার পথ |
| ১২-১৩ | Capstone + নথি + GitHub |

## 31.5 আরও পড়ুন

- [FreeSWITCH documentation](https://developer.signalwire.com/freeswitch/): application, variable, module-এর তালিকা
- [Source code](https://github.com/signalwire/freeswitch): documentation না মিললে শেষ সত্য। এই course-এর অনেক উত্তর সেখান থেকে
- Vanilla config-এর **মন্তব্য** গুলো: `/etc/freeswitch`-এর ভেতরেই একটা বই লুকানো
- RFC 3261 (SIP), 3550 (RTP): একবার চোখ বুলান, ভয় পাবেন না

## Practice

Capstone। আর একবার শেষ হলে [Module 26](26-troubleshooting-playbook.md)-এর তালিকা থেকে বন্ধুকে দিয়ে ভাঙান।

**Checkpoint:** নিজের বানানো system অন্য কাউকে ১৫ মিনিটে বুঝিয়ে দিতে পারলে আপনি তৈরি।

---

[⬅ পূর্ববর্তী: FusionPBX](30-fusionpbx-multitenant-modules.md) | [Course home](README.md) | [পরবর্তী: Cheatsheet ➡](32-cheatsheet.md)
