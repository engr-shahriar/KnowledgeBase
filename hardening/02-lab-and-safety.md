# Module 02: নিরাপদ Lab ও "নিজেকে আটকে না ফেলার" কৌশল

[⬅ পূর্ববর্তী: নিরাপত্তার মূল ধারণা](01-security-basics.md) | [Course home](README.md) | [পরবর্তী: প্রথম স্বাস্থ্য পরীক্ষা ➡](03-first-audit.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 02.1 কেন lab?

Firewall শেখার সময় প্রায় সবাই অন্তত একবার নিজেকেই server থেকে বের করে দেয়। আসল server-এ সেটা দুঃস্বপ্ন, lab-এ সেটা মজা।

দুই ধরনের lab বানাব:

| Lab | কী | কোন module-এ |
|---|---|---|
| **ক. VM** | VirtualBox/VMware/Hyper-V-তে Ubuntu বা Debian server | সব module |
| **খ. netlab** ⭐ | এক Linux-এর ভেতরে ৪টা ছোট "কম্পিউটার" (hacker, office, server, db) | firewall module 07–20 |

VM বানাতে না জানলে আগে [Linux course](../linux/README.md)-এর Module 01 দেখুন। নেবেন: **Ubuntu Server 24.04/26.04** বা **Debian 13**, 2 GB RAM, 20 GB disk। Red Hat পরিবার শিখতে চাইলে সাথে একটা Rocky/Alma VM।

VM তৈরি শেষ হলেই একটা **snapshot** নিন, নাম দিন `clean`। কিছু ভাঙলে এক click-এ ফেরত।

---

## 02.2 Package বসানো

```bash
sudo apt update
sudo apt install -y nftables iptables ufw ipset conntrack nmap tcpdump curl python3 git
```

| অংশ | মানে |
|---|---|
| `sudo` | root ক্ষমতা নিয়ে চালাও |
| `apt update` | দোকানের নতুন মূল্যতালিকা আনো (package-এর তালিকা) |
| `apt install -y` | কিনে আনো, `-y` = সব প্রশ্নে "হ্যাঁ" |
| `nftables iptables ufw` | এই course-এর তিন দারোয়ান |
| `ipset conntrack` | firewall-এর সহকারী tool |
| `nmap` | দরজায় টোকা দিয়ে দেখার tool |
| `tcpdump` | তারের উপর দিয়ে যাওয়া packet দেখার tool |

Course-এর script-গুলো নামান:

```bash
git clone https://github.com/engr-shahriar/KnowledgeBase.git
cd KnowledgeBase/hardening/labs
ls
```

💡 পুরো course-এ `conf/...`, `netlab.sh`, `audit.sh` লেখা command গুলো এই `labs/` folder থেকে চালাবেন।

---

## 02.3 netlab: এক কম্পিউটারে পুরো internet ⭐

Linux-এর **network namespace** এমন একটা জাদু, যেখানে একটা machine-এর ভেতরে আলাদা আলাদা network-এর দুনিয়া বানানো যায়। প্রতিটার নিজের IP, নিজের firewall। Docker-ও এটাই ব্যবহার করে।

```
  hacker  198.51.100.66 ─┐
                         ├── switch ── [wan0] server [lan0] ── db 10.0.0.50
  office  198.51.100.10 ─┘      198.51.100.20   10.0.0.1
```

| চরিত্র | কে |
|---|---|
| **server** | যাকে রক্ষা করছি। এর 22, 80, 443, 3306, 8080 port খোলা |
| **office** | ভালো মানুষ, আপনি |
| **hacker** | খারাপ মানুষ |
| **db** | server-এর পেছনে লুকানো database |

চালু করুন:

```bash
sudo bash netlab.sh up        # চালু
sudo bash netlab.sh test      # hacker আর office সব দরজায় টোকা দেয়
```

আসল output (firewall ছাড়া):

```
from     to                22        80        443       3306      8080      ping
hacker   198.51.100.20     open      open      open      open      open      yes
office   198.51.100.20     open      open      open      open      open      yes
```

দেখলেন? **Hacker database-এর দরজাতেও ঢুকতে পারছে।** Module 08 থেকে এটা বন্ধ করব।

ফলাফলের মানে:

| শব্দ | মানে | দরজার উপমা |
|---|---|---|
| `open` | Connection হয়েছে | দরজা খুলে "আসুন" বলল |
| `refused` | "এখানে কেউ নেই" (TCP RST) | ভেতর থেকে বলল "চলে যান" |
| `rejected` | Firewall ভদ্রভাবে না করল | দারোয়ান বলল "ঢোকা নিষেধ" |
| `timeout` | কোনো উত্তরই নেই (DROP) | টোকা দিচ্ছেন, কেউ সাড়া দেয় না |

বাকি command:

```bash
sudo ip netns exec hl-server bash     # server-এর ভেতরে ঢোকা (বের হতে: exit)
sudo bash netlab.sh reset             # server-এর firewall মুছে আবার শুরু
sudo bash netlab.sh down              # পুরো lab মুছে ফেলা
```

`sudo ip netns exec hl-server bash` ভেঙে দেখি:

| অংশ | মানে |
|---|---|
| `ip netns` | network namespace নিয়ে কাজ |
| `exec hl-server` | `hl-server` নামের দুনিয়ার ভেতরে চালাও |
| `bash` | যে program চালাব (একটা shell) |

⚠️ Namespace শুধু **network** আলাদা করে, file আলাদা করে না। Lab-এর ভেতরে `/etc/ufw`-এর file বদলালে আসল machine-এরটাই বদলায়। তাই netlab-ও একটা VM-এর ভেতরে চালান, আসল server-এ নয়।

💡 আপনার kernel-এ IPv6 চালু থাকলে lab নিজে থেকেই IPv6 address-ও দেয়, তখন `test`-এ চারটা লাইন দেখবেন।

---

## 02.4 নিজেকে আটকে না ফেলার ৫ কৌশল ⭐⭐

আসল server-এ SSH বা firewall বদলানোর আগে **প্রতিবার** এই তালিকা:

**১. দ্বিতীয় দরজা জানা থাকুক।** Cloud provider-এর web console / serial console / VNC একবার আগেই খুলে login পরীক্ষা করুন। SSH মরে গেলেও এটা চলে।

**২. পুরনো SSH জানালা বন্ধ করবেন না।** বদলানোর পর **নতুন আরেকটা** terminal থেকে login করে দেখুন। কাজ করলে তবেই পুরনোটা বন্ধ।

**৩. নিজে থেকে ফেরত যাওয়ার ব্যবস্থা।** আমাদের `safe-apply.sh`:

```bash
sudo bash safe-apply.sh -t 60 -- nft -f /etc/nftables.conf
#                       │     │  └─ যে command firewall বদলাবে
#                       │     └─ এর পরের সবটা command
#                       └─ ৬০ সেকেন্ড অপেক্ষা
```

৬০ সেকেন্ডে `yes` না লিখলে আগের firewall ফিরে আসে। আপনি আটকে গেলে `yes` লিখতেই পারবেন না, তাই ফেরত আসা নিশ্চিত। Terminal মেরে ফেললেও এটা কাজ করে।

**৪. আগে শুধু পরীক্ষা, পরে প্রয়োগ।**

| Tool | শুধু পরীক্ষা |
|---|---|
| sshd | `sudo sshd -t` |
| nftables | `sudo nft -c -f file` |
| iptables | `sudo iptables-restore -t < file` |
| ufw | `sudo ufw --dry-run ...` |
| sudoers | `sudo visudo -c` |

**৫. একবারে একটা বদল।** দশটা একসাথে বদলালে কোনটায় ভাঙল বোঝা যায় না।

---

## 02.5 কাজের খাতা রাখুন

প্রতিটা বদলের আগে config-এর কপি:

```bash
sudo cp -a /etc/ssh/sshd_config /etc/ssh/sshd_config.$(date +%F)
#        │                                          └─ আজকের তারিখ, যেমন 2026-12-28
#        └─ archive: owner, permission, সময় সব ঠিক রেখে কপি
```

আর একটা text file-এ লিখুন: **কবে, কী বদলালাম, কেন, কীভাবে ফেরাব।** ছয় মাস পরের আপনি আজকের আপনাকে ধন্যবাদ দেবে।

---

## ✅ Checkpoint

- [ ] VM আছে, `clean` snapshot আছে
- [ ] `netlab.sh up` ও `test` চলেছে, সব `open` দেখেছি
- [ ] `open`, `refused`, `rejected`, `timeout`-এর পার্থক্য
- [ ] আটকে না যাওয়ার ৫ কৌশল মুখস্থ

## 🧪 Practice

1. `hl-hacker`-এর ভেতরে ঢুকে `curl http://198.51.100.20/` চালান। Server কী উত্তর দেয়?
2. `hl-server`-এর ভেতরে ঢুকে `ip addr` চালান। আসল machine-এর `ip addr`-এর সাথে তুলনা করুন।
3. `hl-server`-এ `safe-apply.sh -t 10 -- nft -f conf/nftables.conf` চালিয়ে ইচ্ছা করে `yes` লিখবেন না। ১০ সেকেন্ড পর `nft list ruleset` দেখুন।
4. আপনার cloud provider-এর web console কোথায়, খুঁজে একবার login করুন।

---

[⬅ পূর্ববর্তী: নিরাপত্তার মূল ধারণা](01-security-basics.md) | [Course home](README.md) | [পরবর্তী: প্রথম স্বাস্থ্য পরীক্ষা ➡](03-first-audit.md)
