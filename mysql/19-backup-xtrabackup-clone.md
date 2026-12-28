# Module 19: Backup ২: XtraBackup ও CLONE (Physical Backup)

[⬅ পূর্ববর্তী: Backup ১](18-backup-mysqldump-shell.md) | [Course home](README.md) | [পরবর্তী: Binary Log ও Point-in-Time Recovery ➡](20-binlog-and-pitr.md)

**Level:** Advanced · **সময়:** ১ ঘণ্টা ১৫ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি বড় database-এর দ্রুত full ও incremental backup নিয়ে ফিরিয়ে আনতে পারবেন।

## 19.1 কেন শুধু folder copy নয়

চালু MySQL-এর `/var/lib/mysql` `cp` করলে copy **নষ্ট** হয়, কারণ copy চলার সময়ও লেখা চলছে। তিনটা ঠিক উপায়:

| উপায় | MySQL বন্ধ? | কখন |
|---|---|---|
| বন্ধ করে copy | হ্যাঁ | ছোট server, maintenance |
| **Percona XtraBackup** | না | বড় database, incremental |
| **CLONE plugin** | না | নতুন replica বানানো |

## 19.2 XtraBackup বসানো

```bash
sudo apt install percona-xtrabackup      # Ubuntu 26.04-এর নিজের repository-তে 8.4
```

⚠️ **Version মিলতে হবে:** MySQL 8.4-এর জন্য XtraBackup 8.4, 8.0-র জন্য 8.0, 9.7-এর জন্য 9.7। অন্য distro-তে [Percona-র নির্দেশনা](https://docs.percona.com/percona-xtrabackup/8.4/)। MariaDB-র জন্য আলাদা: `mariadb-backup`।

## 19.3 Full backup

![XtraBackup-এর তিন ধাপ](images/xtrabackup.svg)

```bash
sudo mkdir -p /backup
sudo xtrabackup --backup --user=root --socket=/var/run/mysqld/mysqld.sock --target-dir=/backup/full 2>&1 | tail -2
sudo cat /backup/full/xtrabackup_checkpoints
```

ফল:

```text
2026-12-28T18:39:23.317396-00:00 0 [Note] [MY-011825] [Xtrabackup] Transaction log of lsn (19292174) to (19455885) was copied.
2026-12-28T18:39:23.523772-00:00 0 [Note] [MY-011825] [Xtrabackup] completed OK!
backup_type = full-backuped
from_lsn = 0
to_lsn = 19292174
last_lsn = 19455885
flushed_lsn = 19455885
redo_memory = 0
redo_frames = 0
```

শেষ লাইনে **`completed OK!`** না থাকলে backup হয়নি। Script-এ এটাই পরীক্ষা করুন।

## 19.4 Incremental: শুধু যা বদলেছে

```bash
sudo mysql shop -e "INSERT INTO customers (name, phone) VALUES ('Incremental Test', '01999999999')"
sudo xtrabackup --backup --user=root --socket=/var/run/mysqld/mysqld.sock \
  --target-dir=/backup/inc1 --incremental-basedir=/backup/full 2>&1 | tail -1
sudo du -sh /backup/full /backup/inc1
```

ফল:

```text
2026-12-28T18:39:26.323040-00:00 0 [Note] [MY-011825] [Xtrabackup] completed OK!
75M	/backup/full
4.2M	/backup/inc1
```

সাধারণ নিয়ম: রবিবার full, বাকি ছয় দিন incremental।

## 19.5 Prepare: ফেরানোর জন্য তৈরি করা

Backup-এ আধা লেখা থাকে। **Prepare** সেগুলো গুছায়। এটা ছাড়া restore করা যায় না।

```bash
sudo xtrabackup --prepare --apply-log-only --target-dir=/backup/full 2>&1 | tail -1
sudo xtrabackup --prepare --target-dir=/backup/full --incremental-dir=/backup/inc1 2>&1 | tail -1
```

ফল:

```text
2026-12-28T18:39:29.307153-00:00 0 [Note] [MY-011825] [Xtrabackup] completed OK!
2026-12-28T18:39:32.831740-00:00 0 [Note] [MY-011825] [Xtrabackup] completed OK!
```

⚠️ `--apply-log-only` **শেষেরটা বাদে সবগুলোতে**। ভুললে পরের incremental আর লাগে না। শুধু full হলে একবার `--prepare`-ই যথেষ্ট।

💡 আসল জীবনে prepare করার আগে backup-এর একটা copy রাখুন, prepare ফিরিয়ে নেওয়া যায় না।

## 19.6 Restore

```bash
sudo systemctl stop mysql
sudo mv /var/lib/mysql /var/lib/mysql.old          # মুছবেন না, সরিয়ে রাখুন
sudo mkdir -m 700 /var/lib/mysql
sudo xtrabackup --copy-back --target-dir=/backup/full --datadir=/var/lib/mysql 2>&1 | tail -1
sudo chown -R mysql:mysql /var/lib/mysql
sudo systemctl start mysql
sudo mysql -e "SELECT name FROM shop.customers WHERE phone = '01999999999'"
```

ফল:

```text
2026-12-28T18:39:34.423996-00:00 0 [Note] [MY-011825] [Xtrabackup] completed OK!
name
Incremental Test
```

- `--copy-back` শুধু **খালি** folder-এ কাজ করে।
- `--datadir` না দিলে Ubuntu-তে `datadir must be specified` আসে, কারণ config file-এ লাইনটা comment করা।
- `chown` ভুললে server চালু হয় না: `Permission denied`।
- 🔴 RHEL-এ আরও লাগে `sudo restorecon -Rv /var/lib/mysql` (SELinux)।
- সব ঠিক দেখলে তবেই `mysql.old` মুছুন।

## 19.7 ছোট করা ও দূরে পাঠানো

```bash
sudo xtrabackup --backup --user=root --socket=/var/run/mysqld/mysqld.sock --stream=xbstream 2>/dev/null | zstd -q > full.xbstream.zst
ls -lh full.xbstream.zst
mkdir -p unpack && zstd -dcq full.xbstream.zst | xbstream -x -C unpack && ls unpack | head -3
```

সরাসরি অন্য server-এ, নিজের disk না ভরে:

```bash
sudo xtrabackup --backup --stream=xbstream | zstd | ssh backup@192.168.56.20 'cat > /backup/db1-full.xbstream.zst'
```

## 19.8 CLONE plugin: এক command-এ copy

```sql
INSTALL PLUGIN clone SONAME 'mysql_clone.so';
```

```bash
sudo install -d -o mysql -g mysql /var/lib/mysql-files/clones
sudo mysql -e "CLONE LOCAL DATA DIRECTORY = '/var/lib/mysql-files/clones/c1'"
sudo ls /var/lib/mysql-files/clones/c1 | head -8
```

ফল:

```text
#clone
#innodb_redo
ib_buffer_pool
ibdata1
mysql
mysql.ibd
shop
sys
```

Ubuntu-র AppArmor MySQL-কে শুধু নিজের কিছু folder-এ লিখতে দেয়, তাই `/var/lib/mysql-files`-এর ভেতরে।

দূরের server থেকে নিজের ওপর copy (`CLONE INSTANCE FROM`) নতুন replica বানাতে সবচেয়ে সহজ: Module 25। ⚠️ সেটা নিজের পুরনো **সব data মুছে** দেয়।

## 19.9 কোনটা নেবেন

| Database | পরামর্শ |
|---|---|
| ১০ GB-র নিচে | `mysqldump` প্রতি রাতে + binlog |
| ১০ থেকে ১০০ GB | `mysqlsh` dump বা XtraBackup |
| ১০০ GB-র বেশি | XtraBackup full + incremental + binlog |
| VM snapshot | বাড়তি নিরাপত্তা, একমাত্র ভরসা নয় |

## ✅ Checkpoint

1. চালু server-এর folder `cp` করা যায়?
2. Prepare কেন?
3. Copy-back-এর পর server চালু হচ্ছে না, প্রথম সন্দেহ?

**উত্তর:** ১) না, নষ্ট হয়। ২) আধা লেখা গুছাতে। ৩) `chown mysql:mysql`।

## 🧪 Practice

Full, তারপর দুটো incremental নিন, মাঝে মাঝে row ঢোকান। তিনটাই prepare করে ফিরিয়ে আনুন, শেষ row আছে কিনা দেখুন।

---

[⬅ পূর্ববর্তী: Backup ১](18-backup-mysqldump-shell.md) | [Course home](README.md) | [পরবর্তী: Binary Log ও Point-in-Time Recovery ➡](20-binlog-and-pitr.md)
