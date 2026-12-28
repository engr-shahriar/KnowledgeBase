# Module 27: রোজকার পরিচর্যা: Monitoring, Disk ও Partition

[⬅ পূর্ববর্তী: High Availability](26-high-availability-cluster.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](28-troubleshooting.md)

**Level:** Advanced · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনার প্রতিদিন, প্রতি সপ্তাহ ও প্রতি মাসের কাজের তালিকা থাকবে, আর সমস্যা হওয়ার আগেই খবর পাবেন।

## 27.1 কখন কী দেখবেন

![রোজকার কাজ](images/ops-calendar.svg)

## 27.2 এক নজরে স্বাস্থ্য

```bash
sudo install -m 750 ~/labs/mysql-health.sh /usr/local/sbin/
sudo mysql-health.sh
```

ফল:

```text
✓ চালু আছে: 0 দিন 0 ঘণ্টা, version 8.4.13-0ubuntu0.26.04.1
✓ Connection চূড়া 1/151 (0%)
✓ Disk 29% ভরা
✓ Buffer pool hit: 95.57%
✓ লম্বা transaction নেই
✓ সব table-এ primary key আছে
```

কোনো `⚠` থাকলে script-এর exit code 1 হয়, তাই cron বা monitoring-এ সরাসরি বসানো যায়।

## 27.3 কোন সংখ্যা পাহারা দেবেন

```sql
SHOW GLOBAL STATUS WHERE variable_name IN
 ('Uptime','Threads_connected','Threads_running','Max_used_connections','Aborted_connects',
  'Slow_queries','Questions','Created_tmp_disk_tables','Innodb_row_lock_waits','Innodb_buffer_pool_wait_free');
```

ফল:

```text
+------------------------------+-------+
| Variable_name                | Value |
+------------------------------+-------+
| Aborted_connects             | 0     |
| Created_tmp_disk_tables      | 0     |
| Innodb_buffer_pool_wait_free | 0     |
| Innodb_row_lock_waits        | 0     |
| Max_used_connections         | 1     |
| Questions                    | 63    |
| Slow_queries                 | 0     |
| Threads_connected            | 1     |
| Threads_running              | 2     |
| Uptime                       | 1     |
+------------------------------+-------+
```

| সংখ্যা | কখন চিন্তা |
|---|---|
| `Threads_running` | CPU core-এর কয়েক গুণ হয়ে থাকলে |
| `Threads_connected` | `max_connections`-এর ৮০% |
| `Aborted_connects` | হঠাৎ বাড়লে: ভুল password বা আক্রমণ |
| `Slow_queries` | রোজকার গড় থেকে লাফ দিলে |
| Replication lag | ৬০ সেকেন্ডের বেশি |
| Disk | ৮০% |
| শেষ সফল backup | ২৬ ঘণ্টার বেশি পুরনো |

এগুলো চালুর পর থেকে মোট গোনা। তাই একবারের মান নয়, **দুই সময়ের তফাত** দেখুন: `mysqladmin extended-status -r -i 5`।

ছবিতে দেখতে: **Prometheus + mysqld_exporter + Grafana**, বা সব একসাথে **Percona PMM**। Prometheus ও Grafana শেখা: [DevOps course](../devops/README.md)।

## 27.4 কে সবচেয়ে বেশি চাপ দিচ্ছে

```sql
SELECT user, statements, statement_avg_latency, current_connections FROM sys.user_summary WHERE user NOT IN ('background');
SELECT table_name, rows_fetched, rows_inserted, rows_updated, rows_deleted
FROM sys.schema_table_statistics WHERE table_schema = 'shop' ORDER BY rows_fetched DESC LIMIT 5;
```

ফল:

```text
+-----------------+------------+-----------------------+---------------------+
| user            | statements | statement_avg_latency | current_connections |
+-----------------+------------+-----------------------+---------------------+
| root            |         67 | 1.44 ms               |                   1 |
| event_scheduler |          0 |   0 ps                |                   1 |
+-----------------+------------+-----------------------+---------------------+
+-------------+--------------+---------------+--------------+--------------+
| table_name  | rows_fetched | rows_inserted | rows_updated | rows_deleted |
+-------------+--------------+---------------+--------------+--------------+
| customers   |            0 |             5 |            0 |            0 |
| order_items |            0 |             8 |            0 |            0 |
| orders      |            0 |             6 |            0 |            0 |
| products    |            0 |             5 |            0 |            0 |
+-------------+--------------+---------------+--------------+--------------+
```

AUTO_INCREMENT শেষ হয়ে আসছে কিনা (`INT` ভরলে হঠাৎ সব `INSERT` বন্ধ):

```sql
SELECT table_name, column_name, data_type, auto_increment, ROUND(auto_increment_ratio * 100, 4) AS used_pct
FROM sys.schema_auto_increment_columns WHERE table_schema = 'shop' ORDER BY auto_increment_ratio DESC LIMIT 5;
```

ফল:

```text
+------------+-------------+-----------+----------------+----------+
| table_name | column_name | data_type | auto_increment | used_pct |
+------------+-------------+-----------+----------------+----------+
| customers  | id          | int       |              6 |   0.0000 |
| orders     | id          | int       |              7 |   0.0000 |
| products   | id          | int       |              6 |   0.0000 |
+------------+-------------+-----------+----------------+----------+
```

৭০% পেরোলে `BIGINT`-এ নেওয়ার পরিকল্পনা করুন (Module 09)।

## 27.5 Disk কে খাচ্ছে

```bash
df -h /var/lib/mysql
sudo sh -c 'du -sh /var/lib/mysql/* | sort -rh | head -6'
sudo sh -c 'du -ch /var/lib/mysql/binlog.* | tail -1'
```

ফল:

```text
Filesystem      Size  Used Avail Use% Mounted on
overlay         252G   20G   50G  29% /
101M	/var/lib/mysql/#innodb_redo
29M	/var/lib/mysql/mysql.ibd
16M	/var/lib/mysql/undo_002
16M	/var/lib/mysql/undo_001
13M	/var/lib/mysql/ibtmp1
12M	/var/lib/mysql/ibdata1
16K	total
```

| কারণ | সমাধান |
|---|---|
| `binlog.*` | `PURGE BINARY LOGS` (Module 20) |
| বড় table | পুরনো data সরানো, 27.6 |
| `ibtmp1` ফুলেছে | বিশাল `ORDER BY`। Restart-এ ছোট হয় |
| `undo_*` | অনেকক্ষণ খোলা transaction (Module 15) |
| log | logrotate, `/var/log/mysql` |

💡 `DELETE` করলে disk ফেরত **আসে না**, শুধু table-এর ভেতরে জায়গা খালি হয়। ফেরত পেতে `OPTIMIZE TABLE`, আর তাতে table-এর সমান ফাঁকা জায়গা লাগে।

## 27.6 Partition: পুরনো data মুহূর্তে মোছা

Log ধরনের table (দিনে লাখ লাখ row, ৯০ দিনের বেশি দরকার নেই)। `DELETE`-এর বদলে মাস ধরে ভাগ:

![Partition](images/partition.svg)

```sql
CREATE TABLE access_log (
  id         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  created_at DATETIME NOT NULL,
  path       VARCHAR(200) NOT NULL,
  PRIMARY KEY (id, created_at)
)
PARTITION BY RANGE COLUMNS (created_at) (
  PARTITION p2026_11 VALUES LESS THAN ('2026-12-01'),
  PARTITION p2026_12 VALUES LESS THAN ('2027-01-01'),
  PARTITION p2027_01 VALUES LESS THAN ('2027-02-01')
);
INSERT INTO access_log (created_at, path) VALUES ('2026-11-10', '/a'), ('2026-12-05', '/b'), ('2027-01-03', '/c');
ALTER TABLE access_log ADD PARTITION (PARTITION p2027_02 VALUES LESS THAN ('2027-03-01'));
ALTER TABLE access_log DROP PARTITION p2026_11;
SELECT partition_name, table_rows FROM information_schema.partitions WHERE table_schema = 'shop' AND table_name = 'access_log';
```

ফল:

```text
+----------------+------------+
| PARTITION_NAME | TABLE_ROWS |
+----------------+------------+
| p2026_12       |          0 |
| p2027_01       |          0 |
| p2027_02       |          0 |
+----------------+------------+
```

- `DROP PARTITION` মুহূর্তের কাজ, disk-ও সাথে সাথে ফেরত।
- সামনের মাসের partition **আগে থেকে** বানাতে cron বা event দিন। না থাকলে `INSERT` ব্যর্থ হয় (error 1526)।
- Partition-এর column প্রতিটা unique key-তে থাকতে হয়, আর foreign key চলে না।
- `WHERE created_at ...` না দিলে সব partition খোঁজে, তখন লাভ নেই।

## 27.7 নিরাপদ restart

1. `SHOW PROCESSLIST;` লম্বা কাজ চলছে?
2. `SELECT * FROM information_schema.innodb_trx;` বড় transaction?
3. `sudo mysqld --validate-config`
4. `sudo systemctl restart mysql`
5. Error log-এর শেষ ২০ লাইন, app-এর একটা পাতা, replica-র অবস্থা।

Restart-এর পরে কিছুক্ষণ ধীর থাকা স্বাভাবিক: RAM খালি থেকে ভরছে।

## 27.8 Update

```bash
apt list --upgradable 2>/dev/null | grep mysql
sudo mysql-backup.sh && sudo apt update && sudo apt install --only-upgrade mysql-server
```

মাসে একবার। Replica থাকলে আগে replica, পরে source।

⚠️ Ubuntu-র `unattended-upgrades` নিজে নিজে MySQL update করে দিনে-দুপুরে restart দিতে পারে। নিজের সময়ে করতে চাইলে `sudo apt-mark hold mysql-server`, তবে তখন হাতে update করার দায়িত্ব আপনার।

## ✅ Checkpoint

1. `DELETE`-এর পরে disk কমে না কেন?
2. ৯০ দিনের log রাখার সবচেয়ে ভালো উপায়?
3. `Threads_running` আর `Threads_connected`-এর তফাত?

**উত্তর:** ১) জায়গা table-এর ভেতরে থেকে যায়। ২) মাস ধরে partition, পুরনোটা `DROP`। ৩) সত্যি কাজ করছে, আর শুধু জুড়ে আছে।

## 🧪 Practice

`mysql-health.sh` প্রতি ১০ মিনিটে চালিয়ে শুধু সমস্যা হলে log-এ লেখে এমন systemd timer বা cron বানান।

---

[⬅ পূর্ববর্তী: High Availability](26-high-availability-cluster.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](28-troubleshooting.md)
