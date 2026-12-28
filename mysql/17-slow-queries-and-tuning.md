# Module 17: Performance: Slow Query ধরা ও Server Tuning

[⬅ পূর্ববর্তী: Index ও EXPLAIN](16-indexes-and-explain.md) | [Course home](README.md) | [পরবর্তী: Backup ১ ➡](18-backup-mysqldump-shell.md)

**Level:** Advanced · **সময়:** ১ ঘণ্টা ১৫ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি "site ধীর" শুনে আন্দাজে না গিয়ে মেপে কারণ বের করতে পারবেন।

## 17.1 ক্রমটা মনে রাখুন

![Tuning-এর পথ](images/tuning-flow.svg)

১০টা ধীর সমস্যার ৮টাই **query বা index**-এর, setting-এর নয়। RAM কেনার আগে query দেখুন।

## 17.2 এই মুহূর্তে কী চলছে

```sql
SHOW FULL PROCESSLIST;
SELECT id, user, db, command, time, state, LEFT(info, 60) AS query
FROM performance_schema.processlist
WHERE command <> 'Sleep' AND user <> 'event_scheduler' ORDER BY time DESC;
```

ফল:

```text
+----+-----------------+-----------+------+---------+------+------------------------+-----------------------+
| Id | User            | Host      | db   | Command | Time | State                  | Info                  |
+----+-----------------+-----------+------+---------+------+------------------------+-----------------------+
|  5 | event_scheduler | localhost | NULL | Daemon  |    0 | Waiting on empty queue | NULL                  |
|  9 | root            | localhost | shop | Query   |    0 | init                   | SHOW FULL PROCESSLIST |
+----+-----------------+-----------+------+---------+------+------------------------+-----------------------+
+----+-------------+------+---------+------+------------+--------------------------------------------------------------+
| id | user        | db   | command | time | state      | query                                                        |
+----+-------------+------+---------+------+------------+--------------------------------------------------------------+
|  7 | system user | NULL | Daemon  |    0 | Suspending | NULL                                                         |
|  9 | root        | shop | Query   |    0 | executing  | SELECT id, user, db, command, time, state, LEFT(info, 60) AS |
+----+-------------+------+---------+------+------------+--------------------------------------------------------------+
```

| State | মানে | দেখুন |
|---|---|---|
| `Waiting for table metadata lock` | ALTER বা খোলা transaction | Module 09 |
| `updating`, অনেকক্ষণ | row lock বা index নেই | Module 15 |
| `Sending data`, `executing` | অনেক row পড়ছে | EXPLAIN |
| `Sleep`, শত শত | app connection ছাড়ছে না | pool-এর সীমা |

একটা query থামাতে `KILL QUERY <id>;`, পুরো connection কাটতে `KILL <id>;`।

## 17.3 Slow query log

```bash
sudo mysql -e "SET PERSIST slow_query_log = ON; SET PERSIST long_query_time = 0.02; SET PERSIST slow_query_log_file = '/var/log/mysql/slow.log'"
cd ~/labs && sudo mysql < shop-big.sql >/dev/null
for c in 42 77 901 1200; do sudo mysql shop -e "SELECT * FROM big_orders WHERE customer_id = $c" >/dev/null; done
sudo mysqldumpslow -s t -t 2 /var/log/mysql/slow.log
```

ফল:

```text
Count: 1  Time=1.13s (1s)  Lock=0.00s (0s)  Rows=0.0 (0), root[root]@localhost
  INSERT INTO big_orders (customer_id, status, amount, created_at, note)
  WITH RECURSIVE seq AS (SELECT N AS n UNION ALL SELECT n + N FROM seq WHERE n < N)
  SELECT N + (n * N) % N,
  ELT(N + n % N, 'S','S','S','S','S','S','S','S','S','S',
  'S','S','S','S','S','S','S','S','S','S'),
  N + (n * N) % N,
  'S' + INTERVAL (n * N) MINUTE,
  CONCAT('S', n)
  FROM seq
Count: 4  Time=0.05s (0s)  Lock=0.00s (0s)  Rows=20.0 (80), root[root]@localhost
  SELECT * FROM big_orders WHERE customer_id = N
Reading mysql slow query log from /var/log/mysql/slow.log
```

- `-s t`: মোট সময়ে সাজাও। `-t 2`: প্রথম দুটো। (Log-এ এর চেয়ে কম ধরনের query থাকলে শেষে `Died` লেখে, ভয়ের কিছু নয়।)
- `N` আর `'S'`: আসল সংখ্যা ও লেখার জায়গায়। তাই একই ধরনের query এক দলে।

আরও বিস্তারিত report:

```bash
sudo pt-query-digest /var/log/mysql/slow.log | sed -n '/^# Profile/,/^$/p' | head -20
```

ফল:

```text
# Profile
# Rank Query ID                            Response time Calls R/Call V/M
# ==== =================================== ============= ===== ====== ====
#    1 0xAB5A89B1517F0AAC0F0FE9848130BB65   1.1252 83.8%     1 1.1252  0.00 INSERT SELECT UNION SELECT big_orders seq
#    2 0x52196FD673C94AE230B226DB324DFBF7   0.2180 16.2%     4 0.0545  0.00 SELECT big_orders
```

আসল server-এ `long_query_time` ১ সেকেন্ড দিয়ে শুরু করুন, বড়গুলো সারলে কমান।

## 17.4 Log ছাড়াই সবচেয়ে ভারী query

MySQL নিজে সব সময় হিসাব রাখে:

```sql
SELECT LEFT(query, 70) AS query, exec_count, FORMAT_PICO_TIME(total_latency) AS total,
       ROUND(rows_examined_avg) AS examined_avg, ROUND(rows_sent_avg) AS sent_avg
FROM sys.x$statement_analysis WHERE db = 'shop' ORDER BY total_latency DESC LIMIT 5;
SELECT LEFT(query, 70) AS query, exec_count, no_index_used_count
FROM sys.statements_with_full_table_scans WHERE db = 'shop' LIMIT 5;
```

ফল:

```text
+------------------------------------------------------------------------+------------+-----------+--------------+----------+
| query                                                                  | exec_count | total     | examined_avg | sent_avg |
+------------------------------------------------------------------------+------------+-----------+--------------+----------+
| INSERT INTO `big_orders` ( `customer_id` , STATUS , `amount` , `create |          1 | 1.13 s    |       200000 |        0 |
| SELECT * FROM `big_orders` WHERE `customer_id` = ?                     |          4 | 218.22 ms |       200000 |       20 |
| CREATE TABLE `orders` ( `id` INTEGER UNSIGNED NOT NULL AUTO_INCREMENT  |          1 | 10.62 ms  |            0 |        0 |
| CREATE TABLE `customers` ( `id` INTEGER UNSIGNED NOT NULL AUTO_INCREME |          1 | 10.09 ms  |            0 |        0 |
| CREATE TABLE `order_items` ( `order_id` INTEGER UNSIGNED NOT NULL , `p |          1 | 9.45 ms   |            0 |        0 |
+------------------------------------------------------------------------+------------+-----------+--------------+----------+
+-------------------------------------------------------------------+------------+---------------------+
| query                                                             | exec_count | no_index_used_count |
+-------------------------------------------------------------------+------------+---------------------+
| SELECT * FROM `big_orders` WHERE `customer_id` = ?                |          4 |                   4 |
| SELECT `id` , SYSTEM_USER , `d ... M_USER != ? ORDER BY TIME DESC |          1 |                   1 |
| INSERT INTO `big_orders` ( `cu ... CONCAT` ( ? , `n` ) FROM `seq` |          1 |                   1 |
+-------------------------------------------------------------------+------------+---------------------+
```

**`examined_avg` অনেক, `sent_avg` অল্প** মানে index নেই।

⚠️ নাম `x$` দিয়ে শুরু কেন? সাধারণ `sys.statement_analysis`-এ সময়টা লেখা হিসেবে থাকে (`860 ms`, `97 us`), তাই `ORDER BY` দিলে ভুল সাজায়। `x$`-এ আসল সংখ্যা।

💡 একবার ২ সেকেন্ড লাগা query-র চেয়ে ২০ মিলিসেকেন্ডের query দিনে ৫ লাখ বার চললে বেশি ভারী। তাই **মোট** সময় দেখুন।

## 17.5 Memory: buffer pool

```sql
SELECT ROUND(@@innodb_buffer_pool_size/1024/1024) AS pool_mb;
SHOW GLOBAL STATUS WHERE variable_name IN ('Innodb_buffer_pool_read_requests','Innodb_buffer_pool_reads','Innodb_buffer_pool_wait_free');
```

ফল:

```text
+---------+
| pool_mb |
+---------+
|     128 |
+---------+
+----------------------------------+--------+
| Variable_name                    | Value  |
+----------------------------------+--------+
| Innodb_buffer_pool_read_requests | 636428 |
| Innodb_buffer_pool_reads         | 856    |
| Innodb_buffer_pool_wait_free     | 0      |
+----------------------------------+--------+
```

- `read_requests`: মোট চাওয়া। `reads`: RAM-এ না পেয়ে disk থেকে আনা।
- `reads / read_requests` ১%-এর বেশি থাকলে, আর RAM ফাঁকা থাকলে, pool বাড়ান।

Restart ছাড়াই:

```sql
SET PERSIST innodb_buffer_pool_size = 268435456;
```

| Server-এর RAM (শুধু MySQL) | Buffer pool |
|---|---|
| 2 GB | 1G |
| 4 GB | 2.5G |
| 8 GB | 5G |
| 16 GB | 11G |
| 64 GB | 48G |

⚠️ বেশি দিলে Linux-এর **OOM killer** MySQL-কেই মেরে ফেলে: `journalctl -k | grep -i oom`

## 17.6 যে setting-গুলো সত্যিই কাজে লাগে

| Setting | কখন বদলাবেন |
|---|---|
| `innodb_buffer_pool_size` | সবসময়, সবার আগে |
| `innodb_redo_log_capacity` | লেখা বেশি: 2G থেকে 8G |
| `innodb_io_capacity` | 8.4-এ default 10000 (SSD ধরে)। পুরনো HDD হলে 200 |
| `max_connections` | "Too many connections", আগে pool দেখুন |
| `tmp_table_size`, `max_heap_table_size` | `Created_tmp_disk_tables` অনেক বাড়লে |
| `sort_buffer_size`, `join_buffer_size` | ⚠️ global বাড়াবেন না। প্রতি connection-এ লাগে, RAM শেষ করে |

Query cache 8.0 থেকে **নেই**। পুরনো tutorial-এর `query_cache_size` লিখলে server চালুই হবে না।

**একবারে একটা setting বদলান**, আগে-পরে মাপুন, লিখে রাখুন।

## 17.7 চাপ দিয়ে মাপা: sysbench

```bash
sudo mysql -e "CREATE DATABASE IF NOT EXISTS sbtest; CREATE USER IF NOT EXISTS 'sb'@'localhost' IDENTIFIED BY 'Sb-Nodi#1'; GRANT ALL ON sbtest.* TO 'sb'@'localhost'"
S="--mysql-socket=/var/run/mysqld/mysqld.sock --mysql-user=sb --mysql-password=Sb-Nodi#1 --tables=2 --table-size=20000"
sysbench oltp_read_write $S prepare >/dev/null
sysbench oltp_read_write $S --threads=4 --time=8 run | grep -E "transactions:|queries:|95th|avg:"
sysbench oltp_read_write $S cleanup >/dev/null
```

ফল:

```text
    transactions:                        6570   (820.70 per sec.)
    queries:                             131400 (16413.96 per sec.)
         avg:                                    4.87
         95th percentile:                        8.74
```

`transactions` বেশি আর `95th percentile` কম হলে ভালো। Production-এ চালাবেন না।

## 17.8 Linux-এর দিক

```bash
free -h                       # swap ব্যবহার হচ্ছে?
vmstat 1 5                    # wa বেশি = disk অপেক্ষা
iostat -x 1 3                 # %util ১০০-র কাছে = disk ভরা কাজ
sudo sysctl vm.swappiness=1   # MySQL-কে swap-এ কম পাঠাও
```

## ✅ Checkpoint

1. "Site ধীর", প্রথম কোন command?
2. ৮ GB RAM-এর DB server-এ buffer pool কত?
3. কেন মোট সময় দেখব, একবারের সময় নয়?

**উত্তর:** ১) `SHOW FULL PROCESSLIST`। ২) প্রায় 5G। ৩) ছোট query লাখ বার চললে সেটাই আসল বোঝা।

## 🧪 Practice

`big_orders`-এ একটা ধীর query চালান, `mysqldumpslow` দিয়ে ধরুন, `EXPLAIN` করুন, index বসান, আবার মাপুন। চারটা সংখ্যা লিখে রাখুন: এটাই আপনার প্রথম tuning report।

---

[⬅ পূর্ববর্তী: Index ও EXPLAIN](16-indexes-and-explain.md) | [Course home](README.md) | [পরবর্তী: Backup ১ ➡](18-backup-mysqldump-shell.md)
