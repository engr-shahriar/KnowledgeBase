# Module 07: Packet, Port ও Netfilter: Firewall-এর ভেতরের গল্প

[⬅ পূর্ববর্তী: SSH Hardening](06-ssh-hardening.md) | [Course home](README.md) | [পরবর্তী: UFW Basics ➡](08-ufw-basics.md)

**Level:** Beginner · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 07.1 Packet = চিঠির খাম

Internet-এ কিছু পাঠালে সেটা ছোট ছোট টুকরো হয়ে যায়। প্রতিটা টুকরো একটা **packet**, ঠিক খামের মতো:

```
┌──────────────────────────────────────────────┐
│ প্রেরক IP   : 198.51.100.66   (source)         │
│ প্রাপক IP   : 198.51.100.20   (destination)    │
│ বাহন        : TCP             (protocol)       │
│ প্রেরক port : 52364           (source port)    │
│ প্রাপক port : 443             (dest port)      │
│ চিহ্ন       : SYN             (flag)           │
├──────────────────────────────────────────────┤
│ ভেতরের চিঠি  : "website-টা দাও"                 │
└──────────────────────────────────────────────┘
```

**Firewall হলো ডাকঘরের দারোয়ান, যে খামের উপরের লেখা পড়ে সিদ্ধান্ত নেয়।** ভেতরের চিঠি সে সাধারণত পড়ে না।

| Protocol | উপমা | উদাহরণ |
|---|---|---|
| **TCP** | Registered ডাক: পৌঁছাল কি না নিশ্চিত | SSH, web, database |
| **UDP** | সাধারণ পোস্টকার্ড: পাঠালাম, শেষ | DNS, VoIP, WireGuard, HTTP/3 |
| **ICMP** | ডাক বিভাগের নিজের নোট | ping, "ঠিকানা পাওয়া যায়নি" |

---

## 07.2 TCP handshake: ফোনে "হ্যালো" বলা

```
আপনি                      Server
  │ ── SYN ─────────────►  │   "হ্যালো, কথা বলা যাবে?"
  │ ◄──────── SYN+ACK ──   │   "হ্যাঁ, শুনতে পাচ্ছেন?"
  │ ── ACK ─────────────►  │   "পাচ্ছি!"
  │ ◄═══ কথাবার্তা ═══►    │
```

নতুন connection-এর **প্রথম** packet সবসময় `SYN`। এটা আটকালে পুরো connection আটকে যায়।

নিজের চোখে দেখুন (netlab চালু রেখে, দুটো terminal):

```bash
# Terminal ১: server-এর তারে কান পাতা
sudo ip netns exec hl-server tcpdump -ni wan0 tcp port 80
# Terminal ২
sudo ip netns exec hl-office curl http://198.51.100.20/
```

| tcpdump অংশ | মানে |
|---|---|
| `-n` | নাম নয়, সংখ্যা |
| `-i wan0` | কোন network card |
| `tcp port 80` | শুধু এই packet |

Output-এ `Flags [S]` = SYN, `[S.]` = SYN+ACK, `[.]` = ACK, `[P.]` = data, `[F.]` = বিদায়, `[R]` = "ভাগো" (RST)।

---

## 07.3 Netfilter: kernel-এর ভেতরের ৫টা চেকপোস্ট ⭐

Linux kernel-এর ভেতরে **Netfilter** নামের ব্যবস্থা আছে। Packet-এর রাস্তায় ৫টা চেকপোস্ট (**hook**):

```
                      ┌─────────── আপনার program (nginx, sshd) ───────────┐
                      │                                                    ▼
                 ③ INPUT                                               ④ OUTPUT
                      ▲                                                    │
                      │ আমার জন্য                                          │
 আসছে ─► ① PREROUTING ─► [রাস্তা ঠিক করা] ─► ② FORWARD ─────────────► ⑤ POSTROUTING ─► যাচ্ছে
                              অন্যের জন্য
```

| চেকপোস্ট | কখন | উদাহরণ |
|---|---|---|
| **PREROUTING** | ঢোকার সাথে সাথে | Port forward (DNAT) |
| **INPUT** ⭐ | গন্তব্য এই machine | SSH, web-এ ঢোকা |
| **FORWARD** | এই machine শুধু রাস্তা | Router, VPN, **Docker container** |
| **OUTPUT** | এই machine থেকে বের হচ্ছে | `apt update` |
| **POSTROUTING** | বের হওয়ার ঠিক আগে | NAT/masquerade |

Server রক্ষায় ৯০% কাজ **INPUT**-এ।

⭐ ufw, firewalld, iptables, nftables: **সবাই এই একই Netfilter-কে নির্দেশ দেয়।** এরা আলাদা firewall নয়, একই দারোয়ানকে আলাদা ভাষায় বলা।

```
 ufw (সবচেয়ে সহজ ভাষা)     firewalld (Red Hat-এর ভাষা)
        │                          │
        ▼                          ▼
 iptables (পুরনো ভাষা)      nftables (নতুন ভাষা)
        └────────► kernel nf_tables ◄────────┘
                        │
                     Netfilter
```

---

## 07.4 Conntrack: দারোয়ানের স্মৃতি ⭐

বোকা দারোয়ান প্রতিটা খামকে আলাদা দেখে। বুদ্ধিমান (**stateful**) দারোয়ান মনে রাখে: "ইনি তো একটু আগে ঢুকেছেন, এটা তারই কথার উত্তর।"

| State | মানে | কী করব |
|---|---|---|
| `NEW` | একদম নতুন | তালিকা দেখে সিদ্ধান্ত |
| `ESTABLISHED` | চেনা, চলমান কথা | যেতে দাও |
| `RELATED` | চেনা কথার আত্মীয় (যেমন ICMP error) | যেতে দাও |
| `INVALID` | মাথামুণ্ডু নেই | ফেলে দাও |

দেখুন:

```bash
sudo ip netns exec hl-server nft add table inet demo       # স্মৃতি চালু করতে একটা ct নিয়ম লাগে
sudo ip netns exec hl-server nft 'add chain inet demo c { type filter hook input priority 0; }'
sudo ip netns exec hl-server nft add rule inet demo c ct state new counter
sudo ip netns exec hl-office curl -s http://198.51.100.20/
sudo ip netns exec hl-server conntrack -L
```

আসল output:

```
tcp 6 119 TIME_WAIT src=198.51.100.10 dst=198.51.100.20 sport=50696 dport=80 src=198.51.100.20 dst=198.51.100.10 sport=80 dport=50696 [ASSURED]
│   │ │   │         └── যাওয়ার দিক ────────────────────────────────────┘ └── ফেরার দিক ──────────────────────────────┘
│   │ │   └ TCP-র অবস্থা
│   │ └ আর কত সেকেন্ড মনে রাখবে
└───┴ protocol
```

শেষে `sudo bash netlab.sh reset`।

---

## 07.5 DROP বনাম REJECT

| | DROP | REJECT |
|---|---|---|
| উপমা | টোকা শুনেও চুপ | দরজা খুলে "না" |
| ওপাশে কী হয় | অপেক্ষা, তারপর timeout | সাথে সাথে error |
| কোথায় | বাইরের দুনিয়া | ভেতরের network, নিজের লোক |
| সুবিধা | Scan ধীর হয় | নিজের সমস্যা দ্রুত ধরা পড়ে |

DROP আপনাকে "অদৃশ্য" করে না: একটা port-ও খোলা থাকলে hacker জানে machine আছে। দুটোই নিরাপদ, পার্থক্য সুবিধার।

---

## 07.6 নিয়মের তিন সূত্র ⭐⭐

**সূত্র ১: উপর থেকে নিচে, প্রথম মিলেই শেষ।**
(ufw আর iptables-এ সত্যি। nftables-এ `drop` চূড়ান্ত, কিন্তু `accept` শুধু সেই table-এর জন্য; Module 15।)

```
১. office থেকে 22 → ACCEPT
২. সবার জন্য 22    → DROP
```

ক্রম উল্টালে office-ও ঢুকতে পারবে না!

**সূত্র ২: কোনোটা না মিললে policy (default)।** নিরাপদ policy = **DROP**।

**সূত্র ৩: প্রতিটা server-এর firewall-এর একই কঙ্কাল।**

```
① নিজের সাথে কথা (loopback)         → accept
② চেনা কথাবার্তা (established)        → accept
③ মাথামুণ্ডুহীন (invalid)             → drop
④ দরকারি ICMP                        → accept (সীমিত)
⑤ দরকারি port                        → accept (যাকে দরকার শুধু তাকে)
⑥ বাকি সব                            → log + drop
```

এই ছয় ধাপ মুখস্থ করুন। ufw, iptables, nftables তিনটাতেই এটাই লিখব, শুধু ভাষা বদলাবে।

---

## 07.7 ICMP পুরো বন্ধ করবেন না

অনেকে "ping বন্ধ = নিরাপদ" ভাবেন। কিন্তু ICMP-র কিছু বার্তা জরুরি:

| বার্তা | বন্ধ করলে |
|---|---|
| `fragmentation-needed` / IPv6 `packet-too-big` | কিছু site খোলে, কিছু ঝুলে থাকে (রহস্যময় সমস্যা) |
| IPv6 neighbor discovery | **পুরো IPv6 অচল** |
| `echo-request` (ping) | নিজের monitoring অন্ধ |

Ping-এ হার সীমা (rate limit) দিলেই যথেষ্ট।

---

## ✅ Checkpoint

- [ ] খামের উপরে কী কী লেখা থাকে
- [ ] SYN, SYN+ACK, ACK
- [ ] ৫টা hook, আর INPUT বনাম FORWARD
- [ ] `ESTABLISHED,RELATED` নিয়ম না থাকলে কী হয়
- [ ] DROP বনাম REJECT
- [ ] ছয় ধাপের কঙ্কাল মুখস্থ

## 🧪 Practice

1. 07.2-এর tcpdump চালিয়ে handshake-এর তিন packet চিহ্নিত করুন।
2. `hl-hacker` থেকে `nmap -p 80,9999 198.51.100.20` চালিয়ে tcpdump-এ দেখুন বন্ধ port-এ কোন flag ফেরত আসে।
3. বলুন কোন hook: (ক) বাইরে থেকে আপনার SSH, (খ) server-এর `apt update`, (গ) Docker container-এর website।
4. একজন বন্ধুকে ছয় ধাপের কঙ্কাল দারোয়ানের গল্প দিয়ে বোঝান।

---

[⬅ পূর্ববর্তী: SSH Hardening](06-ssh-hardening.md) | [Course home](README.md) | [পরবর্তী: UFW Basics ➡](08-ufw-basics.md)
