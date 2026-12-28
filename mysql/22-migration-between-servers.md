# Module 22: Migration ১: এক Server থেকে আরেক Server-এ

[⬅ পূর্ববর্তী: Backup ৩](21-backup-automation.md) | [Course home](README.md) | [পরবর্তী: Migration ২ ➡](23-schema-migrations.md)

**Level:** Advanced · **সময়:** ১ ঘণ্টা ৩০ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি database নতুন server-এ নেবেন, মিলিয়ে দেখবেন, আর দরকারে ফিরে আসবেন।

## 22.1 কোন পথ

![Migration-এর তিন পথ](images/migration-paths.svg)

| পথ | Site বন্ধ থাকে | কখন |
|---|---|---|
| Dump ও restore | dump + restore-এর পুরো সময় | ২০ GB-র নিচে, রাতে বন্ধ রাখা যায় |
| `mysqlsh` dump/load | অনেক কম | ২০ থেকে ৫০০ GB |
| **Replication দিয়ে** | কয়েক সেকেন্ড থেকে মিনিট | site বন্ধ রাখা যাবে না |

উদাহরণ: পুরনো `db1` (192.168.56.11), নতুন `db2` (192.168.56.12)।

## 22.2 আগের দিনের checklist

📍 **db1-এ চালান:**

```bash
# পুরনো server-এ: কী কী আছে লিখে রাখুন
sudo mysql --table <<'EOF'
SELECT @@version, @@sql_mode, @@time_zone, @@lower_case_table_names\G
SELECT table_schema AS db, COUNT(*) AS tables_count, ROUND(SUM(data_length+index_length)/1024/1024,1) AS mb
FROM information_schema.tables WHERE table_schema NOT IN ('mysql','sys','information_schema','performance_schema') GROUP BY 1;
SELECT engine, COUNT(*) FROM information_schema.tables WHERE table_schema = 'shop' AND table_type = 'BASE TABLE' GROUP BY engine;
SELECT user, host, plugin FROM mysql.user WHERE user NOT LIKE 'mysql.%';
EOF
```

ফল:

```text
*************************** 1. row ***************************
               @@version: 8.4.13-0ubuntu0.26.04.1
              @@sql_mode: ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION
             @@time_zone: SYSTEM
@@lower_case_table_names: 0
+------+--------------+------+
| db   | tables_count | mb   |
+------+--------------+------+
| shop |            4 |  0.1 |
+------+--------------+------+
+--------+----------+
| ENGINE | COUNT(*) |
+--------+----------+
| InnoDB |        4 |
+--------+----------+
+------------------+-----------+-------------+
| user             | host      | plugin      |
+------------------+-----------+-------------+
| debian-sys-maint | localhost | auth_socket |
| root             | localhost | auth_socket |
+------------------+-----------+-------------+
```

- [ ] নতুন version একই বা এক ধাপ ওপরে (Module 24)
- [ ] `sql_mode` ও `lower_case_table_names` এক। দ্বিতীয়টা install-এর পরে আর বদলানো যায় না
- [ ] নতুন disk-এ তিন গুণ ফাঁকা জায়গা
- [ ] DNS-এর TTL আগের দিন ৬০ সেকেন্ডে নামানো
- [ ] মহড়া একবার করা, সময় মাপা
- [ ] ফেরার পরিকল্পনা লেখা

## 22.3 পথ ১: Dump ও restore

📍 **db1-এ চালান:**

```bash
# db1-এ
sudo mysql -e "CREATE USER 'app'@'localhost' IDENTIFIED BY 'Boi-Mela#2026-Dhaka'; GRANT SELECT, INSERT, UPDATE, DELETE ON shop.* TO 'app'@'localhost'"
sudo mysql -e "SET GLOBAL super_read_only = ON"        # নতুন লেখা বন্ধ
sudo mysqldump --single-transaction --routines --triggers --events --hex-blob --databases shop | gzip > shop.sql.gz
sudo mysql -BNre "SET print_identified_with_as_hex = ON; SHOW CREATE USER 'app'@'localhost'; SHOW GRANTS FOR 'app'@'localhost'" | sed 's/$/;/' > users.sql
sha256sum shop.sql.gz users.sql > SUMS
```

`super_read_only`: root-ও লিখতে পারবে না, তাই dump-এর পরে কিছু বদলাবে না।

```bash
scp shop.sql.gz users.sql SUMS shahin@192.168.56.12:
# db2-তে
sha256sum -c SUMS
zcat shop.sql.gz | sudo mysql
sudo mysql < users.sql
sudo mysql -e "ANALYZE TABLE shop.customers, shop.products, shop.orders, shop.order_items"
```

মাঝে file না রেখে সরাসরি পাঠানো (db1 থেকে, ssh দিয়ে):

```bash
sudo mysqldump --single-transaction --routines --triggers --events --databases shop | gzip | ssh shahin@192.168.56.12 'zcat | sudo mysql'
```

শেষ হলে (বা বাতিল হলে) পুরনোটায় লেখা আবার খুলতে:

📍 **db1-এ চালান:**

```bash
sudo mysql -e "SET GLOBAL super_read_only = OFF; SET GLOBAL read_only = OFF"
```

## 22.4 মিলিয়ে দেখা: সবচেয়ে জরুরি ধাপ

দুই server-এ একই command চালিয়ে ফল মেলান:

📍 **db1-এ চালান:**

```bash
cat > verify.sh <<'EOF'
#!/usr/bin/env bash
# দুই server-এ চালান, দুই ফলের diff নিন
DB=${1:-shop}
sudo mysql -BNe "SELECT table_name FROM information_schema.tables WHERE table_schema='$DB' AND table_type='BASE TABLE' ORDER BY 1" |
while read -r t; do
  sudo mysql -BNe "SELECT '$t', COUNT(*) FROM $DB.\`$t\`" </dev/null
  sudo mysql -BNe "CHECKSUM TABLE $DB.\`$t\`" </dev/null
done
sudo mysql -BNe "SELECT 'routines', COUNT(*) FROM information_schema.routines WHERE routine_schema='$DB'
UNION ALL SELECT 'triggers', COUNT(*) FROM information_schema.triggers WHERE trigger_schema='$DB'
UNION ALL SELECT 'views', COUNT(*) FROM information_schema.views WHERE table_schema='$DB'"
EOF
chmod +x verify.sh && ./verify.sh shop
```

ফল:

```text
customers	5
shop.customers	1217900221
order_items	8
shop.order_items	4067171251
orders	6
shop.orders	494955636
products	5
shop.products	2855492420
routines	0
triggers	0
views	0
```

```bash
diff <(./verify.sh shop) <(ssh shahin@192.168.56.12 ./verify.sh shop) && echo "✓ হুবহু এক"
```

💡 `CHECKSUM TABLE` দুই আলাদা major version-এ না-ও মিলতে পারে, তখন `COUNT` আর `MAX(id)` মেলান।

## 22.5 পথ ৩: Replication দিয়ে, প্রায় না থামিয়ে

ধারণা: নতুন server কে পুরনোর replica বানান, সে তাল মেলাক, তারপর app ঘোরান।

📍 **db1-এ চালান:**

```bash
# db1 (পুরনো): binlog পড়ার user, GTID ও network
sudo tee /etc/mysql/mysql.conf.d/z-repl.cnf >/dev/null <<'EOF'
[mysqld]
bind-address             = 127.0.0.1,192.168.56.11
server_id                = 11
gtid_mode                = ON
enforce_gtid_consistency = ON
EOF
sudo systemctl restart mysql
sudo mysql -e "CREATE USER 'repl'@'192.168.56.12' IDENTIFIED BY 'Repl-Nodi#2026' REQUIRE SSL; GRANT REPLICATION SLAVE ON *.* TO 'repl'@'192.168.56.12'"
sudo mysqldump --single-transaction --routines --triggers --events --source-data=2 --databases shop | gzip > seed.sql.gz
```

```bash
scp seed.sql.gz shahin@192.168.56.12:
```

📍 **db2-এ চালান:**

```bash
# db2 (নতুন)
sudo tee /etc/mysql/mysql.conf.d/z-repl.cnf >/dev/null <<'EOF'
[mysqld]
bind-address             = 127.0.0.1,192.168.56.12
server_id                = 12
gtid_mode                = ON
enforce_gtid_consistency = ON
EOF
sudo systemctl restart mysql
zcat seed.sql.gz | sudo mysql
sudo mysql -e "CHANGE REPLICATION SOURCE TO SOURCE_HOST='192.168.56.11', SOURCE_USER='repl', SOURCE_PASSWORD='Repl-Nodi#2026', SOURCE_AUTO_POSITION=1, SOURCE_SSL=1; START REPLICA;"
```

দেখুন তাল মিলল কিনা:

📍 **db2-এ চালান:**

```bash
sleep 3
sudo mysql -e "SHOW REPLICA STATUS\G" | grep -E "Running:|Seconds_Behind|Last_.*Error:"
```

ফল:

```text
           Replica_IO_Running: Yes
          Replica_SQL_Running: Yes
                   Last_Error:
        Seconds_Behind_Source: 0
                Last_IO_Error:
               Last_SQL_Error:
```

`Yes`, `Yes`, `0` হলে তৈরি। **Cutover-এর মুহূর্ত:**

📍 **db1-এ চালান:**

```bash
# ১. db1: লেখা বন্ধ
sudo mysql -e "SET GLOBAL super_read_only = ON"
sudo mysql -BNe "SELECT @@global.gtid_executed" > gtid.txt
```

```bash
scp gtid.txt shahin@192.168.56.12:
```

📍 **db2-এ চালান:**

```bash
# ২. db2: পুরনোর শেষ GTID পর্যন্ত পৌঁছেছে? 0 মানে হ্যাঁ
sudo mysql -BNe "SELECT WAIT_FOR_EXECUTED_GTID_SET('$(cat gtid.txt)', 30)"
# ৩. replica থেকে স্বাধীন server
sudo mysql -e "STOP REPLICA; RESET REPLICA ALL; SELECT @@read_only"
# ৪. এবার app-এর DB_HOST বদলে 192.168.56.12 দিন
```

ফল:

```text
0
@@read_only
0
```

পুরনো server এক সপ্তাহ `read_only` অবস্থায় রেখে দিন।

## 22.6 ফেরার পথ (rollback)

App নতুনটায় লেখা শুরু করার **আগে** সমস্যা হলে: শুধু `DB_HOST` ফিরিয়ে দিন, আর db1-এ `super_read_only = OFF`।

লেখা শুরুর **পরে** হলে নতুন data পুরনোতে নেই। তাই গুরুত্বপূর্ণ migration-এ cutover-এর পরপরই উল্টো replication (নতুন → পুরনো) চালু রাখুন।

## 22.7 MariaDB, hosting ও Windows থেকে

| উৎস | খেয়াল রাখুন |
|---|---|
| MariaDB → MySQL | শুধু dump দিয়ে (`mariadb-dump`)। Data folder কখনো নয়। `utf8mb4_uca1400_ai_ci` collation MySQL-এ নেই, dump-এ বদলাতে হয়। User নতুন করে বানান |
| cPanel hosting | phpMyAdmin → Export → SQL। বড় হলে terminal-এ `mysqldump --no-tablespaces` |
| "Access denied; you need PROCESS privilege" | `--no-tablespaces` দিন |
| Windows → Linux | Table নামের বড়-ছোট হাতের অক্ষর আলাদা হয়ে যায়। Code-এ নাম মেলান |
| RDS বা অন্য cloud | `SUPER` নেই, তাই `DEFINER` ও `SET @@GLOBAL.GTID_PURGED` লাইনে আটকায়। `--set-gtid-purged=OFF` দিন |

MariaDB dump-এর collation বদলানো:

```bash
sed -i 's/utf8mb4_uca1400_ai_ci/utf8mb4_0900_ai_ci/g' dump.sql
```

## 22.8 Charset বদলানো: পুরনো utf8 থেকে utf8mb4

📍 **db2-এ চালান:**

```sql
CREATE TABLE old_table (id INT PRIMARY KEY, note VARCHAR(100)) DEFAULT CHARSET = utf8mb3;
INSERT INTO old_table VALUES (1, 'পুরনো লেখা');
ALTER TABLE old_table CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
SELECT table_name, column_name, character_set_name, collation_name
FROM information_schema.columns WHERE table_schema = 'shop' AND table_name = 'old_table' AND character_set_name IS NOT NULL;
SELECT * FROM old_table;
```

ফল:

```text
+------------+-------------+--------------------+--------------------+
| TABLE_NAME | COLUMN_NAME | CHARACTER_SET_NAME | COLLATION_NAME     |
+------------+-------------+--------------------+--------------------+
| old_table  | note        | utf8mb4            | utf8mb4_0900_ai_ci |
+------------+-------------+--------------------+--------------------+
+----+------------------------------+
| id | note                         |
+----+------------------------------+
|  1 | পুরনো লেখা                   |
+----+------------------------------+
```

⚠️ `CONVERT TO` পুরো table নতুন করে বানায় (COPY)। Foreign key-তে থাকা লেখার column দুই দিকেই একই collation চাই। আগে backup।

বাকি কোথায় আছে:

📍 **db1-এ চালান:**

```sql
SELECT table_schema, table_name, table_collation FROM information_schema.tables
WHERE table_collation LIKE 'utf8mb3%' AND table_schema NOT IN ('mysql','sys','information_schema','performance_schema');
```

## ✅ Checkpoint

1. Dump-এর আগে `super_read_only` কেন?
2. কম বন্ধ রেখে migration কীভাবে?
3. মিলিয়ে দেখবেন কী দিয়ে?

**উত্তর:** ১) যাতে dump-এর পরে কিছু না বদলায়। ২) replication দিয়ে। ৩) প্রতি table-এর `COUNT` ও `CHECKSUM`।

## 🧪 Practice

দুটো VM-এ `shop` সরান, `verify.sh`-এর diff খালি আনুন, আর মোট কত মিনিট লেখা বন্ধ ছিল মাপুন।

---

[⬅ পূর্ববর্তী: Backup ৩](21-backup-automation.md) | [Course home](README.md) | [পরবর্তী: Migration ২ ➡](23-schema-migrations.md)
