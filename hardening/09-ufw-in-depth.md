# Module 09: UFW in Depth: ভেতরের কলকব্জা

[⬅ পূর্ববর্তী: UFW Basics](08-ufw-basics.md) | [Course home](README.md) | [পরবর্তী: iptables Basics ➡](10-iptables-basics.md)

**Level:** Intermediate · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 09.1 সব ধরনের নিয়ম লেখার ছাঁচ

```
ufw [--dry-run] [insert N | prepend | delete | route] <allow|deny|reject|limit>
    [in|out [on INTERFACE]] [log|log-all]
    [proto tcp|udp] [from IP [port P]] [to IP [port P]] [comment 'লেখা']
```

চৌকো বন্ধনী `[ ]` মানে "ঐচ্ছিক"। উদাহরণে শিখি:

| চাই | লিখি |
|---|---|
| Port range | `ufw allow 10000:20000/udp` (range-এ protocol বাধ্যতামূলক) |
| শুধু ভেতরের card দিয়ে | `ufw allow in on lan0 to any port 5432 proto tcp` |
| নির্দিষ্ট network → DB | `ufw allow from 10.0.0.0/24 to any port 3306 proto tcp` |
| বের হওয়া বন্ধ (spam রোধ) | `ufw deny out 25/tcp` |
| Log সহ allow | `ufw allow log 22/tcp` |
| শুধু নতুন connection নয়, সব packet log | `ufw allow log-all 22/tcp` |
| আগে দেখি কী হবে | `ufw --dry-run allow 8080/tcp` |

`in on lan0` ভেঙে: **in** = ঢোকার দিক, **on lan0** = এই network card দিয়ে এলে। Database-এর জন্য দারুণ: বাইরের card দিয়ে কেউ এলে নিয়মই মিলবে না।

---

## 09.2 App profile: port মনে রাখার ঝামেলা নেই

```bash
sudo ufw app list
sudo ufw app info 'Nginx Full'
sudo ufw allow 'Nginx Full'
```

Profile থাকে `/etc/ufw/applications.d/`-এ। নিজেরটা বানান:

```ini
# /etc/ufw/applications.d/myapp
[MyApp]
title=My application
description=Web app and its websocket
ports=8443/tcp|8444/tcp
```

```bash
sudo ufw app update MyApp
sudo ufw allow MyApp
```

---

## 09.3 কোন file-এ কী থাকে? ⭐

| File | কাজ | হাতে বদলাবেন? |
|---|---|---|
| `/etc/default/ufw` | IPv6 চালু?, default নীতি | হ্যাঁ |
| `/etc/ufw/ufw.conf` | চালু কি না, log level | `ufw` command দিয়ে |
| `/etc/ufw/before.rules` | আপনার নিয়মের **আগে** চলে | হ্যাঁ (advanced) |
| `/etc/ufw/user.rules` | আপনার `ufw allow...` গুলো | ❌ না |
| `/etc/ufw/after.rules` | আপনার নিয়মের **পরে** | হ্যাঁ (advanced) |
| `before6/user6/after6.rules` | একই, IPv6-এর জন্য | একই |
| `/etc/ufw/sysctl.conf` | kernel network setting | হ্যাঁ |

Packet-এর পথ:

```
INPUT ─► before.rules ─► user.rules (আপনার নিয়ম) ─► after.rules ─► default নীতি
         │
         ├ loopback accept
         ├ ESTABLISHED,RELATED accept
         ├ INVALID drop
         ├ দরকারি ICMP, DHCP, mDNS accept
```

দেখলেন? Module 07-এর কঙ্কালের ①–④ UFW নিজেই `before.rules`-এ করে রেখেছে। আপনি শুধু ⑤ লেখেন।

নিজের চোখে:

```bash
sudo iptables -S ufw-user-input       # আপনার নিয়মের অনুবাদ
sudo ufw show raw                     # সব, counter সহ
sudo ufw show listening               # কোন service শুনছে, কোন নিয়ম তাকে ধরে ⭐
```

`ufw limit 22/tcp`-এর আসল অনুবাদ:

```
-A ufw-user-input -p tcp --dport 22 -m conntrack --ctstate NEW -m recent --set ...
-A ufw-user-input -p tcp --dport 22 -m conntrack --ctstate NEW -m recent --update --seconds 30 --hitcount 6 ... -j ufw-user-limit
-A ufw-user-input -p tcp --dport 22 -j ufw-user-limit-accept
```

পুরোটা বুঝবেন Module 13-তে।

---

## 09.4 IPv6

`/etc/default/ufw`-এ `IPV6=yes` থাকলে `ufw allow 80/tcp` দুই ভাষাতেই নিয়ম বসায়; `status`-এ `(v6)` লেখা দেখবেন। কিন্তু `from 198.51.100.10` লিখলে শুধু IPv4-এর নিয়ম হয়। IPv6 দিয়ে SSH চাইলে আলাদা করে লিখুন:

```bash
sudo ufw allow from 2001:db8:1::10 to any port 22 proto tcp
```

---

## 09.5 Ping নিয়ন্ত্রণ

Default-এ ping খোলা। হার সীমা দিতে `/etc/ufw/before.rules`-এ এই লাইনটা খুঁজুন:

```
-A ufw-before-input -p icmp --icmp-type echo-request -j ACCEPT
```

বদলে দিন:

```
-A ufw-before-input -p icmp --icmp-type echo-request -m limit --limit 5/second --limit-burst 10 -j ACCEPT
-A ufw-before-input -p icmp --icmp-type echo-request -j DROP
```

তারপর `sudo ufw reload`। বাকি ICMP লাইনগুলোতে হাত দেবেন না (Module 07)।

---

## 09.6 Logging

```bash
sudo ufw logging medium
```

| Level | কী লেখে |
|---|---|
| `off` | কিছু না |
| `low` | আটকানো packet (হার সীমিত) ⭐ default |
| `medium` | + invalid, নতুন connection |
| `high` / `full` | + প্রায় সব (disk ভরে যেতে পারে) |

পড়া:

```bash
sudo journalctl -k -g 'UFW BLOCK' --since '1 hour ago'
#               │  └─ grep: এই লেখা খোঁজো
#               └─ kernel-এর log
```

```
[UFW BLOCK] IN=wan0 OUT= MAC=... SRC=198.51.100.66 DST=198.51.100.20 LEN=60 ... PROTO=TCP SPT=42914 DPT=3306 ... SYN
```

| অংশ | মানে |
|---|---|
| `IN=wan0` | কোন card দিয়ে ঢুকছিল |
| `OUT=` (খালি) | এই machine-এর জন্যই ছিল |
| `SRC` / `DST` | কে / কাকে |
| `SPT` / `DPT` | কোন port থেকে / কোন port-এ |
| `SYN` | নতুন connection-এর চেষ্টা |

গল্প: "198.51.100.66 আমার database-এর দরজায় টোকা দিয়েছিল, দারোয়ান ফিরিয়ে দিয়েছে।"

কারা সবচেয়ে বেশি টোকা দেয়:

```bash
sudo journalctl -k -g 'UFW BLOCK' --no-pager | grep -oE 'SRC=[^ ]+' | sort | uniq -c | sort -rn | head
```

---

## 09.7 বের হওয়ার পথেও দারোয়ান (egress)

Hacker ঢুকলে প্রথমেই বাইরে থেকে নিজের tool নামায়। বের হওয়া নিয়ন্ত্রণ করলে সেটা কঠিন হয়:

```bash
sudo ufw default deny outgoing
sudo ufw allow out 53 comment 'DNS'
sudo ufw allow out 80,443/tcp comment 'web, apt'
sudo ufw allow out 123/udp comment 'NTP'
sudo ufw allow out to 10.0.0.50 port 5432 proto tcp comment 'our DB'
```

⚠️ আগে কয়েকদিন কী কী বের হয় দেখুন (`ss -tnp`, `medium` log)। নইলে mail, backup, API চুপচাপ থেমে যাবে। Ubuntu 26.04-এর chrony NTS ব্যবহার করলে `4460/tcp`-ও লাগে।

---

## 09.8 UFW দিয়ে router (NAT ও port forward)

Server যখন পেছনের machine-দের internet দেয় (VPN server, ছোট office):

**১.** `/etc/ufw/sysctl.conf`: `net/ipv4/ip_forward=1`

**২.** `/etc/ufw/before.rules`-এর **একদম শুরুতে** (`*filter`-এর আগে):

```
*nat
:PREROUTING ACCEPT [0:0]
:POSTROUTING ACCEPT [0:0]
-F PREROUTING
-F POSTROUTING
# ভেতরের network বাইরে যাক
-A POSTROUTING -s 10.0.0.0/24 -o wan0 -j MASQUERADE
# বাইরের 9000 → ভেতরের 10.0.0.50:80
-A PREROUTING -i wan0 -p tcp --dport 9000 -j DNAT --to-destination 10.0.0.50:80
COMMIT
```

⚠️ দুটো `-F` লাইন না দিলে প্রতিবার `reload`-এ নিয়ম দ্বিগুণ হতে থাকে। কিন্তু ওই server-এ Docker থাকলে `-F` দেবেন না: Docker-এর nat নিয়মও মুছে যাবে।

**৩.** `route` নিয়ম (FORWARD chain):

```bash
sudo ufw route allow in on lan0 out on wan0 from 10.0.0.0/24
sudo ufw route allow in on wan0 out on lan0 to 10.0.0.50 port 80 proto tcp
sudo ufw reload
```

---

## 09.9 Docker ও UFW: বিখ্যাত ফুটো ⚠️⭐⭐

`docker run -p 3306:3306 mysql` চালালে port 3306 **পুরো দুনিয়ার জন্য খোলা**, UFW-তে `deny` থাকলেও! কারণ Docker packet-কে PREROUTING-এ ঘুরিয়ে FORWARD-এ পাঠায়, আর UFW পাহারা দেয় INPUT-এ।

সমাধান, পছন্দের ক্রমে:

**১. Port শুধু নিজের machine-এ খুলুন** ⭐ (সামনে nginx থাকলে এটাই যথেষ্ট)

```bash
docker run -p 127.0.0.1:3306:3306 mysql
```

**২. Port প্রকাশই করবেন না।** একই Docker network-এর container-রা port publish ছাড়াই কথা বলতে পারে।

**৩. `DOCKER-USER` chain** (Module 20-এ বিস্তারিত)।

---

## 09.10 UFW-এর সীমা

শুধু হাজার IP-র blocklist লাগলে ufw রেখেই **ipset** জুড়ে দিন (Module 14)।

UFW যথেষ্ট নয় যখন: দেশভিত্তিক block, জটিল NAT, প্রতি-IP connection সীমা, বা অনেক server একসাথে। তখন nftables (Module 15–17)।

⚠️ Debian/Ubuntu-তে `ufw` আর `iptables-persistent` package একসাথে থাকতে পারে না। একটা বসালে অন্যটা সরে যায়। এটা ইচ্ছাকৃত: এক বাড়িতে দুই দারোয়ান-প্রধান নয়।

---

## ✅ Checkpoint

- [ ] `before.rules` → `user.rules` → `after.rules`
- [ ] Interface-ভিত্তিক নিয়ম
- [ ] `[UFW BLOCK]` লাইন পড়া
- [ ] Docker কেন UFW এড়িয়ে যায়, তিন সমাধান
- [ ] Egress নিয়ন্ত্রণের লাভ ও ঝুঁকি

## 🧪 Practice

1. `ufw limit` দিয়ে `iptables -S ufw-user-input` মিলিয়ে দেখুন।
2. নিজের app-এর জন্য একটা profile বানান।
3. VM-এ Docker দিয়ে `-p 8080:80` nginx চালান, UFW-তে 8080 deny করুন, বাইরে থেকে খুলুন। তারপর `127.0.0.1:` দিয়ে ঠিক করুন।
4. গত দিনের UFW BLOCK log থেকে সবচেয়ে বেশি টোকা পড়া ৫টা **port** বের করুন (`DPT=`)।

---

[⬅ পূর্ববর্তী: UFW Basics](08-ufw-basics.md) | [Course home](README.md) | [পরবর্তী: iptables Basics ➡](10-iptables-basics.md)
