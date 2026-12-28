# Module 27: Performance ও load test

[⬅ পূর্ববর্তী: সমস্যা সমাধানের খাতা](26-troubleshooting-playbook.md) | [Course home](README.md) | [পরবর্তী: High Availability ➡](28-high-availability.md)

**Level:** Expert · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![কোথায় CPU যায়](images/perf.svg)

## 27.1 কত call পারবে?

"FreeSWITCH কত call নেয়"-এর উত্তর: **কী কাজ করাচ্ছেন** তার উপর।

| কাজ | তুলনামূলক CPU |
|---|---|
| Bypass media | প্রায় শূন্য |
| একই codec, শুধু জোড়া | ১ গুণ |
| Recording সহ | একটু বেশি + **disk** |
| PCMU ↔ PCMA | একটু বেশি |
| OPUS ↔ PCMU, G729 | অনেক গুণ |
| Conference | প্রতি জনে, codec-এর উপর |
| Video mix | অনেক, অনেক |

🔴 কোনো website-এর সংখ্যা বিশ্বাস করবেন না, নিজেরটা মাপুন।

## 27.2 সীমা

`switch.conf.xml`:

```xml
<param name="max-sessions" value="1000"/>
<param name="sessions-per-second" value="30"/>
<param name="rtp-start-port" value="16384"/>
<param name="rtp-end-port" value="32768"/>
```

- এক সাধারণ call = **২ session**। মানে 1000 = ৫০০ call
- প্রতি leg-এ ২টা port (RTP, RTCP)

সীমা পেরোলে log-এ `Over Session Rate of 30!` আর নতুন call 503 পায়। চলমান অবস্থায় বাড়ানো:

```bash
fs_cli -x 'fsctl max_sessions 2000'
fs_cli -x 'fsctl sps 60'
```

⭐ সীমা শত্রু নয়, seat belt। Server ৫০০ call-এ হাঁপালে ৫০১তম-কে "না" বলা সবার কণ্ঠ ভাঙার চেয়ে ভালো।

## 27.3 SIPp দিয়ে মাপা

```bash
apt install -y sip-tester
cd labs/sipp
sipp 192.168.1.10 -sf register-call.xml -s 7001 -au 1001 -ap 'PASSWORD' -r 5 -l 50 -m 200
```

| Option | মানে |
|---|---|
| `-s 7001` | কোন নম্বর (echo) |
| `-r 5` | সেকেন্ডে ৫ call |
| `-l 50` | একসাথে সর্বোচ্চ ৫০ |
| `-m 200` | মোট ২০০, তারপর থামো |

Scenario নিজে login-এর উত্তর দেয়, ৫ সেকেন্ড কথা বলে, রাখে।

⚠️ **নিজের lab server-এ**, অন্য machine থেকে। Provider-এর দিকে কখনো নয়।

আমাদের ৪ core-এর ছোট VM-এ যা পেয়েছি (SIPp signalling, call-এ media প্রায় ছিল না, তাই এটা আপনার server-এর ক্ষমতা নয়, শুধু নমুনা):

| পরীক্ষা | ফল |
|---|---|
| ১০ cps, একসাথে ৫১ | ২০০/২০০ সফল, CPU ~২%, RAM ~২০০ MB |
| ৬০ cps, default সীমা ৩০ | ২০০-র ৮৪টা ব্যর্থ, log-এ `Over Session Rate of 30!` |

## 27.4 ঠিক নিয়মে মাপা

1. আসল কাজের মতো call: একই codec, recording, আসল RTP
2. ধাপে ধাপে বাড়ান: ৫০, ১০০, ২০০... প্রতি ধাপে ৫ মিনিট
3. প্রতি ধাপে দেখুন:

```bash
fs_cli -x status
top -H -p "$(pidof freeswitch)"
iostat -x 5
```

4. ⭐ একই সময়ে **নিজে একটা call করে কান পাতুন**। কণ্ঠ ভাঙা শুরু যেখানে, সেটাই আসল সীমা
5. সেই সংখ্যার **৬০%** পর্যন্ত production-এ

Idle CPU ৪০%-এর নিচে নামলে সাবধান: কণ্ঠ প্রতি ২০ ms-এ চায়, গড় CPU ঠিক থাকলেও এক মুহূর্তের দেরিতে কাটা শোনায়।

## 27.5 দ্রুত করার তালিকা, কাজের ক্রমে

| করুন | লাভ |
|---|---|
| ⭐ দুই দিকে এক codec | সবচেয়ে বড় |
| Log level `notice`/`warning` | Disk ও CPU |
| Recording আলাদা SSD/NVMe-তে, WAV-এ | শব্দ কাটা বন্ধ |
| `mod_cdr_csv` + `json_cdr` একসাথে নয় | |
| অব্যবহৃত module বাদ | RAM |
| `/var/lib/freeswitch/db` tmpfs-এ, বা PostgreSQL | অনেক registration হলে |
| `presence` না লাগলে `manage-presence=false` | অনেক BLF হলে বড় লাভ |
| Physical/dedicated CPU, "burstable" নয় | Cloud-এ রহস্যময় শব্দ কাটা |

systemd (package-এ আগে থেকেই আছে, দেখুন `systemctl cat freeswitch`):

```ini
LimitNOFILE=100000
LimitRTPRIO=infinity
```

RTP packet kernel-এ হারায়? `nstat -az UdpRcvbufErrors`। শূন্য না হলে:

```bash
sysctl -w net.core.rmem_max=16777216
```

## 27.6 একটায় না কুলালে

![বড় করা: আগে লম্বা, পরে চওড়া](images/scale.svg)

| ধাপ | কী |
|---|---|
| ১ | বড় CPU, codec ঠিক |
| ২ | কাজ ভাগ: conference আলাদা server, recording আলাদা |
| ⭐ ৩ | সামনে **Kamailio**, পেছনে কয়েকটা FreeSWITCH |

Kamailio registration ধরে আর call ভাগ করে দেয়, FreeSWITCH শুধু কণ্ঠ আর logic। একটা FreeSWITCH পড়লে বাকিরা চলে। [Asterisk jobs course](../asterisk-jobs/README.md)-এর Module 17-এ (Job 93) ঠিক এই গঠন আছে।

`mod_distributor` দিয়ে FreeSWITCH নিজেও কয়েকটা gateway-তে ভাগ করতে পারে:

```xml
<action application="bridge" data="sofia/gateway/${distributor(providers)}/88$1"/>
```

## Practice

1. `7001`-এ ৫, ১০, ২০ cps; তিনটার CPU লিখে গ্রাফ আঁকুন।
2. `sessions-per-second` ৫ করে ১০ cps চালান, log-এ কী আসে।
3. একই পরীক্ষা `7300`-এ (recording), `iostat` পাশে।

**Checkpoint:** 1000 `max-sessions` মানে কতগুলো সাধারণ call, আর কেন?

---

[⬅ পূর্ববর্তী: সমস্যা সমাধানের খাতা](26-troubleshooting-playbook.md) | [Course home](README.md) | [পরবর্তী: High Availability ➡](28-high-availability.md)
