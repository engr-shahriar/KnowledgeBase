# Module 36: শেষ project, interview ও পথচলা

[⬅ পূর্ববর্তী: Scratch install](35-scratch-install.md) | [Course home](README.md)

**Level:** Expert · **সময়:** নিজের গতিতে · **Hands-on:** হ্যাঁ

---

![VICIdial expert-এর সিঁড়ি](images/roadmap.svg)

## 36.1 Capstone: "নকল client"-এর পুরো কাজ

একটা কাল্পনিক client: **GreenHome Solar**, ১৫ জন agent, আমেরিকায় call, রাতে inbound। সব lab-এ করা যায়।

| # | চাওয়া | Module | প্রমাণ |
|---|---|---|---|
| ১ | ৩ জন agent, ১ জন team lead, আলাদা user group | 06, 07 | Team lead system settings দেখতে পান না |
| ২ | `SOLAR` campaign, ADAPT, drop limit ৩% | 10, 13 | Outbound report |
| ৩ | নিজের status: `APPT`, `RENTER`, `NOROOF` | 12 | Dispo পাতার ছবি |
| ৪ | ৫০ lead load, একটা DNC, একটা duplicate | 09, 22 | `DNCL` status |
| ৫ | Script আর "ছাদের মাপ" custom field | 18 | |
| ৬ | Inbound DID, IVR, রাতে voicemail | 15, 16 | |
| ৭ | সব call রেকর্ড, MP3 | 19 | একটা file |
| ৮ | Website form থেকে `add_lead`, ৩০ সেকেন্ডে call | 26 | Lead থেকে call-এর সময়ের তফাত |
| ৯ | `APPT` হলে CRM-এ | 27 | CRM-এর ছবি |
| ১০ | রাতের backup, আর একবার restore | 29 | কত মিনিট লাগল |
| ১১ | এক পাতার handover: login, কী কোথায়, কে কী করবে | | |

নিজেকে নম্বর দিন: প্রতিটা প্রমাণসহ ১০। ৮০-র উপরে হলে আপনি টাকা নিয়ে এই কাজ করার জন্য তৈরি। আসল ১৫টা job-এর উদাহরণ: [Asterisk jobs, Module 09 থেকে 11](../asterisk-jobs/README.md)।

## 36.2 Interview-এর ২০টা প্রশ্ন

| প্রশ্ন | ছোট উত্তর |
|---|---|
| Hopper কী? | Call-এর জন্য তৈরি lead-এর ছোট লাইন, প্রতি মিনিটে `AST_VDhopper.pl` ভরে |
| RATIO আর ADAPT? | RATIO নির্দিষ্ট গুণ, ADAPT drop % দেখে নিজে বদলায় |
| Drop কী, সীমা কত? | ধরেছেন কিন্তু agent নেই; US safe harbor ৩%, ৩০ দিন, campaign ধরে |
| 8368 বনাম 8369? | সাধারণ বনাম AMD |
| Inbound call কোন table-এ? | `vicidial_closer_log`, `campaign_id` = in-group |
| `VDAD` user মানে? | কোনো agent পাননি, dialer নিজে |
| Agent READY, call নেই? | Campaign, hopper, ASTVDauto, carrier log, blended টিক, ক্রমে |
| Keepalive 5 আর 7 কোথায়? | শুধু এক server-এ |
| Hopper cron দুই server-এ চললে? | একই lead দুবার call |
| MyISAM-এ কী সাবধান? | Rollback নেই, table lock |
| LAGGED কেন? | Browser থেকে খবর থেমেছে: net, tab ঘুম, database |
| `rebuild_conf_files`? | `Y` হলে keepalive conf নতুন করে লেখে |
| Recording-এর তিন ধাপ? | move/mix, compress, ftp |
| Dispo Call URL-এ `VAR` কেন? | না দিলে ঘরগুলো বদলায় না |
| Non-agent আর agent API? | System বনাম login করা একজন |
| API 200 দিল, তবু ব্যর্থ? | Body-তে `ERROR:` দেখতে হয় |
| Cluster-এর ক্রম? | Database, web, archive, telephony |
| Update-এর ক্রম? | Master DB আগে; downgrade নেই |
| Webphone-এর আগে কী? | আসল certificate, 443 আর 8089 দুটোতেই |
| Toll fraud হলে প্রথম কাজ? | Provider-এ trunk বন্ধ |

মুখস্থ নয়, প্রতিটার পর "কীভাবে দেখাবেন?" জিজ্ঞেস করলে lab-এ দেখাতে পারতে হবে।

## 36.3 ১০ সপ্তাহের পথ

| সপ্তাহ | Module | শেষে পারবেন |
|---|---|---|
| ১ | 01 থেকে 03 | Lab চালানো, একটা call-এর গল্প বলা |
| ২ | 04 থেকে 07 | আসল server বসানো |
| ৩ | 08 থেকে 11 | প্রথম outbound campaign |
| ৪ | 12 থেকে 14 | Predictive আর list সামলানো |
| ৫ | 15 থেকে 17 | Inbound, IVR, transfer |
| ৬ | 18 থেকে 22 | Script, recording, report, আইন |
| ৭ | 23 থেকে 25 | ভেতরের যন্ত্রপাতি |
| ৮ | 26 থেকে 28 | API, CRM, নিরাপত্তা |
| ৯ | 29 থেকে 32 | Backup, cluster, SSL |
| ১০ | 33 থেকে 36 | AI, troubleshooting, capstone |

## 36.4 হাতের কাছে রাখুন

| জিনিস | কোথায় |
|---|---|
| সব setting-এর মানে | Admin পাতার **?** চিহ্ন ⭐ |
| API, log, CLI | Server-এর `docs/` folder |
| Forum | vicidial.org-এর forum: আগে খোঁজা, তারপর প্রশ্ন, version-সহ |
| ViciBox manual | vicibox.com-এর documentation |
| সমস্যার গাছ | [Module 34](34-troubleshooting.md) |
| Asterisk নিজে | [Asterisk course](../asterisk/README.md) |

## 36.5 নৈতিক কথা

VICIdial শক্তিশালী। যে কাজ নেবেন না: অনুমতি ছাড়া list, অন্যের caller ID, প্রতারণার script, "DNC বন্ধ করে দাও"। একটা এমন কাজে নাম জড়ালে পরের দশটা ভালো কাজ হারাবেন।

## ✅ শেষ Checkpoint

- [ ] Capstone ৮০+
- [ ] ২০টা প্রশ্নের মধ্যে ১৭টা না দেখে
- [ ] [Module 34](34-troubleshooting.md)-এর ছয়টা ভাঙা নিজে ধরেছি
- [ ] নিজের নোটের খাতা আছে

🎉 শূন্য থেকে এতদূর। এখন আপনি শুধু VICIdial চালান না, বোঝেন।

---

[⬅ পূর্ববর্তী: Scratch install](35-scratch-install.md) | [Course home](README.md)
