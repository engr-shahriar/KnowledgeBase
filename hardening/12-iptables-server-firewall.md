# Module 12: iptables দিয়ে পূর্ণ Server Firewall

[⬅ পূর্ববর্তী: iptables-এর ৫ Table ও ৫ Chain](11-iptables-tables-and-chains.md) | [Course home](README.md) | [পরবর্তী: iptables Advanced ➡](13-iptables-advanced.md)

**Level:** Intermediate · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 12.1 লক্ষ্য

Module 01-এর দোকানের website:

| কে | কোথায় | সিদ্ধান্ত |
|---|---|---|
| সবাই | 80, 443 | ✅ |
| office | 22 | ✅ (মিনিটে ৫টা নতুন connection) |
| সবাই | ping | ✅ সীমিত |
| বাকি সব | | ❌ log + drop |

---

## 12.2 এক এক লাইন করে বানাই ⭐

`hl-server`-এর ভেতরে, খালি firewall থেকে শুরু। **ক্রম লক্ষ্য করুন: policy সবার শেষে।**

### ① নিজের সাথে কথা

```bash
iptables -A INPUT -i lo -j ACCEPT
```

`lo` = loopback, machine-এর নিজের ভেতরের ফোন লাইন। Web app নিজের database-এর সাথে এই লাইনেই কথা বলে। বন্ধ করলে অদ্ভুত সব সমস্যা।

### ② চেনা কথাবার্তা

```bash
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
```

| অংশ | মানে |
|---|---|
| `-m conntrack` | দারোয়ানের স্মৃতির বাক্স খোলো |
| `--ctstate ESTABLISHED,RELATED` | যার সাথে কথা চলছে, বা তার আত্মীয় |

এটা না দিলে `apt update`-ও চলবে না: আপনার প্রশ্ন বের হবে, উত্তর ঢুকতে পারবে না। এটা উপরে রাখি কারণ ৯৯% packet এখানেই মেলে, তাই firewall দ্রুত চলে।

### ③ মাথামুণ্ডুহীন packet

```bash
iptables -A INPUT -m conntrack --ctstate INVALID -j DROP
```

### ④ Ping, সীমিত হারে

```bash
iptables -A INPUT -p icmp --icmp-type echo-request -m limit --limit 5/second --limit-burst 10 -j ACCEPT
```

`limit` বোঝার উপমা, **টোকেনের বাক্স**: বাক্সে ১০টা টোকেন আছে (`--limit-burst 10`)। প্রতি ping একটা নেয়। প্রতি সেকেন্ডে ৫টা নতুন টোকেন ঢোকে (`--limit 5/second`)। টোকেন শেষ হলে নিয়মটা আর মেলে না, packet নিচে যায়।

⚠️ `limit`-এর বাক্স **সবার জন্য একটাই**। একজন ping করে শেষ করলে অন্যরাও পাবে না। প্রতি IP-র আলাদা বাক্সের জন্য `hashlimit` (Module 13)।

### ⑤ SSH: নিজের chain বানিয়ে

```bash
iptables -N SSH_GUARD
iptables -A INPUT -p tcp --dport 22 -m conntrack --ctstate NEW -j SSH_GUARD
```

| অংশ | মানে |
|---|---|
| `-N SSH_GUARD` | **N**ew: নতুন একটা খাতা |
| `-j SSH_GUARD` | নতুন SSH connection হলে সেই খাতায় যাও |

খাতার ভেতরে:

```bash
iptables -A SSH_GUARD ! -s 198.51.100.10 -j DROP
iptables -A SSH_GUARD -m recent --name SSH --update --seconds 60 --hitcount 6 -j DROP
iptables -A SSH_GUARD -m recent --name SSH --set -j ACCEPT
```

| লাইন | বাংলায় |
|---|---|
| ১ | Office **না** হলে বিদায় (`!` = না) |
| ২ | `SSH` নামের নোটবুকে দেখো: এই IP গত ৬০ সেকেন্ডে ৬ বার বা বেশি এসেছে (এবারেরটা সহ)? বিদায় |
| ৩ | নোটবুকে নাম লেখো (`--set`), আর ঢুকতে দাও |

পরীক্ষায় দেখা ফল: পরপর ৮ বার চেষ্টায় প্রথম ৫টা ঢোকে, বাকি ৩টা আটকায়। `--update` নিজেও সময় নতুন করে লেখে, তাই bot চেষ্টা চালিয়ে গেলে আটকেই থাকে; ৬০ সেকেন্ড চুপ থাকলে আবার পারে।

### ⑥ Website

```bash
iptables -A INPUT -p tcp -m multiport --dports 80,443 -m conntrack --ctstate NEW -j ACCEPT
```

HTTP/3 (QUIC) চালালে `-p udp --dport 443`-ও লাগবে।

### ⑦ বাকি সব: ডায়েরিতে লেখো, ফেলে দাও

```bash
iptables -A INPUT -m limit --limit 5/minute -j LOG --log-prefix "FW-DROP: "
```

`limit` ছাড়া LOG দেবেন না: হামলার সময় log-ই disk ভরে server ফেলে দেবে।

### ⑧ সবার শেষে policy

```bash
iptables -P INPUT DROP
iptables -P FORWARD DROP
iptables -P OUTPUT ACCEPT
```

SSH নিয়ম আগে, DROP policy পরে। উল্টো করলে মাঝপথে নিজেই বাইরে।

---

## 12.3 ফল

```
from     to                22        80        443       3306      8080      ping
hacker   198.51.100.20     timeout   open      open      timeout   timeout   yes
office   198.51.100.20     open      open      open      timeout   timeout   yes
```

`iptables -L INPUT -n -v --line-numbers` (আসল):

```
Chain INPUT (policy DROP 0 packets, 0 bytes)
num   pkts bytes target     prot ... source       destination
1        0     0 ACCEPT     0    --  lo  *  ...
2       15   720 ACCEPT     0        ...          ctstate RELATED,ESTABLISHED
3        0     0 DROP       0        ...          ctstate INVALID
5        3   180 SSH_GUARD  6        ...          tcp dpt:22 ctstate NEW
6        4   240 ACCEPT     6        ...          multiport dports 80,443 ctstate NEW
7        8   480 LOG_DROP   0        ...
```

`pkts` পড়ুন: ৩টা SSH চেষ্টা, ৪টা web, ৮টা নিষিদ্ধ দরজায় টোকা। **Counter-ই firewall-এর সাক্ষী।**

---

## 12.4 একবারে বসানো: iptables-restore ⭐

২০টা `iptables` command পরপর চালালে মাঝখানে আধা-তৈরি firewall থাকে। পেশাদাররা পুরো খাতা **একবারে** (atomic) বসান:

```
*filter                                  ← কোন table
:INPUT DROP [0:0]                        ← chain, policy, [packet:byte গণনা]
:FORWARD DROP [0:0]
:OUTPUT ACCEPT [0:0]
:SSH_GUARD - [0:0]                       ← নিজের chain-এর policy নেই, তাই "-"
-A INPUT -i lo -j ACCEPT                 ← একই নিয়ম, শুরুতে "iptables" ছাড়া
...
COMMIT                                   ← "এবার সব একসাথে চালু"
```

পুরো file: [`labs/conf/fw-iptables.sh`](labs/conf/fw-iptables.sh)। এতে IPv4 আর IPv6 দুটোই আছে, আর log+drop একটা আলাদা chain-এ (`LOG_DROP`)।

netlab-এ:

```bash
sudo ip netns exec hl-server bash conf/fw-iptables.sh
sudo bash netlab.sh test
```

আসল server-এ, নিজের IP দিয়ে, নিরাপত্তা জাল সহ:

```bash
sudo OFFICE4=আপনার.IP OFFICE6=আপনার:IPv6 bash safe-apply.sh -t 60 -- bash conf/fw-iptables.sh
```

আপনার IP জানতে server-এ `echo $SSH_CLIENT` (প্রথম অংশ)।

⚠️ `iptables-restore` ওই table-এর পুরনো সব নিয়ম মুছে নতুন বসায়। Docker চললে তার নিয়মও যাবে; পরে `sudo systemctl restart docker` লাগবে।

---

## 12.5 IPv6: ভুলে যাওয়া জানালা ⭐

`iptables` শুধু IPv4! IPv6-এর জন্য আলাদা `ip6tables`। Server-এ IPv6 থাকলে আর `ip6tables` খালি থাকলে আপনার সব পরিশ্রম পাশের খোলা জানালা দিয়ে মিথ্যা হয়ে যায়।

```bash
ip -6 addr show scope global       # public IPv6 আছে?
sudo ip6tables -S                  # পাহারা আছে?
```

IPv6-এর বাড়তি নিয়ম, এটা ছাড়া IPv6 চলেই না:

```bash
ip6tables -A INPUT -p ipv6-icmp -j ACCEPT
```

---

## 12.6 Reboot-এর পরেও থাকুক

iptables নিয়ম শুধু RAM-এ। Reboot = সব শেষ!

🟠 **Debian/Ubuntu**

```bash
sudo apt install iptables-persistent       # ⚠️ ufw সরে যাবে, দুটো একসাথে থাকে না
sudo netfilter-persistent save             # → /etc/iptables/rules.v4 ও rules.v6
```

🔴 **RHEL 9/10** (নতুন কাজে firewalld/nftables ভালো; RHEL 7/8-এ package-এর নাম `iptables-services`)

```bash
sudo dnf install iptables-nft-services
sudo systemctl disable --now firewalld
sudo iptables-save  | sudo tee /etc/sysconfig/iptables
sudo ip6tables-save | sudo tee /etc/sysconfig/ip6tables
sudo systemctl enable --now iptables ip6tables
```

হাতে backup ও ফেরত:

```bash
sudo iptables-save > fw-$(date +%F).v4
sudo iptables-restore -t < fw-2026-12-28.v4      # -t = শুধু পরীক্ষা
sudo iptables-restore    < fw-2026-12-28.v4
```

⚠️ **প্রতি বদলের পর আবার save।** চালু, বন্ধ, uninstall সহ পুরো জীবনচক্র Module 18-তে, আর ipset থাকলে তার আলাদা save Module 14-তে।

⭐ শেষ পরীক্ষা সবসময়: **সুবিধামতো সময়ে একবার reboot দিয়ে** দেখুন নিয়ম ফিরেছে।

---

## 12.7 নিজের জন্য নিয়ম যোগ করার ছাঁচ

```bash
# Database শুধু app server থেকে
-A INPUT -p tcp -s 10.0.1.20 --dport 5432 -m conntrack --ctstate NEW -j ACCEPT
# Monitoring server থেকে node_exporter
-A INPUT -p tcp -s 10.0.1.5 --dport 9100 -m conntrack --ctstate NEW -j ACCEPT
# WireGuard VPN সবার জন্য
-A INPUT -p udp --dport 51820 -j ACCEPT
# VPN-এর ভেতর থেকে SSH
-A INPUT -i wg0 -p tcp --dport 22 -m conntrack --ctstate NEW -j ACCEPT
```

সব `-A INPUT -j LOG_DROP`-এর **উপরে**।

---

## ✅ Checkpoint

- [ ] আট ধাপ না দেখে লিখতে পারি
- [ ] Policy কেন শেষে
- [ ] টোকেনের বাক্স দিয়ে `limit` বোঝানো
- [ ] `recent`-এর `--set` ও `--update`
- [ ] `ip6tables` আলাদা
- [ ] Reboot-এর পরেও নিয়ম থাকে, প্রমাণসহ

## 🧪 Practice

1. 12.2 হাতে টাইপ করে বানান, `test` মেলান।
2. office থেকে দ্রুত ৮ বার 22-তে connect করুন: `for i in $(seq 8); do timeout 1 bash -c 'exec 3<>/dev/tcp/198.51.100.20/22' && echo ok || echo blocked; done`। কয়টা `ok`?
3. ② নম্বর নিয়ম মুছে `hl-server` থেকে `curl http://198.51.100.10` চেষ্টা করুন, কী হয় ব্যাখ্যা করুন। (office-এ service নেই; `refused` আর `timeout`-এর পার্থক্যটাই উত্তর।)
4. VM-এ persist করে reboot দিন, `iptables -S` দেখুন।

---

[⬅ পূর্ববর্তী: iptables-এর ৫ Table ও ৫ Chain](11-iptables-tables-and-chains.md) | [Course home](README.md) | [পরবর্তী: iptables Advanced ➡](13-iptables-advanced.md)
