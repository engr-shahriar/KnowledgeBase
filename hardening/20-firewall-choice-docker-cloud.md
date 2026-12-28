# Module 20: firewalld, Docker, Cloud ও Troubleshooting

[⬅ পূর্ববর্তী: তুলনা ও সিদ্ধান্ত](19-firewall-comparison.md) | [Course home](README.md) | [পরবর্তী: fail2ban ও CrowdSec ➡](21-fail2ban-crowdsec.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 20.1 কোনটা নেব? ⭐

| আপনি / আপনার server | বাছুন |
|---|---|
| Ubuntu/Debian, কয়েকটা port, নতুন | **ufw** |
| RHEL/Rocky/Alma | **firewalld** |
| বড় তালিকা, জটিল নিয়ম, automation | **nftables** |
| পুরনো server, আগে থেকে iptables | iptables রাখুন, নতুন করে বানালে nftables |

পাঁচ tool-এর পূর্ণ তুলনা, ভালো-মন্দ ও সিদ্ধান্তের গাছ: [Module 19](19-firewall-comparison.md)।

**এক server, এক দারোয়ান-প্রধান।** কে এখন কাজ করছে:

```bash
sudo ufw status 2>/dev/null
systemctl is-active firewalld nftables ufw
sudo nft list ruleset | grep -E '^table'
```

---

## 20.2 firewalld: Red Hat-এর দারোয়ান (সংক্ষেপে)

মূল ধারণা **zone** = বিশ্বাসের মাত্রা। বাসা, অফিস, রাস্তা: একেক জায়গায় একেক সতর্কতা।

```bash
sudo firewall-cmd --get-active-zones
sudo firewall-cmd --list-all

sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --permanent --remove-service=cockpit
sudo firewall-cmd --reload
```

| অংশ | মানে |
|---|---|
| `--permanent` | file-এ লেখো (reboot-এও থাকবে), কিন্তু **এখনই চালু নয়** |
| `--reload` | file-এরটা এখন চালু করো |
| দুটোই না দিলে | এখনই চালু, reboot-এ হারাবে |

শুধু office-কে SSH:

```bash
sudo firewall-cmd --permanent --new-zone=office
sudo firewall-cmd --permanent --zone=office --add-source=198.51.100.10/32
sudo firewall-cmd --permanent --zone=office --add-service=ssh
sudo firewall-cmd --permanent --zone=public --remove-service=ssh
sudo firewall-cmd --reload
```

নিরাপত্তা জাল: `--timeout=60` দিলে (`--permanent` ছাড়া) ৬০ সেকেন্ড পর নিয়ম নিজে উঠে যায়। বিস্তারিত [Linux course-এর Module 18](../linux/18-nftables-firewalld-ufw.md)-এ।

---

## 20.3 Docker ও firewall ⭐⭐

**সমস্যা:** `-p 3306:3306` দিলে Docker PREROUTING-এ DNAT করে, packet যায় FORWARD দিয়ে। আপনার INPUT নিয়ম তাকে দেখেই না।

```
বাইরে ─► PREROUTING (Docker DNAT) ─► FORWARD ─► container
                                      ▲
                     আপনার INPUT নিয়ম এখানে নেই!
```

**সমাধান ১ (সেরা): শুধু localhost-এ publish**

```yaml
services:
  db:
    image: mariadb:lts
    ports:
      - "127.0.0.1:3306:3306"     # অথবা ports: একদম বাদ
```

সব container-এর default বদলাতে `/etc/docker/daemon.json`: `{ "ip": "127.0.0.1" }`। (User-defined network-এর জন্য compose-এ লেখাই নিশ্চিত উপায়।)

**সমাধান ২: DOCKER-USER chain** (iptables backend, যা এখনও default)

Docker এই chain-টা আপনার জন্য খালি রাখে, নিজে ছোঁয় না:

```bash
# container-এর 8080 (ভেতরের port 80) শুধু office থেকে
sudo iptables -I DOCKER-USER -i eth0 -p tcp -m conntrack --ctorigdstport 8080 --ctdir ORIGINAL ! -s 198.51.100.10 -j DROP
```

| অংশ | মানে |
|---|---|
| `-i eth0` | বাইরের card (আপনারটার নাম দিন) |
| `--ctorigdstport 8080` | ঠিকানা বদলের **আগের** port। এখানে `--dport` লিখলে container-এর ভেতরের port ধরতে হয় |
| `--ctdir ORIGINAL` | শুধু যাওয়ার দিক, উত্তর নয় |

**Docker 29+ nftables backend:** ডিসেম্বর ২০২৬-এও *experimental*, Swarm-এ চলে না, `DOCKER-USER` নেই। চালালে নিজের table-এ, নিজের forward chain-এ নিয়ম লিখুন:

```nft
table ip my-docker-guard {
    chain forward {
        type filter hook forward priority filter - 1; policy accept;
        iifname "eth0" ip saddr != 198.51.100.10 ct original proto-dst 8080 drop
    }
}
```

`drop` চূড়ান্ত (Module 17), তাই Docker-এর accept একে হারাতে পারে না।

**যাচাই সবসময় বাইরে থেকে:** অন্য machine-এ `nmap -Pn -p 3306,8080 server`।

---

## 20.4 Cloud firewall: গেটের বাইরে আরেক গেট

| Cloud | নাম |
|---|---|
| AWS | Security Group (stateful) + NACL (stateless) |
| Azure | Network Security Group |
| Google Cloud | VPC firewall rules |
| DigitalOcean, Hetzner | Cloud Firewall |

দুটোই রাখুন: Cloud firewall হামলাকে server পর্যন্ত আসতেই দেয় না, আর host firewall বাঁচায় যদি কেউ cloud-এ ভুল করে সব খুলে দেয় বা একই VPC-র পাশের server hack হয়।

⭐ সাধারণ সমস্যা: "ufw-তে খুলেছি, তবু ঢুকছে না" → cloud security group-এ খোলেননি।

---

## 20.5 Troubleshooting: পাঁচ প্রশ্ন ⭐⭐

"Site খুলছে না!" আন্দাজ নয়, ক্রমে:

```
১. Service কি শুনছে?         sudo ss -tlnp | grep :443
      না  → service চালু করুন (firewall-এর দোষ নয়)
      127.0.0.1-এ → bind address বদলান
২. নিজের ভেতর থেকে চলে?       curl -vk https://127.0.0.1/
      না  → service-এর সমস্যা
৩. Packet আসছে?              sudo tcpdump -ni any tcp port 443
      SYN নেই → cloud firewall, DNS, router
      SYN আছে, উত্তর নেই → host firewall
৪. কোন নিয়মে মরছে?           counter দেখুন; nft monitor trace
৫. উত্তর ফিরছে?               ip route get <client IP>
```

ওপাশের error-ও সূত্র দেয়:

| Error | সম্ভাব্য কারণ |
|---|---|
| `Connection refused` | Service চলছে না, বা `reject`/RST |
| `Connection timed out` | DROP, cloud firewall, ভুল IP |
| `No route to host` | `REJECT` (icmp) বা network সমস্যা |
| শুধু কিছু মানুষের সমস্যা | IPv6 বন্ধ, blocklist, fail2ban ban |
| ছোট পাতা খোলে, বড় file ঝোলে | MTU / ICMP বন্ধ |

---

## 20.6 Firewall-এর নিয়মিত পরীক্ষা

| কখন | কী |
|---|---|
| প্রতি বদলের পর | বাইরে থেকে `nmap -Pn -p-` |
| প্রতি মাসে | ০-counter নিয়ম কি এখনও লাগে? |
| প্রতি মাসে | IPv6 থেকেও scan: `nmap -6 -Pn server` |
| Reboot-এর পর | নিয়ম ফিরেছে তো? |

Config Git-এ রাখুন (password ছাড়া)। "কে, কবে, কেন" আপনা থেকেই লেখা থাকবে।

---

## ✅ Checkpoint

- [ ] কোন পরিস্থিতিতে কোন firewall
- [ ] `--permanent` ও `--reload`
- [ ] Docker-এর তিন সমাধান
- [ ] Cloud + host দুই স্তর কেন
- [ ] পাঁচ প্রশ্নের ক্রম

## 🧪 Practice

1. VM-এ Docker nginx `-p 8080:80` চালিয়ে `DOCKER-USER` দিয়ে শুধু এক IP-কে দিন, বাইরে থেকে প্রমাণ করুন।
2. বন্ধুকে দিয়ে আপনার VM-এ একটা গোলমাল করান (service বন্ধ / 127.0.0.1-এ bind / firewall drop), পাঁচ প্রশ্নে কারণ বের করুন।
3. একই firewall (web + office SSH) ufw, iptables, nftables তিনটায় বানিয়ে `netlab test` মেলান।

---

[⬅ পূর্ববর্তী: তুলনা ও সিদ্ধান্ত](19-firewall-comparison.md) | [Course home](README.md) | [পরবর্তী: fail2ban ও CrowdSec ➡](21-fail2ban-crowdsec.md)
