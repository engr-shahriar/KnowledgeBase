# VICIdial: শূন্য থেকে Expert

> দুনিয়ার সবচেয়ে বেশি ব্যবহৃত open source call center software, একদম গোড়া থেকে।
> কল্পনা নয়: এই course-এর lab-এ একটা পুরো VICIdial আপনার নিজের PC-তে চলে, নিজে call করে, agent-কে দেয়, রেকর্ড করে।

![একটা call-এর যাত্রা](images/call-life.svg)

---

## কীভাবে পড়বেন

1. **[Module 01](01-what-is-vicidial.md)** থেকে **[03](03-practice-lab.md)**: ধারণা, তারপর নিজের PC-তে চলা VICIdial।
2. প্রতি module-এর শেষে **Checkpoint** আর **Practice**, lab খোলা রেখে।
3. আটকালে **[Module 34](34-troubleshooting.md)**: লক্ষণ ধরে গাছ।
4. শেষে **[Module 36](36-capstone-and-roadmap.md)**: একটা পুরো client-এর কাজ, ১০ সপ্তাহের পরিকল্পনা।

| আপনি | কোথা থেকে |
|---|---|
| Call center-এর manager | 01, 02, 05, 10 থেকে 16, 20 থেকে 22 |
| Agent বা trainer | 01, 11, 12, 17 |
| System admin | 01 থেকে 08, 19, 24, 25, 28 থেকে 32, 34, 35 |
| Developer | 02, 03, 18, 24 থেকে 27, 33 |
| Linux বা Asterisk নতুন | আগে [Linux](../linux/README.md)-এর Beginner, [Asterisk](../asterisk/README.md)-এর 01 থেকে 06 |

## Module-গুলো

| # | Module | Level |
|---|---|---|
| 01 | [VICIdial কী, আর call center কীভাবে চলে](01-what-is-vicidial.md) | Beginner |
| 02 | [ভেতরের ছবি: একটা call-এর জীবন](02-life-of-a-call.md) | Beginner |
| 03 | [নিজের PC-তে practice VICIdial (Docker)](03-practice-lab.md) | Beginner |
| 04 | [ViciBox 13 দিয়ে আসল server বসানো](04-install-vicibox.md) | Beginner |
| 05 | [Admin panel চেনা ও প্রথম setup](05-admin-panel.md) | Beginner |
| 06 | [User, User Group ও অনুমতি](06-users-and-groups.md) | Beginner |
| 07 | [ফোন: softphone, PJSIP ও webphone](07-phones.md) | Beginner |
| 08 | [Carrier ও dialplan: বাইরের দুনিয়ার দরজা](08-carrier-and-dialplan.md) | Beginner |
| 09 | [List, lead load ও hopper](09-lists-leads-hopper.md) | Beginner |
| 10 | [প্রথম outbound campaign](10-first-campaign.md) | Beginner |
| 11 | [Agent screen: agent-এর পুরো একটা দিন](11-agent-screen.md) | Beginner |
| 12 | [Status, pause code, hotkey ও callback](12-statuses-and-callbacks.md) | Intermediate |
| 13 | [Dial method ও predictive-এর অংক](13-dial-methods-predictive.md) | Intermediate |
| 14 | [List-এর কৌশল: recycle, filter, mix, reset](14-list-strategy.md) | Intermediate |
| 15 | [Inbound: DID, in-group ও blended](15-inbound.md) | Intermediate |
| 16 | [Call Menu (IVR), আওয়াজ ও after hours](16-call-menu-ivr.md) | Intermediate |
| 17 | [Transfer, 3-way ও park](17-transfer-3way-park.md) | Intermediate |
| 18 | [Script, web form ও custom field](18-scripts-forms-fields.md) | Intermediate |
| 19 | [Recording: তোলা, বদলানো, রাখা](19-recording.md) | Intermediate |
| 20 | [Real-time, listen, barge ও whisper](20-realtime-and-monitoring.md) | Intermediate |
| 21 | [Report: সংখ্যা দিয়ে দল চালানো](21-reports.md) | Intermediate |
| 22 | [DNC, আইন, আর drop rate](22-dnc-law-drop-rate.md) | Intermediate |
| 23 | [AMD, voicemail বার্তা, survey ও remote agent](23-amd-survey-remote-agents.md) | Advanced |
| 24 | [ভেতরের যন্ত্রপাতি: screen, cron, log](24-processes-cron-logs.md) | Advanced |
| 25 | [Database ও দরকারি SQL](25-database-and-sql.md) | Advanced |
| 26 | [Non-Agent API: বাইরে থেকে VICIdial চালানো](26-non-agent-api.md) | Advanced |
| 27 | [Agent API, Dispo Call URL ও CRM জোড়া](27-agent-api-and-crm.md) | Expert |
| 28 | [নিরাপত্তা: toll fraud থেকে পুরনো ছিদ্র](28-security.md) | Expert |
| 29 | [Backup, restore ও update](29-backup-and-update.md) | Advanced |
| 30 | [Cluster: ২০ থেকে ৫০০ agent](30-cluster.md) | Expert |
| 31 | [Performance: "সব ধীর" থেকে মসৃণ](31-performance.md) | Expert |
| 32 | [SSL আর ViciPhone: browser-ই ফোন](32-ssl-and-webphone.md) | Expert |
| 33 | [VICIdial-এর সাথে AI](33-ai-with-vicidial.md) | Expert |
| 34 | [সমস্যা সারানো: লক্ষণ ধরে গাছ](34-troubleshooting.md) | Expert |
| 35 | [Scratch install: ভেতরের প্রতিটা ধাপ](35-scratch-install.md) | Expert |
| 36 | [শেষ project, interview ও পথচলা](36-capstone-and-roadmap.md) | Expert |

## Lab ও code

| কী | কোথায় |
|---|---|
| পুরো VICIdial, নকল provider, দুই agent ফোন (Docker) | [`labs/vici-lab/`](labs/vici-lab/) |
| Predictive dialing-এর simulator | [`labs/tools/predictive_sim.py`](labs/tools/predictive_sim.py) |
| API client, CSV থেকে lead | [`labs/tools/vici_api.py`](labs/tools/vici_api.py) |
| Dispo Call URL ধরার ছোট CRM | [`labs/tools/crm_webhook.py`](labs/tools/crm_webhook.py) |
| Recording থেকে মান যাচাই | [`labs/tools/call_qa.py`](labs/tools/call_qa.py) |

## কী পরীক্ষা করা, কী নয়

ডিসেম্বর ২০২৬-এ lab-এ **আসল call দিয়ে চালানো**: auto dial, manual dial, AMD, inbound, IVR, 3-way, barge, whisper, callback, recording (MP3 পর্যন্ত), দুই API, Dispo Call URL, backup ও restore, course-এর SQL।

**চালানো হয়নি**, official manual আর source code থেকে লেখা: ViciBox 13 ISO install, আসল provider, cluster ও replica, SSL ও ViciPhone, survey, remote agent, 2FA, password encryption, AI agent জোড়া। যেখানে প্রযোজ্য, module-এ লেখা আছে।

Version: ViciBox 13.1, VICIdial 2.14 (SVN r4080)। Lab: Ubuntu 24.04, Asterisk 20, MariaDB 10.11, PHP 8.3। Menu আর setting আপনার version-এ একটু আলাদা হতে পারে।

## চিহ্ন

| চিহ্ন | মানে |
|---|---|
| ⭐ | খুব জরুরি |
| ⚠️ / ⛔ | সাবধান / কখনো করবেন না |
| 🧪 | হাতে-কলমে |

উদাহরণের `2025550xxx`, `10.0.0.x`, `example.com`, নাম আর password সব কাল্পনিক।
