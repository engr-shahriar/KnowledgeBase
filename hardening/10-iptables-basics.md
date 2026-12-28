# Module 10: iptables Basics: প্রতিটি অক্ষর ভেঙে ভেঙে

[⬅ পূর্ববর্তী: UFW in Depth](09-ufw-in-depth.md) | [Course home](README.md) | [পরবর্তী: iptables-এর ৫ Table ও ৫ Chain ➡](11-iptables-tables-and-chains.md)

**Level:** Intermediate · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ (netlab-এ)

---

## 10.1 ২০২৬-এ iptables কেন শিখব?

iptables পুরনো ভাষা, ২০০১ থেকে। নতুন কাজে nftables ভালো। তবু শিখবেন, কারণ:

1. Docker, Kubernetes, fail2ban, হাজারো পুরনো server এখনও এই ভাষায় কথা বলে।
2. UFW-এর ভেতরটা iptables।
3. এটা বুঝলে nftables এক বিকেলের ব্যাপার।

```bash
iptables -V
# iptables v1.8.10 (nf_tables)
```

`(nf_tables)` মানে ভাষা পুরনো, কিন্তু ভেতরে নতুন ইঞ্জিন। `(legacy)` দেখলে পুরনো ইঞ্জিন। **দুটো মেশাবেন না**: একটার নিয়ম অন্যটা দেখায় না। RHEL 9-এ `iptables-nft` deprecated ঘোষিত, তাই Red Hat পরিবারে নতুন কাজ nftables/firewalld-এ করুন।

এই module-এর সব কাজ **netlab**-এর ভেতরে:

```bash
sudo bash netlab.sh up
sudo ip netns exec hl-server bash      # এখন থেকে আপনি server-এর ভেতরে, root
```

---

## 10.2 চার শব্দ: table, chain, rule, target

একটা স্কুল ভাবুন:

| শব্দ | স্কুলে | iptables-এ |
|---|---|---|
| **Table** | বিভাগ: নিরাপত্তা বিভাগ, ঠিকানা-বদল বিভাগ | `filter`, `nat`, `mangle`, `raw`, `security` |
| **Chain** | গেট: ঢোকার গেট, বের হওয়ার গেট | `INPUT`, `OUTPUT`, `FORWARD`... |
| **Rule** | দারোয়ানের খাতার এক লাইন | "নীল পোশাক হলে ঢুকতে দাও" |
| **Target** | সিদ্ধান্ত | `ACCEPT`, `DROP`, `REJECT`, `LOG` |

| Table | কাজ | কবে লাগে |
|---|---|---|
| **filter** ⭐ | ঢুকতে দেব কি না | ৯০% সময়। `-t` না লিখলে এটাই |
| **nat** | খামের ঠিকানা বদল | Router, port forward |
| **mangle** | খামের অন্য লেখা বদল | QoS, mark |
| **raw** | স্মৃতি (conntrack) এড়ানো | DDoS, উচ্চ গতি |
| **security** | SELinux-এর label | খুব কম |

এখানে শুধু `filter`-এ হাত পাকাই। পাঁচটা table ও পাঁচটা chain গভীরে, কারণসহ: **পরের module (11)**-এ।

---

## 10.3 এখন কী আছে?

```bash
iptables -L -n -v --line-numbers
```

| Option | পুরো নাম | মানে |
|---|---|---|
| `-L` | List | তালিকা দেখাও |
| `-n` | numeric | IP-কে নামে বদলাতে যেয়ো না (নইলে খুব ধীর) |
| `-v` | verbose | কতটা packet মিলেছে, কোন interface |
| `--line-numbers` | | প্রতিটা নিয়মের নম্বর |

খালি firewall:

```
Chain INPUT (policy ACCEPT 0 packets, 0 bytes)
num   pkts bytes target     prot opt in     out     source               destination
```

`policy ACCEPT` মানে "খাতায় নাম না থাকলেও ঢুকতে দাও"। বিপজ্জনক default।

নিয়মগুলো command আকারে দেখতে (কপি করার জন্য আদর্শ): `iptables -S`।

---

## 10.4 প্রথম নিয়ম: প্রতিটি অক্ষর ⭐

"৮০ নম্বর port-এ সবাইকে ঢুকতে দাও":

```bash
iptables -A INPUT -p tcp --dport 80 -j ACCEPT
```

```
iptables   -A INPUT      -p tcp       --dport 80        -j ACCEPT
│          │             │            │                 │
│          │             │            │                 └─ jump: সিদ্ধান্ত = ঢুকতে দাও
│          │             │            └─ destination port: গন্তব্য ফ্ল্যাট ৮০
│          │             └─ protocol: TCP বাহন
│          └─ Append: INPUT খাতার একদম শেষে যোগ করো
└─ দারোয়ান-প্রধানকে ডাকো
```

বাংলায় পড়ুন: *"INPUT খাতার শেষে লেখো: TCP-তে এসে ৮০ নম্বরে যেতে চাইলে, ঢুকতে দাও।"*

⚠️ `--dport` লিখতে হলে আগে `-p tcp` বা `-p udp` লাগবেই। ICMP-র কোনো port নেই।

দ্বিতীয় নিয়ম: "শুধু office থেকে SSH":

```bash
iptables -A INPUT -p tcp -s 198.51.100.10 --dport 22 -j ACCEPT
#                        └─ source: কার কাছ থেকে
```

তৃতীয়: "database কাউকে না":

```bash
iptables -A INPUT -p tcp --dport 3306 -j DROP
```

অন্য terminal-এ `sudo bash netlab.sh test` চালিয়ে দেখুন। **3306 `timeout`**, কিন্তু hacker এখনও 22-তে ঢুকছে! কেন? Policy এখনও `ACCEPT`: office-কে "হ্যাঁ" বলেছি, কিন্তু বাকিদের "না" বলিনি।

---

## 10.5 খাতায় কাটাকুটি: যোগ, ঢোকানো, বদল, মোছা

| কাজ | Command | মনে রাখার উপায় |
|---|---|---|
| শেষে যোগ | `iptables -A INPUT ...` | **A**ppend |
| শুরুতে ঢোকাও | `iptables -I INPUT ...` | **I**nsert |
| ৩ নম্বরে ঢোকাও | `iptables -I INPUT 3 ...` | |
| ৩ নম্বর বদলাও | `iptables -R INPUT 3 ...` | **R**eplace |
| ৩ নম্বর মোছো | `iptables -D INPUT 3` | **D**elete |
| হুবহু লিখে মোছো | `iptables -D INPUT -p tcp --dport 80 -j ACCEPT` | |
| আছে কি না | `iptables -C INPUT ...` | **C**heck (script-এ) |
| পুরো খাতা মোছো | `iptables -F INPUT` | **F**lush ⚠️ |
| গণনা শূন্য | `iptables -Z` | **Z**ero |
| Default নীতি | `iptables -P INPUT DROP` | **P**olicy ⚠️ |

হাতে-কলমে (আসল output):

```bash
iptables -F
iptables -A INPUT -p tcp --dport 22 -j ACCEPT
iptables -A INPUT -p tcp --dport 3306 -j DROP
iptables -I INPUT 1 -s 198.51.100.66 -j DROP       # hacker-কে সবার উপরে
iptables -L INPUT -n --line-numbers
```

```
num  target     prot opt source               destination
1    DROP       0    --  198.51.100.66        0.0.0.0/0
2    ACCEPT     6    --  0.0.0.0/0            0.0.0.0/0            tcp dpt:22
3    DROP       6    --  0.0.0.0/0            0.0.0.0/0            tcp dpt:3306
```

`prot` কলামে `6` = TCP, `17` = UDP, `1` = ICMP, `0` = সব। (কিছু version নাম দেখায়।) `0.0.0.0/0` = "যে কেউ"।

---

## 10.6 ক্রমের পরীক্ষা ⭐

ভুল:

```bash
iptables -F
iptables -A INPUT -p tcp --dport 22 -j DROP
iptables -A INPUT -p tcp -s 198.51.100.10 --dport 22 -j ACCEPT
```

Office ঢুকতে পারবে? **না।** প্রথম লাইনেই মিলে DROP। দ্বিতীয় লাইন কেউ পড়েই না।

ঠিক: নির্দিষ্ট নিয়ম **উপরে**, সাধারণ নিয়ম **নিচে**। `-L -v`-এর `pkts` কলাম দেখুন: ভুল version-এ দ্বিতীয় নিয়মের গণনা চিরকাল ০।

---

## 10.7 দরকারি শর্ত (match) এক টেবিলে

| লিখি | মানে |
|---|---|
| `-s 10.0.0.0/24` | এই network থেকে |
| `-d 10.0.0.1` | এই ঠিকানায় |
| `-i wan0` | এই card দিয়ে **ঢুকছে** (INPUT, FORWARD, PREROUTING-এ) |
| `-o wan0` | এই card দিয়ে **বের হচ্ছে** (OUTPUT, FORWARD, POSTROUTING-এ) |
| `--sport 53` | যে port থেকে আসছে |
| `! -s 10.0.0.0/24` | এই network **বাদে** সবাই |
| `-p icmp --icmp-type echo-request` | ping |
| `-m multiport --dports 80,443` | কয়েকটা port একসাথে |
| `-m conntrack --ctstate NEW` | শুধু নতুন connection |
| `-m iprange --src-range 10.0.0.5-10.0.0.9` | IP-র সারি |
| `-m comment --comment "office ssh"` | নোট |

`-m` মানে **module**: বাড়তি ক্ষমতার বাক্স। `-m multiport` = "multiport বাক্সটা খোলো", তারপর তার নিজের option `--dports`।

---

## 10.8 সিদ্ধান্ত (target)

| Target | কী করে | থামে? |
|---|---|---|
| `ACCEPT` | ঢুকতে দাও | হ্যাঁ |
| `DROP` | চুপচাপ ফেলে দাও | হ্যাঁ |
| `REJECT` | "না" বলে ফেরাও | হ্যাঁ |
| `REJECT --reject-with tcp-reset` | "এখানে কেউ থাকে না" (বন্ধ port-এর মতো) | হ্যাঁ |
| `LOG --log-prefix "X: "` | ডায়েরিতে লেখো | **না**, পরের নিয়মে যায় ⭐ |
| `RETURN` | এই খাতা ছেড়ে আগের খাতায় ফেরো | |
| `আমার_CHAIN` | অন্য খাতায় যাও | |

`LOG` থামে না, তাই LOG-এর পরে আলাদা `DROP` লাগে।

---

## 10.9 সবচেয়ে বিপজ্জনক দুই লাইন ⚠️⭐⭐

```bash
iptables -P INPUT DROP
iptables -F
```

কী হয়? প্রথমে policy = DROP। তারপর `-F` সব নিয়ম মুছল, **কিন্তু policy মোছে না।** ফলে: কোনো ACCEPT নিয়ম নেই, default DROP, আপনার SSH-ও শেষ। Netlab-এ পরীক্ষা করা:

```
# iptables -S INPUT
-P INPUT DROP          ← শুধু এটুকু বাকি: সব বন্ধ!
```

নিরাপদ পরিষ্কার সবসময় এই ক্রমে:

```bash
iptables -P INPUT ACCEPT      # আগে দরজা খোলো
iptables -P FORWARD ACCEPT
iptables -P OUTPUT ACCEPT
iptables -F                   # তারপর খাতা মোছো
iptables -X                   # নিজের বানানো chain মোছো
```

---

## ✅ Checkpoint

- [ ] `iptables -A INPUT -p tcp -s X --dport 22 -j ACCEPT` প্রতিটি অংশ মুখে বলতে পারি
- [ ] `-A` বনাম `-I`
- [ ] নির্দিষ্ট উপরে, সাধারণ নিচে
- [ ] `LOG` কেন থামে না
- [ ] `-F` কেন policy মোছে না এবং তার বিপদ

## 🧪 Practice (netlab)

1. লিখুন: "office network 198.51.100.0/24 থেকে 8080, hacker বাদে।" (ইঙ্গিত: hacker-ও ওই network-এ, তাই ক্রম লাগবে।)
2. 10.6-এর ভুল ও ঠিক দুটোই চালিয়ে `test` ও `pkts` মিলিয়ে দেখুন।
3. 3306-এ `DROP` আর 8080-তে `REJECT --reject-with tcp-reset` দিয়ে `test`-এ `timeout` ও `refused` দেখুন।
4. `iptables -L INPUT -n -v` আর `nft list ruleset` পাশাপাশি রেখে একই নিয়ম দুই ভাষায় চিনুন।

---

[⬅ পূর্ববর্তী: UFW in Depth](09-ufw-in-depth.md) | [Course home](README.md) | [পরবর্তী: iptables-এর ৫ Table ও ৫ Chain ➡](11-iptables-tables-and-chains.md)
