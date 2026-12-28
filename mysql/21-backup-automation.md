# Module 21: Backup ৩: Automation, দূরে রাখা ও Restore Test

[⬅ পূর্ববর্তী: Binary Log ও Point-in-Time Recovery](20-binlog-and-pitr.md) | [Course home](README.md) | [পরবর্তী: Migration ১ ➡](22-migration-between-servers.md)

**Level:** Advanced · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে প্রতি রাতে নিজে নিজে backup হবে, দূরে যাবে, আর ব্যর্থ হলে আপনি জানবেন।

## 21.1 ৩-২-১ নিয়ম

![3-2-1](images/backup-321.svg)

**৩**টা copy, **২** ধরনের জায়গায়, **১**টা অন্য শহরে বা cloud-এ। আজকাল আরও একটা: একটা copy এমন, যা server hack হলেও **মোছা যায় না**।

দুটো প্রশ্ন মালিককে আগে করুন:

| প্রশ্ন | নাম | উদাহরণ |
|---|---|---|
| কতটা data হারানো সহ্য হবে? | RPO | ১ ঘণ্টা → binlog লাগবে |
| কতক্ষণ বন্ধ সহ্য হবে? | RTO | ৩০ মিনিট → physical backup বা replica |

## 21.2 তৈরি script

`labs/mysql-backup.sh` যা করে: প্রতি database আলাদা file, user আলাদা, শেষ লাইন পরীক্ষা, checksum, পুরনো মোছা। আধা backup কখনো ভালো backup-এর জায়গায় বসে না।

```bash
sudo install -m 750 ~/labs/mysql-backup.sh ~/labs/restore-test.sh /usr/local/sbin/
sudo mysql-backup.sh
sudo find /var/backups/mysql -type f
```

ফল:

```text
✓ shop 4.0K
✓ শেষ: /var/backups/mysql/2026-12-28_221155 (12K)
/var/backups/mysql/.lock
/var/backups/mysql/2026-12-28_221155/shop.sql.gz
/var/backups/mysql/2026-12-28_221155/users.sql
/var/backups/mysql/2026-12-28_221155/SHA256SUMS
```

## 21.3 প্রতি রাতে নিজে নিজে

systemd timer (cron-এর চেয়ে ভালো: log থাকে, PC বন্ধ থাকলে পরে চালায়):

```bash
sudo cp ~/labs/conf/mysql-backup.service ~/labs/conf/mysql-backup.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now mysql-backup.timer
sudo systemctl start mysql-backup.service       # এখনই একবার
systemctl show mysql-backup.service -p Result
systemctl list-timers mysql-backup.timer --no-pager
```

ফল:

```text
Result=success
NEXT                            LEFT LAST PASSED UNIT               ACTIVATES
Tue 2026-12-29 02:33:01 UTC 4h 21min -         - mysql-backup.timer mysql-backup.service
1 timers listed.
Pass --all to see loaded but inactive timers, too.
Created symlink '/etc/systemd/system/timers.target.wants/mysql-backup.timer' → '/etc/systemd/system/mysql-backup.timer'.
```

Cron চাইলে, `sudo crontab -e`:

```text
30 2 * * * /usr/local/sbin/mysql-backup.sh >> /var/log/mysql-backup.log 2>&1
```

## 21.4 Restore test: আসল পরীক্ষা

> যে backup কখনো ফেরাননি, সেটা backup নয়, আশা।

```bash
LAST=$(sudo sh -c 'ls -1d /var/backups/mysql/20*' | tail -1)
sudo restore-test.sh $LAST/shop.sql.gz
```

ফল:

```text
✓ checksum
customers                 এখন: 5        backup: 5
order_items               এখন: 8        backup: 8
orders                    এখন: 6        backup: 6
products                  এখন: 5        backup: 5
✓ restore test পাস
```

আলাদা নামে (`restoretest_shop`) ফিরিয়ে table গোনে, তারপর মুছে দেয়। মাসে একবার চালান, আর বছরে দুবার **একদম নতুন VM-এ** পুরোটা ফেরান।

## 21.5 Encrypt করে দূরে পাঠানো

```bash
LAST=$(sudo sh -c 'ls -1d /var/backups/mysql/20*' | tail -1)
openssl rand -base64 32 | sudo tee /root/backup.key >/dev/null && sudo chmod 600 /root/backup.key
sudo tar -C "$LAST" -c . | sudo openssl enc -aes-256-cbc -pbkdf2 -salt -pass file:/root/backup.key -out /var/backups/shop.tar.enc
# খুলে দেখা:
sudo openssl enc -d -aes-256-cbc -pbkdf2 -pass file:/root/backup.key -in /var/backups/shop.tar.enc | tar -t
```

⚠️ Key-র copy **server-এর বাইরে** রাখুন (password manager)। Key হারালে backup-ও শেষ।

পাঠানো:

```bash
rsync -a /var/backups/mysql/ backup@192.168.56.20:/backup/db1/      # আরেক server
rclone copy /var/backups/shop.tar.enc mydrive:mysql-backup/         # Google Drive, S3 ইত্যাদি
```

💡 আরও ভালো: backup server নিজে এসে **টেনে নিক** (pull)। তাহলে db server hack হলেও সে পুরনো backup মুছতে পারে না।

## 21.6 ব্যর্থ হলে জানা

```bash
sudo tee /etc/systemd/system/mysql-backup-alert.service >/dev/null <<'EOF'
[Unit]
Description=Tell someone the MySQL backup failed
[Service]
Type=oneshot
ExecStart=/usr/bin/logger -p user.err "MySQL BACKUP FAILED"
EOF
sudo mkdir -p /etc/systemd/system/mysql-backup.service.d
printf '[Unit]\nOnFailure=mysql-backup-alert.service\n' | sudo tee /etc/systemd/system/mysql-backup.service.d/alert.conf >/dev/null
sudo systemctl daemon-reload
systemctl show mysql-backup.service -p OnFailure
```

`logger`-এর জায়গায় email বা Telegram-এর script দিন। আর [healthchecks.io](https://healthchecks.io)-এর মতো "না এলে জানাও" সেবা আরও ভালো: server পুরো মরে গেলেও খবর আসে।

## 21.7 কতদিন রাখবেন

| ধরন | কতদিন |
|---|---|
| প্রতিদিন | ১৪ দিন (`KEEP_DAYS=14`) |
| প্রতি সপ্তাহ | ৮ সপ্তাহ |
| প্রতি মাস | ১২ মাস |
| Binlog | কমপক্ষে দুটো full backup-এর মাঝের সময়, সাধারণত ৭ দিন |

## ✅ Checkpoint

1. ৩-২-১ মানে?
2. RPO আর RTO?
3. Encryption key কোথায় রাখবেন?

**উত্তর:** ১) ৩ copy, ২ জায়গা, ১টা দূরে। ২) কতটা data হারানো যাবে, কতক্ষণ বন্ধ থাকা যাবে। ৩) server-এর বাইরে।

## 🧪 Practice

ইচ্ছে করে backup ব্যর্থ করান (`sudo systemctl stop mysql`, তারপর backup service চালান)। `journalctl -u mysql-backup` ও `journalctl -p err -n 5`-এ খবর এলো কিনা দেখুন। MySQL আবার চালু করতে ভুলবেন না।

---

[⬅ পূর্ববর্তী: Binary Log ও Point-in-Time Recovery](20-binlog-and-pitr.md) | [Course home](README.md) | [পরবর্তী: Migration ১ ➡](22-migration-between-servers.md)
