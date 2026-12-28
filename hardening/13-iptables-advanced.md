# Module 13: iptables Advanced: Rate limit, ipset, NAT ও Trace

[⬅ পূর্ববর্তী: iptables দিয়ে পূর্ণ Server Firewall](12-iptables-server-firewall.md) | [Course home](README.md) | [পরবর্তী: ipset গভীরে ➡](14-ipset.md)

**Level:** Advanced · **সময়:** ৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 13.1 তিন ধরনের "বেশি হয়ে যাচ্ছে"

| Module | প্রশ্ন | হিসাব |
|---|---|---|
| `limit` | মোট কত দ্রুত? | সবার জন্য এক বাক্স |
| `hashlimit` ⭐ | **এই IP** কত দ্রুত? | প্রতি IP-র আলাদা বাক্স |
| `connlimit` | **এই IP**-র একসাথে কয়টা connection খোলা? | চলমান সংখ্যা |
| `recent` | এই IP কি একটু আগেও এসেছিল? | নোটবুক |

### hashlimit

```bash
iptables -A INPUT -p tcp --dport 443 -m conntrack --ctstate NEW \
  -m hashlimit --hashlimit-name https --hashlimit-mode srcip \
  --hashlimit-above 10/second --hashlimit-burst 20 -j DROP
```

| অংশ | মানে |
|---|---|
| `--hashlimit-name https` | এই হিসাবের খাতার নাম |
| `--hashlimit-mode srcip` | প্রতি source IP-র আলাদা বাক্স |
| `--hashlimit-above 10/second` | সেকেন্ডে ১০টার **বেশি** হলে মিলবে |
| `--hashlimit-burst 20` | হঠাৎ ২০টা পর্যন্ত মাফ |

এই নিয়মটা "বেশি হলে DROP", তাই এর **পরে** সাধারণ ACCEPT থাকবে। Lab-এ দ্রুত ৪০টা connection চেষ্টায় ২৬টা ঢুকেছে, বাকিটা আটকেছে।

### connlimit

```bash
iptables -A INPUT -p tcp --syn --dport 80 \
  -m connlimit --connlimit-above 3 --connlimit-mask 32 \
  -j REJECT --reject-with tcp-reset
```

| অংশ | মানে |
|---|---|
| `--syn` | শুধু নতুন connection-এর প্রথম packet |
| `--connlimit-above 3` | একসাথে ৩টার বেশি |
| `--connlimit-mask 32` | প্রতিটা IP আলাদা (24 = পুরো পাড়া মিলে) |

Lab-এ ৬টা খোলার চেষ্টা: ৩টা সফল, ৪–৬ `Connection refused`। (শেখার জন্য ৩; আসল website-এ browser একাই অনেকগুলো খোলে, আর এক office/মোবাইল operator-এর হাজার মানুষ এক IP থেকে আসতে পারে। তাই ৫০–১০০ থেকে শুরু করুন।)

---

## 13.2 ipset: হাজার IP, এক নিয়ম ⭐

১০,০০০ খারাপ IP-র জন্য ১০,০০০ নিয়ম লিখলে প্রতিটা packet ১০,০০০ লাইন পড়বে। ipset হলো অভিধানের মতো: এক ঝলকে "আছে/নেই"।

```bash
ipset create badguys hash:net timeout 3600
ipset add badguys 198.51.100.66
ipset add badguys 203.0.113.0/24 timeout 86400
iptables -I INPUT -m set --match-set badguys src -j DROP
ipset list badguys
```

| অংশ | মানে |
|---|---|
| `create badguys` | `badguys` নামের তালিকা |
| `hash:net` | IP ও network রাখা যাবে (`hash:ip` = শুধু IP) |
| `timeout 3600` | ১ ঘণ্টা পর নিজে মুছে যাবে |
| `--match-set badguys src` | packet-এর **source** তালিকায় আছে? |

```bash
ipset test badguys 198.51.100.66      # আছে কি না
ipset del  badguys 198.51.100.66      # বাদ
ipset save > /etc/ipset.conf          # reboot-এর জন্য রাখা
ipset restore -! < /etc/ipset.conf    # -! = আগে থেকে থাকলে সমস্যা নেই
```

এটা শুধু স্বাদ নেওয়া। সব ধরন, auto-ban, `swap`, ufw/Docker-এর সাথে জোড়া: **পরের module (14)** পুরোটাই ipset।

⚠️ Boot-এ iptables নিয়মের **আগে** ipset restore হতে হবে (🟠 package `ipset-persistent`)। nftables-এ এই ঝামেলাই নেই, set built-in।

---

## 13.3 অদ্ভুত packet (scan-এর ছদ্মবেশ)

```bash
# কোনো flag নেই (NULL scan)
iptables -t raw -A PREROUTING -p tcp --tcp-flags ALL NONE -j DROP
# FIN+URG+PSH জ্বলছে (Xmas scan 🎄)
iptables -t raw -A PREROUTING -p tcp --tcp-flags ALL FIN,PSH,URG -j DROP
# SYN আর FIN একসাথে ("হ্যালো বিদায়")
iptables -t raw -A PREROUTING -p tcp --tcp-flags SYN,FIN SYN,FIN -j DROP
```

`--tcp-flags দেখো জ্বলবে`: প্রথম অংশে যে flag গুলো পরীক্ষা করব, দ্বিতীয় অংশে যেগুলো জ্বলা থাকলে মিলবে।

💡 সত্যি কথা: conntrack-এর `INVALID → DROP` আর default DROP থাকলে এগুলোর বেশিরভাগ এমনিতেই আটকায়। ব্লগের ৫০ লাইনের "anti-hacker iptables script"-এ মুগ্ধ হবেন না; ছোট ও বোঝা যায় এমন firewall-ই ভালো।

---

## 13.4 NAT: খামের ঠিকানা বদল

`hl-server`-এর পেছনে `db` (10.0.0.50) লুকানো। তার private IP internet-এ অচল।

### Masquerade: ভেতরের সবাই এক নামে বাইরে যায়

অফিসের সব চিঠি যেমন একই অফিস-ঠিকানা দিয়ে যায়:

```bash
sysctl -w net.ipv4.ip_forward=1          # "আমি অন্যের packet পার করব"
iptables -t nat -A POSTROUTING -s 10.0.0.0/24 -o wan0 -j MASQUERADE
iptables -P FORWARD DROP
iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A FORWARD -i lan0 -o wan0 -j ACCEPT
```

| অংশ | মানে |
|---|---|
| `-t nat` | ঠিকানা-বদল বিভাগ |
| `POSTROUTING` | বের হওয়ার ঠিক আগে |
| `-s 10.0.0.0/24 -o wan0` | ভেতরের কেউ বাইরের card দিয়ে গেলে |
| `MASQUERADE` | প্রেরকের জায়গায় আমার IP লেখো |

IP স্থির হলে `-j SNAT --to-source 198.51.100.20` একটু দ্রুত।

### DNAT (port forward): রিসেপশনিস্ট

"৯০০০ নম্বরে কেউ চাইলে ভেতরের 10.0.0.50-এর ৮০-তে পাঠাও":

```bash
iptables -t nat -A PREROUTING -i wan0 -p tcp --dport 9000 -j DNAT --to-destination 10.0.0.50:80
iptables -A FORWARD -i wan0 -p tcp -d 10.0.0.50 --dport 80 -m conntrack --ctstate NEW -j ACCEPT
#                                    └─ খেয়াল করুন: এখানে নতুন ঠিকানা ও port, কারণ DNAT আগে হয়ে গেছে
```

পরীক্ষা: `sudo ip netns exec hl-office curl http://198.51.100.20:9000/`

⭐ DNAT শুধু ঠিকানা বদলায়, **অনুমতি দেয় না**। FORWARD-এ আলাদা অনুমতি লাগে। নতুনদের port forward কাজ না করার এক নম্বর কারণ।

---

## 13.5 বের হওয়া নিয়ন্ত্রণ (egress)

```bash
iptables -A OUTPUT -o lo -j ACCEPT
iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -p udp -m multiport --dports 53,123 -j ACCEPT
iptables -A OUTPUT -p tcp -m multiport --dports 53,80,443 -j ACCEPT
iptables -A OUTPUT -m limit --limit 5/minute -j LOG --log-prefix "FW-OUT: "
iptables -P OUTPUT DROP
```

আরও সূক্ষ্ম, শুধু এক user-কে:

```bash
iptables -A OUTPUT -m owner --uid-owner www-data -p tcp --dport 25 -j REJECT
```

`owner` module শুধু OUTPUT-এ চলে, কারণ শুধু নিজের program-এর মালিক আমরা জানি। Web app hack হলে spam পাঠানো বন্ধ।

---

## 13.6 Troubleshooting: packet হারাল কোথায়? ⭐

**ধাপ ১: Counter।**

```bash
iptables -Z; (চেষ্টা করুন); iptables -L -n -v --line-numbers | awk '$2 > 0'
```

**ধাপ ২: tcpdump।** Packet কি আদৌ card পর্যন্ত আসছে? `tcpdump` INPUT firewall-এর **আগে** দেখে। তাই tcpdump-এ SYN দেখা যায় কিন্তু উত্তর নেই = firewall বা service সমস্যা। SYN-ই নেই = সমস্যা বাইরে (cloud security group, router)।

**ধাপ ৩: TRACE।** Packet-এর পায়ে GPS:

```bash
iptables -t raw -A PREROUTING -s 198.51.100.66 -p tcp --dport 3306 -j TRACE
xtables-monitor --trace              # (nf_tables version-এ)
iptables -t raw -D PREROUTING -s 198.51.100.66 -p tcp --dport 3306 -j TRACE   # শেষে মুছুন!
```

⚠️ netlab-এ LOG নিয়মের লেখা দেখতে আগে আসল machine-এ: `sudo sysctl -w net.netfilter.nf_log_all_netns=1`, তারপর `sudo dmesg | grep FW-DROP`। Namespace-এর log default-এ চাপা থাকে।

---

## 13.7 conntrack-এর খাতা ভরে গেলে

`dmesg`-এ `nf_conntrack: table full, dropping packet` মানে স্মৃতির খাতা ভর্তি, নতুন অতিথি ফেরত যাচ্ছে।

```bash
sysctl net.netfilter.nf_conntrack_count net.netfilter.nf_conntrack_max
sudo sysctl -w net.netfilter.nf_conntrack_max=262144       # স্থায়ী: /etc/sysctl.d/
```

সাধারণ traffic বাড়লে বাড়ান; হামলা হলে আগে কারণ থামান (Module 31)।

---

## 13.8 nftables-এ অনুবাদ

```bash
iptables-translate -A INPUT -p tcp --dport 22 -s 198.51.100.10 -m conntrack --ctstate NEW -j ACCEPT
```

```
nft 'add rule ip filter INPUT ip saddr 198.51.100.10 tcp dport 22 ct state new counter accept'
```

পুরো firewall: `iptables-save > fw.v4 && iptables-restore-translate -f fw.v4 > fw.nft`। ফলটা কাঁচা, set দিয়ে গুছিয়ে নিন। সেই নতুন ভাষা শুরু Module 15-তে; তার আগে ipset।

---

## ✅ Checkpoint

- [ ] `limit`, `hashlimit`, `connlimit`, `recent` কখন কোনটা
- [ ] ipset কেন দ্রুত
- [ ] MASQUERADE বনাম DNAT, কোনটা কোন hook-এ
- [ ] Port forward-এ FORWARD অনুমতি
- [ ] তিন ধাপের troubleshooting

## 🧪 Practice (netlab)

1. ipset দিয়ে hacker block করে `test` চালান, তারপর `timeout 20` দিয়ে ২০ সেকেন্ড পর নিজে খুলে যাওয়া দেখুন।
2. 13.4-এর port forward বানান, FORWARD নিয়মটা ইচ্ছা করে বাদ দিয়ে দেখুন কী হয়।
3. hacker থেকে `nmap -sX -p 80 198.51.100.20` (Xmas scan) চালিয়ে counter-এ ধরুন।
4. আপনার Module 12-এর firewall `iptables-restore-translate` দিয়ে অনুবাদ করুন।

---

[⬅ পূর্ববর্তী: iptables দিয়ে পূর্ণ Server Firewall](12-iptables-server-firewall.md) | [Course home](README.md) | [পরবর্তী: ipset গভীরে ➡](14-ipset.md)
