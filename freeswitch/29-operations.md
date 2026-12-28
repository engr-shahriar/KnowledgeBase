# Module 29: Monitoring, backup, upgrade, Docker

[⬅ পূর্ববর্তী: High Availability](28-high-availability.md) | [Course home](README.md) | [পরবর্তী: FusionPBX ➡](30-fusionpbx-multitenant-modules.md)

**Level:** Expert · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Server-এর দেখভাল](images/ops.svg)

## 29.1 কী কী দেখবেন

| মাপ | সীমা ছাড়ালে |
|---|---|
| ⭐ Gateway `REGED`? | বাইরের call সব বন্ধ |
| একসাথে call | হঠাৎ অনেক = fraud |
| ঘণ্টায় বিদেশি call | ০-র বেশি হলে message |
| Registration সংখ্যা | হঠাৎ অর্ধেক = network |
| ASR | অর্ধেক হলে provider |
| Idle CPU | ৪০%-এর নিচে |
| Disk | ৮০% |
| Certificate-এর মেয়াদ | ১৪ দিন বাকি |

## 29.2 Prometheus

`labs/ops/metrics.py`:

```bash
. <(cat /root/freeswitch-lab.txt); export ESL_PASS
python3 labs/ops/metrics.py &
curl -s http://127.0.0.1:9282/metrics
```

```
freeswitch_up 1
freeswitch_sessions 2
freeswitch_sessions_total 341
freeswitch_sessions_per_second 0
freeswitch_cpu_idle_percent 98.6
freeswitch_registrations 5
freeswitch_gateway_ok{gateway="provider1"} 1
```

Prometheus rule:

```yaml
groups:
- name: freeswitch
  rules:
  - alert: GatewayDown
    expr: freeswitch_gateway_ok == 0
    for: 2m
  - alert: TooManyCallsAtNight
    expr: freeswitch_sessions > 10 and on() (hour() >= 16 or hour() < 2)
    for: 5m
  - alert: FreeSwitchDown
    expr: freeswitch_up == 0 or absent(freeswitch_up)
    for: 1m
```

⚠️ Prometheus-এর `hour()` **UTC**: ১৬ থেকে ২ মানে বাংলাদেশের রাত ১০টা থেকে সকাল ৮টা।

Prometheus না থাকলে cron-এর এক script-ই যথেষ্ট: `fs_cli -x 'sofia status gateway provider1' | grep -q REGED || curl ...` (Telegram বা Google Chat webhook)।

## 29.3 Backup

`labs/ops/backup.sh` রাতে নেয়: `/etc/freeswitch`, script, voicemail, আর **চলমান** SQLite-এর নিরাপদ copy (`sqlite3 .backup`; সরাসরি `cp` করলে আধা লেখা file আসতে পারে)।

```bash
cp labs/ops/backup.sh /usr/local/sbin/fs-backup.sh
chmod 750 /usr/local/sbin/fs-backup.sh
/usr/local/sbin/fs-backup.sh
echo '30 2 * * * root /usr/local/sbin/fs-backup.sh' > /etc/cron.d/fs-backup
```

🔴 File-এর ভেতরে password আছে: অনুমতি `600`, অন্য জায়গায় পাঠালে encrypt (`restic`, `gpg`)। একই server-এ থাকা backup আসল backup নয়।

⭐ **Config git-এ:** private repo-তে `/etc/freeswitch`, password আলাদা file-এ (`vars_secret.xml`, `.gitignore`-এ)। "কাল কে কী বদলেছে"-র উত্তর এক command-এ।

**Restore পরীক্ষা** তিন মাসে একবার: নতুন VM, install, `tar -xzf`, `systemctl start`, একটা call।

## 29.4 Upgrade

```bash
fs_cli -x version
/usr/local/sbin/fs-backup.sh
fs_cli -x 'fsctl pause'
fs_cli -x 'show calls count'
apt update && apt install --only-upgrade 'freeswitch*'
systemctl restart freeswitch
fs_cli -x version
```

| ধাপ | কেন |
|---|---|
| Release note পড়ুন | 1.11.0-তে ৩০টা module বাদ আর regex engine বদল: না পড়লে রাত নষ্ট |
| আগে lab-এ | নিজের config দিয়ে |
| `fsctl pause` | নতুন call নেওয়া বন্ধ, পুরনোরা শেষ করুক। ফেরাতে `fsctl resume` |
| Upgrade-এর পর | `sofia status`, একটা ভেতরের, একটা বাইরের, একটা আসা call |
| ⭐ `apt install` config-এর প্রশ্ন করলে | নিজেরটা রাখুন (`N`), পরে `.dpkg-dist` মিলিয়ে দেখুন |

ফেরার পথ: পুরনো version-এর package (`apt install freeswitch=1.11.4~...`) আর backup। VM হলে আগে snapshot।

Source থেকে হলে: `git fetch --tags`, নতুন tag, আবার `configure`, `make`, `make install`। Config মোছে না।

## 29.5 Docker-এ FreeSWITCH

`labs/ops/Dockerfile` (build করে চালিয়ে দেখা: ৬ মিনিটের মতো, `healthy`):

```bash
cd labs/ops
docker build -t freeswitch-lab .
docker run -d --name fs --network host freeswitch-lab
docker exec fs fs_cli -x status
```

⭐ `--network host` কেন? RTP-র ১৬,০০০ port। `-p 16384-32768:...` দিলে Docker হাজার হাজার নিয়ম বানিয়ে মিনিটের পর মিনিট আটকে থাকে, আর NAT-এর ঝামেলা যোগ হয়। Host network Linux-এ, Docker Desktop-এ নয়।

⚠️ FreeSWITCH যে server-এ, সেখানে শুধু আরেকটা কাজে Docker বসালেও সাবধান: Docker iptables-এর `FORWARD` default **DROP** করে দেয়। আমাদের lab-এর bridge-এর সব gateway এভাবে `FAIL_WAIT`-এ গিয়েছিল। নিজের bridge-এর জন্য ACCEPT নিয়ম দিন।

| Container ভালো | Container-এ সাবধান |
|---|---|
| Test, CI, lab | Real-time priority আলাদা দিতে হয় (`--cap-add SYS_NICE`) |
| একই জিনিস সব জায়গায় | Voicemail, recording, db volume-এ রাখুন |
| দ্রুত rollback | Restart মানে call কাটা, orchestrator নিজে নিজে সরালে বিপদ |

## 29.6 দৈনিক, সাপ্তাহিক, মাসিক

| কখন | কী |
|---|---|
| রোজ, ২ মিনিট | Gateway, গত রাতের বিদেশি call, disk |
| সপ্তাহে | `sipvicious` চেষ্টার সংখ্যা, fail2ban, ASR |
| মাসে | Update, failover, অব্যবহৃত user সরানো |
| ৩ মাসে | Restore পরীক্ষা, password যাচাই |

## Practice

1. Gateway বন্ধ করে alert আসা পর্যন্ত কত সময় লাগে মাপুন।
2. Backup থেকে সম্পূর্ণ নতুন VM-এ restore করে একটা call করুন।

**Checkpoint:** চলমান SQLite file সরাসরি `cp` করলে সমস্যা কী?

---

[⬅ পূর্ববর্তী: High Availability](28-high-availability.md) | [Course home](README.md) | [পরবর্তী: FusionPBX ➡](30-fusionpbx-multitenant-modules.md)
