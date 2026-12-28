# Module 25: Replication: একই Data দুই Server-এ

[⬅ পূর্ববর্তী: Migration ৩](24-version-upgrade.md) | [Course home](README.md) | [পরবর্তী: High Availability ➡](26-high-availability-cluster.md)

**Level:** Advanced · **সময়:** ১ ঘণ্টা ১৫ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি GTID replication বসাতে, দেখতে, ভাঙলে ঠিক করতে ও replica-কে মূল বানাতে পারবেন।

## 25.1 কীভাবে কাজ করে

![Replication-এর ভেতর](images/replication.svg)

1. **Source** সব বদল binlog-এ লেখে।
2. **Replica**-র receiver thread সেটা টেনে এনে relay log-এ রাখে।
3. Applier thread নিজের ওপর একই বদল চালায়।

| লাভ | লাভ নয় |
|---|---|
| শুধু-পড়া কাজ ভাগ করা | **Backup নয়!** `DROP TABLE` এক সেকেন্ডে replica-তেও যায় |
| Source মরলে তৈরি আরেকটা | সাধারণত একটু পিছিয়ে থাকে |
| Replica থেকে backup, source-এ চাপ নেই | লেখার গতি বাড়ায় না |

**GTID** হলো প্রতিটা transaction-এর নম্বর: `server-এর UUID:১২৩`। এতে replica নিজেই জানে কোনটা বাকি, file ও position গুনতে হয় না।

## 25.2 দুই server-এর config

`db1` = source (192.168.56.11), `db2` = replica (192.168.56.12)।

📍 **db1-এ চালান:**

```bash
# db1
sudo tee /etc/mysql/mysql.conf.d/z-repl.cnf >/dev/null <<'EOF'
[mysqld]
bind-address             = 127.0.0.1,192.168.56.11
server_id                = 11
gtid_mode                = ON
enforce_gtid_consistency = ON
EOF
sudo systemctl restart mysql
sudo mysql -e "INSTALL PLUGIN clone SONAME 'mysql_clone.so'"
sudo mysql -e "CREATE USER 'repl'@'192.168.56.%' IDENTIFIED BY 'Repl-Nodi#2026' REQUIRE SSL; GRANT REPLICATION SLAVE, BACKUP_ADMIN ON *.* TO 'repl'@'192.168.56.%'"
```

📍 **db2-এ চালান:**

```bash
# db2
sudo tee /etc/mysql/mysql.conf.d/z-repl.cnf >/dev/null <<'EOF'
[mysqld]
bind-address             = 127.0.0.1,192.168.56.12
server_id                = 12
gtid_mode                = ON
enforce_gtid_consistency = ON
super_read_only          = ON
EOF
sudo systemctl restart mysql
```

- `server_id` প্রতি server-এ **আলাদা**, না হলে চলবে না।
- `super_read_only`: ভুল করে replica-তে লেখা আটকায়। না দিলে একদিন data আলাদা হয়ে যাবে।

⚠️ VM clone করে db2 বানালে আগে `auto.cnf` মুছুন (Module 04), না হলে `equal MySQL server UUIDs` error।

## 25.3 প্রথম copy, CLONE দিয়ে

⚠️ এতে db2-র নিজের সব data মুছে যায়।

📍 **db2-এ চালান:**

```bash
sudo mysql -e "SET GLOBAL super_read_only = OFF; INSTALL PLUGIN clone SONAME 'mysql_clone.so'; SET GLOBAL clone_valid_donor_list = '192.168.56.11:3306'"
sudo mysql -e "CLONE INSTANCE FROM 'repl'@'192.168.56.11':3306 IDENTIFIED BY 'Repl-Nodi#2026' REQUIRE SSL" 2>&1 || true
sleep 6
sudo systemctl is-active mysql || sudo systemctl restart mysql
sudo mysql --table -e "SELECT state, error_no FROM performance_schema.clone_status; SHOW DATABASES LIKE 'shop'"
```

ফল:

```text
active
+-----------+----------+
| state     | error_no |
+-----------+----------+
| Completed |        0 |
+-----------+----------+
+-----------------+
| Database (shop) |
+-----------------+
| shop            |
+-----------------+
```

`Restart server failed (mysqld is not managed by supervisor process)` দেখালে ভয় নেই: data এসে গেছে, শুধু server নিজে চালু হতে পারেনি। `systemctl` দিয়ে চালু করুন।

CLONE না চাইলে Module 22-এর dump-এর পথ, বা XtraBackup।

## 25.4 চালু করা ও দেখা

📍 **db2-এ চালান:**

```bash
sudo mysql -e "CHANGE REPLICATION SOURCE TO SOURCE_HOST='192.168.56.11', SOURCE_USER='repl', SOURCE_PASSWORD='Repl-Nodi#2026', SOURCE_AUTO_POSITION=1, SOURCE_SSL=1"
sudo mysql -e "START REPLICA"
sleep 3
sudo mysql -e "SHOW REPLICA STATUS\G" | grep -E "Source_Host|Replica_IO_Running|Replica_SQL_Running:|Seconds_Behind|Last_(IO|SQL)_Error:|Executed_Gtid"
```

ফল:

```text
                  Source_Host: 192.168.56.11
           Replica_IO_Running: Yes
          Replica_SQL_Running: Yes
        Seconds_Behind_Source: 0
                Last_IO_Error:
               Last_SQL_Error:
            Executed_Gtid_Set: c2c71b5e-030b-11f2-8d1c-969c2a5c8a6e:1-2
```

| ঘর | ভালো মান |
|---|---|
| `Replica_IO_Running` | `Yes`: source থেকে আনতে পারছে |
| `Replica_SQL_Running` | `Yes`: নিজের ওপর চালাতে পারছে |
| `Seconds_Behind_Source` | `0` বা অল্প |

পরীক্ষা:

📍 **db1-এ চালান:**

```bash
sudo mysql shop -e "INSERT INTO products (name, price, stock) VALUES ('Replication Test', 99, 1)"
```

📍 **db2-এ চালান:**

```bash
sleep 1
sudo mysql --table shop -e "SELECT id, name FROM products WHERE name = 'Replication Test'"
sudo mysql shop -e "DELETE FROM products WHERE id = 1" 2>&1 || true
```

ফল:

```text
+----+------------------+
| id | name             |
+----+------------------+
|  6 | Replication Test |
+----+------------------+
ERROR 1290 (HY000) at line 1: The MySQL server is running with the --super-read-only option so it cannot execute this statement
```

দ্বিতীয়টা আটকাল (1290): replica-তে লেখা যায় না, ঠিক যেমন চাই।

## 25.5 ভাঙলে

**IO thread থেমেছে** (`Replica_IO_Running: Connecting` বা `No`): network, firewall, password বা TLS। `Last_IO_Error` পড়ুন।

**SQL thread থেমেছে:** replica-র data আলাদা হয়ে গেছে। বিস্তারিত:

📍 **db2-এ চালান:**

```sql
SELECT worker_id, last_error_number, last_error_message
FROM performance_schema.replication_applier_status_by_worker WHERE last_error_number <> 0;
```

| Error | কেন | করণীয় |
|---|---|---|
| 1062 Duplicate entry | replica-তে আগে কেউ লিখেছে | ওই row মেলান |
| 1032 Can't find record | replica-তে কেউ মুছেছে | ওই row মেলান |
| `purged required binary logs` (1236) | source পুরনো binlog মুছে ফেলেছে | নতুন করে CLONE |

একটা transaction বাদ দেওয়া যায়, খালি transaction বসিয়ে:

```sql
STOP REPLICA;
SET GTID_NEXT = 'source-uuid:123';   -- status-এ যেটায় আটকেছে
BEGIN; COMMIT;
SET GTID_NEXT = 'AUTOMATIC';
START REPLICA;
```

⚠️ এতে data আলাদাই থাকে, শুধু চাকা ঘোরে। সন্দেহ থাকলে **নতুন করে CLONE** করাই পরিষ্কার সমাধান।

**দুটো কি সত্যিই এক?** `pt-table-checksum` (percona-toolkit) দিয়ে মাসে একবার দেখুন।

## 25.6 পিছিয়ে পড়া (lag)

| কারণ | সমাধান |
|---|---|
| বিশাল এক `UPDATE` বা `DELETE` | ভাগে ভাগে (Module 07) |
| Primary key ছাড়া table | key দিন |
| Replica-র disk ধীর | source-এর সমান hardware |
| লম্বা report | আলাদা report replica |

8.4-এ applier default-এ ৪টা worker নিয়ে চলে (`replica_parallel_workers`), দরকারে বাড়ান।

**ইচ্ছে করে পিছিয়ে রাখা** replica ভুল `DROP` থেকে বাঁচায়: `CHANGE REPLICATION SOURCE TO SOURCE_DELAY = 3600;` (১ ঘণ্টা পিছিয়ে)।

## 25.7 Failover: replica-কে মূল বানানো

**পরিকল্পিত** (source বেঁচে আছে):

📍 **db1-এ চালান:**

```bash
sudo mysql -e "SET GLOBAL super_read_only = ON"        # db1: লেখা বন্ধ
```

📍 **db2-এ চালান:**

```bash
sleep 1
sudo mysql -e "SHOW REPLICA STATUS\G" | grep Seconds_Behind      # 0 হতে হবে
sudo mysql -e "STOP REPLICA; RESET REPLICA ALL; SET GLOBAL super_read_only = OFF; SET GLOBAL read_only = OFF"
sudo mysql shop -e "INSERT INTO products (name, price, stock) VALUES ('New Source', 1, 1); SELECT COUNT(*) FROM products"
```

ফল:

```text
        Seconds_Behind_Source: 0
COUNT(*)
7
```

তারপর app-এর host বদলান, আর db1-কে db2-র replica বানান। Config file-এও `super_read_only` অদলবদল করতে ভুলবেন না, না হলে restart-এর পর নতুন source লেখা নেবে না।

**হঠাৎ মৃত্যু:** db1 ফিরে এলে সে যেন আবার source হয়ে না বসে (**split brain**: দুজনেই লেখা নিচ্ছে)। তাই আগে db1 বন্ধ বা network থেকে আলাদা, তারপর db2-কে তুলুন।

নিজে নিজে failover চাইলে পরের module।

## 25.8 Semisync: হারানো আরও কমানো

সাধারণ replication-এ source `COMMIT` বলে আগে, replica পায় একটু পরে। Source ঠিক তখন মরলে শেষ কয়েকটা হারায়। **Semisynchronous**-এ অন্তত একটা replica পেলে তবে `COMMIT` শেষ হয়। দাম: প্রতিটা লেখা একটু ধীর।

```sql
-- source-এ
INSTALL PLUGIN rpl_semi_sync_source SONAME 'semisync_source.so';
SET PERSIST rpl_semi_sync_source_enabled = ON;
-- replica-তে
INSTALL PLUGIN rpl_semi_sync_replica SONAME 'semisync_replica.so';
SET PERSIST rpl_semi_sync_replica_enabled = ON;
STOP REPLICA IO_THREAD; START REPLICA IO_THREAD;
```

## ✅ Checkpoint

1. Replica কি backup?
2. ভালো থাকার তিনটা চিহ্ন?
3. Failover-এর আগে db1 কেন বন্ধ রাখব?

**উত্তর:** ১) না। ২) দুটো `Yes` আর lag 0। ৩) split brain ঠেকাতে।

## 🧪 Practice

Replica-তে `super_read_only` বন্ধ করে একটা row মুছুন, তারপর source-এ ওই row বদলান। Error 1032 দেখুন, আর নতুন CLONE দিয়ে ঠিক করুন।

---

[⬅ পূর্ববর্তী: Migration ৩](24-version-upgrade.md) | [Course home](README.md) | [পরবর্তী: High Availability ➡](26-high-availability-cluster.md)
