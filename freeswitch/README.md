# FreeSWITCH: শূন্য থেকে Expert

[⬅ Knowledge Base](../README.md)

FreeSWITCH একটা free, open source voice platform: অফিসের ফোন, call center, conference, browser phone, AI agent, সব এক program-এ। এই course-এ কিছুই না জানা মানুষ থেকে production চালানো engineer পর্যন্ত ধাপে ধাপে। ভাষা সহজ বাংলা, technical শব্দ ইংরেজিতেই।

![শেখার সিঁড়ি](images/roadmap.svg)

**Version:** FreeSWITCH **1.11.5** (ডিসেম্বর ২০২৬) · **OS:** Debian 13/12, Ubuntu 24.04

## কীভাবে পড়বেন

1. একটা VM নিন ([Module 02](02-lab-and-install.md)), internet-এ খুলবেন না।
2. ক্রমে পড়ুন। প্রতিটা command নিজে চালান, নিজে call করে শুনুন।
3. প্রতি module-এর শেষের **Practice** আর **Checkpoint** বাদ দেবেন না।
4. আটকে গেলে [Module 26](26-troubleshooting-playbook.md)-এর ২৫টা সমস্যার তালিকা।
5. Asterisk জানলে আগে [Module 32](32-cheatsheet.md)-এর তুলনা দেখে নিন।

⚠️ আপনার server আগে থেকেই থাকলে সবার আগে [Module 24](24-security.md): ২০২৬-এ 1.11.2 ও তার আগের version-এ মারাত্মক গর্ত ধরা পড়েছে।

## Module তালিকা

| # | Module | Level |
|---|---|---|
| 01 | [FreeSWITCH কী, আর কেন শিখবেন](01-what-is-freeswitch.md) | Beginner |
| 02 | [Lab তৈরি ও Install](02-lab-and-install.md) | Beginner |
| 03 | [Folder, XML config ও fs_cli](03-folders-xml-fs-cli.md) | Beginner |
| 04 | [প্রথম call: দুই ফোন জোড়া](04-first-call.md) | Beginner |
| 05 | [SIP, RTP ও Sofia Profile](05-sip-rtp-sofia.md) | Beginner |
| 06 | [Dialplan-এর ভিত্তি](06-dialplan-basics.md) | Beginner |
| 07 | [Dialplan গভীরে: শর্ত, সময়, failover](07-dialplan-advanced.md) | Intermediate |
| 08 | [Directory: user, group, domain](08-directory-users.md) | Intermediate |
| 09 | [Gateway: provider-এর সাথে বাইরের call](09-gateways-trunks.md) | Intermediate |
| 10 | [IVR: "Sales-এর জন্য ১ চাপুন"](10-ivr.md) | Intermediate |
| 11 | [Voicemail, transfer, park, pickup](11-office-features.md) | Intermediate |
| 12 | [Conference: অনেকজনের meeting](12-conference.md) | Intermediate |
| 13 | [Call center: queue ও agent](13-call-center.md) | Intermediate |
| 14 | [Recording, শব্দের file ও TTS](14-recording-sounds-tts.md) | Intermediate |
| 15 | [CDR: call-এর হিসাব ও report](15-cdr-reports.md) | Intermediate |
| 16 | [NAT, codec ও media-র পথ](16-nat-codec-media.md) | Intermediate |
| 17 | [Lua দিয়ে call চালানো](17-lua.md) | Advanced |
| 18 | [Event Socket (১): বাইরে থেকে FreeSWITCH চালানো](18-event-socket-inbound.md) | Advanced |
| 19 | [Event Socket (২): Python-এ IVR ও dialer](19-event-socket-outbound-dialer.md) | Advanced |
| 20 | [Database: user ও config বাইরে রাখা](20-xml-curl-database.md) | Advanced |
| 21 | [TLS ও SRTP: call গোপন রাখা](21-tls-srtp.md) | Advanced |
| 22 | [WebRTC: browser থেকেই ফোন](22-webrtc.md) | Advanced |
| 23 | [AI কণ্ঠ agent জোড়া](23-ai-voice-agent.md) | Expert |
| 24 | [Security: hacker, toll fraud, ২০২৬-এর গর্ত](24-security.md) | Expert |
| 25 | [Log, SIP trace ও debug](25-logs-and-debugging.md) | Expert |
| 26 | [সমস্যা সমাধানের খাতা: ২৫টা আসল সমস্যা](26-troubleshooting-playbook.md) | Expert |
| 27 | [Performance ও load test](27-performance-load-test.md) | Expert |
| 28 | [High Availability: একটা পড়লেও call চলুক](28-high-availability.md) | Expert |
| 29 | [Monitoring, backup, upgrade, Docker](29-operations.md) | Expert |
| 30 | [FusionPBX, multi-tenant ও বাকি module](30-fusionpbx-multitenant-modules.md) | Expert |
| 31 | [Capstone, interview ও পেশার পথ](31-capstone-and-career.md) | Expert |
| 32 | [Cheatsheet: এক পাতায় সব](32-cheatsheet.md) | সবাই |

## Labs

[`labs/`](labs/README.md)-এ তৈরি config, Python, Lua, webphone, load test আর operations-এর script।

## কী পরীক্ষা করা হয়েছে, কী হয়নি

সৎভাবে জানিয়ে রাখা, যেন কোথায় নিজে বেশি সাবধান হবেন বোঝা যায়।

| পরীক্ষিত (FreeSWITCH 1.11.5, Ubuntu 24.04, আসল call) | পরীক্ষা হয়নি (documentation বা source code থেকে লেখা) |
|---|---|
| Source থেকে build, Docker image | SignalWire token দিয়ে package install |
| Login, call, failover, একসাথে বাজা, voicemail, park, `88` | Desk phone, মোবাইল app, internet পেরোনো NAT |
| IVR, queue, conference, recording, Lua PIN | Email voicemail, video, verto, fax, SMS |
| দুই নকল provider, failover, `limit` | আসল provider বা নম্বর |
| Event Socket: monitor, dialer, IVR, AI bridge (নকল AI) | OpenAI SIP, `mod_audio_stream` |
| JSON CDR, `mod_xml_curl` directory | `mod_xml_curl` dialplan |
| TLS 1.3 + SRTP, Chrome webphone দুই দিকে | TURN, মোবাইল browser |
| চলমান call-এর মাঝে master `kill -9`, call উদ্ধার | keepalived দিয়ে নিজে নিজে বদল |
| `MESSAGE` আক্রমণের পথ বন্ধ (407), fail2ban filter | fail2ban দিয়ে সত্যিকার ban, FusionPBX, RHEL |
| SIPp load test, metrics, backup | Prometheus rule, coturn, nftables সহ পুরো production |

"ফোন" হিসেবে ছিল আরেকটা FreeSWITCH, SIPp আর আসল Chrome।

## সম্পর্কিত course

- [Asterisk Administrator](../asterisk/README.md): অন্য বড় open source PBX
- [১০০টা Voice Freelance Job](../asterisk-jobs/README.md): শেখা জিনিস দিয়ে আসল কাজ
- [Linux Administrator](../linux/README.md) · [Server Hardening](../hardening/README.md) · [Containers](../containers/README.md)
