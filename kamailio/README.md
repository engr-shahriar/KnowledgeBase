# Kamailio: শূন্য থেকে Expert

> কিছুই জানেন না, এখান থেকে শুরু করুন। শেষে নিজে লিখবেন load balancer, WebRTC gateway আর পুরো SBC।
> প্রতিটা config আসল **Kamailio 6.1.6**-এ, আসল register ও call দিয়ে চালিয়ে দেখা।

![Kamailio কোথায় বসে](images/where.svg)

---

## কীভাবে পড়বেন

1. **ক্রমে** যান। প্রতিটা module আগেরটার ওপর দাঁড়ানো।
2. **Module 03**-এ lab বানান: এক command-এ Kamailio, rtpengine, database, দুই PBX, নকল provider।
3. প্রতিটা module-এ: পড়ুন, `./lab.sh use NN`, `./lab.sh test NN`, তারপর **নিজে ভাঙুন**।
4. Practice বাদ দেবেন না।

```bash
cd kamailio/labs
./lab.sh up && ./lab.sh db
./lab.sh use 07 && ./lab.sh test 07
```

![শেখার পথ](images/roadmap.svg)

| আপনি | শুরু করুন |
|---|---|
| Linux নতুন | [Linux course](../linux/README.md)-এর Beginner অংশ |
| SIP, PBX নতুন | Module 01 থেকেই, পাশে [Asterisk course](../asterisk/README.md) 01-06 |
| Asterisk জানেন | Module 01 চোখ বুলিয়ে 03 থেকে |
| Kamailio চালান, আটকে গেছেন | [33 Playbook](33-troubleshooting.md), [34 Cheatsheet](34-cheatsheet.md) |

## Module-গুলো

| # | Module | Level |
|---|---|---|
| 01 | [Kamailio কী, কোথায় বসে, কেন লাগে](01-what-is-kamailio.md) | Beginner |
| 02 | [SIP: যেটুকু না জানলে Kamailio শেখা যায় না](02-sip-essentials.md) | Beginner |
| 03 | [Lab বানানো ও Kamailio install](03-lab-and-install.md) | Beginner |
| 04 | [রোজকার চালানো: command, log, চোখে SIP দেখা](04-daily-operations.md) | Beginner |
| 05 | [প্রথম config: Kamailio-কে কথা বলানো](05-first-config.md) | Beginner |
| 06 | [Config-এর ভাষা: variable, শর্ত, লেখা কাটাছেঁড়া](06-config-language.md) | Beginner |
| 07 | [Registrar: দুই ফোনের প্রথম call](07-registrar-first-call.md) | Intermediate |
| 08 | [Transaction ও routing: একসাথে বাজানো, একে একে, না ধরলে voicemail](08-tm-routing.md) | Intermediate |
| 09 | [Database ও password: আসল user](09-database-auth.md) | Intermediate |
| 10 | [সাথে আসা kamailio.cfg: ১১০০ line পড়তে শেখা](10-default-config.md) | Intermediate |
| 11 | [NAT: ঘরের router-এর পেছনের ফোন](11-nat.md) | Intermediate |
| 12 | [rtpengine: কণ্ঠের রাস্তা](12-rtpengine.md) | Intermediate |
| 13 | [Dispatcher: call ভাগ করা ও failover](13-dispatcher.md) | Intermediate |
| 14 | [Trunk ও LCR: দুনিয়ার সাথে জোড়া](14-trunk-lcr.md) | Intermediate |
| 15 | [নিরাপত্তা: আক্রমণ ঠেকানো](15-security.md) | Advanced |
| 16 | [TLS: SIP-এর তালা](16-tls.md) | Advanced |
| 17 | [WebRTC: Browser থেকে call](17-webrtc.md) | Advanced |
| 18 | [Dialog: চলমান call গোনা, সীমা, কাটা](18-dialog.md) | Advanced |
| 19 | [CDR: কে কাকে কতক্ষণ, বিলের হিসাব](19-acc-cdr.md) | Advanced |
| 20 | [Presence ও BLF: সহকর্মী কথায় ব্যস্ত কি না](20-presence-blf.md) | Advanced |
| 21 | [Message ও Push: ঘুমন্ত mobile app-এ call](21-message-push.md) | Advanced |
| 22 | [SIP message বদলানো: header, caller ID, body](22-header-manipulation.md) | Advanced |
| 23 | [নিজের API: "এই call কোথায় যাবে?"](23-http-api.md) | Advanced |
| 24 | [নজরদারি: metrics, log, Homer](24-monitoring.md) | Advanced |
| 25 | [KEMI: routing লিখুন Lua বা Python-এ](25-kemi-lua-python.md) | Expert |
| 26 | [High Availability: এক server মরলেও ফোন চলবে](26-ha.md) | Expert |
| 27 | [Performance: কত call নিতে পারে, মেপে দেখা](27-performance.md) | Expert |
| 28 | [গভীর debug: memory, crash, আটকে যাওয়া](28-debug-memory.md) | Expert |
| 29 | [প্রকল্প: পূর্ণ SBC](29-sbc-project.md) | Expert |
| 30 | [Multi-tenant: এক server-এ অনেক কোম্পানি](30-multitenant.md) | Expert |
| 31 | [IMS, VoLTE ও STIR/SHAKEN: operator-এর দুনিয়া](31-ims-stir-shaken.md) | Expert |
| 32 | [আসল server-এ বসানো, git, upgrade](32-deploy-upgrade.md) | Expert |
| 33 | [সমস্যা সমাধানের playbook](33-troubleshooting.md) | Expert |
| 34 | [Cheatsheet: এক পাতায় সব](34-cheatsheet.md) | সবার জন্য |
| 35 | [Expert হওয়ার পথ: practice, interview, কাজ](35-expert-path.md) | Expert |

## চিহ্ন

| চিহ্ন | মানে |
|---|---|
| ⭐ | খুব জরুরি, মনে রাখুন |
| ⚠️ | সাবধান, এখানে মানুষ ভুল করে |
| ✅ / 🧪 | নিজেকে যাচাই / হাতে করুন |

`172.30.0.x`, `203.0.113.x`, `example.com`, নম্বর ও password সব কাল্পনিক। Lab-এর password আসল server-এ ব্যবহার করবেন না।

## Labs

| Folder | কী |
|---|---|
| [`labs/cfg/`](labs/cfg/) | সব config, module-এর নম্বর দিয়ে |
| [`labs/tests/`](labs/tests/) | প্রতিটা config-এর পরীক্ষা |
| [`labs/tools/`](labs/tools/) | ছোট SIP ফোন, নমুনা API, load test |
| [`labs/web/`](labs/web/) | Browser ফোন |

## সত্যি কথা: কী পরীক্ষা করা, কী নয়

| | |
|---|---|
| ✅ আসল register, call ও কণ্ঠ দিয়ে | `labs/cfg/`-এর সব config, Kamailio 6.1.6 (source থেকে বানানো), rtpengine 11.5, Asterisk 20, Ubuntu 24.04 container-এ |
| ✅ আসল Chrome দিয়ে | WebRTC, দুই দিকে call ও কণ্ঠ |
| ✅ মেপে দেখা | Load ও HA-র সংখ্যা, এক machine-এর ছোট lab-এ |
| ⚠️ নিজে চালানো হয়নি, document থেকে | kamailio.org-এর apt ও RPM install, Let's Encrypt, fail2ban, Homer, Prometheus/Grafana server, দুই network card-এর SBC, STIR/SHAKEN, IMS, CI workflow |
| ⚠️ আসল জিনিস দিয়ে হয়নি | Provider, desk phone, বাসার router, FCM/APNs push। Lab-এ এগুলোর নকল ব্যবহার করা |

তথ্য যাচাই: ডিসেম্বর ২০২৬।
