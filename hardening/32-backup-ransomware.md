# Module 32: Backup ও Ransomware: শেষ ভরসা

[⬅ পূর্ববর্তী: DDoS ও IDS](31-ddos-and-ids.md) | [Course home](README.md) | [পরবর্তী: CIS Benchmark, OpenSCAP ও Ansible ➡](33-compliance-ansible.md)

**Level:** Intermediate → Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 32.1 সব তালা ভাঙলেও

**Ransomware** আপনার সব file তালাবদ্ধ করে টাকা চায়। টাকা দিলেও ফেরত নিশ্চিত নয়। একমাত্র নিশ্চিত উত্তর: "আমার কাছে আরেক কপি আছে।"

কিন্তু আজকের hacker আগে **backup** খোঁজে ও মোছে, তারপর তালা দেয়। তাই backup-কেও রক্ষা করতে হয়।

---

## 32.2 3-2-1-1-0 নিয়ম ⭐

| সংখ্যা | মানে |
|---|---|
| **3** | ৩টা কপি (আসলটা সহ) |
| **2** | ২ ধরনের জায়গায় |
| **1** | ১টা অন্য শহরে/cloud-এ |
| **1** | ১টা **মোছা যায় না** (immutable/offline) |
| **0** | restore পরীক্ষায় ০ ভুল |

দুই প্রশ্ন আগে ঠিক করুন:
- **RPO:** কত ঘণ্টার কাজ হারালে সহ্য হবে? (২৪ ঘণ্টা → দিনে এক backup)
- **RTO:** কত ঘণ্টায় ফিরতে হবে?

---

## 32.3 restic: encrypted, ছোট, দ্রুত

```bash
sudo apt install restic
sudo sh -c 'umask 077; openssl rand -base64 32 > /root/.restic-pass'
export RESTIC_REPOSITORY=sftp:backup@10.0.0.5:/srv/restic/web1
export RESTIC_PASSWORD_FILE=/root/.restic-pass

restic init
restic backup /etc /home /var/www --exclude-caches
restic snapshots
restic check --read-data-subset=5%
```

| অংশ | মানে |
|---|---|
| `RESTIC_REPOSITORY` | কোথায় রাখব (sftp, S3, B2, local...) |
| `init` | খাতা খোলা, একবারই |
| `backup` | শুধু বদলে যাওয়া অংশ পাঠায় |
| `check --read-data-subset=5%` | কপি পচে যায়নি তো? ৫% পড়ে দেখো |

⚠️ `.restic-pass` হারালে backup চিরতরে অকেজো। Password manager-এ **ও** কাগজে রাখুন, server-এর বাইরে।

Database আগে dump করুন; চলন্ত database-এর file কপি ভাঙা হতে পারে:

```bash
mariadb-dump --single-transaction --all-databases | gzip > /var/backups/db.sql.gz
sudo -u postgres pg_dumpall | gzip > /var/backups/pg.sql.gz
```

পুরনো মোছা:

```bash
restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --prune
```

---

## 32.4 এমন backup যা hacker মুছতে পারে না ⭐⭐

Server-এর কাছে যদি backup মোছার চাবি থাকে, hacker-এর কাছেও আছে।

| উপায় | কীভাবে |
|---|---|
| **Append-only** | Backup machine-এ `rest-server --append-only`: যোগ করা যায়, মোছা যায় না |
| **Object Lock** | S3/B2 bucket-এ Object Lock (compliance mode), ৩০ দিন: মালিকও মুছতে পারে না |
| **Pull** | Backup machine এসে নিয়ে যায়; web server-এর কাছে কোনো চাবিই নেই |
| **Offline** | Disk খুলে আলমারিতে |

`forget --prune` চালাবেন backup machine থেকে, web server থেকে নয়।

---

## 32.5 স্বয়ংক্রিয়: systemd timer

```ini
# /etc/systemd/system/backup.service
[Unit]
Description=Nightly restic backup
OnFailure=backup-alert.service

[Service]
Type=oneshot
Environment=RESTIC_REPOSITORY=sftp:backup@10.0.0.5:/srv/restic/web1
Environment=RESTIC_PASSWORD_FILE=/root/.restic-pass
Environment=RESTIC_CACHE_DIR=/var/cache/restic
ExecStart=/usr/bin/restic backup /etc /home /var/www /var/backups --exclude-caches
```

```ini
# /etc/systemd/system/backup.timer
[Timer]
OnCalendar=*-*-* 02:30:00
RandomizedDelaySec=20m
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl enable --now backup.timer
sudo systemctl start backup.service && journalctl -u backup -n 20
```

`Persistent=true`: রাতে server বন্ধ থাকলে চালু হয়েই backup নেবে। `OnFailure`: ব্যর্থ হলে alert (Module 29-এর webhook দিয়ে নিজের `backup-alert.service` বানান)।

---

## 32.6 Restore: আসল পরীক্ষা ⭐

> পরীক্ষা না করা backup মানে backup **নেই**, শুধু আশা আছে।

```bash
restic restore latest --target /tmp/restore-test --include /etc
diff -r /etc /tmp/restore-test/etc | head
```

প্রতি তিন মাসে পূর্ণ মহড়া: **নতুন** VM-এ শুধু backup আর নিজের নোট দিয়ে পুরো service দাঁড় করান, ঘড়ি ধরে। যত ঘণ্টা লাগল সেটাই আপনার আসল RTO।

---

## 32.7 Ransomware ধরলে

1. **Network বিচ্ছিন্ন করুন**, power বন্ধ নয় (memory-র প্রমাণ থাকে)
2. Backup machine-এর সাথে সংযোগ কাটুন
3. কোন কোন machine আক্রান্ত, তালিকা
4. Module 34-এর ধাপ
5. পরিষ্কার **নতুন** OS, তারপর data restore (config চোখে দেখে; পুরনো cron/service চোখ বুজে ফেরাবেন না)
6. ঢোকার পথটা বন্ধ না করে restore করলে কালই আবার হবে

---

## ✅ Checkpoint

- [ ] 3-2-1-1-0
- [ ] RPO, RTO লিখিত
- [ ] Backup-এর একটা কপি যা server থেকে মোছা যায় না
- [ ] গত ৩ মাসে restore পরীক্ষা হয়েছে
- [ ] Restic password server-এর বাইরেও আছে

## 🧪 Practice

1. restic দিয়ে `/etc` backup, একটা file মুছে restore।
2. নতুন VM-এ পূর্ণ মহড়া, সময় লিখুন।
3. Backup server-এ append-only চালু করে web server থেকে `restic forget` চেষ্টা করুন। ব্যর্থ হওয়াটাই সাফল্য।

---

[⬅ পূর্ববর্তী: DDoS ও IDS](31-ddos-and-ids.md) | [Course home](README.md) | [পরবর্তী: CIS Benchmark, OpenSCAP ও Ansible ➡](33-compliance-ansible.md)
