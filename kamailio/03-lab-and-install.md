# Module 03: Lab বানানো ও Kamailio install

[⬅ পূর্ববর্তী: SIP](02-sip-essentials.md) | [Course home](README.md) | [পরবর্তী: রোজকার চালানো ➡](04-daily-operations.md)

**Level:** Beginner · **সময়:** ৩ ঘণ্টা

---

## 3.1 শেখার lab: এক command-এ পুরো টেলিফোন কোম্পানি

![Lab-এর ছবি](images/lab.svg)

Docker দিয়ে ৯টা ছোট "server"। ভাঙলে মুছে আবার। লাগবে: Linux বা Windows (WSL2), Docker, ৪ GB RAM, ৫ GB জায়গা। Docker নতুন হলে [Containers course](../containers/02-install-first-container.md)।

```bash
git clone https://github.com/engr-shahriar/KnowledgeBase.git
cd KnowledgeBase/kamailio/labs
./lab.sh up          # প্রথমবার Kamailio source থেকে compile হয়: ৩ থেকে ১০ মিনিট
./lab.sh db          # database ও user বানানো
```

| Container | IP | ভূমিকা |
|---|---|---|
| `kam1` | 172.30.0.5 | ⭐ আপনার Kamailio |
| `kam2` | 172.30.0.6 | দ্বিতীয়টা, শুধু [Module 26](26-ha.md)-এ |
| `rtp` | 172.30.0.7 | rtpengine, কণ্ঠ |
| `db`, `redis` | .8, .9 | MariaDB, Redis |
| `pbx1`, `pbx2` | .11, .12 | দুটো Asterisk |
| `provider` | .50 | নকল SIP provider |
| `ua` | .100 | ফোন ও পরীক্ষা এখান থেকে |
| `attacker` | .200 | আক্রমণের অভিনয় |

### `lab.sh`-এর সব কাজ

| Command | কী করে |
|---|---|
| `./lab.sh use 07` | Module 07-এর config যাচাই করে `kam1`-এ চালায় |
| `./lab.sh test 07` | আসল register ও call দিয়ে পরীক্ষা |
| `./lab.sh phone --user 1001 --password pass1001 --call 1002` | হাতে call |
| `./lab.sh cmd core.uptime` | চলমান Kamailio-কে প্রশ্ন |
| `./lab.sh sip` | SIP message চোখে দেখা (sngrep) |
| `./lab.sh log` | log |
| `./lab.sh sql` | database-এ ঢোকা |
| `./lab.sh down` | সব বন্ধ |

প্রথম পরীক্ষা:

```bash
./lab.sh use 05
./lab.sh test 05
```

```text
kam1 এখন চালাচ্ছে: 05-hello.cfg
✅ OPTIONS-এ 200   [SIP/2.0 200 Hello from Kamailio]
✅ REGISTER-এ 404   [SIP/2.0 404 Nobody here yet]
```

💡 Config থাকে `labs/cfg/`-এ, আপনার নিজের editor-এ খুলুন, বদলান, আবার `./lab.sh use NN`।

---

## 3.2 আসল server-এ install: কোন পথ

| পথ | কখন | ভালো | খারাপ |
|---|---|---|---|
| Distro-র নিজের package | শেখা, ছোট কাজ | এক command | পুরনো: Ubuntu 24.04-এ 5.7, Debian 13-এ 6.0 |
| ⭐ `deb.kamailio.org` | আসল কাজ | নতুন stable, সহজ upgrade | বাইরের repo |
| Source | নিজের বদল, বিশেষ module | পুরো নিয়ন্ত্রণ | আপডেটের দায় আপনার |
| Docker | Kubernetes, CI | একই জিনিস সবখানে | Network বুঝতে হয় |

### ক) Kamailio-র নিজের repo (Debian 13 / Ubuntu 24.04)

```bash
. /etc/os-release
wget -O- https://deb.kamailio.org/kamailiodebkey.gpg | sudo gpg --dearmor -o /usr/share/keyrings/kamailio.gpg
echo "deb [signed-by=/usr/share/keyrings/kamailio.gpg] http://deb.kamailio.org/kamailio61 $VERSION_CODENAME main" | sudo tee /etc/apt/sources.list.d/kamailio.list
sudo apt update
sudo apt install -y kamailio kamailio-mysql-modules kamailio-tls-modules kamailio-websocket-modules kamailio-extra-modules
kamailio -V
```

| অংশ | মানে |
|---|---|
| `kamailio61` | 6.1 series। 6.0 চাইলে `kamailio60` |
| `$VERSION_CODENAME` | `trixie`, `bookworm`, `noble`: নিজে বসে যায় |
| `signed-by` | শুধু এই চাবিতে সই করা package মানবে |
| `kamailio-*-modules` | বাড়তি module আলাদা package-এ। `cannot open module` দেখলে এটাই বাদ পড়েছে ⭐ |

চাবির fingerprint মিলিয়ে নিন (Kamailio wiki অনুযায়ী): `E79A CECB 87D8 DCD2 3A20 AD2F FB40 D3E6 508E A4C8`

```bash
gpg --show-keys --fingerprint /usr/share/keyrings/kamailio.gpg
```

⚠️ এই apt অংশটা আমার পরীক্ষার পরিবেশ থেকে চালানো যায়নি। Lab-এর সবকিছু source থেকে বানানো 6.1.6 দিয়ে পরীক্ষিত।

কোন module কোন package-এ:

```bash
apt-file search dispatcher.so        # আগে: sudo apt install apt-file && sudo apt-file update
```

### খ) Source থেকে (lab-এ যা চলছে)

```bash
sudo apt install -y git gcc g++ make flex bison pkg-config default-libmysqlclient-dev libssl-dev libcurl4-openssl-dev libxml2-dev libpcre2-dev libjansson-dev libevent-dev
git clone --depth 1 -b 6.1.6 https://github.com/kamailio/kamailio.git
cd kamailio
make PREFIX=/usr/local include_modules="db_mysql tls websocket" cfg
make -j"$(nproc)" all
sudo make install
```

| অংশ | মানে |
|---|---|
| `-b 6.1.6` | ঠিক এই release, চলমান উন্নয়নের code নয় |
| `include_modules` | বাইরের library লাগে এমন module default-এ বাদ থাকে। যেগুলো চাই তাদের নাম |
| `cfg` | কী কী বানাবে ঠিক করা, এখনো compile নয় |
| `all`, `install` | compile, তারপর `/usr/local`-এ বসানো |

🔴 RHEL, Rocky, AlmaLinux: 6.1-এ AlmaLinux 10 ও Rocky 10-এর RPM যোগ হয়েছে। ঠিকানা [Kamailio wiki-র RPM পাতায়](https://www.kamailio.org/wikidocs/)।

---

## 3.3 কোথায় কী থাকে

| জিনিস | Package | Source |
|---|---|---|
| Config | `/etc/kamailio/kamailio.cfg` | `/usr/local/etc/kamailio/` |
| নিজের বদল | `/etc/kamailio/kamailio-local.cfg` | একই folder |
| kamctl-এর setting | `/etc/kamailio/kamctlrc` | একই folder |
| Module | `/usr/lib/x86_64-linux-gnu/kamailio/modules/` | `/usr/local/lib64/kamailio/modules/` |
| RPC socket | `/run/kamailio/` | `/run/kamailio/` |
| চালু করার setting | `/etc/default/kamailio` | নিজে বানান |

```bash
sudo systemctl enable --now kamailio
systemctl status kamailio
sudo ss -lunp | grep 5060          # শুনছে তো?
```

`/etc/default/kamailio`-তে memory:

```bash
SHM_MEMORY=512      # সব process-এর ভাগের খাতা, MB
PKG_MEMORY=16       # প্রতি process-এর নিজের খাতা, MB
```

কত দেবেন, [Module 27](27-performance.md)-এ মেপে দেখাব।

---

## 3.4 Firewall

| Port | কেন | কার জন্য খোলা |
|---|---|---|
| 5060/udp, tcp | SIP | ফোন ও provider |
| 5061/tcp | SIP over TLS | ফোন |
| 443 বা 8443/tcp | WebSocket (WSS) | Browser |
| 30000-40000/udp | কণ্ঠ (rtpengine) | সবাই |
| 2223/udp | rtpengine-কে আদেশ | ❌ কখনো বাইরে নয় |
| 5090/udp | DMQ | ❌ শুধু দুই Kamailio-র মধ্যে |

---

## ✅ Checkpoint

- [ ] `./lab.sh test 05` সবুজ
- [ ] `kamailio -V`-এ version দেখেছি
- [ ] Config, module, log কোথায় থাকে জানি

## 🧪 Practice

1. `./lab.sh down`, তারপর `up` ও `db`: সব আবার ঠিক হয়?
2. `docker exec kam1 ls /usr/local/lib64/kamailio/modules | wc -l` দিয়ে module গুনুন।
3. একটা VM-এ 3.2-এর (ক) পথে package install করে `systemctl status kamailio` দেখুন।

---

[⬅ পূর্ববর্তী: SIP](02-sip-essentials.md) | [Course home](README.md) | [পরবর্তী: রোজকার চালানো ➡](04-daily-operations.md)
