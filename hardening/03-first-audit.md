# Module 03: প্রথম স্বাস্থ্য পরীক্ষা: Server-এ আসলে কী চলছে?

[⬅ পূর্ববর্তী: নিরাপদ Lab ও "নিজেকে আটকে না ফেলার" কৌশল](02-lab-and-safety.md) | [Course home](README.md) | [পরবর্তী: Update ও Package নিরাপত্তা ➡](04-updates-and-packages.md)

**Level:** Beginner · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 03.1 আগে মাপুন, পরে ওষুধ

ডাক্তার আগে জ্বর মাপেন, তারপর ওষুধ দেন। আমরাও আগে server-এর অবস্থা দেখব। এই module-এর কোনো command কিছু বদলায় না, শুধু দেখে।

আট প্রশ্ন: **কে আমি? কোন OS? কোন দরজা খোলা? কে শুনছে? কোন service চলে? কারা user? কে login করেছে? বাইরে থেকে কেমন দেখায়?**

---

## 03.2 প্রশ্ন ১–২: machine-এর পরিচয়

```bash
hostnamectl                 # নাম, OS, kernel, VM না physical
cat /etc/os-release         # OS version
uname -r                    # চলমান kernel
uptime                      # কতদিন ধরে চালু
```

💡 `uptime`-এ "up 700 days" গর্বের নয়, চিন্তার বিষয়: মানে ৭০০ দিন kernel update চালু হয়নি।

---

## 03.3 প্রশ্ন ৩–৪: কোন দরজা খোলা? ⭐

**Port** হলো বিল্ডিংয়ের ফ্ল্যাট নম্বর। IP address = বিল্ডিং, port = ফ্ল্যাট। ফ্ল্যাট 22-এ SSH থাকে, 80-তে web।

```bash
sudo ss -tulpn
```

| অক্ষর | মানে |
|---|---|
| `ss` | socket statistics (পুরনো `netstat`-এর নতুন রূপ) |
| `-t` | TCP |
| `-u` | UDP |
| `-l` | listening: যারা দরজা খুলে অপেক্ষা করছে |
| `-p` | process: কোন program (`sudo` ছাড়া দেখায় না) |
| `-n` | numeric: নাম নয়, সংখ্যা দেখাও |

মনে রাখার সূত্র: **"tulpn" = "টিউলিপ-এন"** 🌷

উদাহরণ output:

```
Netid State  Local Address:Port  Process
tcp   LISTEN 0.0.0.0:22          users:(("sshd",pid=812))
tcp   LISTEN 0.0.0.0:3306        users:(("mariadbd",pid=990))
tcp   LISTEN 127.0.0.1:6379      users:(("redis-server",pid=871))
tcp   LISTEN [::]:80             users:(("nginx",pid=1021))
```

**Local Address-ই আসল কথা:**

| ঠিকানা | কে ঢুকতে পারে | বিপদ |
|---|---|---|
| `127.0.0.1:6379` | শুধু এই machine নিজে | ✅ কম |
| `10.0.0.1:5432` | শুধু ভেতরের network | 🟡 মাঝারি |
| `0.0.0.0:3306` | **সব IPv4**, পুরো দুনিয়া | 🔴 database হলে ভয়াবহ |
| `[::]:80` | **সব IPv6** (সাধারণত IPv4-ও) | web হলে স্বাভাবিক |

উপরের output-এ সমস্যা কোনটা? **3306**: database পুরো দুনিয়ার জন্য খোলা।

প্রতিটা লাইনের জন্য তিনটা প্রশ্ন করুন: **এটা কী? লাগে কি? বাইরে থেকে লাগে কি?**

---

## 03.4 প্রশ্ন ৫: কোন service চলে?

```bash
systemctl list-units --type=service --state=running     # এখন চলছে
systemctl list-unit-files --type=service --state=enabled # boot-এ চালু হয়
```

| অংশ | মানে |
|---|---|
| `list-units` | memory-তে থাকা unit |
| `list-unit-files` | disk-এ থাকা সব unit ও তাদের boot-সেটিং |
| `--type=service` | শুধু service |
| `--state=running` / `enabled` | চলমান / boot-এ চালু |

অচেনা নাম দেখলে: `systemctl status নাম` আর `systemctl cat নাম`। বন্ধ করা শিখব Module 22-তে।

---

## 03.5 প্রশ্ন ৬: কারা user?

```bash
# যাদের login shell আছে
awk -F: '$7 !~ /(nologin|false)$/ {print $1, $3, $7}' /etc/passwd

# UID 0 = root-এর ক্ষমতা। শুধু "root" থাকা উচিত ⭐
awk -F: '$3 == 0 {print $1}' /etc/passwd

# কারা sudo পারে
getent group sudo wheel

# খালি password?
sudo awk -F: '$2 == "" {print $1}' /etc/shadow
```

প্রথমটা ভেঙে দেখি:

| অংশ | মানে |
|---|---|
| `awk` | লাইন ধরে ধরে text পড়ার tool |
| `-F:` | কলামগুলো `:` দিয়ে আলাদা |
| `$7` | সপ্তম কলাম (login shell) |
| `!~ /(nologin\|false)$/` | শেষে nologin বা false **নেই** এমন |
| `print $1, $3, $7` | নাম, UID, shell দেখাও |

⚠️ root ছাড়া আর কারও UID 0 দেখলে ধরে নিন backdoor। সোজা Module 34।

---

## 03.6 প্রশ্ন ৭: কে ঢুকেছে, কে চেষ্টা করেছে?

```bash
w                                   # এখন কে login, কী করছে
last -n 20                          # সফল login-এর ইতিহাস
sudo lastb -n 20                    # ব্যর্থ login ⭐ (ভয় পাবেন না!)
sudo journalctl -u ssh -S today | grep -E 'Failed|Accepted'
#               │      └─ আজকের
#               └─ ssh service-এর log (RHEL-এ: -u sshd)
```

💡 `last`/`lastb` কিছু নতুন distro-তে (যেমন Debian 13) আলাদা package-এ বা অনুপস্থিত। তখন `journalctl`-ই ভরসা।

কোন IP সবচেয়ে বেশি চেষ্টা করেছে?

```bash
sudo journalctl -u ssh --no-pager | grep 'Failed password' \
  | grep -oE 'from [0-9a-f.:]+' | sort | uniq -c | sort -rn | head
```

| ধাপ | কাজ |
|---|---|
| `grep 'Failed password'` | শুধু ব্যর্থ লাইন |
| `grep -oE 'from ...'` | লাইনের শুধু IP অংশটুকু |
| `sort` | একই IP পাশাপাশি আনো |
| `uniq -c` | গুনে একটা করে রাখো |
| `sort -rn` | বড় সংখ্যা উপরে |
| `head` | প্রথম ১০টা |

---

## 03.7 প্রশ্ন ৮: বাইরে থেকে কেমন দেখায়? ⭐

ভেতর থেকে দেখা আর রাস্তা থেকে দেখা আলাদা। **অন্য** একটা machine থেকে:

```bash
nmap -Pn -p- 198.51.100.20
nmap -Pn -sV -p 22,80,443 198.51.100.20
```

| অংশ | মানে |
|---|---|
| `nmap` | network mapper: দরজায় দরজায় টোকা |
| `-Pn` | আগে ping করো না, ধরে নাও machine চালু |
| `-p-` | সব ৬৫৫৩৫টা port |
| `-p 22,80,443` | শুধু এই কয়টা |
| `-sV` | service-এর version-ও জিজ্ঞেস করো |

| nmap বলে | মানে |
|---|---|
| `open` | কেউ শুনছে |
| `closed` | কেউ শুনছে না, কিন্তু machine উত্তর দিল |
| `filtered` | Firewall চুপচাপ ফেলে দিচ্ছে ✅ |

netlab-এ হাতে-কলমে:

```bash
sudo ip netns exec hl-hacker nmap -Pn -p 22,80,443,3306,8080 198.51.100.20
```

⚠️ শুধু নিজের server-এ।

---

## 03.8 সব একসাথে: audit.sh ⭐

`labs/audit.sh` এই course-এর প্রায় সব বিষয় একবারে পরীক্ষা করে। শুধু পড়ে, কিছু বদলায় না।

```bash
sudo bash audit.sh | tee before.txt
#                  └─ পর্দায়ও দেখাও, file-এও রাখো
```

একটা hardening-না-করা Ubuntu 24.04-এর আসল ফল (অংশ):

```
== 3. SSH (Module 06) ==
  [FAIL] permitrootlogin = without-password
         -> PermitRootLogin no
  [FAIL] passwordauthentication = yes
...
== ফল ==
  PASS 16   WARN 6   FAIL 11   Score 48%
```

প্রতিটা FAIL-এর পাশে লেখা কোন module-এ সমাধান। Course শেষে আবার চালিয়ে `before.txt`-এর সাথে তুলনা করবেন।

### Lynis: পেশাদার পরীক্ষক

```bash
sudo apt install lynis            # 🔴 RHEL: EPEL থেকে dnf install lynis
sudo lynis audit system --quick   # --quick = মাঝে মাঝে Enter চাইবে না
sudo grep -E 'warning|suggestion' /var/log/lynis-report.dat
```

শেষে **Hardening index** (০–১০০) দেয়। এই সংখ্যা বাড়ানো লক্ষ্য নয়, **প্রতিটা পরামর্শ বোঝা** লক্ষ্য।

---

## ✅ Checkpoint

- [ ] `ss -tulpn`-এর প্রতিটা অক্ষর
- [ ] `0.0.0.0` আর `127.0.0.1`-এর পার্থক্য এক বাক্যে
- [ ] UID 0-এর মানে
- [ ] nmap-এর open/closed/filtered
- [ ] `before.txt` রাখা আছে

## 🧪 Practice

1. আপনার server-এর `ss -tulpn`-এর প্রতিটা লাইনের পাশে লিখুন: কী, লাগে কি, বাইরে থেকে লাগে কি।
2. `python3 -m http.server 9999` চালান, `ss`-এ খুঁজুন। তারপর `python3 -m http.server 9999 --bind 127.0.0.1` দিয়ে আবার। কী বদলাল?
3. গত ২৪ ঘণ্টায় সবচেয়ে বেশি ব্যর্থ login-এর IP বের করুন।
4. Lynis চালিয়ে ৩টা suggestion বেছে সেগুলোর মানে নিজের ভাষায় লিখুন।

---

[⬅ পূর্ববর্তী: নিরাপদ Lab ও "নিজেকে আটকে না ফেলার" কৌশল](02-lab-and-safety.md) | [Course home](README.md) | [পরবর্তী: Update ও Package নিরাপত্তা ➡](04-updates-and-packages.md)
