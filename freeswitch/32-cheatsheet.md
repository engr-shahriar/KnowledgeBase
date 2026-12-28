# Module 32: Cheatsheet: এক পাতায় সব

[⬅ পূর্ববর্তী: Capstone](31-capstone-and-career.md) | [Course home](README.md)

**Level:** সবাই · **সময়:** হাতের কাছে রাখুন · **Hands-on:** হ্যাঁ

---

![Port ও পথের মানচিত্র](images/cheat.svg)

## 32.1 রোজকার command

| কাজ | `fs_cli -x '...'` |
|---|---|
| অবস্থা | `status` |
| SIP দরজা, gateway | `sofia status` |
| Login করা ফোন | `show registrations` |
| চলমান call | `show calls`, `show channels` |
| Config আবার পড়ো | `reloadxml` (⚠️ `[Success]` দেখুন) |
| ACL | `reloadacl` |
| Certificate | `reloadcert` |
| নতুন gateway | `sofia profile external rescan` |
| বদলানো gateway | `sofia profile external killgw NAME`, তারপর `rescan` |
| Profile restart | `sofia profile internal restart` |
| Call কাটো | `uuid_kill UUID` |
| Call পাঠাও | `uuid_transfer UUID 1002 XML default` |
| Call বানাও | `originate user/1001 1002 XML default` |
| সব variable | `uuid_dump UUID` |
| Trace | `sofia global siptrace on` / `off` |
| নতুন call বন্ধ | `fsctl pause` / `fsctl resume` |
| Regex পরীক্ষা | `regex 01711223344\|^(01\d{9})$\|$1` |

## 32.2 Port

| Port | কী | বাইরে? |
|---|---|---|
| 5060 udp/tcp | internal | সাবধানে |
| 5061 tcp | internal TLS | হ্যাঁ |
| 5080 | external | শুধু provider |
| 5081 tcp | external TLS | শুধু provider |
| 5066 | ws | না |
| 7443 | wss | হ্যাঁ, বা nginx |
| 8021 | Event Socket | 🔴 কখনো না |
| 8081/8082 | verto | না লাগলে বন্ধ |
| 16384-32768 udp | RTP | হ্যাঁ |

## 32.3 Vanilla ও course-এর নম্বর

| নম্বর | কী |
|---|---|
| 1000-1019 | User |
| 2000, 2001, 2002 | Sales, support, billing group |
| 3000-3399, 35xx | Conference |
| 4000, `*98` | Voicemail |
| 5000 | Demo IVR |
| 6000, 6001-6099 | Park |
| 9196, 9664 | Echo, music |
| `**` + ext, `*8` | Pickup |
| `88` + ext, 779 | আড়ি পাতা (বদলান!) |
| **7000, 7001, 7002** | Hello, echo, info |
| **7010** | অফিসের সময় |
| **7020, 7021** | Failover, একসাথে |
| **7100** | IVR |
| **7200, 7210, 7211** | Queue, agent login, logout |
| **7300** | Recording |
| **7400** | Lua PIN |
| **7500, 7700** | Python IVR, AI bridge |
| **7600** | Conference (PIN 4321, `#` নয়) |

## 32.4 Bridge-এর ভাষা

| লেখা | মানে |
|---|---|
| `user/1001@domain` | Directory-র user |
| `sofia/gateway/provider1/88017...` | Provider দিয়ে |
| `sofia/internal/1001%domain` | Register করা contact, directory ছাড়া |
| `sofia/external/100@203.0.113.5` | সরাসরি IP-তে |
| `loopback/7010/default` | Dialplan-এর ভেতর দিয়ে |
| `group/sales@domain` | Group |
| `a,b` | একসাথে (প্রতি user-এর এক ফোন) |
| `a\|b` | একের পর এক |
| `a:_:b` | একসাথে, সবার সব ফোন |
| `{x=1}` | পুরো call-এ |
| `[x=1]` | শুধু এই leg-এ |

## 32.5 সবচেয়ে কাজের variable

| Variable | কাজ |
|---|---|
| `hangup_after_bridge=true` | কথা শেষে caller-ও শেষ |
| `continue_on_fail=true` | ব্যর্থ হলে পরের line |
| `call_timeout=20` / `originate_timeout` | কতক্ষণ বাজবে |
| `ignore_early_media=true` | Provider-এর রিং শব্দ বাদ |
| `effective_caller_id_number` | কী নম্বর দেখাবে |
| `absolute_codec_string=PCMA` | শুধু এই codec |
| `rtp_secure_media=mandatory` | SRTP ছাড়া নয় |
| `sip_auth_username` | যাচাই করা user |
| `originate_disposition` | Bridge-এর ফল |
| `RECORD_STEREO=true` | দুই কানে দুজন |
| `sip_h_X-Name` | নিজের SIP header পাঠাও |

## 32.6 Asterisk জানা লোকের জন্য

| Asterisk | FreeSWITCH |
|---|---|
| `extensions.conf` | `dialplan/default/*.xml` |
| `pjsip.conf` endpoint | `directory/default/1001.xml` |
| `pjsip.conf` transport | `sip_profiles/internal.xml` |
| Trunk | `sip_profiles/external/x.xml` gateway |
| `exten => _01XXXXXXXXX` | `expression="^(01\d{9})$"` |
| `${EXTEN}` | `${destination_number}` বা `$1` |
| `${CALLERID(num)}` | `${caller_id_number}` |
| `Dial(PJSIP/1001,20)` | `call_timeout=20` + `bridge user/1001` |
| `Dial(A&B)` | `bridge A:_:B` |
| `${DIALSTATUS}` | `${originate_disposition}` |
| `Playback()` / `Read()` | `playback` / `play_and_get_digits` |
| `Goto()` | `transfer` |
| `Gosub()` | `execute_extension` |
| `Set(__x=1)` | `export` |
| `Queue()` | `callcenter` |
| `ConfBridge()` | `conference` |
| `MixMonitor()` | `record_session` |
| AMI | Inbound Event Socket |
| AGI / ARI | Outbound Event Socket |
| `asterisk -rvvv` | `fs_cli` |
| `core reload` | `reloadxml` |
| `rtp set debug on` | `uuid_debug_media UUID both on` |

⚠️ সবচেয়ে বড় মনের বদল: Asterisk line ধরে ধরে **চালায়**। FreeSWITCH আগে **পুরো তালিকা বানায়**, তারপর চালায়।

## 32.7 নতুন server-এর ১৫ টিক

- [ ] Version 1.11.3 বা নতুন
- [ ] `default_password` বদলানো, প্রতি user আলাদা
- [ ] `ClueCon` বদলানো, 8021 শুধু 127.0.0.1
- [ ] অব্যবহৃত user ও module বাদ
- [ ] `public`-এ outbound নেই, `public_extensions` মোছা
- [ ] `88`, `779` supervisor-এর জন্য
- [ ] আন্তর্জাতিক বন্ধ বা সীমিত, `limit`, provider-এ দৈনিক সীমা
- [ ] Firewall: 5080 শুধু provider
- [ ] fail2ban, course-এর filter, `fail2ban-regex` দিয়ে প্রমাণ
- [ ] ২০২৬-এর ICE ও RTP variable
- [ ] `ext-rtp-ip` ঠিক, বাইরে থেকে দুই দিকে শব্দ
- [ ] Timezone `Asia/Dhaka`
- [ ] Log level `notice`, log rotate
- [ ] Backup অন্য জায়গায়, restore পরীক্ষিত
- [ ] Gateway ও fraud-এর alert

## Practice

নিজের একটা server-এ 32.7 ধরে টিক দিন। ফাঁকা ঘরগুলোই আপনার পরের কাজ।

---

[⬅ পূর্ববর্তী: Capstone](31-capstone-and-career.md) | [Course home](README.md)
