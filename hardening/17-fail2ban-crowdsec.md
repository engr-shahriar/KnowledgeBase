# Module 17: fail2ban ও CrowdSec: বারবার ভুল চাবি ঘোরালে বিদায়

[⬅ পূর্ববর্তী: Firewall বাছাই, Docker, Cloud ও Troubleshooting](16-firewall-choice-docker-cloud.md) | [Course home](README.md) | [পরবর্তী: Service কমানো ও systemd Sandbox ➡](18-services-systemd-sandbox.md)

**Level:** Intermediate · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 17.1 Firewall-এর পরে কেন আরেকজন?

Firewall দেখে **খামের উপর**। কিন্তু কেউ খোলা দরজা দিয়ে ঢুকে ১০০ বার ভুল password দিচ্ছে, সেটা জানে শুধু **log**।

**fail2ban** হলো সেই পাহারাদার যে CCTV দেখে (log পড়ে) আর দারোয়ানকে বলে (firewall): "এই লোকটাকে ১ ঘণ্টা ঢুকতে দিও না।"

```
sshd log: "Failed password from 203.0.113.9"  ×৪
        │
     fail2ban (filter মেলায়, গোনে)
        │
     nft: 203.0.113.9 → ১ ঘণ্টা বন্ধ
```

---

## 17.2 তিন শব্দ

| শব্দ | মানে | উপমা |
|---|---|---|
| **filter** | log-এর কোন লাইন "খারাপ" | কোন আচরণ সন্দেহজনক |
| **action** | কী করব | ঢোকা বন্ধ |
| **jail** | filter + action + সংখ্যা | পুরো নিয়মটা |

---

## 17.3 Install ও config

```bash
sudo apt install fail2ban                                  # 🟠
sudo dnf install epel-release && sudo dnf install fail2ban # 🔴
```

⚠️ `jail.conf` কখনো edit করবেন না, update-এ মুছে যায়। নিজের কথা `jail.local`-এ লিখুন। আমাদেরটা: [`labs/conf/jail.local`](labs/conf/jail.local)

```ini
[DEFAULT]
ignoreip = 127.0.0.1/8 ::1 198.51.100.10
findtime = 10m
maxretry = 4
bantime = 1h
bantime.increment = true
bantime.maxtime = 1w
backend = systemd
banaction = nftables-multiport
banaction_allports = nftables-allports

[sshd]
enabled = true

[recidive]
enabled = true
backend = auto
logpath = /var/log/fail2ban.log
findtime = 1d
maxretry = 3
bantime = 1w
```

| লাইন | মানে |
|---|---|
| `ignoreip` | এদের কখনো ban নয় ⭐ নিজের IP |
| `findtime` + `maxretry` | ১০ মিনিটে ৪ বার ভুল... |
| `bantime` | ...হলে ১ ঘণ্টা বন্ধ |
| `bantime.increment` | আবার করলে শাস্তি দ্বিগুণ হতে থাকে |
| `bantime.maxtime` | সর্বোচ্চ ১ সপ্তাহ |
| `backend = systemd` | file নয়, journal পড়ো (rsyslog না থাকলেও চলে) |
| `banaction` | কোন দারোয়ান। ufw হলে `ufw`, firewalld হলে `firewallcmd-rich-rules` |
| `[recidive]` | ১ দিনে ৩ বার ban খেলে সব port-এ ১ সপ্তাহ বন্ধ |

💡 SSH-এর port বদলালে `[sshd]`-তে `port = 2222` দিন, নইলে ভুল দরজা বন্ধ করবে।

```bash
sudo fail2ban-client -t                    # config পরীক্ষা
sudo systemctl enable --now fail2ban
sudo systemctl restart fail2ban            # বদলালে
```

---

## 17.4 প্রতিদিনের command

```bash
sudo fail2ban-client status
sudo fail2ban-client status sshd
sudo fail2ban-client set sshd banip 203.0.113.9
sudo fail2ban-client set sshd unbanip 203.0.113.9
sudo fail2ban-client unban --all
sudo nft list table inet f2b-table         # firewall-এ সত্যিই বসেছে?
```

⚠️ নিজেই ban হয়ে গেলে: cloud console দিয়ে ঢুকে `unbanip`।

---

## 17.5 নিজের filter লেখা ⭐

আপনার app log লেখে: `2026-12-28 10:00:01 LOGIN FAILED user=admin ip=203.0.113.9`

```ini
# /etc/fail2ban/filter.d/myapp.conf
[Definition]
failregex = ^.*LOGIN FAILED user=\S+ ip=<HOST>\s*$
```

`<HOST>` মানে "এখানে IP আছে"। আগে পরীক্ষা, তারপর চালু:

```bash
fail2ban-regex /var/log/myapp.log /etc/fail2ban/filter.d/myapp.conf
# Lines: 200 lines, 0 ignored, 14 matched, 186 missed
```

```ini
# jail.local-এ
[myapp]
enabled = true
backend = auto
port = http,https
logpath = /var/log/myapp.log
```

⚠️ `failregex` ঢিলা হলে hacker username-এর জায়গায় অন্যের IP লিখে তাকে ban করাতে পারে। তাই শুরুতে `^` ও শেষে `$` দিয়ে শক্ত করুন।

⚠️ Site-এর সামনে Cloudflare/proxy থাকলে log-এ proxy-র IP আসে, fail2ban তখন **Cloudflare-কেই** ban করবে! আগে আসল IP log করুন (nginx `real_ip` module)।

---

## 17.6 CrowdSec: পাড়ার সবাই মিলে পাহারা

fail2ban একা দেখে। **CrowdSec**-এ হাজারো server খবর ভাগ করে: "এই IP আমাকে আক্রমণ করেছে", তখন আপনার কাছে আসার আগেই সে বন্ধ।

| | fail2ban | CrowdSec |
|---|---|---|
| সহজ | ⭐ | মাঝারি |
| শেখে কোথা থেকে | নিজের log | নিজের log + সবার তালিকা |
| শনাক্ত ও বাধা | একসাথে | আলাদা (engine + **bouncer**) |
| তথ্য বাইরে যায়? | না | হামলাকারীর IP ইত্যাদি (বন্ধ করা যায়) |

```bash
curl -fsSLo crowdsec.sh https://install.crowdsec.net
less crowdsec.sh && sudo sh crowdsec.sh             # repository যোগ
sudo apt install crowdsec crowdsec-firewall-bouncer-nftables
sudo cscli collections list                         # কী কী পাহারা দিচ্ছে
sudo cscli decisions list                           # কে কে বন্ধ
sudo cscli decisions add --ip 203.0.113.9 --duration 4h
sudo cscli decisions delete --ip 203.0.113.9
sudo cscli alerts list
sudo cscli metrics
```

⚠️ Bouncer না বসালে CrowdSec শুধু **দেখে**, কাউকে থামায় না।

একই service-এ fail2ban আর CrowdSec দুটো একসাথে চালাবেন না; একটা বাছুন।

---

## 17.7 এটা কি যথেষ্ট?

না। হাজার IP থেকে প্রতিটা ২ বার করে চেষ্টা করলে কেউ ধরা পড়ে না। fail2ban হলো দ্বিতীয় স্তর; প্রথম স্তর **password login-ই বন্ধ** (Module 06)। OpenSSH 9.8+-এর নিজের `PerSourcePenalties`-ও একই কাজের একটা অংশ করে।

---

## ✅ Checkpoint

- [ ] filter, action, jail
- [ ] `ignoreip`-এ নিজের IP
- [ ] `fail2ban-regex` দিয়ে filter পরীক্ষা
- [ ] Proxy-র পেছনে থাকলে কী বিপদ
- [ ] CrowdSec-এর bouncer

## 🧪 Practice

1. দুই VM-এ: একটায় fail2ban, অন্যটা থেকে ভুল password ৫ বার। `nft list table inet f2b-table`-এ IP খুঁজুন, unban করুন।
2. 17.5-এর নকল log file বানিয়ে `fail2ban-regex` চালান।
3. `recidive` কেন আলাদা jail, নিজের ভাষায় লিখুন।

---

[⬅ পূর্ববর্তী: Firewall বাছাই, Docker, Cloud ও Troubleshooting](16-firewall-choice-docker-cloud.md) | [Course home](README.md) | [পরবর্তী: Service কমানো ও systemd Sandbox ➡](18-services-systemd-sandbox.md)
