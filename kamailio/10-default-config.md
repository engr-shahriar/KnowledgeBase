# Module 10: সাথে আসা kamailio.cfg: ১১০০ line পড়তে শেখা

[⬅ পূর্ববর্তী: Database ও password](09-database-auth.md) | [Course home](README.md) | [পরবর্তী: NAT ➡](11-nat.md)

**Level:** Intermediate · **সময়:** ৪ ঘণ্টা

---

Install করলে একটা তৈরি config আসে। বহু server এটা দিয়েই চলে, আর চাকরির interview-তে এটাই দেখায়।

## 10.1 Feature = switch

Config-এ সব লেখা আছে, কিন্তু বন্ধ। `#!define WITH_...` দিলে চালু।

| Switch | চালু হয় | আর কী লাগে |
|---|---|---|
| `WITH_MYSQL` | Database | `kamailio-mysql-modules` |
| `WITH_AUTH` | Password | MYSQL |
| `WITH_IPAUTH` | বিশ্বস্ত IP | AUTH, `address` table |
| `WITH_USRLOCDB` | Register তালিকা DB-তে | MYSQL |
| `WITH_NAT` | NAT + media relay | rtpproxy বা rtpengine |
| `WITH_RTPENGINE` | rtpproxy-র বদলে rtpengine | NAT |
| `WITH_NATSIPPING` | SIP OPTIONS দিয়ে NAT খোলা রাখা | NAT |
| `WITH_RTPRELAY` | কণ্ঠ সবসময় relay দিয়ে | NAT |
| `WITH_TLS` | TLS | `tls.cfg` |
| `WITH_ANTIFLOOD` | pike + ban | |
| `WITH_PSTN` | বাইরের নম্বর gateway-তে | `pstn.gw_ip` |
| `WITH_VOICEMAIL` | না ধরলে voicemail server | `voicemail.srv_ip` |
| `WITH_MULTIDOMAIN` | অনেক domain | `domain` table |
| `WITH_PRESENCE` | BLF | MYSQL |
| `WITH_ACCDB` | হিসাব DB-তে | বাড়তি column |
| `WITH_JSONRPC` | HTTP দিয়ে আদেশ | |
| `WITH_DEBUG` | কোন line চলল, সব log | শুধু পরীক্ষায় |

---

## 10.2 ⭐ মূল file-এ হাত দেবেন না

মূল file শুরুতেই পাশের `kamailio-local.cfg` খোঁজে। নিজের সব সেখানে:

```cfg
# kamailio.cfg-এর পাশে "kamailio-local.cfg" নামে রাখুন। মূল file-এ হাত না দিয়েই feature চালু হয়।
# এখানে NAT বন্ধ: default file-এ rtpengine-এর ঠিকানা 127.0.0.1 লেখা, lab-এ সে আলাদা container-এ
#!define WITH_MYSQL
#!define WITH_AUTH
#!define WITH_USRLOCDB
#!define WITH_ANTIFLOOD
#!define DBURL "mysql://kamailio:kamailiorw@172.30.0.8/kamailio"
listen=udp:172.30.0.5:5060
alias="lab.test"
```

তাহলে upgrade-এ মূল file বদলালেও আপনার কাজ থাকে, আর কী বদলেছেন এক নজরে দেখা যায়।

⚠️ সীমা: যা `#!define` বা global setting নয়, তা এখান থেকে বদলায় না। যেমন rtpengine-এর ঠিকানা মূল file-এ `127.0.0.1:2223` লেখা; rtpengine অন্য server-এ থাকলে মূল file-ই ছুঁতে হয়।

```bash
./lab.sh use 10
./lab.sh test 10          # kamctl add দিয়ে 2001, 2002 বানিয়ে call
```

---

## 10.3 ভেতরের পথ

![Default config-এর পথ](images/default-flow.svg)

| Route | কাজ | আমাদের কোন module |
|---|---|---|
| `REQINIT` | ban, pike, scanner, Max-Forwards, sanity | 08, 15 |
| `NATDETECT` | ফোন NAT-এ? | 11 |
| `WITHINDLG` | চলমান call | 08 |
| `AUTH` | IP বা password | 09 |
| `SIPOUT` | অন্যের domain | |
| `PRESENCE` | SUBSCRIBE, PUBLISH | 20 |
| `REGISTRAR` | `save()` | 07 |
| `PSTN` | `+` বা `00` নম্বর gateway-তে | 14 |
| `LOCATION` | alias, তারপর `lookup()` | 07 |
| `RELAY` | তিনটা `t_on_...` জুড়ে `t_relay()` | 08 |
| `NATMANAGE` | rtpengine-কে ডাকা | 12 |
| `TOVOICEMAIL` | না পেলে | 08 |

### পড়ার কৌশল

1. আগে শুধু `request_route { }` পড়ুন, ১০টা `route(...)` ডাক
2. একটা REGISTER মাথায় নিয়ে আঙুল দিয়ে পথ ধরুন, কোথায় `exit`?
3. তারপর একটা INVITE
4. যে `#!ifdef` বন্ধ, তার ভেতরটা বাদ দিন

কোন line সত্যি চালু, দেখতে:

```bash
kamcmd core.ppdefines | grep WITH_
```

---

## 10.4 নিজে লিখব, না default?

| Default ভালো | নিজের ভালো |
|---|---|
| সাধারণ registrar | Load balancer, SBC, trunk router |
| দ্রুত শুরু | কম line মানে কম ভুল, আপনি প্রতিটা বোঝেন |
| ফোন সরাসরি Kamailio-তে | শুধু server আর server |

এই course-এর SBC মাত্র প্রায় ১১০ line। Load balancer-এ ১১০০ line-এর default ব্যবহার মানে এমন ১০০০ line, যা আপনার দরকার নেই কিন্তু ভাঙতে পারে।

⚠️ Default-এ flag নম্বর লেখা থাকে (`FLT_ACC 1`, `FLT_NATS 5`)। নিজের নতুন flag-এ অন্য নম্বর নিন।

---

## ✅ Checkpoint

- [ ] `kamailio-local.cfg` দিয়ে password চালু করেছি
- [ ] REGISTER-এর পথ মুখে বলতে পারি
- [ ] কখন default নেব না জানি

## 🧪 Practice

1. `WITH_MULTIDOMAIN` চালু করুন। কোন `modparam` নতুন চালু হলো?
2. `WITH_DEBUG` চালু করে একটা call: log-এ config-এর line নম্বর ধরে পথটা মিলিয়ে নিন। শেষে বন্ধ করুন।

---

[⬅ পূর্ববর্তী: Database ও password](09-database-auth.md) | [Course home](README.md) | [পরবর্তী: NAT ➡](11-nat.md)
