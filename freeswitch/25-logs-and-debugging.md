# Module 25: Log, SIP trace ও debug

[⬅ পূর্ববর্তী: Security](24-security.md) | [Course home](README.md) | [পরবর্তী: সমস্যা সমাধানের খাতা ➡](26-troubleshooting-playbook.md)

**Level:** Expert · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![কোথায় দেখবেন](images/debug-map.svg)

## 25.1 Log-এর level

| Level | নাম | কখন |
|---|---|---|
| 0 | CONSOLE | |
| 3 | ERR | 🔴 সবসময় দেখুন |
| 4 | WARNING | ভুল password এখানে |
| 5 | NOTICE | Call শুরু, শেষ |
| 6 | INFO | |
| ⭐ 7 | DEBUG | Dialplan-এর প্রতিটা ধাপ, শুধু debug-এর সময় |

```bash
fs_cli -x 'fsctl loglevel 7'
fs_cli -x 'fsctl loglevel notice'
```

Server-এর log level (উপরের) আর আপনার পর্দার level (`/log 7`) আলাদা। Server-এ কম থাকলে পর্দায় বেশি চাইলেও আসবে না।

Module ধরে, `logfile.conf.xml`-এ:

```xml
<map name="all" value="console,info,notice,warning,err,crit,alert"/>
<map name="mod_callcenter" value="debug"/>
```

⚠️ Production-এ সবসময় DEBUG রাখলে disk ভরে, আর log-এ নম্বর/PIN থেকে যায়।

## 25.2 একটা call-এর পুরো গল্প

⭐ প্রতিটা line-এর শুরুতে সেই leg-এর UUID থাকে। তাই:

```bash
grep -a 'Processing' /var/log/freeswitch/freeswitch.log | tail -5
grep -a 'a33f482c-01c4' /var/log/freeswitch/freeswitch.log | less
```

`-a` লাগে, কারণ log-এ মাঝে মাঝে এমন অক্ষর থাকে যে grep একে binary ভাবে।

যে line গুলো খুঁজবেন, ক্রমে:

```
New Channel sofia/internal/1001@... [uuid]
Processing Extension 1001 <1001>->1002 in context default
Dialplan: ... Regex (PASS) [Local_Extension] ...
EXECUTE ... bridge(user/1002@192.168.1.10)
Ring-Ready sofia/internal/1002...
Channel [...] has been answered
Hangup sofia/internal/1001... [NORMAL_CLEARING]
```

গল্পটা যেখানে থামে, সমস্যা সেখানেই।

B-leg-এর UUID পেতে: A-র লেখার মধ্যে `New Channel` line, বা `uuid_dump`-এ `other_leg_unique_id`।

## 25.3 SIP দেখা

**সবচেয়ে আরামের: sngrep**

```bash
apt install -y sngrep
sngrep port 5060 or port 5080
```

Call-এর তালিকা, Enter চাপলে ধাপের ছবি, F2 তে save।

**FreeSWITCH-এর ভেতর থেকে** (TLS call-ও খোলা দেখা যায়, sngrep পারে না):

```bash
fs_cli -x 'sofia global siptrace on'
fs_cli -x 'sofia global siptrace off'
fs_cli -x 'sofia loglevel all 9'
fs_cli -x 'sofia loglevel all 0'
```

**পরে দেখার জন্য রেখে দেওয়া:**

```bash
tcpdump -ni any -s0 -w /tmp/call.pcap -G 60 -W 1 'port 5060 or port 5080 or udp portrange 16384-32768'
```

৬০ সেকেন্ডে নিজেই থামে। Wireshark-এ **Telephony → VoIP Calls → Play Streams**: কণ্ঠ শোনা যায়। ⚠️ মানে pcap file-এ মানুষের কথা আছে, যেখানে সেখানে পাঠাবেন না।

## 25.4 চলমান call মাপা

```bash
fs_cli -x 'uuid_dump <uuid>' | grep -E 'codec|remote_media|rtp_use|hangup|sip_call_id'
fs_cli -x 'show channels as json'
fs_cli -x 'uuid_debug_media <uuid> both on'
```

`uuid_debug_media` প্রতিটা RTP packet log-এ লেখে (seq, port, IP)। এক দিকে শব্দ না এলে: read (`R`) আছে, write (`W`) নেই, নাকি উল্টো? ৫ সেকেন্ড চালিয়ে `off`।

মান, call শেষে CDR-এ:

| Variable | মানে |
|---|---|
| `rtp_audio_in_mos` | ৫-এর কাছে ভালো |
| `rtp_audio_in_skip_packet_count` | হারানো |
| `rtp_audio_in_jitter_max_variance` | আসার সময়ের ওঠানামা |

Jitter বেশি হলে: `<action application="set" data="jitterbuffer_msec=60:200:20"/>` (answer-এর আগে)।

## 25.5 FreeSWITCH নিজে পড়ে গেলে

```bash
journalctl -u freeswitch -n 50
coredumpctl list freeswitch
```

Core থাকলে:

```bash
coredumpctl debug freeswitch
```

gdb-তে `bt full` আর `thread apply all bt`। GitHub issue করলে এই output, version (`fs_cli -x version`), আর কীভাবে ঘটাবেন, এই তিনটা দিন। তার আগে ওখানে password/নম্বর মুছুন।

CPU ১০০% কিন্তু call কম? কোন thread:

```bash
top -H -p "$(pidof freeswitch)"
```

প্রায়ই `session:ready()` ছাড়া Lua loop ([Module 17](17-lua.md))।

## 25.6 দ্রুত তালিকা

| প্রশ্ন | Command |
|---|---|
| বেঁচে আছে? | `status` |
| দরজা খোলা? | `sofia status` |
| ফোন login? | `sofia status profile internal reg 1001` |
| কোথায় খুঁজবে? | `sofia_contact */1001@domain` |
| User চেনে? | `user_exists id 1001 domain` |
| Dialplan মেলে? | `/log 7`, `Regex (PASS)` |
| Gateway? | `sofia status gateway provider1` |
| IP চেনে? | `acl 203.0.113.10 providers` |
| Codec? | `show codec` |
| সময় ঠিক? | `strftime` |

## Practice

1. ভুল password, নেই এমন নম্বর, codec না মেলা: তিনটা ভুল call করে log-এর আসল line তিনটা খাতায় লিখুন।
2. একটা pcap ধরে Wireshark-এ নিজের কণ্ঠ শুনুন। তারপর TLS+SRTP call-এ একই চেষ্টা।

**Checkpoint:** UUID ধরে একটা call-এর শুরু থেকে শেষ log থেকে বের করতে পারেন।

---

[⬅ পূর্ববর্তী: Security](24-security.md) | [Course home](README.md) | [পরবর্তী: সমস্যা সমাধানের খাতা ➡](26-troubleshooting-playbook.md)
