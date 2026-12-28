# Module 35: Scratch install: ভেতরের প্রতিটা ধাপ

[⬅ পূর্ববর্তী: সমস্যা সারানো](34-troubleshooting.md) | [Course home](README.md) | [পরবর্তী: শেষ project ➡](36-capstone-and-roadmap.md)

**Level:** Expert · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Scratch install-এর সাত তলা](images/scratch.svg)

## 35.1 কখন, কখন নয়

| পথ | কখন |
|---|---|
| **ViciBox** ⭐ | প্রায় সব সময় |
| Scratch (AlmaLinux, Ubuntu, Debian) | Cloud-এ ISO চলে না, কোম্পানি নির্দিষ্ট OS চায়, অথবা শেখার জন্য |
| Internet-এর "one-click VICIdial script" | ⚠️ root হয়ে অচেনা লোকের script। পড়ে তারপর |

Scratch-এর দাম: প্রতিটা OS update আপনার দায়িত্ব। আমাদের lab-ই তার প্রমাণ, [Module 03](03-practice-lab.md)-এর সাতটা গর্ত দেখুন।

আমাদের lab-এর [`Dockerfile`](labs/vici-lab/Dockerfile) আর [`start-vici.sh`](labs/vici-lab/start-vici.sh) আসলে একটা **চলা scratch install**, Ubuntu 24.04-এ। এই module সেটার প্রতিটা ধাপের মানে।

## 35.2 সাত তলা

### ১. Package

```bash
apt-get install -y asterisk asterisk-modules mariadb-server apache2 libapache2-mod-php php-mysql \
  libasterisk-agi-perl libdbi-perl libdbd-mysql-perl libnet-telnet-perl libnet-server-perl \
  libproc-processtable-perl libcrypt-eksblowfish-perl screen sox lame cron
```

| কেন | |
|---|---|
| `libasterisk-agi-perl` | না থাকলে call ধরে, agent-এর কাছে যায় না |
| `libnet-server-perl` | `FastAGI_log.pl` |
| `screen` | আট কর্মীর ঘর |
| `sox`, `lame` | Recording মেশানো, MP3 |

Production-এ Asterisk source থেকে, VICIdial-এর নিজের patch-সহ বসানো হয় (`docs/SCRATCH_INSTALL.txt`)। Lab-এ Ubuntu-রটাই, patch ছাড়া।

### ২. Code

```bash
svn checkout svn://svn.eflo.net:3690/agc_2-X/trunk /usr/src/astguiclient/trunk
```

Lab-এ একই code-এর Git কপি, একটা **নির্দিষ্ট commit-এ আটকানো**, যাতে কাল code বদলালেও lab একই থাকে।

### ৩. Database

```sql
CREATE DATABASE asterisk DEFAULT CHARACTER SET utf8 COLLATE utf8_unicode_ci;
CREATE USER 'cron'@'localhost' IDENTIFIED BY 'LAMBA_PASSWORD';
GRANT SELECT,CREATE,ALTER,INSERT,UPDATE,DELETE,LOCK TABLES ON asterisk.* TO 'cron'@'localhost';
```

```bash
mysql asterisk < extras/MySQL_AST_CREATE_tables.sql       # ৩৪৬ table
sed 's/10\.10\.10\.15/YOUR_IP/g' extras/first_server_install.sql | mysql asterisk
```

`my.cnf`-এ দুটো জরুরি কথা:

```
sql_mode = NO_ENGINE_SUBSTITUTION     # strict mode থাকলে VICIdial-এর পুরনো query ভাঙে
skip-name-resolve
```

### ৪. `install.pl`

```bash
perl install.pl --no-prompt --copy_sample_conf_files --asterisk_version=20.X \
  --web=/var/www/html --server_ip=YOUR_IP --DB_server=localhost --DB_database=asterisk \
  --DB_user=cron --DB_pass=LAMBA_PASSWORD --active_keepalives=1234568C
```

এটা যা করে: `/etc/astguiclient.conf` লেখে, perl script `/usr/share/astguiclient`-এ, AGI `/var/lib/asterisk/agi-bin`-এ, web পাতা web root-এ, নমুনা conf `/etc/asterisk`-এ বসায়।

⚠️ `--copy_sample_conf_files` শুধু **প্রথমবার**। পরে দিলে নিজের `extensions.conf` মুছে যাবে।

### ৫. Asterisk-এর কথা

```
modules.conf   : noload=chan_sip.so        (PJSIP হলে)
pjsip.conf     : transport 0.0.0.0:5060
manager.conf   : bindaddr = 127.0.0.1      (AMI বাইরে নয়)
```

আর সব `*-vicidial.conf` **আগে থেকেই ফাঁকা থাকতে হবে**, না হলে প্রথমবার ConfBridge উঠবে না:

```bash
for f in pjsip pjsip_wizard confbridge musiconhold meetme extensions voicemail sip iax; do
  touch /etc/asterisk/$f-vicidial.conf
done
```

### ৬. Web

PHP: `short_open_tag = On`, `memory_limit = 128M`+, `max_execution_time = 360`, `upload_max_filesize = 40M`+ (lead file), `date.timezone` server-এর সাথে এক।

### ৭. Cron আর চালু

[Module 24](24-processes-cron-logs.md)-এর তালিকার cron, তারপর:

```bash
/usr/share/astguiclient/start_asterisk_boot.pl
```

এটা `screen`-এর ভেতরে Asterisk তোলে, আর keepalive এক মিনিটে বাকি কর্মীদের।

## 35.3 নতুন Linux-এর ফাঁদ

VICIdial-এর perl script `ps`-এর output পড়ে বোঝে কে বেঁচে আছে। Ubuntu 24.04-এর `ps -o "%p %a"` লম্বা লাইন কেটে দেয়, তাই script ভাবে listener মৃত, আর নিজে বন্ধ হয়। Lab-এর সমাধান:

```bash
grep -rl 'ps -o "%p %a"' bin | xargs sed -i 's/ps -o "%p %a"/ps -o pid=,args=/'
```

শিক্ষা: "process উঠে আর মরে" দেখলে log-এর শেষ লাইন পড়ুন, তারপর script-টা হাতে চালান। Google-এ এই রোগের উত্তর ছিল না, log-এ ছিল।

## 35.4 দ্বিতীয় server

একই ধাপ, শুধু: ৩ বাদ (database আগেরটাই), `--DB_server=DB_IP`, keepalive থেকে `5` আর `7` বাদ, cron থেকে hopper, optimize, GMTnow, cleanup, flush বাদ ([Module 30](30-cluster.md))। `install.pl --build_multiserver_conf` দুই server-এর মাঝের IAX2-র লেখা বানিয়ে দেয়।

## 35.5 বসানোর পর যাচাই

- [ ] `screen -ls`-এ আট `AST...`, দুই মিনিট পরও
- [ ] `asterisk -rx "manager show connected"`-এ `sendcron`, `updatecron`, `listencron` ধরনের নাম
- [ ] `ss -lntp | grep 4577`
- [ ] Agent login, manual call, auto call, inbound, recording
- [ ] Reboot করে আবার সব নিজে উঠেছে
- [ ] 3306, 5038 বাইরে থেকে বন্ধ

## ✅ Checkpoint

- [ ] সাত তলা ক্রমে বলতে পারি
- [ ] `install.pl` কী কোথায় বসায় জানি
- [ ] দ্বিতীয় server-এ কোন keepalive বাদ জানি

## 🧪 Practice

একটা খালি Ubuntu 24.04 VM-এ `Dockerfile` আর `start-vici.sh` দেখে **হাতে** এক লাইন এক লাইন করে VICIdial বসান। কোথায় আটকালেন লিখে রাখুন। যিনি এটা একবার পেরেছেন, তাঁর কাছে ViciBox-এর কোনো রোগই আর রহস্য নয়।

---

[⬅ পূর্ববর্তী: সমস্যা সারানো](34-troubleshooting.md) | [Course home](README.md) | [পরবর্তী: শেষ project ➡](36-capstone-and-roadmap.md)
