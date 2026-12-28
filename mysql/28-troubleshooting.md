# Module 28: Troubleshooting: সমস্যা ধরে সমাধান

[⬅ পূর্ববর্তী: রোজকার পরিচর্যা](27-monitoring-and-maintenance.md) | [Course home](README.md) | [পরবর্তী: Cheat Sheet ➡](29-cheat-sheet.md)

**Level:** Advanced · **সময়:** ১ ঘণ্টা ১৫ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে রাত তিনটার phone-এও আপনি শান্ত থেকে ধাপে ধাপে কারণ বের করবেন।

## 28.1 আগে গাছটা

![সমস্যা খোঁজার গাছ](images/trouble-tree.svg)

**তিনটা নিয়ম:** ১) আগে log পড়ুন। ২) একবারে একটা জিনিস বদলান। ৩) কিছু মোছার আগে copy রাখুন।

## 28.2 Server চালু হচ্ছে না

```bash
sudo systemctl status mysql --no-pager
sudo tail -40 /var/log/mysql/error.log
sudo journalctl -u mysql -n 40 --no-pager
df -h /var/lib/mysql && free -h
```

| Log-এ | কারণ | সমাধান |
|---|---|---|
| `unknown variable 'xyz=...'` | config-এ ভুল বা উঠে যাওয়া নাম | ওই লাইন comment, `--validate-config` |
| `No space left on device` | disk ভরা | 28.4 |
| `Permission denied`, `errno: 13` | মালিক ভুল, বা AppArmor/SELinux | `chown -R mysql:mysql`, 28.3 |
| `Address already in use` | আরেকটা mysqld চলছে | `sudo ss -tlnp \| grep 3306` |
| `Cannot allocate memory` | buffer pool RAM-এর চেয়ে বড় | কমান |
| `Unable to lock ./ibdata1` | আগের mysqld এখনো বেঁচে | `pgrep -a mysqld`, অপেক্ষা |
| কিছুই নেই, শুধু `killed` | OOM killer | `journalctl -k \| grep -i oom` |

ইচ্ছে করে ভেঙে দেখি:

```bash
printf '[mysqld]\nquery_cache_size = 64M\n' | sudo tee /etc/mysql/mysql.conf.d/zz-bad.cnf >/dev/null
sudo mysqld --validate-config 2>&1 | grep ERROR || true
sudo rm /etc/mysql/mysql.conf.d/zz-bad.cnf
sudo mysqld --validate-config && echo "এবার ঠিক"
```

ফল:

```text
2026-12-28T22:18:41.128793Z 0 [ERROR] [MY-000067] [Server] unknown variable 'query_cache_size=64M'.
2026-12-28T22:18:41.128830Z 0 [ERROR] [MY-010119] [Server] Aborting
এবার ঠিক
```

## 28.3 Data folder সরানোর পর চালু হয় না

Ubuntu-তে **AppArmor** নতুন জায়গায় যেতে দেয় না। `/data/mysql`-এ নিতে:

```bash
sudo systemctl stop mysql
sudo rsync -a /var/lib/mysql/ /data/mysql/
echo 'alias /var/lib/mysql/ -> /data/mysql/,' | sudo tee -a /etc/apparmor.d/tunables/alias
sudo systemctl reload apparmor
printf '[mysqld]\ndatadir = /data/mysql\n' | sudo tee /etc/mysql/mysql.conf.d/z-datadir.cnf
sudo systemctl start mysql
```

🔴 RHEL-এ SELinux:

```bash
sudo semanage fcontext -a -t mysqld_db_t "/data/mysql(/.*)?"
sudo restorecon -Rv /data/mysql
```

আটকাচ্ছে কিনা বুঝতে: `sudo journalctl -k | grep -i denied`

## 28.4 Disk ১০০% ভরা

MySQL মরে না, লেখা থামিয়ে জায়গার **অপেক্ষা** করে। তাই জায়গা দিলেই চলতে থাকে।

1. `df -h`, আর inode: `df -i`
2. তাড়াতাড়ি জায়গা: পুরনো log, `/tmp`, `sudo apt clean`, `sudo journalctl --vacuum-size=200M`
3. MySQL-এ ঢোকা গেলে: `PURGE BINARY LOGS BEFORE NOW() - INTERVAL 1 DAY;` (replica দেখে)
4. Disk বড় করুন: [Linux course-এর LVM](../linux/README.md)

⚠️ `/var/lib/mysql`-এর কিছু `rm` করবেন না। বিশেষ করে `ibdata1`, `#innodb_redo`, `undo_*`।

## 28.5 Too many connections (1040)

```bash
sudo mysql -e "SET GLOBAL max_connections = 10"
for i in $(seq 9); do sudo mysql -e "SELECT SLEEP(5)" >/dev/null 2>&1 & done; sleep 1
sudo mysql --table -e "SELECT user, command, COUNT(*) AS total FROM performance_schema.processlist GROUP BY user, command"
wait; sudo mysql -e "SET GLOBAL max_connections = 200"
```

ফল:

```text
+-----------------+---------+-------+
| user            | command | total |
+-----------------+---------+-------+
| event_scheduler | Daemon  |     1 |
| system user     | Daemon  |     1 |
| root            | Query   |    10 |
+-----------------+---------+-------+
```

MySQL admin-এর জন্য **একটা বাড়তি জায়গা** রাখে, তাই `sudo mysql` সাধারণত তখনও ঢোকে।

| আসল কারণ | সমাধান |
|---|---|
| ধীর query, সবাই লাইনে | ওই query (Module 17) |
| App connection ছাড়ছে না | pool-এর সীমা, `wait_timeout = 600` |
| PHP-FPM-এর worker বেশি | worker × server ≤ `max_connections` |

শুধু `max_connections = 5000` দেওয়া সমাধান নয়, তখন RAM শেষ হবে।

## 28.6 Error-এর অভিধান

| নম্বর | Message | কোথায় যাবেন |
|---|---|---|
| 1040 | Too many connections | 28.5 |
| 1044, 1142 | denied to database / command denied | GRANT নেই, Module 13 |
| 1045 | Access denied (password) | Module 12 |
| 1049 | Unknown database | নামের বানান, বড়-ছোট হাতের অক্ষর |
| 1062 | Duplicate entry | unique key, Module 07 |
| 1071 | Specified key was too long | লম্বা VARCHAR-এ index, prefix দিন |
| 1114 | The table is full | disk ভরা |
| 1130 | Host not allowed | `'user'@'host'`, Module 14 |
| 1153 | Packet too large | `max_allowed_packet = 256M`, server ও client দুই দিকে |
| 1205 | Lock wait timeout | Module 15 |
| 1213 | Deadlock | Module 15 |
| 1292 | Incorrect datetime value | `'0000-00-00'` বা ভুল format |
| 1366 | Incorrect string value | `utf8mb4` নয়, Module 05 |
| 1418 | no DETERMINISTIC | Module 11 |
| 1449 | definer does not exist | Module 11 |
| 1451, 1452 | Foreign key fails | Module 06 |
| 1524, 2059 | native_password / plugin not loaded | Module 12 |
| 2002 | Can't connect through socket | server বন্ধ |
| 2003 (111) | Connection refused | bind-address, Module 14 |
| 2006, 2013 | Server has gone away | `wait_timeout`, packet, বা server crash: log দেখুন |
| 3024 | max execution time exceeded | ধীর query |

নম্বর থেকে মানে: `perror 1205`

## 28.7 Table বা server নষ্ট (corruption)

লক্ষণ: log-এ `Database page corruption`, `Assertion failure`, বারবার restart।

1. **থামুন।** `sudo systemctl stop mysql`, তারপর পুরো folder copy: `sudo cp -a /var/lib/mysql /backup/mysql.broken`
2. Disk ও RAM পরীক্ষা: `sudo smartctl -a /dev/sda`, `journalctl -k | grep -iE "i/o error|ata|nvme"`
3. **ভালো backup আছে?** সেটাই ফেরান + binlog (Module 20)। শেষ।
4. Backup নেই? শেষ চেষ্টা, `innodb_force_recovery` দিয়ে শুধু পড়ার জন্য তোলা:

```bash
printf '[mysqld]\ninnodb_force_recovery = 1\n' | sudo tee /etc/mysql/mysql.conf.d/zz-recovery.cnf
sudo systemctl start mysql          # না হলে 2, 3 ... একে একে
sudo mysqldump --all-databases --routines --events > rescue.sql
# তারপর এই file সরিয়ে, নতুন খালি datadir-এ rescue.sql ফেরান
```

⚠️ ১ থেকে ৩ মোটামুটি নিরাপদ। **৪ বা বেশি data স্থায়ীভাবে নষ্ট করতে পারে**, শুধু copy-র ওপর করুন।

## 28.8 হঠাৎ সব ধীর: ৫ মিনিটের পথ

```sql
SHOW FULL PROCESSLIST;
SELECT * FROM sys.innodb_lock_waits\G
SELECT trx_mysql_thread_id, trx_started, trx_query FROM information_schema.innodb_trx ORDER BY trx_started LIMIT 5;
SELECT * FROM sys.schema_table_lock_waits\G
```

ফল:

```text
+----+-----------------+-----------+------+---------+------+------------------------+-----------------------+
| Id | User            | Host      | db   | Command | Time | State                  | Info                  |
+----+-----------------+-----------+------+---------+------+------------------------+-----------------------+
|  5 | event_scheduler | localhost | NULL | Daemon  |    6 | Waiting on empty queue | NULL                  |
| 21 | root            | localhost | shop | Query   |    0 | init                   | SHOW FULL PROCESSLIST |
+----+-----------------+-----------+------+---------+------+------------------------+-----------------------+
```

1. একই query অনেকগুলো? → index বা plan (Module 16)।
2. সবাই একজনের পেছনে? → blocker `KILL`।
3. MySQL ফাঁকা, তবু ধীর? → `top`, `iostat -x 1`, `free -h`। অন্য কেউ server খাচ্ছে।
4. কাল পর্যন্ত ঠিক ছিল? → কাল কী বদলেছে: deploy, migration, data-র পরিমাণ।

## 28.9 ঘটনার পরে লিখে রাখা

```text
কখন শুরু, কখন ধরা পড়ল, কখন ঠিক হলো:
কী দেখা গেছে (error, graph):
আসল কারণ:
কী করে ঠিক হলো:
আবার যেন না হয়, তার জন্য কী (কে, কবে):
```

## ✅ Checkpoint

1. Server চালু হচ্ছে না, প্রথম কাজ?
2. Error 2002 মানে?
3. `innodb_force_recovery = 5` কখন?

**উত্তর:** ১) error log-এর শেষ ৪০ লাইন। ২) server চলছে না। ৩) backup নেই, আর শুধু copy-র ওপর, একদম শেষ উপায়।

## 🧪 Practice

বন্ধুকে বলুন আপনার lab VM-এ একটা জিনিস ভাঙতে (config, permission, disk ভরা, ভুল password)। আপনি 28.1-এর গাছ ধরে বের করুন, ঘড়ি ধরে।

---

[⬅ পূর্ববর্তী: রোজকার পরিচর্যা](27-monitoring-and-maintenance.md) | [Course home](README.md) | [পরবর্তী: Cheat Sheet ➡](29-cheat-sheet.md)
