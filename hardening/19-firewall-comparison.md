# Module 19: তুলনা ও সিদ্ধান্ত: ipset, iptables, firewalld, nftables, ufw

[⬅ পূর্ববর্তী: Install থেকে Uninstall](18-firewall-lifecycle.md) | [Course home](README.md) | [পরবর্তী: firewalld, Docker, Cloud ও Troubleshooting ➡](20-firewall-choice-docker-cloud.md)

**Level:** সব level · **সময়:** ২ ঘণ্টা · **Hands-on:** চিন্তার

---

## 19.1 আগে ভুলটা ভাঙি: এরা পাঁচ ভাই নয় ⭐⭐

"কোনটা ভালো?" জিজ্ঞেস করার আগে জানুন, এরা **এক স্তরের জিনিসই নয়**। গাড়ির উপমা:

| গাড়িতে | Firewall-এ | কে |
|---|---|---|
| ইঞ্জিন | আসল কাজ, kernel-এর ভেতরে | **netfilter** (+ nf_tables) |
| Gear ও steering, হাতে চালানো | সরাসরি নিয়ম লেখার ভাষা | **iptables** (পুরনো), **nftables** (নতুন) |
| Automatic গাড়ির সহজ বোতাম | সহজ ভাষা, ভেতরে অন্যকে দিয়ে কাজ করায় | **ufw**, **firewalld** |
| ঠিকানার বই | শুধু তালিকা, নিজে চালায় না | **ipset** |

```
   আপনি
    │
    ├── ufw ───────► iptables ──┐
    │                  ▲        │
    │                ipset      ├──► kernel: netfilter ──► packet
    │                           │
    ├── firewalld ─► nftables ──┘
    │
    └── সরাসরি iptables বা nftables
```

তাই:

- **ufw বনাম iptables** প্রতিযোগিতা নয়: ufw আপনার হয়ে iptables লেখে।
- **ipset** কখনো একা বাছার জিনিস নয়; সে iptables-এর **সহকারী**।
- আসল সিদ্ধান্ত দুটো: *(১) সহজ বোতাম, না হাতে চালানো? (২) হাতে হলে পুরনো ভাষা, না নতুন?*

---

## 19.2 মুখোমুখি ⭐

| প্রশ্ন | ufw | firewalld | iptables | nftables | ipset |
|---|---|---|---|---|---|
| কী জিনিস | সহজ বোতাম | এলাকা (zone) ভিত্তিক manager | হাতে লেখা নিয়ম | হাতে লেখা, আধুনিক | তালিকা |
| কার ঘরে জন্ম | Ubuntu | Red Hat | সবখানে | সবখানে | iptables-এর সাথী |
| ভেতরে কাকে চালায় | iptables | nftables | netfilter | netfilter | iptables-কে সাহায্য |
| শেখা | ৩০ মিনিট | আধা দিন | কয়েক সপ্তাহ | ১–২ সপ্তাহ | ১ ঘণ্টা |
| IPv4 + IPv6 এক নিয়মে | ✅ | ✅ | ❌ আলাদা command | ✅ `inet` | ❌ আলাদা set |
| Reboot-এ নিজে থাকে | ✅ | ✅ `--permanent` | ❌ হাতে save | file + enable | ❌ হাতে save |
| বড় তালিকা (হাজার IP) | ❌ (ipset জুড়ে) | ✅ ভেতরে আছে | ❌ (ipset জুড়ে) | ✅ ভেতরে আছে | ✅ এটাই কাজ |
| পুরোটা এক মুহূর্তে বদল | প্রায় | ✅ | table ধরে, `iptables-restore` | ✅ পুরো file | ✅ `swap` |
| NAT / port forward | file হাতে লিখে | ✅ সহজ command | ✅ পূর্ণ | ✅ পূর্ণ | নিজে নয় |
| mangle: mark, MSS, DSCP | `before.rules`-এ হাতে | সীমিত | ✅ পূর্ণ | ✅ প্রায় পূর্ণ | mark মিলাতে পারে |
| Trace দিয়ে debug | iptables দিয়ে | nft দিয়ে | ✅ | ✅ সবচেয়ে সুন্দর | `test`, `counters` |
| Program থেকে চালানো | কঠিন | D-Bus | মোটামুটি | ✅ JSON (`nft -j`) | মোটামুটি |
| চলন্ত daemon | না | হ্যাঁ | না | না | না |
| ২০২৬-এ ভবিষ্যৎ | সক্রিয় | সক্রিয় | পুরনো, RHEL 9 থেকে deprecated | ⭐ এটাই ভবিষ্যৎ | RHEL 9 থেকে deprecated |

---

## 19.3 প্রত্যেকের ভালো, মন্দ, কখন, কেন

### ufw

| 👍 ভালো | 👎 মন্দ |
|---|---|
| মানুষের ভাষা: `ufw allow 80` | জটিল হলে `before.rules` হাতে লিখতে হয় |
| IPv6 নিজে থেকে | হাজার IP-তে ধীর |
| নিজে persist, নিজে নিরাপদ মূল নিয়ম | Docker-এর published port থামায় না ⚠️ |
| নতুনের ভুল কম | Red Hat-এ অতিথি |

**কখন:** Ubuntu/Debian-এ এক বা কয়েকটা server, কয়েকটা port। **কেন:** firewall না থাকার সবচেয়ে বড় কারণ হলো "কঠিন লাগে"। **কখন নয়:** router, শত নিয়ম, দেশভিত্তিক block।

### firewalld

| 👍 ভালো | 👎 মন্দ |
|---|---|
| Zone: card বা source ধরে আলাদা বিশ্বাস | Zone, policy, rich rule: শব্দ বেশি |
| চালু connection না কেটে বদল | `--permanent` ভুলে যাওয়া নিত্যদিনের ভুল |
| `--timeout`, runtime পরীক্ষা | নিজে তৈরি নিয়ম শত শত লাইন, পড়া কঠিন |
| ipset, NAT, service নাম ভেতরেই | সূক্ষ্ম কাজে সীমা; `direct` rule deprecated |
| Red Hat-এর support, Ansible module | একটা daemon সবসময় চলে |

**কখন:** RHEL/Rocky/Alma/Fedora; একাধিক card; laptop যেটা বাসা-অফিস ঘোরে। **কেন:** ওই distro-র সব tool ও documentation একে ধরেই লেখা। **কখন নয়:** খুব ছোট container, খুব সূক্ষ্ম packet কারসাজি।

প্রমাণ: পরীক্ষায় প্রায় খালি একটা firewalld-ই ৫০০-র বেশি লাইনের nft ruleset বানিয়েছে। কাজ ঠিক, কিন্তু হাতে পড়ার জিনিস নয়।

### iptables

| 👍 ভালো | 👎 মন্দ |
|---|---|
| সবখানে আছে, ২৫ বছরের উদাহরণ | IPv4/IPv6 আলাদা, এক ভুলে জানালা খোলা |
| Docker, Kubernetes, ufw-র ভাষা | অনেক নিয়মে ধীর (১০,০০০ নিয়মে আমরা প্রায় ২০ গুণ দেখেছি) |
| প্রচুর match ও target | নিজে persist হয় না |
| অগণিত মানুষ চেনে | নতুন ক্ষমতা আর আসে না |

**কখন:** আগে থেকেই iptables চলছে; Docker-এর `DOCKER-USER`; কোনো software শুধু এটাই বোঝে। **কেন:** চলন্ত জিনিস অকারণে ভাঙবেন না। **কখন নয়:** নতুন project।

### nftables

| 👍 ভালো | 👎 মন্দ |
|---|---|
| IPv4+IPv6 এক নিয়মে | পুরনো tutorial কম |
| Set, map, vmap ভেতরে: ipset লাগে না | `accept` চূড়ান্ত নয়, নতুনদের অবাক করে |
| পুরো file এক মুহূর্তে, ভুল থাকলে কিছুই বসে না | পুরনো version-এ কিছু syntax নেই |
| Trace, JSON, `dormant` | Docker-এর নিজস্ব nft backend এখনও experimental |
| সব বড় distro-র ভবিষ্যৎ | `flush ruleset` অন্যদের নিয়মও মোছে ⚠️ |

**কখন:** নতুন server, router, অনেক নিয়ম, Git/Ansible দিয়ে config। **কেন:** একবার শিখলে আগামী দশক। **কখন নয়:** শুধু ৩টা port খুলতে হবে আর দলে কেউ nft জানে না।

### ipset

| 👍 ভালো | 👎 মন্দ |
|---|---|
| ১০ হাজার IP-তেও এক নিয়মের গতি | একা কিছু করে না |
| নিয়ম না ছুঁয়ে তালিকা বদল | Boot-এর ক্রম ভুল হলে পুরো firewall বসে না |
| timeout, auto-ban, swap | IPv4/IPv6 আলাদা |
| Docker ও ufw-র সাথে জোড়া যায় | nftables পড়তে পারে না; সেখানে নিজের set |

**কখন:** iptables বা ufw-ভিত্তিক server-এ ২০টার বেশি IP। **কেন:** গতি ও সহজ বদল। **কখন নয়:** nftables বা firewalld, ওদের নিজেরটা আছে।

---

## 19.4 সিদ্ধান্তের গাছ ⭐⭐

```
শুরু
 │
 ├─ আগে থেকেই একটা firewall ঠিকমতো চলছে?
 │     └─ হ্যাঁ → সেটাই রাখুন। বদলের কারণ না থাকলে বদল নয়।
 │
 ├─ Server Red Hat পরিবারের?
 │     └─ হ্যাঁ → firewalld     (router/জটিল হলে nftables)
 │
 ├─ Ubuntu/Debian, শুধু কয়েকটা port?
 │     ├─ হ্যাঁ → ufw
 │     │     └─ সাথে বড় blocklist? → ufw + ipset (before.init)
 │     └─ সাথে Docker? → port 127.0.0.1-এ publish + ufw,
 │                       বা DOCKER-USER (+ ipset)
 │
 ├─ Router, NAT, শত নিয়ম, map, automation?
 │     └─ nftables
 │
 └─ Kubernetes node?
       └─ kube-proxy/CNI-র নিয়ম ছোঁবেন না;
          node-এর বাইরে cloud firewall, ভেতরে NetworkPolicy
```

---

## 19.5 বাস্তব ১০টা পরিস্থিতি

| # | পরিস্থিতি | নিন | কেন |
|---|---|---|---|
| ১ | প্রথম VPS, WordPress | ufw | ৫ command, ভুল কম |
| ২ | কোম্পানির ৪০টা Rocky server | firewalld + Ansible | distro-র নিজের, সমর্থিত |
| ৩ | Docker host, ১০টা container | `127.0.0.1` publish + ufw, বা `DOCKER-USER` | ufw একা container আটকায় না |
| ৪ | Asterisk/VoIP, প্রতিদিন হাজার হামলা | nftables set, বা iptables + ipset + fail2ban | বড়, বদলাতে থাকা তালিকা |
| ৫ | অফিসের router, দুই ISP | nftables (mark, NAT, map) | এক file-এ সব |
| ৬ | WireGuard VPN server | nftables বা iptables | FORWARD, NAT, MSS clamp লাগে |
| ৭ | ১০ বছরের পুরনো server, ৩০০ iptables লাইন | iptables রাখুন, ধীরে nft | `iptables-restore-translate` দিয়ে শুরু |
| ৮ | Laptop, বাসা-café-অফিস | firewalld (zone) বা ufw | জায়গা বদলালে বিশ্বাস বদলায় |
| ৯ | DDoS-এর মুখে থাকা site | upstream/CDN + nftables | একা host firewall যথেষ্ট নয় |
| ১০ | Interview-এর প্রস্তুতি | iptables ও nftables দুটোই | দুটোই জিজ্ঞেস করে |

---

## 19.6 একই কাজ, পাঁচ ভাষায় ⭐

**কাজ:** শুধু office (198.51.100.10) SSH পাবে, সবাই HTTPS, একটা দুষ্টু পাড়া (203.0.113.0/24) সব জায়গায় বন্ধ।

**ufw**

```bash
ufw default deny incoming
ufw deny from 203.0.113.0/24                      # deny আগে!
ufw allow from 198.51.100.10 to any port 22 proto tcp
ufw allow 443/tcp
ufw enable
```

**firewalld**

```bash
firewall-cmd --permanent --zone=drop --add-source=203.0.113.0/24
firewall-cmd --permanent --new-zone=office
firewall-cmd --permanent --zone=office --add-source=198.51.100.10/32
firewall-cmd --permanent --zone=office --add-service=ssh
firewall-cmd --permanent --zone=office --add-service=https
firewall-cmd --permanent --zone=public --remove-service=ssh
firewall-cmd --permanent --zone=public --add-service=https
firewall-cmd --reload
```

(Office-এর IP এখন `office` zone-এর বাসিন্দা, `public`-এর নিয়ম তার জন্য চলে না। তাই ওখানেও `https` লাগে।)

**iptables + ipset**

```bash
ipset create bad hash:net
ipset add bad 203.0.113.0/24
iptables -A INPUT -i lo -j ACCEPT
iptables -A INPUT -m set --match-set bad src -j DROP
iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
iptables -A INPUT -p tcp -s 198.51.100.10 --dport 22 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
iptables -P INPUT DROP                            # + ip6tables-এ আবার সব! + save!
```

**nftables**

```nft
table inet fw {
    set bad { type ipv4_addr; flags interval; elements = { 203.0.113.0/24 } }
    chain input {
        type filter hook input priority filter; policy drop;
        iif "lo" accept
        ip saddr @bad drop
        ct state established,related accept
        meta l4proto { icmp, ipv6-icmp } accept
        ip saddr 198.51.100.10 tcp dport 22 accept
        tcp dport 443 accept
    }
}
```

লাইন গুনুন, তারপর নিজেকে জিজ্ঞেস করুন: ৬ মাস পরে রাত ৩টায় কোনটা পড়তে সবচেয়ে সহজ হবে? **সেটাই আপনার জন্য সেরা।** (উপরের iptables অংশে ping-এর নিয়ম বাদ রাখা, ছোট রাখার জন্য।)

---

## 19.7 একসাথে চালানো যায়?

| জোড়া | চলে? | মন্তব্য |
|---|---|---|
| ufw + ipset | ✅ | `before.init` (Module 14) |
| iptables + ipset | ✅ | এটাই জন্মগত জোড়া |
| ufw + হাতে iptables | ⚠️ | reload-এ হারাতে পারে; `before.rules`-এ লিখুন |
| ufw + firewalld | ❌ | দুই প্রধান; একটাও অন্যটাকে থামায় না, আপনি থামান |
| firewalld + `nftables.service` | ❌ | একটা চালু হলে অন্যটা বন্ধ হয় |
| firewalld + নিজের আলাদা nft table | ⚠️ | সম্ভব; `drop` সবার উপরে, `accept` নয় |
| nftables + Docker (iptables) | ⚠️ | নিজের table আলাদা রাখুন, `flush ruleset` নয় |
| fail2ban + যেকোনোটা | ✅ | `banaction` মিলিয়ে দিন |
| iptables-legacy + iptables-nft | ❌❌ | দুই আলাদা খাতা, একে অন্যকে দেখে না |

---

## 19.8 এক লাইনে মনে রাখুন

- **ufw**: "আমার শুধু দরজা খোলা-বন্ধ দরকার।"
- **firewalld**: "আমার বাড়িতে অনেক এলাকা, আর আমি Red Hat-এ থাকি।"
- **iptables**: "আমার বাবা এই ভাষায় কথা বলতেন, Docker এখনও বলে।"
- **nftables**: "আমি আগামী দশ বছরের বাড়ি বানাচ্ছি।"
- **ipset**: "আমি শুধু তালিকা রাখি, তবে খুব দ্রুত।"

আর যেটাই নিন: **ঠিকভাবে বসানো ufw, ভুলভাবে বসানো nftables-এর চেয়ে হাজার গুণ নিরাপদ।**

---

## ✅ Checkpoint

- [ ] পাঁচটার কোনটা কোন স্তরে, ছবি এঁকে দেখাতে পারি
- [ ] ipset কেন firewall-এর বিকল্প নয়
- [ ] প্রতিটার দুটো ভালো, দুটো মন্দ
- [ ] নিজের server-এর জন্য বাছাই, **কারণসহ** এক প্যারায়
- [ ] কোন জোড়া বিপজ্জনক

## 🧪 Practice

1. 19.6-এর ufw, iptables ও nftables version netlab-এ বানিয়ে `test`-এর ফল মেলান। কোথায় `ping` আলাদা, কেন?
2. আপনার (বা বন্ধুর) তিনটা server-এর জন্য সিদ্ধান্তের গাছ ধরে বাছুন, এক লাইন করে কারণ লিখুন।
3. বসকে বোঝান: "আমরা ufw থেকে nftables-এ যাব কি না", পক্ষে তিন, বিপক্ষে তিন যুক্তি।

---

[⬅ পূর্ববর্তী: Install থেকে Uninstall](18-firewall-lifecycle.md) | [Course home](README.md) | [পরবর্তী: firewalld, Docker, Cloud ও Troubleshooting ➡](20-firewall-choice-docker-cloud.md)
