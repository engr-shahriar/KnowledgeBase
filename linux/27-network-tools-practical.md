# Module 27: Network Tool হাতে-কলমে: traceroute, mtr, tcpdump, Wireshark (UDP, SIP, RTP সহ)

[⬅ পূর্ববর্তী: Expert Path ও Cheat Sheet](26-expert-path-and-cheatsheet.md) | [Course home](README.md)

**Level:** Intermediate → Expert · **সময়:** ৬–৮ ঘণ্টা · **Hands-on:** হ্যাঁ (নিরাপদ lab সহ)

[Module 15](15-networking-fundamentals.md)-এ tool-গুলোর সাথে পরিচয় হয়েছে। এখানে শিখবেন **কোন সমস্যায় কোনটা, কোন option দিয়ে, আর output পড়ে কী সিদ্ধান্ত**। শেষে ১২টা বাস্তব case। Lab case-গুলোর output আসল, এই module-এর lab থেকে নেওয়া (লম্বা line কোথাও ছোট করা)।

---

## 27.1 কোন প্রশ্নে কোন tool ⭐

| প্রশ্ন | Tool | Section |
|---|---|---|
| Host বেঁচে আছে? দেরি কত? | `ping` | 27.3 |
| পথটা কোন কোন router দিয়ে? কোথায় থামছে? | `traceroute` | 27.4 |
| কোন hop-এ loss বা দেরি **শুরু** হচ্ছে? | `mtr` | 27.5 |
| Port খোলা, বন্ধ, নাকি firewall-এ আটকানো? | `nc`, `nmap` | 27.6 |
| Packet কি আদৌ এসেছে? কী ছিল ভেতরে? | `tcpdump` | 27.7 |
| পুরো আলাপ চোখে দেখা, graph, কণ্ঠ শোনা | Wireshark | 27.8 |
| Server-এ বসেই pcap থেকে হিসাব | `tshark` | 27.9 |
| Line-এ আসলে কত Mbps যায়, UDP-তে loss কত? | `iperf3` | 27.10 |
| SIP call-এর ladder terminal-এ | `sngrep` | [Asterisk 29](../asterisk/29-sngrep.md) |

**দুই দলে ভাগ করে মনে রাখুন:** `ping`, `traceroute`, `mtr`, `nmap`, `iperf3` **নিজে packet পাঠায়** (প্রশ্ন করে)। `tcpdump`, Wireshark, `tshark`, `sngrep` **শুধু শোনে** (CCTV)। বেশির ভাগ সমস্যায় দুটোই লাগে: এক পাশ থেকে পাঠান, অন্য পাশে শুনুন।

### Install

```bash
# 🟠 Debian/Ubuntu
sudo apt install -y traceroute mtr-tiny tcpdump tshark nmap iperf3 netcat-openbsd dnsutils iputils-arping ethtool
# 🔴 RHEL/Rocky/Alma  (tshark আসে wireshark-cli-তে)
sudo dnf install -y traceroute mtr tcpdump wireshark-cli nmap iperf3 nmap-ncat bind-utils iputils ethtool
```

⚠️ **অনুমতি:** `nmap` ও packet capture শুধু নিজের বা লিখিত অনুমতি পাওয়া network-এ। Capture-এ password, call, ব্যক্তিগত তথ্য থাকতে পারে: কাজ শেষে মুছুন।

---

## 27.2 Lab: এক machine-এর ভেতরে ফোন, দুই router আর PBX

[`labs/nettools/`](labs/nettools/)-এ দুটো file: `lab.sh` network বানায় ও ইচ্ছা করে সমস্যা ঢোকায়, `voip.py` সত্যিকারের SIP + RTP call করে। আসল network-এ হাত পড়ে না।

```
phone 192.168.10.51 ── r1 ──(10.0.12.0/30)── r2 ── pbx 203.0.113.10
               .1 ┘      .1             .2      └ .1   (SIP 5060, HTTP 8080)
```

```bash
sudo apt install -y nftables python3      # lab-এর জন্য (🔴 dnf-এও একই নাম)
cd linux/labs/nettools
sudo bash lab.sh up
sudo bash lab.sh call --dtmf 12
```

```
--> REGISTER
  <-- SIP/2.0 401 Unauthorized
--> REGISTER (password সহ)
  <-- SIP/2.0 200 OK
--> INVITE 600 (559 byte)
  <-- SIP/2.0 100 Trying
  <-- SIP/2.0 180 Ringing
  <-- SIP/2.0 200 OK
--> BYE
  <-- SIP/2.0 200 OK
ফোন: পাঠিয়েছি 250, পেয়েছি 251 RTP
```

| Command | কাজ |
|---|---|
| `lab.sh on phone <command>` | ফোনের ভেতর থেকে command চালাও (`r1`, `r2`, `pbx`-ও হয়) |
| `lab.sh call --to 404` / `--to 486` | ভুল নম্বর / ব্যস্ত নম্বর |
| `lab.sh fault <নাম>` | সমস্যা চালু: `loss oneway reject drop mtu frag dscp pbxdown` |
| `lab.sh clear` | সমস্যা সরাও |
| `lab.sh down` | সব বন্ধ |

💡 Capture-এর জন্য দুটো terminal রাখুন: একটায় `tcpdump`, অন্যটায় `call`। প্রথম 401 ভুল নয়, SIP এভাবেই password চায় ([Asterisk 04](../asterisk/04-sip-and-rtp-fundamentals.md))।

---

## 27.3 `ping`: সবচেয়ে সহজ, সবচেয়ে ভুল বোঝা

```bash
ping -c 20 -i 0.2 203.0.113.10            # ২০টা, ০.২ সেকেন্ড পরপর: loss ও জিটারের ধারণা
ping -c 3 -M do -s 1472 203.0.113.10      # ১৫০০ byte-এর packet, টুকরো করা নিষেধ → MTU পরীক্ষা
ping -c 50 -i 0.02 -s 172 -Q 0xb8 203.0.113.10   # RTP-র মতো আকার, হার ও QoS চিহ্ন (root ছাড়া ছোট -i নাও চলতে পারে)
```

| Option | মানে |
|---|---|
| `-c` | কয়টা |
| `-i` | কত সেকেন্ড পরপর |
| `-s` | ভেতরের data (IP + ICMP header আরও ২৮ byte: 1472 + 28 = 1500) |
| `-M do` | Don't Fragment |
| `-Q` | ToS/DSCP byte (`0xb8` = EF, কণ্ঠের চিহ্ন) |

| শেষ লাইন | মানে |
|---|---|
| `min/avg/max/mdev` | `mdev` বড় = দেরি ওঠানামা করছে, কণ্ঠের জন্য খারাপ |
| `ttl=62` | Linux ৬৪ দিয়ে শুরু করে, তাই মাঝে ২টা router |

⚠️ ping বন্ধ মানে host মৃত নয় (ICMP আটকানো থাকতে পারে)। ping চলা মানেও service ঠিক নয়: **ping ICMP, আপনার SIP হলো UDP 5060**। তাই একই protocol ও port দিয়ে পরীক্ষা করুন।

---

## 27.4 `traceroute` গভীরভাবে ⭐

### কীভাবে কাজ করে

প্রতিটা packet-এ TTL নামের একটা গণনা থাকে। প্রতি router ১ কমায়; শূন্য হলে packet ফেলে দিয়ে জানায় "ICMP time exceeded"। traceroute এটাই কাজে লাগায়:

```
TTL=1 ─► r1 ✗ "সময় শেষ"  → hop 1 = r1
TTL=2 ─► r1 ─► r2 ✗        → hop 2 = r2
TTL=3 ─► r1 ─► r2 ─► pbx   → পৌঁছে গেছে, শেষ
```

```bash
sudo bash lab.sh on phone traceroute -n 203.0.113.10
```

```
traceroute to 203.0.113.10 (203.0.113.10), 30 hops max, 60 byte packets
 1  192.168.10.1  0.025 ms  0.026 ms  0.025 ms
 2  10.0.12.2  0.044 ms  0.032 ms  0.035 ms
 3  203.0.113.10  0.113 ms  0.056 ms  0.036 ms
```

প্রতি hop-এ ৩ বার চেষ্টা, তাই ৩টা সময়। এই সময় **যাওয়া-আসা মিলিয়ে**, আর শুধু ওই hop পর্যন্ত।

### কোন protocol দিয়ে খুঁজবেন ⭐

Firewall এক protocol আটকায়, আরেকটা ছাড়ে। তাই traceroute তিন রকমে চালান:

| Command | কী পাঠায় | কখন |
|---|---|---|
| `traceroute -n HOST` | UDP, port 33434 থেকে বাড়তে থাকে | Linux-এর default |
| `sudo traceroute -n -I HOST` | ICMP echo (Windows-এর `tracert`-ও এটা) | UDP আটকানো থাকলে |
| `sudo traceroute -n -T -p 443 HOST` | TCP SYN | ⭐ ওয়েব/SSH/SIP-TLS: firewall-এর খোলা port দিয়ে |
| `sudo traceroute -n -U -p 5060 HOST` | UDP, সবসময় 5060-এ | ⭐ SIP-এর পথ |

| Option | মানে |
|---|---|
| `-n` | নাম খোঁজো না (অনেক দ্রুত) |
| `-q 1` | প্রতি hop-এ ১ বার |
| `-m 15` | সর্বোচ্চ ১৫ hop |
| `-w 2` | ২ সেকেন্ড অপেক্ষা |
| `-i eth1` / `-s IP` | কোন interface / কোন source IP থেকে (একাধিক line থাকলে) |
| `--mtu` | ⭐ পথের কোথায় MTU কমেছে |

### Output-এর চিহ্ন

| দেখলেন | মানে |
|---|---|
| `* * *` মাঝখানে, পরে আবার hop আসে | ওই router উত্তর দেয় না। **সমস্যা নয়** |
| `* * *` শুরু হয়ে শেষ পর্যন্ত | হয় ওখানে আটকেছে, নয়তো গন্তব্য এই packet-এর উত্তর দেয় না |
| `!X` | Firewall স্পষ্ট করে "নিষেধ" বলেছে |
| `!H` / `!N` | Host / network-এ পৌঁছানো যায় না (route নেই) |
| `!F` | বড় packet, টুকরো করা দরকার (MTU) |
| একই IP বারবার ঘুরেফিরে | **Routing loop** |
| এক hop-এ ভিন্ন ভিন্ন IP | Load balancing, একাধিক পথ |

`lab.sh fault reject` দিয়ে:

```
$ traceroute -n -m 6 -U -p 5060 203.0.113.10
 1  192.168.10.1  0.024 ms  0.014 ms  0.030 ms
 2  10.0.12.2  0.035 ms  0.019 ms  0.018 ms
 3  10.0.12.2  0.019 ms !X  0.014 ms !X  0.015 ms !X      ← r2-ই আটকাচ্ছে, নিজেই স্বীকার করছে
```

⚠️ **UDP 5060-এর ফাঁদ:** সমস্যা ছাড়াও lab-এ `-U -p 5060` চালালে hop 3 থেকে `* * *` দেখাবে। কারণ PBX packet পেয়েছে, কিন্তু সেটা SIP নয় বলে চুপ থেকেছে। **UDP-তে নীরবতা = "আটকানো" অথবা "পেয়েছে কিন্তু উত্তর দেয়নি"।** নিশ্চিত হতে ওপাশে `tcpdump` চালান।

💡 যাওয়ার পথ আর ফেরার পথ আলাদা হতে পারে। তাই **দুই দিক থেকেই** traceroute নিন।

---

## 27.5 `mtr`: loss ঠিক কোথায় ⭐

`mtr` = ping + traceroute, বারবার। ISP বা SIP provider-এর কাছে অভিযোগ করতে এটাই প্রমাণ।

```bash
mtr -n -rwz -c 200 203.0.113.10                  # report: ২০০ বার, -w পুরো নাম, -z AS নম্বর (কোন ISP)
sudo mtr -n -rw -u -P 5060 -c 100 203.0.113.10   # UDP 5060
sudo mtr -n -rw -T -P 443 -c 100 203.0.113.10    # TCP 443
```

| Column | মানে |
|---|---|
| `Loss%` | উত্তর আসেনি |
| `Snt` | কয়টা পাঠানো |
| `Last / Avg / Best / Wrst` | সময় (ms) |
| `StDev` | ওঠানামা: বড় হলে jitter |

### সবচেয়ে বড় ভুল পড়া ⭐

এই দুটো report-ই lab থেকে, router-এ ICMP-র সীমা (rate limit) চালু রেখে:

```
সব ঠিক আছে:                                       পথে আসলেই ৫% loss:
HOST              Loss%  Snt  Avg  StDev          HOST              Loss%  Snt   Avg  StDev
1. 192.168.10.1   80.0%   50  0.6   1.6           1. 192.168.10.1   87.5%  200   0.1   0.1
2. 10.0.12.2      80.0%   50  0.1   0.2           2. 10.0.12.2      87.5%  200  42.2   8.0
3. 203.0.113.10    0.0%   50  0.1   0.0           3. 203.0.113.10    3.5%  200  40.0   8.6
```

বাঁ পাশে মাঝের router-এ ৮০% loss, অথচ **কোনো সমস্যা নেই**: শেষ hop ০%। Router packet ঠিকই পাঠাচ্ছে, শুধু "সময় শেষ" চিঠি লিখতে কৃপণ।

| ছবি | সিদ্ধান্ত |
|---|---|
| মাঝের hop-এ loss, শেষে ০% | ✅ উপেক্ষা করুন |
| Hop N থেকে শেষ পর্যন্ত **প্রতিটায়** loss | ❌ N-এর আশেপাশে সমস্যা |
| Hop N থেকে Avg লাফ দেয় ও থেকে যায় | N-এ দেরি যোগ হচ্ছে (ডান পাশে hop 2 থেকে ~40 ms) |
| শুধু একটা hop-এ Avg বেশি, পরে কম | ওই router-এর CPU ব্যস্ত, উপেক্ষা |
| শেষ hop `???` ১০০% (UDP) | গন্তব্য উত্তর দেয় না, 27.4-এর ফাঁদ |

🧪 নিজে দেখুন: `sudo bash lab.sh on r1 sysctl -w net.ipv4.icmp_ratelimit=1000`, তারপর `sudo bash lab.sh on phone mtr -n -rw -c 50 -i 0.1 203.0.113.10`।

---

## 27.6 Port পরীক্ষা: TCP সহজ, UDP চালাক

```bash
nc -zv -w 3 203.0.113.10 8080               # TCP: succeeded / refused / timed out
sudo nmap -n -sS -p 22,8080 203.0.113.10    # TCP SYN scan
sudo nmap -n -sU -p 5060,5061 203.0.113.10  # ⭐ UDP scan
```

| ফল | TCP-তে তারে যা ঘটে | মানে |
|---|---|---|
| open | SYN → SYN-ACK | কেউ শুনছে |
| closed (refused) | SYN → RST | Host আছে, ওই port-এ কেউ নেই |
| filtered (timeout) | SYN → নীরবতা | Firewall DROP, বা পথ নেই |

UDP-তে handshake নেই। তাই `nmap -sU` 5060-এ আসল SIP প্রশ্ন (OPTIONS) পাঠায়, আর উত্তর দেখে বলে:

```
PORT     STATE  SERVICE
5060/udp open   sip          ← SIP উত্তর এসেছে
5061/udp closed sip-tls      ← "port unreachable" ICMP এসেছে
```

কোনো উত্তরই না এলে লেখে `open|filtered`: "জানি না"।

⚠️ `nc -zvu host 5060` UDP-তে **প্রায়ই মিথ্যা "succeeded"** বলে; ICMP error না পেলেই ধরে নেয় খোলা। UDP-তে এটা বিশ্বাস করবেন না।

---

## 27.7 `tcpdump`: packet কি এসেছে? ⭐

মূল option-এর ব্যাখ্যা [Module 15.7](15-networking-fundamentals.md) ও [Asterisk 30.2](../asterisk/30-tcpdump-wireshark-tshark.md)-তে। এখানে filter ও output পড়া।

### Filter বানানো

`কী ধরনের` + `কোন দিক` + `মান`, মাঝে `and` / `or` / `not`:

```bash
sudo tcpdump -i any -nn 'host 203.0.113.10'
sudo tcpdump -i any -nn 'src host 192.168.10.51 and udp dst port 5060'
sudo tcpdump -i any -nn 'net 192.168.10.0/24 and not port 22'          # ⭐ নিজের SSH বাদ
sudo tcpdump -i any -nn 'udp portrange 10000-20000'                    # RTP
sudo tcpdump -i any -nn '(udp port 5060) or icmp'                      # ⭐ SIP + "পৌঁছায়নি" খবর
sudo tcpdump -i any -nn 'tcp[tcpflags] & (tcp-syn|tcp-rst) != 0'       # connection শুরু ও প্রত্যাখ্যান
sudo tcpdump -i any -nn 'ip[6:2] & 0x1fff != 0'                        # fragment-এর ২য়, ৩য় টুকরো
sudo tcpdump -i eth0 -nn -e 'vlan 20 and udp port 5060'                # voice VLAN
sudo tcpdump -i any -nn -A 'udp port 5060 and udp[8:4] = 0x494e5649'   # শুধু INVITE ("INVI")
```

💡 Filter সবসময় **single quote**-এ, নইলে shell `(`, `&`, `|` খেয়ে ফেলবে।

### UDP / SIP line পড়া

```
23:54:33.343360 IP 192.168.10.51.5060 > 203.0.113.10.5060: SIP: INVITE sip:600@203.0.113.10 SIP/2.0
│                  │             │      │                   └─ port 5060 বলে SIP চিনেছে
│                  │             │      └─ গন্তব্য IP.port
│                  │             └─ source port (শেষ সংখ্যাটা)
│                  └─ source IP
└─ সময়, microsecond পর্যন্ত
```

### RTP পড়া: `-T rtp`

```bash
sudo tcpdump -i any -nn -T rtp 'udp portrange 10000-20000'
```

```
23:54:34.358717 IP 192.168.10.51.11800 > 203.0.113.10.14000: udp/rtp 160 c0 * 26987 812450151
23:54:34.378799 IP 192.168.10.51.11800 > 203.0.113.10.14000: udp/rtp 160 c0  26988 812450311
                                                                  │   │  │   │        └─ timestamp: প্রতিবার +160
                                                                  │   │  │   └─ sequence: প্রতিবার +1, ফাঁক = হারানো
                                                                  │   │  └─ * = marker, কথার শুরু
                                                                  │   └─ c0 = payload type 0 = G.711 ulaw (c8 = alaw)
                                                                  └─ ১৬০ byte কণ্ঠ = ২০ ms
```

### TCP পড়া

| Flag | মানে |
|---|---|
| `[S]` → `[S.]` → `[.]` | Handshake: SYN, SYN-ACK, ACK |
| `[P.]` | Data |
| `[F.]` | ভদ্রভাবে বিদায় |
| `[R.]` / `[R]` | দরজা মুখের উপর বন্ধ |
| একই `seq` বারবার | **Retransmission**: উত্তর ফিরছে না |

### কোথায় দাঁড়িয়ে শুনবেন ⭐

- **একই সময় দুই জায়গায়** capture নিন। যেখানে আছে আর যেখানে নেই, সমস্যা তার মাঝে।
- আসা packet tcpdump দেখে firewall-এর **আগে**। তাই "tcpdump-এ আছে, app-এ নেই" = local firewall, ভুল port, বা অসম্পূর্ণ fragment।
- যাওয়া packet দেখে firewall-এর **পরে**। Local firewall আটকালে tcpdump-এ আসবেই না।
- File-এ লিখতে `-w /tmp/a.pcap`; লম্বা সময় ধরতে ring buffer ([Asterisk 30.3](../asterisk/30-tcpdump-wireshark-tshark.md))।

---

## 27.8 Wireshark: চোখে দেখা

### pcap আনার দুই উপায়

**ক) File নিয়ে আসা** (সবচেয়ে নিরাপদ অভ্যাস): server-এ `-w`, তারপর `scp`।

**খ) সরাসরি (live) দেখা:** server-এ GUI লাগে না।

```bash
# Linux/macOS terminal, অথবা Windows-এর cmd.exe
ssh root@203.0.113.10 "tcpdump -i any -U -s0 -w - 'udp port 5060 or icmp'" | wireshark -k -i -
```

| অংশ | মানে |
|---|---|
| `-w -` | file নয়, stdout-এ লেখো |
| `-U` | জমিয়ে না রেখে সাথে সাথে পাঠাও |
| `-k -i -` | এখনই শুরু, stdin থেকে পড়ো |

⚠️ Windows PowerShell 5.1-এর pipe binary নষ্ট করে, তাই **cmd.exe** ব্যবহার করুন (`wireshark` PATH-এ না থাকলে `"C:\Program Files\Wireshark\Wireshark.exe"`)। বিকল্প: Wireshark install-এর সময় **sshdump** বেছে নিন, তখন capture তালিকায় "SSH remote capture" আসে।

⚠️ Filter-এ port 22 ঢুকতে দেবেন না: SSH নিজের traffic নিজে ধরে অসীম চক্র বানাবে।

### তিনটা জানালা

```
┌ Packet List ────── প্রতি লাইনে একটা packet: সময়, source, destination, protocol, Info
├ Packet Details ─── বাছা packet-এর স্তর: Ethernet → IP → UDP → SIP → SDP
└ Packet Bytes ───── কাঁচা byte
```

### শুরুর ৬টা কাজ ⭐

1. **Statistics → Protocol Hierarchy:** file-এ কী কী আছে, এক নজরে।
2. **Statistics → Conversations → UDP/TCP:** কে কার সাথে, কত packet। এক দিকে শূন্য? One-way ধরা পড়ল।
3. যেকোনো field-এ right click → **Apply as Filter**: filter মুখস্থ করতে হয় না।
4. Right click → **Follow → TCP/UDP Stream**: এক আলাপ একসাথে।
5. Field-এ right click → **Apply as Column**: যেমন DSCP বা Call-ID সব লাইনে।
6. **View → Time Display Format → Seconds Since Previous Displayed Packet:** কোথায় দেরি, সাথে সাথে চোখে পড়ে।

**VoIP:** Telephony → VoIP Calls → Flow Sequence / Play Streams; Telephony → RTP → RTP Streams → Analyze। বিস্তারিত ও কণ্ঠ শোনা: [Asterisk 30.4](../asterisk/30-tcpdump-wireshark-tshark.md)।

### Display filter (দেখার সময়; capture filter থেকে ভাষা আলাদা)

| Filter | কী দেখায় |
|---|---|
| `ip.addr == 192.168.10.51` | এই host-এর সব |
| `udp.port == 5060` / `tcp.port == 443` | port ধরে |
| `sip.Method == "INVITE"` / `sip.Status-Code >= 400` | call শুরু / SIP ব্যর্থতা |
| `rtp && ip.dsfield.dscp != 46` | QoS চিহ্ন হারানো কণ্ঠ |
| `rtpevent` | DTMF |
| `icmp.type == 3` | Unreachable: কে, কেন ফেরত দিল |
| `tcp.flags.reset == 1` | Connection প্রত্যাখ্যান |
| `tcp.analysis.retransmission` | ⭐ আবার পাঠাতে হয়েছে |
| `tcp.analysis.zero_window` | গ্রাহক program ধীর, network নয় |
| `dns.flags.rcode != 0` / `dns.time > 0.5` | DNS ভুল / ধীর DNS |
| `tls.handshake.type == 1` | TLS ClientHello (ভেতরে SNI নাম) |
| `frame.time_delta_displayed > 1` | ১ সেকেন্ডের বেশি বিরতি |

---

## 27.9 `tshark`: Wireshark-এর মাথা, terminal-এ

```bash
tshark -r a.pcap -q -z io,phs            # কোন protocol কত
tshark -r a.pcap -q -z conv,udp          # কে কার সাথে, দুই দিকে কত ⭐
tshark -r a.pcap -q -z sip,stat          # SIP code ও method গণনা
tshark -r a.pcap -q -z rtp,streams       # loss ও jitter ⭐
tshark -r a.pcap -q -z expert            # Wireshark-এর নিজের সন্দেহের তালিকা
tshark -r a.pcap -Y 'sip.Status-Code>=400' -T fields -E header=y -E separator='|' \
       -e frame.time_relative -e sip.Status-Line -e sip.to.user
```

`-Y` = display filter, `-T fields -e X` = শুধু এই ঘর, `-q -z X` = শুধু পরিসংখ্যান। Lab-এ তিনটা call-এর (600, 404, 486) capture-এ শেষ command:

```
frame.time_relative|sip.Status-Line|sip.to.user
1.029315000|SIP/2.0 401 Unauthorized|1001
7.351919000|SIP/2.0 404 Not Found|404
7.475505000|SIP/2.0 486 Busy Here|486
```

(আরও দুটো 401 বাদ দেওয়া হয়েছে; প্রতি REGISTER-এ একটা, স্বাভাবিক।)

---

## 27.10 `iperf3`: line কতটা নিতে পারে?

দুই প্রান্তেই লাগে। TCP দিয়ে গতি, **UDP দিয়ে কণ্ঠের উপযোগিতা**।

```bash
iperf3 -s                                              # ওপাশে (port 5201 খোলা থাকতে হবে)
iperf3 -c 203.0.113.10                                 # TCP: সর্বোচ্চ গতি
iperf3 -c 203.0.113.10 -R                              # উল্টো দিক (download)
iperf3 -c 203.0.113.10 -u -b 6.88M -l 172 -t 30        # ⭐ ১০০টা G.711 call-এর নকল
```

**হিসাব:** এক call = সেকেন্ডে ৫০ packet × ১৭২ byte (১৬০ কণ্ঠ + ১২ RTP header) × ৮ = 68.8 kbps। ১০০ call = 6.88 Mbps (IP/Ethernet header সহ তারে প্রায় 8.7 Mbps)। `-l 172` না দিলে বড় packet যাবে, কণ্ঠের নকল হবে না।

```
সব ঠিক:       0.00-10.00 sec  8.20 MBytes  6.88 Mbits/sec  0.015 ms  0/50005 (0%)       receiver
fault loss:   0.00-10.05 sec  7.80 MBytes  6.50 Mbits/sec  5.412 ms  2475/50002 (4.9%)  receiver
                                                           └ jitter  └ হারানো/মোট
```

`receiver` লাইনটাই আসল। Loss < 1% ও jitter < 30 ms হলে কণ্ঠের জন্য ভালো।

⚠️ Office সময়ে `iperf3` নিজেই line ভরে সবার call নষ্ট করতে পারে। ছোট `-b` দিয়ে শুরু করুন।

---

## 27.11 বাস্তব Case: UDP, SIP, RTP ⭐

### Case 1: ফোন register হয় না। তিন রকম "না"

```bash
sudo bash lab.sh fault drop                                            # পরে reject, তারপর pbxdown
sudo bash lab.sh on phone tcpdump -i eth0 -nn 'udp port 5060 or icmp'  # terminal ১
sudo bash lab.sh call                                                  # terminal ২
```

```
drop:     33.68 IP 192.168.10.51.5060 > 203.0.113.10.5060: SIP: REGISTER ...
          34.18 REGISTER   35.18 REGISTER   37.18 REGISTER         ← 0.5, 1, 2 সেকেন্ড পর আবার; উত্তর নেই

reject:   IP 192.168.10.51.5060 > 203.0.113.10.5060: SIP: REGISTER ...
          IP 10.0.12.2 > 192.168.10.51: ICMP host 203.0.113.10 unreachable - admin prohibited filter

pbxdown:  IP 192.168.10.51.5060 > 203.0.113.10.5060: SIP: REGISTER ...
          IP 203.0.113.10 > 192.168.10.51: ICMP 203.0.113.10 udp port 5060 unreachable
```

| দেখলেন | দোষী | করণীয় |
|---|---|---|
| শুধু বারবার REGISTER | পথে কেউ চুপচাপ ফেলছে, বা উত্তর ফিরছে না | PBX-এ tcpdump: পৌঁছায় কি? |
| `admin prohibited` | ICMP যে **পাঠিয়েছে** (`10.0.12.2`), সেই firewall | তার rule |
| `udp port 5060 unreachable`, PBX থেকে | PBX বেঁচে আছে, কিন্তু 5060-এ কেউ শুনছে না | `ss -lunp`, service চালু করুন |

💡 এজন্যই SIP ধরার সময় filter-এ সবসময় `or icmp` যোগ করুন।

### Case 2: ফোনে রিং হয় না, "call failed"

Network ঠিক আছে, উত্তরেই কারণ লেখা: `sip.Status-Code >= 400`।

| Code | মানে | প্রথমে দেখুন |
|---|---|---|
| 401/407, তারপর আবার 401 | Password ভুল | User/secret |
| 403 | নিষেধ | Provider-এর IP তালিকা, ব্যালেন্স |
| 404 | নম্বর নেই | Dialplan, নম্বরের format (`+880`) |
| 408 / উত্তরই নেই | Timeout | Case 1 |
| 486 | ব্যস্ত | স্বাভাবিক |
| 488 | Codec মেলেনি | দুই পাশের SDP-র `m=` ও `a=rtpmap` |
| 503 | Provider নিতে পারছে না | Trunk-এর channel সীমা |

### Case 3: One-way audio, মাঝের firewall

```bash
sudo bash lab.sh fault oneway
# terminal ১ ও ২-এ, phone আর pbx দুই জায়গায় একই capture:
sudo bash lab.sh on phone timeout 12 tcpdump -i eth0 -nn 'udp portrange 10000-20000' | grep -oE 'IP [0-9.]+ > [0-9.]+' | sort | uniq -c
sudo bash lab.sh on pbx   timeout 12 tcpdump -i eth0 -nn 'udp portrange 10000-20000' | grep -oE 'IP [0-9.]+ > [0-9.]+' | sort | uniq -c
sudo bash lab.sh call     # terminal ৩
```

```
ফোনের কাছে:   250 IP 192.168.10.51.11800 > 203.0.113.10.14000     ← ফোন পাঠাচ্ছে
              251 IP 203.0.113.10.14000 > 192.168.10.51.11800
PBX-এর কাছে:  251 IP 203.0.113.10.14000 > 192.168.10.51.11800     ← ফোনের কণ্ঠ নেই!
```

ফোনের কাছে দুই দিক, PBX-এর কাছে এক দিক। **মাঝের কেউ ফোন → PBX RTP ফেলছে।** SIP (5060) খোলা, কিন্তু 10000-20000 খোলা হয়নি: firewall-এর সবচেয়ে প্রচলিত ভুল।

### Case 4: One-way audio, SDP-তে ভুল IP (NAT)

লক্ষণ একই, কারণ আলাদা। PBX-এ capture:

```bash
sudo bash lab.sh clear
sudo bash lab.sh on pbx tcpdump -i eth0 -nn -w /tmp/nat.pcap     # terminal ১, call শেষে Ctrl+C
sudo bash lab.sh call --sdp-ip 192.168.99.99                     # terminal ২
tshark -r /tmp/nat.pcap -Y sdp -T fields -e ip.src -e sip.Method -e sip.Status-Code \
       -e sdp.connection_info.address -e sdp.media.port
```

```
192.168.10.51   INVITE        192.168.99.99   11800     ← packet এসেছে .10.51 থেকে, চিঠিতে লেখা .99.99
203.0.113.10            200   203.0.113.10    14002
```

```
250 IP 192.168.10.51.11800 > 203.0.113.10.14002
251 IP 203.0.113.10.14002 > 192.168.99.99.11800         ← PBX ভুল ঠিকানায় কণ্ঠ পাঠাচ্ছে
    IP 203.0.113.1 > 203.0.113.10: ICMP net 192.168.99.99 unreachable
```

**নিয়ম:** `ip.src` আর SDP-র `c=` ঠিকানা না মিললে NAT সমস্যা। সমাধান (`rtp_symmetric`, `external_media_address`, SIP ALG বন্ধ): [Asterisk 10](../asterisk/10-nat-codec-and-audio-quality.md)।

### Case 5: কণ্ঠ কাটা কাটা: কার দোষ?

```bash
sudo bash lab.sh fault loss
sudo bash lab.sh on phone tcpdump -i eth0 -nn -w /tmp/p.pcap     # terminal ১
sudo bash lab.sh on pbx   tcpdump -i eth0 -nn -w /tmp/b.pcap     # terminal ২
sudo bash lab.sh call --secs 10                                  # terminal ৩, শেষে ১ ও ২-এ Ctrl+C
tshark -r /tmp/p.pcap -q -z rtp,streams; tshark -r /tmp/b.pcap -q -z rtp,streams
```

| Capture | Stream | Pkts | Lost | Mean jitter | Max delta |
|---|---|---|---|---|---|
| ফোনের কাছে | ফোন → PBX | 500 | 0 (0.0%) | 0.09 ms | 25 ms |
| **PBX-এর কাছে** | **ফোন → PBX** | **470** | **30 (6.0%)** | **9.9 ms** | **74 ms** |
| দুই জায়গায় | PBX → ফোন | 503 | 0 (0.0%) | 0.09 ms | 26 ms |

ফোন নিখুঁত পাঠিয়েছে, PBX-এ পৌঁছাতে ৬% হারিয়েছে, উল্টো দিক ঠিক। তাই **ফোন নয়, PBX নয়, মাঝের network-এর upload দিক।** এবার `mtr` দিয়ে hop খুঁজুন, আর office-এর upload line ভরা কিনা দেখুন।

💡 Jitter/loss সবসময় **গ্রহণকারীর পাশের** capture-এ মাপুন। পাঠানোর পাশে সব stream-ই সুন্দর।

### Case 6: IVR-এ key কাজ করে না (DTMF)

```bash
tshark -r a.pcap -Y 'rtpevent.end_of_event==1' -T fields -e frame.time_relative -e ip.src -e rtpevent.event_id
```

```
3.147923000   192.168.10.51   1
3.167941000   192.168.10.51   1      ← একই key ৩ বার: স্বাভাবিক, হারানো ঠেকাতে
3.188061000   192.168.10.51   1
3.647714000   192.168.10.51   2
```

- Event আছে → network ঠিক, IVR/PBX-এর setting দেখুন।
- Event নেই → ফোন অন্যভাবে পাঠাচ্ছে (SIP INFO বা inband)। দুই পাশে `rfc4733` দিন।
- SDP-তে `telephone-event` আছে তো? `a=rtpmap:101 telephone-event/8000`

### Case 7: ব্যস্ত সময়ে কণ্ঠ খারাপ: QoS চিহ্ন টিকছে?

ফোন RTP-তে DSCP 46 (EF) লেখে, যেন router আগে পাঠায়। মাঝের কোনো router মুছে দিলে লাভ নেই।

```bash
sudo bash lab.sh fault dscp      # এবার pbx-এ capture করে:
tshark -r d.pcap -Y 'sip || rtp' -T fields -e ip.src -e ip.dsfield.dscp | sort | uniq -c
```

```
55 192.168.10.51   0       ← ফোন 46 পাঠিয়েছিল, এসেছে 0: r1 মুছে দিয়েছে
 6 203.0.113.10   24       ← SIP, CS3
51 203.0.113.10   46       ← RTP, EF
```

`tcpdump -v`-তে একই জিনিস `tos 0xb8` (= 46 × 4) হিসেবে দেখা যায়। ⚠️ Internet-এর পথে ISP সাধারণত DSCP মানে না; নিজের LAN, WAN ও VPN-এ কাজ করে।

### Case 8: ছোট call যায়, "বড়" INVITE হারায় (UDP fragmentation)

অনেক codec, video, বা লম্বা header থাকলে INVITE ১৫০০ byte ছাড়ায়। তখন IP একে টুকরো করে:

```bash
sudo bash lab.sh call --big --secs 1
```

```
IP 192.168.10.51.5060 > 203.0.113.10.5060: SIP: INVITE sip:600@203.0.113.10 SIP/2.0
IP 192.168.10.51 > 203.0.113.10: ip-proto-17                    ← ২য় টুকরো: এতে port নম্বরই নেই!
```

২য় টুকরোয় port নেই, তাই কিছু firewall/NAT ফেলে দেয়। `lab.sh fault frag` দিয়ে একই call:

```
$ tcpdump -nn -v 'udp port 5060'        (PBX-এ, lab.sh call --big)
05.792 IP (tos 0x60, ttl 62, id 47558, offset 0, flags [+], proto UDP (17), length 1500)   ← INVITE-এর ১ম টুকরো
06.293 IP (tos 0x60, ttl 62, id 47559, offset 0, flags [+], proto UDP (17), length 1500)   ← আবার
07.294 IP (tos 0x60, ttl 62, id 47560, offset 0, flags [+], proto UDP (17), length 1500)   ← আবার
```

REGISTER চলে, INVITE পৌঁছেছে বলে মনে হয়, অথচ PBX **একদম চুপ**। Kernel অর্ধেক packet app-কে দেয় না। চিহ্ন: `flags [+]` ("আরও টুকরো আছে") কিন্তু পরেরটা নেই।

⚠️ `udp port 5060` filter ২য় টুকরো **ধরে না**। Fragment সন্দেহ হলে filter দিন `'udp port 5060 or ip[6:2] & 0x1fff != 0'`।

**সমাধান:** SIP-এ TCP বা TLS, অপ্রয়োজনীয় codec বাদ, firewall-এ fragment ছাড়া।

---

## 27.12 বাস্তব Case: TCP, DNS, LAN

### Case 9: "Service-এ connect হচ্ছে না"

```
খোলা (8080):   > 203.0.113.10.8080: Flags [S]     < Flags [S.]     > Flags [.]
বন্ধ (9999):   > 203.0.113.10.9999: Flags [S]     < Flags [R.]                     ← host আছে, service নেই
DROP:          > Flags [S]   > Flags [S]   > Flags [S]  ...                        ← firewall/route
```

Server-এ `[S]` আসছে, `[S.]` যাচ্ছে, তবু client আবার `[S]` পাঠায়? উত্তর ফেরার পথে হারাচ্ছে: default route বা asymmetric routing দেখুন।

### Case 10: SSH/ওয়েব খোলে, কিন্তু বড় page/file-এ আটকে যায় (MTU) ⭐

VPN, PPPoE, tunnel-এ খুব প্রচলিত। `lab.sh fault mtu` চালালে মাঝের পথ ১৪০০ byte, আর "ছোট করো" ICMP আটকানো:

```bash
sudo bash lab.sh on phone curl -m 5 http://203.0.113.10:8080/                       # ✅ hello from pbx
sudo bash lab.sh on phone curl -m 5 -o /dev/null http://203.0.113.10:8080/big.bin   # ❌ আটকে timeout
```

PBX-এ tcpdump:

```
33.746 203.0.113.10.8080 > 192.168.10.51: Flags [P.], seq 1:205, length 204: HTTP/1.0 200 OK    ← ছোট, পৌঁছেছে
33.967 Flags [.], seq 205:1653, length 1448
34.391 Flags [.], seq 205:1653, length 1448      ← একই seq বারবার, দেরি দ্বিগুণ হচ্ছে
35.222 Flags [.], seq 205:1653, length 1448
36.886 Flags [.], seq 205:1653, length 1448
```

**ছোট যায়, বড় বারবার একই seq = MTU black hole।** প্রমাণ ও মাপ:

```bash
sudo bash lab.sh on phone ping -c 2 -M do -s 1472 203.0.113.10   # Frag needed and DF set (mtu = 1400)
sudo bash lab.sh on phone ping -c 2 -M do -s 1372 203.0.113.10   # ✅ 1372 + 28 = 1400
sudo bash lab.sh on phone traceroute -n --mtu 203.0.113.10
```

```
 1  192.168.10.1  0.030 ms F=1500  0.018 ms  0.021 ms
 2  10.0.12.2  0.021 ms F=1400  0.016 ms  0.016 ms         ← r1-এর পর থেকে ১৪০০
```

**সমাধান:** ICMP "fragmentation needed" আটকাবেন না; tunnel interface-এ সঠিক MTU; router-এ TCP MSS clamp:

```bash
sudo nft add rule inet filter forward tcp flags syn tcp option maxseg size set rt mtu
```

⚠️ MSS clamp শুধু TCP বাঁচায়। UDP (SIP, RTP, VPN) নয়।

### Case 11: "Internet ধীর", আসলে DNS

```bash
sudo tcpdump -i any -nn 'port 53'             # terminal ১
dig example.com; dig @1.1.1.1 example.com     # terminal ২: "Query time" তুলনা
```

| tcpdump-এ | মানে |
|---|---|
| প্রশ্ন যায়, ৫ সেকেন্ড পর আবার যায় | প্রথম DNS server মৃত (৫ সেকেন্ড হলো resolver-এর default timeout) |
| উত্তরে `NXDomain` | নামটাই নেই: বানান, search domain |
| উত্তরে `ServFail` | DNS server নিজে সমস্যায়, বা DNSSEC |
| কোনো প্রশ্নই যায় না | `/etc/hosts` বা cache থেকে উত্তর |

### Case 12: একই LAN-এ অদ্ভুত আচরণ: IP conflict ও DHCP

```bash
sudo arping -I eth0 -c 3 192.168.10.1              # একই IP থেকে দুটো আলাদা MAC? = IP conflict
ip neigh                                           # FAILED = ওই IP-তে কেউ নেই
sudo tcpdump -i eth0 -nn -e arp                    # কে কাকে খুঁজছে, MAC সহ
sudo tcpdump -i eth0 -nn -v 'port 67 or port 68'   # DHCP: Discover → Offer → Request → ACK
```

- `Discover` বারবার, `Offer` নেই → DHCP server পৌঁছায় না: VLAN বা relay দেখুন।
- দুই আলাদা IP থেকে `Offer` → অচেনা (rogue) DHCP server, কেউ নিজের router লাগিয়েছে।
- IP ফোন ভুল VLAN-এ? `tcpdump -e`-তে `vlan 20` দেখা যাচ্ছে কিনা মিলান।

---

## 27.13 এক পাতার সিদ্ধান্ত-ছক ⭐

```
সমস্যা এল
 ├─ পৌঁছায়?        ping / mtr  ─ শেষ hop-এ loss? ─ হ্যাঁ ─► কোন hop থেকে শুরু (27.5)
 ├─ Port?          TCP: nc -zv   UDP: nmap -sU ─────────► 27.6
 ├─ দুই প্রান্তে tcpdump ('... or icmp')
 │    ├─ এ পাশে আছে, ও পাশে নেই ───────► মাঝের firewall/route (Case 1, 3)
 │    ├─ দুই পাশে আছে, app পায় না ─────► local firewall, ভুল port, fragment (Case 8)
 │    └─ উত্তর যাচ্ছে ভুল ঠিকানায় ──────► NAT/SDP (Case 4)
 ├─ সব পৌঁছায়, মান খারাপ ─► tshark rtp,streams দুই পাশে (Case 5), DSCP (Case 7)
 └─ ছোট যায়, বড় যায় না ──► MTU (Case 10), UDP fragment (Case 8)
```

### Provider/ISP-কে ticket-এ যা দেবেন

1. সময় **timezone সহ**, দুই পাশের public IP ও port।
2. SIP হলে **Call-ID** (তারা এটা দিয়েই খোঁজে), from/to নম্বর।
3. `mtr -rwz -c 200`, দুই দিক থেকেই।
4. ছোট pcap: শুধু ওই call। গ্রাহকের কণ্ঠ থাকলে আগে অনুমতি।

---

## ✅ Checkpoint

- [ ] traceroute-এর `-I`, `-T -p`, `-U -p` কখন কোনটা, আর `*`, `!X`, `F=` পড়তে পারি
- [ ] mtr-এ মাঝের hop-এর ৮০% loss কেন উপেক্ষা করা যায়, বলতে পারি
- [ ] UDP-তে "নীরবতা"-র দুই মানে জানি
- [ ] drop, reject আর service-বন্ধ, তিনটাকে capture দেখে আলাদা করতে পারি
- [ ] দুই পাশের capture মিলিয়ে one-way audio ও loss-এর জায়গা বলতে পারি
- [ ] SDP-র `c=` আর `ip.src` মিলিয়ে NAT সমস্যা ধরতে পারি
- [ ] MTU black hole ও UDP fragment চিনতে পারি

## 🧪 Practice

1. বন্ধুকে বলুন `lab.sh fault`-এর যেকোনো একটা চালাতে, আপনাকে না জানিয়ে। শুধু `tcpdump`, `mtr` ও `tshark` দিয়ে বের করুন কোনটা। ৮টাই পারলে আপনি তৈরি।
2. `lab.sh call --dtmf 159` capture করে Wireshark-এ খুলুন: ladder দেখুন, সুর শুনুন, DTMF খুঁজুন।
3. `fault loss` চালু রেখে `iperf3` (১০০ call-এর নকল) আর `tshark rtp,streams`-এর loss মিলিয়ে দেখুন।
4. নিজের বাসা থেকে `mtr -rwz -c 100 1.1.1.1` নিন: কোন hop-এ ISP শুরু, কোনটা ICMP-তে কৃপণ?
5. `fault mtu` চালু রেখে `ping -M do -s` দিয়ে ঠিক কত byte পর্যন্ত যায় বের করুন। শেষে `sudo bash lab.sh down`।

### আরও গভীরে

[SIP debugging](../asterisk/28-sip-debugging-in-depth.md) · [sngrep](../asterisk/29-sngrep.md) · [Asterisk-এ tcpdump/Wireshark](../asterisk/30-tcpdump-wireshark-tshark.md) · [NAT ও audio quality](../asterisk/10-nat-codec-and-audio-quality.md) · [Troubleshooting Playbook](23-troubleshooting-playbook.md)

---

[⬅ পূর্ববর্তী: Expert Path ও Cheat Sheet](26-expert-path-and-cheatsheet.md) | [Course home](README.md)
