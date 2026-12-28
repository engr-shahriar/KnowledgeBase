# Module 13: nftables Basics: নতুন ভাষা, পরিষ্কার চিন্তা

[⬅ পূর্ববর্তী: iptables Advanced](12-iptables-advanced.md) | [Course home](README.md) | [পরবর্তী: nftables দিয়ে পূর্ণ Server Firewall ➡](14-nftables-server-firewall.md)

**Level:** Intermediate · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ (netlab-এ)

---

## 13.1 কেন নতুন ভাষা?

| | iptables | nftables |
|---|---|---|
| IPv4 ও IPv6 | দুই tool, দুই খাতা | **এক খাতা** (`inet`) ⭐ |
| অনেক IP/port | আলাদা ipset | নিজের ভেতরেই set ও map |
| একবারে বদল | `iptables-restore` | স্বাভাবিক নিয়মই এটা |
| Log + drop | দুই নিয়ম | এক নিয়ম |
| Table/chain | আগে থেকে বানানো | নিজে বানান, যা লাগে শুধু তা-ই |
| পড়তে | `-m multiport --dports 80,443` | `tcp dport { 80, 443 }` |

Debian 10+ ও RHEL 8+ থেকে nftables-ই মূল ব্যবস্থা।

---

## 13.2 বাক্স, তাক, কাগজ

```
table  = বাক্স          (নাম আপনি দেবেন)
 └─ chain = তাক         (কোন চেকপোস্টে বসবে বলে দিতে হয়)
     └─ rule = কাগজ     (একটা নির্দেশ)
```

নতুন nftables সম্পূর্ণ **খালি**। কোনো INPUT chain আগে থেকে নেই। আপনি বানিয়ে বলে দেবেন "এটাকে input চেকপোস্টে ঝোলাও"।

**Family** (বাক্সের ধরন):

| Family | কী ধরে |
|---|---|
| `inet` ⭐ | IPv4 + IPv6 দুটোই |
| `ip` / `ip6` | শুধু একটা |
| `arp`, `bridge`, `netdev` | বিশেষ কাজ |

---

## 13.3 প্রথম firewall, হাতে হাতে ⭐

```bash
sudo bash netlab.sh up
sudo ip netns exec hl-server bash
```

**ধাপ ১: বাক্স**

```bash
nft add table inet fw
```

| অংশ | মানে |
|---|---|
| `nft` | tool |
| `add table` | নতুন বাক্স |
| `inet` | IPv4 ও IPv6 দুটোর জন্য |
| `fw` | নাম, যা খুশি |

**ধাপ ২: তাক, চেকপোস্টে ঝোলানো**

```bash
nft add chain inet fw input '{ type filter hook input priority filter; policy accept; }'
```

| অংশ | মানে |
|---|---|
| `chain inet fw input` | `fw` বাক্সে `input` নামের তাক |
| `type filter` | কাজ: ছাঁকা (অন্যগুলো `nat`, `route`) |
| `hook input` | কোন চেকপোস্ট ⭐ আসল কথা এটাই, নাম নয় |
| `priority filter` | একই চেকপোস্টে অনেক তাক থাকলে কে আগে (`filter` = 0; ছোট সংখ্যা আগে) |
| `policy accept` | কিছু না মিললে ঢুকতে দাও (আপাতত!) |

⚠️ `{ }` আর `;` shell-এর বিশেষ চিহ্ন, তাই পুরোটা একক উদ্ধৃতি `'...'`-এ।

**ধাপ ৩: কাগজ (নিয়ম)**

```bash
nft add rule inet fw input iif lo accept
nft add rule inet fw input ct state established,related accept
nft add rule inet fw input ct state invalid drop
nft add rule inet fw input ip saddr 198.51.100.10 tcp dport 22 accept
nft add rule inet fw input tcp dport '{ 80, 443 }' accept
```

শেষের আগেরটা ভেঙে:

```
nft add rule   inet fw input    ip saddr 198.51.100.10    tcp dport 22     accept
│              │                │                         │                └─ সিদ্ধান্ত
│              │                │                         └─ TCP-র গন্তব্য port 22
│              │                └─ IP খামের প্রেরক-ঠিকানা (source address)
│              └─ কোন বাক্সের কোন তাকে
└─ নতুন নিয়ম শেষে যোগ
```

প্রায় ইংরেজি বাক্যের মতো পড়া যায়!

**ধাপ ৪: এবার default বন্ধ**

```bash
nft add chain inet fw input '{ policy drop; }'
```

(একই chain আবার `add` করলে শুধু policy বদলায়, নিয়ম থাকে।)

`sudo bash netlab.sh test` চালান: port-এর ফল Module 11-এর মতোই। শুধু `ping` এখন `no`, কারণ ICMP-র নিয়ম লিখিনি। আসল server-এ ICMP, বিশেষ করে IPv6-এর ICMPv6, খুলতেই হবে; পূর্ণ file Module 14-তে।

---

## 13.4 দেখা

```bash
nft list ruleset                       # সব
nft list tables
nft list table inet fw
nft list chain inet fw input
nft -a list chain inet fw input        # -a = handle নম্বর সহ ⭐
nft -n list ruleset                    # নামের বদলে সংখ্যা
```

---

## 13.5 যোগ, ঢোকানো, বদল, মোছা

nftables-এ প্রতিটা নিয়মের একটা **handle** (স্থায়ী roll নম্বর) আছে। iptables-এর লাইন নম্বরের মতো এটা বদলায় না।

```bash
nft -a list chain inet fw input
#   tcp dport { 80, 443 } accept # handle 9
```

| কাজ | Command |
|---|---|
| শেষে যোগ | `nft add rule inet fw input ...` |
| শুরুতে | `nft insert rule inet fw input ...` |
| handle 9-এর **পরে** | `nft add rule inet fw input handle 9 ...` |
| handle 9-এর **আগে** | `nft insert rule inet fw input handle 9 ...` |
| বদলাও | `nft replace rule inet fw input handle 9 ...` |
| মোছো | `nft delete rule inet fw input handle 9` |
| তাক খালি | `nft flush chain inet fw input` ⚠️ policy থাকে! |
| বাক্স মোছো | `nft delete table inet fw` |
| সব মোছো | `nft flush ruleset` ⚠️ Docker, fail2ban সহ সব |

💡 iptables-এর উল্টো, `nft flush ruleset`-এ chain-ও চলে যায়, তাই policy-ও। ফলে সব **খোলা** হয়, আটকে যান না।

---

## 13.6 শর্ত লেখার অভিধান ⭐

| চাই | লিখি |
|---|---|
| Source IPv4 | `ip saddr 10.0.0.0/24` |
| Source IPv6 | `ip6 saddr 2001:db8::/32` |
| Port | `tcp dport 22`, `udp dport 53` |
| অনেক port | `tcp dport { 22, 80, 443 }` |
| Range | `tcp dport 8000-8100` |
| ছাড়া | `ip saddr != 10.0.0.0/24` |
| Interface ঢোকার | `iifname "wan0"` |
| Interface বের হওয়ার | `oifname "wan0"` |
| স্মৃতি | `ct state new` |
| Ping | `icmp type echo-request` / `icmpv6 type echo-request` |
| TCP/UDP একসাথে | `meta l4proto { tcp, udp } th dport 53` |
| হার সীমা | `limit rate 5/second` |
| গণনা | `counter` |
| ডায়েরি | `log prefix "X: "` |
| নোট | `comment "office"` |

`iif` বনাম `iifname`: `iif` interface-এর নম্বর মনে রাখে (দ্রুত, কিন্তু নিয়ম বসানোর সময় interface থাকতেই হবে), `iifname` নাম মেলায় (wg0, docker0-এর মতো পরে আসা interface-এর জন্য এটা)। `lo` সবসময় থাকে, তাই `iif lo` ঠিক আছে।

**`counter` মনে রাখুন:** iptables-এ গণনা নিজে থেকেই হয়, nftables-এ লিখে দিতে হয়: `tcp dport 22 counter accept`।

---

## 13.7 একাধিক কাজ এক নিয়মে

```bash
nft add rule inet fw input tcp dport 3306 counter log prefix '"DB-KNOCK: "' drop
```

বাম থেকে ডানে: মিলল? → গোনো → লেখো → ফেলে দাও। সিদ্ধান্ত (`accept`/`drop`) সবার শেষে।

---

## 13.8 iptables জানা মানুষের অনুবাদ টেবিল

| iptables | nftables |
|---|---|
| `-A INPUT` | `add rule inet fw input` |
| `-I INPUT` | `insert rule inet fw input` |
| `-s X` / `-d X` | `ip saddr X` / `ip daddr X` |
| `-p tcp --dport 22` | `tcp dport 22` |
| `-m multiport --dports 80,443` | `tcp dport { 80, 443 }` |
| `-i eth0` / `-o eth0` | `iifname "eth0"` / `oifname "eth0"` |
| `--ctstate NEW` | `ct state new` |
| `-m limit --limit 5/min` | `limit rate 5/minute` |
| `-j ACCEPT` / `DROP` / `REJECT` | `accept` / `drop` / `reject` |
| `-j REJECT --reject-with tcp-reset` | `reject with tcp reset` |
| `-P INPUT DROP` | chain-এ `policy drop;` |
| `iptables-save` | `nft list ruleset` |
| `iptables-restore < f` | `nft -f f` |

---

## ✅ Checkpoint

- [ ] table → chain → rule
- [ ] `hook input` আর chain-এর নামের পার্থক্য
- [ ] `inet` family কেন দারুণ
- [ ] handle দিয়ে মোছা
- [ ] `counter` নিজে লিখতে হয়
- [ ] `flush chain` বনাম `flush ruleset`

## 🧪 Practice (netlab)

1. 13.3 হাতে টাইপ করে বানান, `test` মেলান।
2. একটা `counter drop` নিয়ম 8080-র জন্য `insert` করুন, hacker দিয়ে টোকা দিয়ে counter দেখুন, handle দিয়ে মুছুন।
3. chain-এর নাম `input` বদলে `bagan` দিয়ে (hook input রেখে) বানান। কাজ করে? কেন?
4. Module 10-এর Practice ১-এর নিয়মটা nftables-এ লিখুন।

---

[⬅ পূর্ববর্তী: iptables Advanced](12-iptables-advanced.md) | [Course home](README.md) | [পরবর্তী: nftables দিয়ে পূর্ণ Server Firewall ➡](14-nftables-server-firewall.md)
