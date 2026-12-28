# Module 11: iptables-এর ৫ Table ও ৫ Chain: filter, nat, mangle, raw, security

[⬅ পূর্ববর্তী: iptables Basics](10-iptables-basics.md) | [Course home](README.md) | [পরবর্তী: iptables দিয়ে পূর্ণ Server Firewall ➡](12-iptables-server-firewall.md)

**Level:** Intermediate → Expert · **সময়:** ৬ ঘণ্টা · **Hands-on:** হ্যাঁ (netlab-এ)

---

## 11.1 আগে গল্প: চিঠির কারখানা ⭐

ভাবুন server একটা বড় **ডাকঘর**। প্রতিটা packet একটা চিঠি। ডাকঘরে দুটো আলাদা জিনিস আছে:

| জিনিস | ডাকঘরে | iptables-এ |
|---|---|---|
| **কোথায়** দাঁড়িয়ে দেখছি | গেট: ঢোকার, ভেতরের, বের হওয়ার | **Chain** |
| **কী কাজ** করছি | বিভাগ: পাহারা, ঠিকানা-বদল, stamp, খাতা-ছাড় | **Table** |

এক গেটে একাধিক বিভাগের লোক পরপর দাঁড়ায়। চিঠি গেটে এলে প্রথমে এক বিভাগ দেখে, তারপর আরেক বিভাগ।

**Table = কেন (কাজের ধরন)। Chain = কখন ও কোথায় (যাত্রার কোন মুহূর্তে)।** এই এক লাইন মাথায় থাকলে বাকি module সহজ।

পাঁচ বিভাগ:

| Table | ডাকঘরের লোক | এক কথায় কাজ | কবে লাগে |
|---|---|---|---|
| **filter** ⭐ | দারোয়ান | ঢুকতে দেব কি না | সবসময় |
| **nat** ⭐ | ঠিকানা-লেখক | From/To ঠিকানা বদল | Router, port forward, VPN |
| **mangle** | stamp ও রঙের লোক | চিঠির গায়ের **অন্য লেখা** বদল, বা অদৃশ্য রঙ লাগানো | দুই internet line, VPN-এর MTU, voice-কে আগে পাঠানো |
| **raw** | গেটের বাইরের লোক | "এটা খাতায় তুলো না" | DDoS, ব্যস্ত DNS server, TRACE |
| **security** | গোয়েন্দা বিভাগ | SELinux-এর label | SELinux দিয়ে network নিয়ন্ত্রণ |

---

## 11.2 পাঁচ Chain: যাত্রার পাঁচ মুহূর্ত ⭐

| Chain | মুহূর্ত | কোন packet |
|---|---|---|
| `PREROUTING` | card দিয়ে ঢুকেই, "কোথায় যাবে" ঠিক হওয়ার **আগে** | বাইরে থেকে আসা সব |
| `INPUT` | ঠিক হলো: এই server-এর জন্যই | আমার জন্য আসা |
| `FORWARD` | ঠিক হলো: অন্য কারও জন্য, আমি শুধু পার করছি | router, Docker, VPN |
| `OUTPUT` | এই server-এর কোনো program পাঠাল | আমার নিজের |
| `POSTROUTING` | card দিয়ে বের হওয়ার ঠিক আগে | বের হওয়া সব |

সব বিভাগ সব গেটে থাকে না। কে কোথায় আছে (iptables 1.8.10-এ দেখা):

| Table | PREROUTING | INPUT | FORWARD | OUTPUT | POSTROUTING |
|---|---|---|---|---|---|
| raw | ✅ | | | ✅ | |
| mangle | ✅ | ✅ | ✅ | ✅ | ✅ |
| nat | ✅ | ✅ | | ✅ | ✅ |
| filter | | ✅ | ✅ | ✅ | |
| security | | ✅ | ✅ | ✅ | |

মুখস্থ নয়, **কারণ** দিয়ে মনে রাখুন:

- `filter`-এ PREROUTING নেই, কারণ তখনও জানি না packet আমার জন্য, না অন্যের।
- `nat`-এ FORWARD নেই, কারণ ঠিকানা বদলের মানে হয় ঢোকার সময় (কোথায় যাবে) বা বের হওয়ার সময় (কে পাঠাল)।
- `raw`-এ শুধু শুরুর দুই গেট, কারণ খাতায় (conntrack) ওঠার **আগেই** ধরতে হয়।
- `mangle` সবখানে, কারণ stamp যেকোনো মুহূর্তে লাগানো যায়।

নিজে দেখুন:

```bash
for t in raw mangle nat filter security; do echo "== $t"; iptables -t $t -S; done
```

| অংশ | মানে |
|---|---|
| `-t $t` | **t**able: কোন বিভাগ। না লিখলে `filter` |
| `-S` | **S**how: command আকারে দেখাও। `-P` লাইনগুলোই built-in chain |

---

## 11.3 নিজের চোখে: packet-এর ভ্রমণ 🧪⭐⭐

বইয়ের ছবি বিশ্বাস না করে প্রমাণ দেখুন। Lab-এ একটা script আছে, যা প্রতিটা table-এর প্রতিটা chain-এ একজন করে "নোট-লেখক" (`LOG`) বসায়, তারপর তিন রকম packet পাঠায়:

```bash
sudo bash netlab.sh up
sudo bash packet-tour.sh
```

আসল output:

```
== ১. অতিথি এল server-এর নিজের website-এ (INPUT পথ)
  raw/PREROUTING       গন্তব্য 198.51.100.20:80
  mangle/PREROUTING    গন্তব্য 198.51.100.20:80
  nat/PREROUTING       গন্তব্য 198.51.100.20:80
  mangle/INPUT         গন্তব্য 198.51.100.20:80
  filter/INPUT         গন্তব্য 198.51.100.20:80
  nat/INPUT            গন্তব্য 198.51.100.20:80
  security/INPUT       গন্তব্য 198.51.100.20:80

== ২. অতিথিকে পাঠানো হলো পেছনের db-তে (FORWARD পথ, DNAT সহ)
  raw/PREROUTING       গন্তব্য 198.51.100.20:9000
  mangle/PREROUTING    গন্তব্য 198.51.100.20:9000
  nat/PREROUTING       গন্তব্য 198.51.100.20:9000
  mangle/FORWARD       গন্তব্য 10.0.0.50:80        ← ঠিকানা বদলে গেছে!
  filter/FORWARD       গন্তব্য 10.0.0.50:80
  security/FORWARD     গন্তব্য 10.0.0.50:80
  mangle/POSTROUTING   গন্তব্য 10.0.0.50:80
  nat/POSTROUTING      গন্তব্য 10.0.0.50:80

== ৩. server নিজে বাইরে গেল (OUTPUT পথ)
  raw/OUTPUT → mangle/OUTPUT → nat/OUTPUT → filter/OUTPUT → security/OUTPUT
  → mangle/POSTROUTING → nat/POSTROUTING
```

(তৃতীয়টা এখানে এক লাইনে ছোট করে লেখা।)

ছবিতে:

```
        ঢোকা                                                    বের হওয়া
card ─► PREROUTING ──► [পথ ঠিক করা] ──► FORWARD ──────────────► POSTROUTING ─► card
        raw            আমার জন্য?       mangle                  mangle
        (conntrack)      │              filter                  nat (SNAT)
        mangle           ▼              security                  ▲
        nat (DNAT)     INPUT                                      │
                       mangle, filter,                          OUTPUT
                       nat, security                            raw, (conntrack), mangle,
                         │                                      nat, filter, security
                         ▼                                        ▲
                       আপনার program ─────────────────────────────┘
```

**এখান থেকে তিনটা সোনার শিক্ষা:**

1. ⭐ FORWARD-এ নিয়ম লিখলে **নতুন** ঠিকানা (`10.0.0.50:80`) লিখবেন, পুরনো (`:9000`) নয়। DNAT ততক্ষণে হয়ে গেছে।
2. ক্রম সবসময়: **raw → mangle → nat → filter → security** (ঢোকা ও বের হওয়ার শুরুতে)।
3. INPUT-এ `nat` আর `security`-র ক্রম অনেক পুরনো ছবিতে উল্টো আঁকা। iptables 1.8.10 (nf_tables)-এ আমরা উপরেরটাই দেখেছি। কাজে এর প্রভাব প্রায় নেই, কিন্তু ছবি না মিললে ভয় পাবেন না।

---

## 11.4 filter table: দারোয়ান

**কী:** হ্যাঁ/না সিদ্ধান্ত। **কখন:** ৯০% কাজ। **Chain:** INPUT, FORWARD, OUTPUT।

| প্রশ্ন | Chain | উদাহরণ |
|---|---|---|
| কে আমার server-এ ঢুকবে? | INPUT | `iptables -A INPUT -p tcp --dport 22 -s 198.51.100.10 -j ACCEPT` |
| আমার ভেতর দিয়ে কে কোথায় যাবে? | FORWARD | `iptables -A FORWARD -i lan0 -o wan0 -j ACCEPT` |
| আমার program কোথায় যেতে পারবে? | OUTPUT | `iptables -A OUTPUT -p tcp --dport 25 -j REJECT` |

`-t filter` লেখা লাগে না, এটাই default। নিচের দুটো হুবহু এক:

```bash
iptables           -A INPUT -p tcp --dport 80 -j ACCEPT
iptables -t filter -A INPUT -p tcp --dport 80 -j ACCEPT
```

⚠️ সাধারণ ভুল: port forward করা website আটকাতে INPUT-এ নিয়ম লেখা। Packet তো INPUT দিয়ে যায়ই না, যায় FORWARD দিয়ে (উপরের ভ্রমণ ২)। Docker-এও ঠিক এই গল্প (Module 20)।

---

## 11.5 nat table: ঠিকানা-লেখক

**কী:** চিঠির To বা From ঠিকানা বদল। **কখন:** একটা public IP দিয়ে অনেকে internet-এ, বা বাইরের port ভেতরের machine-এ।

| Target | কোন chain | কী বদলায় | উদাহরণ |
|---|---|---|---|
| `DNAT` | PREROUTING, OUTPUT | **To** (গন্তব্য) | port forward |
| `REDIRECT` | PREROUTING, OUTPUT | To = আমি নিজেই, অন্য port | 7000 → 80 |
| `SNAT` | POSTROUTING, INPUT | **From** (প্রেরক), স্থির IP | office gateway |
| `MASQUERADE` | POSTROUTING | From = card-এর বর্তমান IP | বাসার dynamic IP |
| `NETMAP` | PREROUTING, POSTROUTING, OUTPUT | পুরো network এক-এক করে | দুই অফিসের IP মিলে গেলে |

মনে রাখুন: **D**NAT = **D**estination, ঢোকার সময়। **S**NAT = **S**ource, বের হওয়ার সময়।

### REDIRECT: একই বাড়ির অন্য দরজা

```bash
iptables -t nat -A PREROUTING -p tcp --dport 7000 -j REDIRECT --to-ports 80
```

| অংশ | মানে |
|---|---|
| `-t nat` | ঠিকানা-বদল বিভাগ |
| `-A PREROUTING` | ঢুকেই, পথ ঠিক হওয়ার আগে |
| `--dport 7000` | ৭০০০ নম্বর দরজায় এলে |
| `-j REDIRECT --to-ports 80` | এই server-এরই ৮০ নম্বরে পাঠাও |

পরীক্ষা: `sudo ip netns exec hl-office curl http://198.51.100.20:7000/` → `hello 198.51.100.10, this is port 80`। কাজে লাগে: app root ছাড়া 8080-তে চলে, বাইরের মানুষ 80-তে আসে।

### ⭐ nat শুধু প্রথম চিঠিটা দেখে

একটা connection-এ হাজার packet থাকতে পারে। `nat`-এর নিয়ম শুধু **প্রথম** packet পড়ে, সিদ্ধান্ত খাতায় (conntrack) লেখে, বাকিরা খাতা দেখে নিজে নিজেই বদলে যায়।

Lab-এ একই নিয়ম দুই table-এ রেখে ৩ বার website খুললাম:

```
nat    PREROUTING   pkts 3     ← ৩ connection = ৩
mangle PREROUTING   pkts 15    ← সব packet
```

তাই দুটো নিয়ম:

1. **nat-এ কখনো block করবেন না।** iptables নিজেই আটকায়: `The "nat" table is not intended for filtering, the use of DROP is therefore inhibited.`
2. nat নিয়ম বদলালে **পুরনো connection পুরনো ঠিকানাতেই থাকে**। পরিষ্কার করতে: `conntrack -D -p tcp --orig-port-dst 9000`।

💡 মজার ব্যাপার: machine-এ কোথাও conntrack-এর দরকার না থাকলে (কোনো `ctstate` বা NAT নিয়মই নেই), nat table-এর গণনা ০ থাকে। খাতাই খোলা হয়নি, nat কী দেখবে! একটা `--ctstate` নিয়ম দিলেই গণনা শুরু।

### Hairpin NAT: নিজের বাড়িতে ফোন ⭐ (expert)

`db`-র মানুষ যদি বাইরের ঠিকানা `198.51.100.20:9000` দিয়ে নিজেরই পেছনের service খোঁজে, কাজ করে না। কেন? চিঠি যায় server হয়ে, কিন্তু উত্তর আসে সরাসরি, অচেনা ঠিকানা থেকে। ওষুধ: এই ক্ষেত্রে From-ও বদলাও।

```bash
iptables -t nat -A PREROUTING  -p tcp -d 198.51.100.20 --dport 9000 -j DNAT --to-destination 10.0.0.50:80
iptables -t nat -A POSTROUTING -s 10.0.0.0/24 -d 10.0.0.50 -p tcp --dport 80 -j MASQUERADE
```

Lab-এ দ্বিতীয় লাইন ছাড়া `curl` ঝুলে থাকে, দ্বিতীয় লাইন দিলে `hello 10.0.0.1, this is port 80`। (Office-এ বসে নিজের public domain না খুললে প্রায়ই এটাই কারণ।)

MASQUERADE ও port forward-এর পূর্ণ উদাহরণ Module 13-তে।

---

## 11.6 mangle table: stamp ও অদৃশ্য রঙ ⭐⭐

**কী:** mangle চিঠি আটকায় না, ঠিকানাও বদলায় না। দুটো কাজ করে:

1. **খামের গায়ের ছোট লেখা বদলায়** (TTL, DSCP, MSS), যা বাইরের দুনিয়াও দেখে।
2. **অদৃশ্য রঙ লাগায়** (mark), যা শুধু এই server-এর ভেতরে দেখা যায়, packet-এ লেখা হয় না।

**কখন লাগে?** সাধারণ একটা web server-এ প্রায় কখনো না। Router, VPN, দুই internet line, VoIP, transparent proxy-তে প্রায় সবসময়।

| Target | কী করে | আসল প্রয়োজন |
|---|---|---|
| `MARK` | packet-এ রঙ | ভিন্ন পথে পাঠানো, গতি ভাগ |
| `CONNMARK` | পুরো connection-এ রঙ | উত্তরও যেন একই পথে যায় |
| `TCPMSS` ⭐ | packet-এর মাপ ছোট রাখতে বলা | VPN-এ "ছোট পাতা খোলে, বড় file ঝোলে" |
| `DSCP` / `TOS` | "জরুরি" stamp | VoIP, video |
| `TTL` | কত ধাপ বাঁচবে | বিশেষ network |
| `TPROXY` | ঠিকানা না বদলেই proxy-তে | transparent proxy, CDN |
| `CLASSIFY` | সরাসরি `tc`-র শ্রেণি | গতি নিয়ন্ত্রণ |

### ৬.ক MARK: রঙ লাগিয়ে আলাদা রাস্তা ⭐

**গল্প:** অফিসে দুই internet: একটা দামি ও দ্রুত, একটা সস্তা। "HTTPS দামি line দিয়ে, বাকি সব সস্তা দিয়ে।" রাস্তা ঠিক করার লোক (routing) port বোঝে না, কিন্তু **রঙ** বোঝে।

```bash
# ১. রঙ লাগাও
iptables -t mangle -A PREROUTING -i lan0 -p tcp --dport 443 -j MARK --set-mark 0x10
# ২. "এই রঙ দেখলে ১০০ নম্বর রাস্তার খাতা দেখো"
ip rule add fwmark 0x10 table 100
# ৩. ১০০ নম্বর খাতায় অন্য রাস্তা
ip route add default via 198.51.100.66 table 100
```

| অংশ | মানে |
|---|---|
| `-t mangle -A PREROUTING` | রাস্তা ঠিক হওয়ার **আগে** রঙ লাগাতে হবে, পরে লাগালে লাভ নেই |
| `-j MARK --set-mark 0x10` | ১৬ নম্বর রঙ (hex-এ `0x10`) |
| `fwmark 0x10` | "firewall-এর লাগানো রঙ ১৬" |
| `table 100` | আলাদা রাস্তার খাতা (iptables-এর table নয়!) |

প্রমাণ, কোনো packet না পাঠিয়েই:

```bash
ip route get 192.0.2.1 mark 0x10
# 192.0.2.1 via 198.51.100.66 dev wan0 table 100 src 198.51.100.20 mark 0x10
```

(Lab-এর `198.51.100.66`-কে এখানে "দ্বিতীয় router" ধরে নিয়েছি। কাজ শেষে: `ip rule del fwmark 0x10; ip route flush table 100`।)

server-এর **নিজের** traffic-এ রঙ লাগাতে chain হবে `OUTPUT`। তখন kernel রঙ দেখে রাস্তা আবার নতুন করে ঠিক করে।

⚠️ আসল machine-এ দুই line থাকলে `rp_filter=1` ভিন্ন পথের packet ফেলে দিতে পারে। ওই card-এ `2` (loose) দিন (Module 23)।

### ৬.খ রঙ দিয়ে এক table থেকে আরেক table-এ খবর পাঠানো

mangle-এ চিনে রঙ লাগান, filter-এ রঙ দেখে সিদ্ধান্ত নিন:

```bash
iptables -t mangle -A PREROUTING -s 198.51.100.66 -j MARK --set-mark 0x66
iptables -A INPUT -m mark --mark 0x66 -j DROP
```

| অংশ | মানে |
|---|---|
| `-m mark --mark 0x66` | "গায়ে ০x৬৬ রঙ আছে?" |

Lab-এ `test`: hacker সব জায়গায় `timeout`, office সব `open`। এক শর্ত অনেক জায়গায় লাগলে এভাবে একবার চিনলেই হয়। বড় tool-গুলো (Kubernetes, Tailscale, অনেক VPN) ভেতরে এটাই করে, তাই তাদের mark-এর সাথে যেন আপনারটা না মেলে।

💡 **Mask:** `--set-xmark 0x10/0xff` মানে শুধু শেষ ৮ bit বদলাও, বাকিদের রঙ অক্ষত রাখো। অন্য tool-ও mark ব্যবহার করলে এভাবে লিখুন।

### ৬.গ CONNMARK: পুরো আলাপের রঙ ⭐

`MARK` এক packet-এর গায়ে, পরের packet-এ থাকে না। `CONNMARK` রঙটা conntrack-এর **খাতায়** লেখে, তাই connection-এর সব packet, এমনকি উত্তরও, একই রঙ পায়।

```bash
# ঢোকার পথে: খাতায় রঙ থাকলে packet-এ লাগাও, আর কিছু করার দরকার নেই
iptables -t mangle -A PREROUTING -j CONNMARK --restore-mark
iptables -t mangle -A PREROUTING -m mark ! --mark 0 -j ACCEPT
# নতুন আলাপ: রঙ ঠিক করো, তারপর খাতায় তোলো
iptables -t mangle -A PREROUTING -i wan0 -p tcp --dport 80 -j MARK --set-mark 0x1
iptables -t mangle -A PREROUTING -j CONNMARK --save-mark
# উত্তর বের হওয়ার সময়: খাতার রঙ আবার লাগাও
iptables -t mangle -A OUTPUT -j CONNMARK --restore-mark
```

| অংশ | মানে |
|---|---|
| `--save-mark` | packet-এর রঙ → খাতায় |
| `--restore-mark` | খাতার রঙ → packet-এ |
| `! --mark 0` | রঙ আছে (শূন্য **নয়**) |

Lab-এর গণনা: একবার website খুলতে ৫ packet এল। `MARK` চলল মাত্র **১ বার**, বাকি ৪টা খাতা থেকেই রঙ পেল। উত্তরের ৫টাও `0x1` রঙ পেল। `conntrack -L`-এ শেষে `mark=1`।

**আসল ব্যবহার:** server-এ দুই ISP। ISP-2 দিয়ে আসা অতিথির উত্তর যেন ISP-2 দিয়েই ফেরে। নইলে উত্তর ভুল IP থেকে যায় আর site "মাঝে মাঝে" খোলে।

### ৬.ঘ TCPMSS: VPN-এর বিখ্যাত রোগের ওষুধ ⭐⭐

**রোগ:** VPN বা PPPoE-তে Google খোলে, কিন্তু বড় পাতা বা file ঝুলে থাকে। **কারণ:** tunnel-এর মুখ ছোট (যেমন 1420), কিন্তু দুই পাশ বড় মাপের বাক্স (1500) পাঠাচ্ছে। মাঝপথে বাক্স আটকায়, আর "ছোট করো" খবরটা (ICMP) কেউ block করে রেখেছে।

**ওষুধ:** প্রথম হ্যালোতেই (SYN) লিখে দাও "আমাকে ছোট বাক্স পাঠিও":

```bash
iptables -t mangle -A FORWARD -p tcp --tcp-flags SYN,RST SYN -j TCPMSS --clamp-mss-to-pmtu
```

| অংশ | মানে |
|---|---|
| `FORWARD` | যাদের packet আমি পার করি (VPN server, router) |
| `--tcp-flags SYN,RST SYN` | SYN আর RST দেখো; শুধু SYN জ্বলা চাই। বাক্সের মাপ শুধু হ্যালোতেই বলা হয় |
| `TCPMSS` | **M**aximum **S**egment **S**ize: এক বাক্সে কত byte মাল |
| `--clamp-mss-to-pmtu` | পথের মাপ দেখে নিজে ঠিক করো |

হাতে মাপ দিতে: `--set-mss 1200`। Lab-এ এটা দিয়ে `tcpdump`-এ `db`-র কাছে পৌঁছানো SYN-এ দেখা গেল `mss 1200`।

### ৬.ঙ DSCP: "জরুরি" stamp

ফোনের কথা ১ সেকেন্ড দেরি হলে বিরক্তি, email ১০ সেকেন্ড দেরিতেও সমস্যা নেই। তাই ফোনের packet-এ stamp:

```bash
iptables -t mangle -A OUTPUT -p udp --sport 10000:20000 -j DSCP --set-dscp-class EF
```

| অংশ | মানে |
|---|---|
| `--sport 10000:20000` | Asterisk-এর কথার (RTP) port |
| `--set-dscp-class EF` | **E**xpedited **F**orwarding: সবার আগে পাঠাও |

`tcpdump -v`-এ `tos 0xb8` দেখা যাবে (EF-এর hex রূপ, Lab-এ মেলানো)। ⚠️ Stamp মানে অনুরোধ। আপনার router/switch মানতে configure করা থাকলে তবেই লাভ; public internet সাধারণত পাত্তা দেয় না।

### ৬.চ TTL: চিঠির আয়ু

প্রতিটা router TTL ১ কমায়, শূন্য হলে packet মরে (চিরকাল ঘোরা ঠেকাতে)।

```bash
iptables -t mangle -A POSTROUTING -o wan0 -j TTL --ttl-set 100
```

Office থেকে ping-এ দেখা গেল `ttl=100`। দরকার খুব কম: multicast বা বিশেষ network-এ। ⚠️ `--ttl-inc` দিয়ে বাড়ালে routing loop-এর packet আর মরবে না, পুরো network বসে যেতে পারে।

### ৬.ছ TPROXY ও CLASSIFY (জেনে রাখুন)

- **TPROXY** ঠিকানা **না বদলে** packet একটা local proxy-র হাতে দেয়, তাই proxy আসল গন্তব্য দেখে। REDIRECT-এ সেটা হারায় (conntrack ঘেঁটে বের করতে হয়)। সাথে `ip rule` আর proxy-তে `IP_TRANSPARENT` লাগে, তাই proxy-র নিজের documentation ধরে করুন।
- **CLASSIFY** packet-কে `tc`-র একটা গতির শ্রেণিতে ফেলে: `-t mangle -A POSTROUTING -o wan0 -p tcp --sport 80 -j CLASSIFY --set-class 1:20`। আগে `tc qdisc` বানানো থাকতে হবে।

### mangle-এর চার ভুল ⚠️

1. mangle-এ block করা। সম্ভব, কিন্তু পরে কেউ খুঁজে পাবে না। Block = filter।
2. রাস্তা বদলানোর MARK `POSTROUTING`-এ লাগানো। তখন রাস্তা ঠিক হয়ে গেছে।
3. ভাবা যে mark অন্য server-এ পৌঁছায়। না, শুধু এই kernel-এর ভেতরে। বাইরে পাঠাতে DSCP।
4. `iptables -F` দিয়ে ভাবা mangle-ও পরিষ্কার। না, শুধু filter! (11.9 দেখুন।)

---

## 11.7 raw table: খাতায় ওঠার আগে

**কী:** conntrack-এর খাতায় নাম ওঠার **আগের** একমাত্র জায়গা। **কখন:** সেকেন্ডে লাখো packet, বা TRACE।

খাতায় লেখারও খরচ আছে। খুব ব্যস্ত DNS server-এ প্রতিটা প্রশ্ন আলাদা "আলাপ", খাতা ভরে যায়। তাই বলি "এদের লিখো না":

```bash
iptables -t raw -A PREROUTING -p udp --dport 53 -j CT --notrack
iptables -t raw -A OUTPUT     -p udp --sport 53 -j CT --notrack
iptables -A INPUT -p udp --dport 53 -j ACCEPT
```

| অংশ | মানে |
|---|---|
| `-j CT --notrack` | conntrack-এ তুলো না (পুরনো নাম `-j NOTRACK`) |
| দ্বিতীয় লাইন | উত্তরও তুলো না, দুই দিকই লাগবে |
| তৃতীয় লাইন | ⚠️ এরা `ESTABLISHED` বা `NEW` কোনোটাই নয়, তাই **state ছাড়া** ACCEPT লাগবেই |

এদের অবস্থার নাম `UNTRACKED`: `-m conntrack --ctstate UNTRACKED` দিয়েও ধরা যায়। Lab-এ port 80-তে notrack দিয়ে website ও SSH দুটোই খুললাম: খাতায় শুধু 22 উঠল, 80 উঠল না, অথচ website চলল।

⚠️ Notrack packet-এ **NAT কাজ করে না** (nat খাতা-নির্ভর)। Docker বা port forward-এর traffic-এ দেবেন না।

raw-এর আরও দুই কাজ:

| কাজ | উদাহরণ |
|---|---|
| সবচেয়ে সস্তা DROP: হামলাকারীকে খাতায় ওঠার আগেই | `iptables -t raw -A PREROUTING -m set --match-set badguys src -j DROP` (ipset, Module 14) |
| TRACE: packet-এর পায়ে GPS | Module 13 |

আর FTP বা SIP-এর মতো পুরনো protocol-এ সাহায্যকারী (helper) লাগলে এখন raw-এ বলে দিতে হয়: `-t raw -A PREROUTING -p tcp --dport 21 -j CT --helper ftp`।

---

## 11.8 security table: SELinux-এর গোয়েন্দা

**কী:** packet-এ SELinux label লাগায় (`SECMARK`), যাতে SELinux policy বলতে পারে "শুধু `httpd` এই packet ছুঁতে পারবে"। **কখন:** সামরিক/সরকারি ধরনের কড়া (MLS) পরিবেশে। সাধারণ server-এ খালি থাকাই স্বাভাবিক।

```bash
# 🔴 SELinux চালু থাকলে
iptables -t security -A INPUT -p tcp --dport 80 -j SECMARK --selctx system_u:object_r:httpd_packet_t:s0
iptables -t security -A INPUT -j CONNSECMARK --save
```

SELinux ছাড়া machine-এ এটা error দেয় (Ubuntu lab-এ দিয়েছে, তাই পুরোটা এখানে পরীক্ষিত নয়)। এই table filter-এর **পরে**, তাই শুধু অনুমতি পাওয়া packet-ই এখানে পৌঁছায়।

---

## 11.9 সব table দেখা, মোছা ও ফাঁদ ⚠️⭐

`iptables -L` বা `iptables -F` **শুধু filter** ছোঁয়। nat বা mangle-এর ভূত থেকে যায়, আর মানুষ ঘণ্টার পর ঘণ্টা খোঁজে।

```bash
iptables-save                                 # সব table একসাথে দেখা ⭐
iptables -t mangle -L -n -v --line-numbers    # একটা table, গণনা সহ
```

পুরো পরিষ্কার (নিরাপদ ক্রমে):

```bash
iptables -P INPUT ACCEPT; iptables -P FORWARD ACCEPT; iptables -P OUTPUT ACCEPT
for t in raw mangle nat filter security; do
  iptables -t "$t" -F      # নিয়ম মোছো
  iptables -t "$t" -X      # নিজের chain মোছো
done
```

⚠️ Docker, Kubernetes বা VPN চললে `nat` মুছলে তাদের network ভাঙবে। পরে `systemctl restart docker`।

---

## 11.10 নিজের chain: jump, goto, RETURN

বড় firewall-কে ছোট ছোট খাতায় ভাগ করুন, যেমন program-এ function।

```bash
iptables -N WEB                                   # নতুন খাতা
iptables -A WEB -s 198.51.100.66 -j RETURN        # hacker: এই খাতা ছেড়ে ফেরত যাও
iptables -A WEB -j ACCEPT                         # বাকিরা ঢোকো
iptables -A INPUT -p tcp --dport 80 -j WEB        # ৮০-তে এলে WEB খাতা দেখো
iptables -A INPUT -p tcp --dport 80 -j DROP       # ফেরত এলে এখানে
```

`test`: hacker-এর 80 `timeout`, office-এর `open`। Hacker WEB থেকে `RETURN` হয়ে INPUT-এর **পরের** লাইনে নামল, সেখানে DROP।

| শব্দ | মানে | খেলার উপমা |
|---|---|---|
| `-j CHAIN` (jump) | যাও, শেষ হলে **এখানেই ফিরো** | বন্ধুর বাসায় গিয়ে নিজের বাসায় ফেরা |
| `-g CHAIN` (goto) | যাও, শেষ হলে এখানে ফিরো **না** | বাসা বদল। Built-in chain থেকে গেলে শেষে policy চলে |
| `-j RETURN` | এখনই ফেরো | |
| built-in chain-এ `RETURN` | policy চলে | |

| Command | কাজ |
|---|---|
| `iptables -E WEB SITE` | নাম বদল (r**E**name) |
| `iptables -F WEB` তারপর `-X WEB` | মোছা। আগে যারা এখানে পাঠায় তাদের নিয়ম মুছুন, নইলে `CHAIN_DEL failed (Device or resource busy)` |

নিজের chain-এর policy হয় না। শেষ পর্যন্ত কিছু না মিললে আগের chain-এ ফেরে।

---

## 11.11 কোন কাজে কোন table: সিদ্ধান্তের গাছ ⭐⭐

```
কী করতে চাই?
├─ আটকাব / ঢুকতে দেব ───────────────► filter
│    └─ লাখো packet-এর হামলা, CPU শেষ ► raw PREROUTING + ipset
├─ To/From ঠিকানা বা port বদলাব ─────► nat
├─ এই traffic অন্য রাস্তা/গতি পাবে ───► mangle MARK (+ ip rule / tc)
├─ VPN-এ বড় file ঝোলে ──────────────► mangle TCPMSS
├─ ফোন/video আগে যাক ───────────────► mangle DSCP
├─ conntrack খাতা ভরে যাচ্ছে ─────────► raw CT --notrack
├─ packet কোথায় হারাচ্ছে ─────────────► raw TRACE
└─ SELinux label ────────────────────► security
```

## 11.12 nftables-এ এদের কী হলো?

nftables-এ বাঁধা table নেই। নিজে table বানান, chain-এর `type`, `hook` ও `priority` দিয়ে একই জায়গা পান:

| iptables | nftables chain-এর প্রথম লাইন |
|---|---|
| raw PREROUTING | `type filter hook prerouting priority raw;` |
| mangle PREROUTING | `type filter hook prerouting priority mangle;` |
| mangle OUTPUT | `type route hook output priority mangle;` ⭐ `route`, নইলে mark দেখে রাস্তা বদলায় না |
| nat PREROUTING | `type nat hook prerouting priority dstnat;` |
| nat POSTROUTING | `type nat hook postrouting priority srcnat;` |
| filter INPUT | `type filter hook input priority filter;` |

| iptables target | nft (`iptables-translate`-এর ফল) |
|---|---|
| `MARK --set-mark 0x10` | `meta mark set 0x10` |
| `CONNMARK --restore-mark` | `meta mark set ct mark` |
| `TCPMSS --clamp-mss-to-pmtu` | `tcp option maxseg size set rt mtu` |
| `DSCP --set-dscp-class EF` | `ip dscp set ef` |
| `CT --notrack` | `notrack` |

---

## ✅ Checkpoint

- [ ] "Table = কেন, Chain = কখন" নিজের ভাষায় বোঝাতে পারি
- [ ] পাঁচ table-এর কাজ, আর কোন chain-এ আছে, **কারণসহ**
- [ ] DNAT-এর পর FORWARD-এ কোন ঠিকানা লিখব
- [ ] nat কেন শুধু প্রথম packet দেখে, আর তাই সেখানে কেন block নয়
- [ ] MARK, CONNMARK ও DSCP-র পার্থক্য
- [ ] VPN-এ বড় file ঝুললে কোন এক লাইন
- [ ] notrack-এর তিন শর্ত (দুই দিক, state ছাড়া ACCEPT, NAT নয়)
- [ ] `iptables -F` কোন table মোছে, কোনগুলো মোছে না

## 🧪 Practice (netlab)

1. `packet-tour.sh` চালান। ভ্রমণ ২-এ কোন জায়গায় গন্তব্য বদলাল, কেন?
2. 11.6-এর ৬.খ বানিয়ে `test` চালান, তারপর `iptables -F` দিয়ে আবার `test`। hacker ফিরে এল কেন? `iptables-save`-এ mangle-এর নিয়ম কি এখনও আছে?
3. `REDIRECT` দিয়ে 2200 → 22 করুন। তারপর filter-এ `--dport 2200` DROP দিন। কাজ করল? কেন না? (ইঙ্গিত: ভ্রমণ ২।)
4. port 80-তে notrack দিন, আর filter-এ শুধু `--ctstate NEW,ESTABLISHED -j ACCEPT` ও policy DROP রাখুন। Website খোলে? সারান।
5. TCPMSS 1000 দিয়ে `hl-db`-তে `tcpdump -ni eth0 -v tcp` চালিয়ে `mss` দেখুন।

---

[⬅ পূর্ববর্তী: iptables Basics](10-iptables-basics.md) | [Course home](README.md) | [পরবর্তী: iptables দিয়ে পূর্ণ Server Firewall ➡](12-iptables-server-firewall.md)
