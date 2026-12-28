# Module 09: Table বদলানো: ALTER TABLE ও বড় Table-এ Online DDL

[⬅ পূর্ববর্তী: JOIN](08-joins-and-reports.md) | [Course home](README.md) | [পরবর্তী: Schema Design ➡](10-schema-design.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি চালু website-এর table বদলাতে পারবেন, site না আটকে।

## 9.1 রোজকার ALTER

```sql
ALTER TABLE customers ADD COLUMN email VARCHAR(190) NULL AFTER phone;
ALTER TABLE customers MODIFY COLUMN email VARCHAR(200) NULL;
ALTER TABLE customers RENAME COLUMN email TO email_address;
ALTER TABLE customers ALTER COLUMN city SET DEFAULT 'Chattogram';
ALTER TABLE customers ADD CONSTRAINT uk_email UNIQUE (email_address);
SHOW CREATE TABLE customers\G
ALTER TABLE customers DROP INDEX uk_email, DROP COLUMN email_address;
```

ফল:

```text
*************************** 1. row ***************************
       Table: customers
Create Table: CREATE TABLE `customers` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `phone` varchar(20) NOT NULL,
  `email_address` varchar(200) DEFAULT NULL,
  `city` varchar(50) NOT NULL DEFAULT 'Chattogram',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `phone` (`phone`),
  UNIQUE KEY `uk_email` (`email_address`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci
```

| লিখুন | কাজ |
|---|---|
| `ADD COLUMN x ... AFTER y` | নতুন column, y-এর পরে |
| `DROP COLUMN x` | column ও তার data মুছে যায় |
| `MODIFY COLUMN x <পুরো নতুন type>` | type বদল |
| `RENAME COLUMN x TO y` | শুধু নাম |
| `CHANGE COLUMN x y <type>` | নাম ও type একসাথে |
| `ADD INDEX name (col)` / `DROP INDEX name` | index |
| `ADD CONSTRAINT ... FOREIGN KEY` | সম্পর্ক |
| `RENAME TO new_name` | table-এর নাম |

⚠️ `MODIFY`-এ যা লিখবেন না তা **হারায়**। `NOT NULL DEFAULT 0` থাকা column-এ শুধু `MODIFY x INT` লিখলে `NOT NULL` ও `DEFAULT` দুটোই যায়। আগে `SHOW CREATE TABLE` দেখে পুরো লাইন copy করুন।

⚠️ নাম বদলানো বা column মোছা মানে পুরনো app code ভাঙা। Live system-এ ধাপে ধাপে: Module 23।

## 9.2 তিনটা পথ: INSTANT, INPLACE, COPY

![ALTER-এর তিন পথ](images/alter-paths.svg)

| পথ | কী করে | সময় |
|---|---|---|
| `INSTANT` | শুধু তালিকায় লেখে | মুহূর্ত, table যত বড়ই হোক |
| `INPLACE` | table চালু রেখে ভেতরে কাজ | বড় হলে লম্বা, কিন্তু পড়া-লেখা চলে |
| `COPY` | পুরো table নকল করে | লম্বা, **লেখা বন্ধ থাকে** |

| কাজ | পথ |
|---|---|
| Column যোগ, মোছা, নাম বদল, default বদল | INSTANT |
| Index যোগ বা মোছা | INPLACE |
| `VARCHAR` একটু বড় করা (২৫৫ byte-এর সীমা না পেরোলে) | INPLACE, মুহূর্ত |
| Type বদল (`INT` → `BIGINT`, `DECIMAL(10,2)` → `DECIMAL(14,2)`), charset বদল | COPY |

**সোনার নিয়ম:** যে পথ চান সেটা লিখে দিন। সম্ভব না হলে MySQL error দেবে, চুপচাপ COPY করে site আটকাবে না।

```sql
ALTER TABLE orders ADD COLUMN note VARCHAR(100) NULL, ALGORITHM=INSTANT;
ALTER TABLE orders ADD INDEX idx_status (status), ALGORITHM=INPLACE, LOCK=NONE;
SHOW INDEX FROM orders;
```

ফল:

```text
+--------+------------+--------------------+--------------+-------------+-----------+-------------+----------+--------+------+------------+---------+-
| Table  | Non_unique | Key_name           | Seq_in_index | Column_name | Collation | Cardinality | Sub_part | Packed | Null | Index_type | Comment | 
+--------+------------+--------------------+--------------+-------------+-----------+-------------+----------+--------+------+------------+---------+-
| orders |          0 | PRIMARY            |            1 | id          | A         |           6 |     NULL |   NULL |      | BTREE      |         | 
| orders |          1 | fk_orders_customer |            1 | customer_id | A         |           4 |     NULL |   NULL |      | BTREE      |         | 
| orders |          1 | idx_status         |            1 | status      | A         |           4 |     NULL |   NULL |      | BTREE      |         | 
+--------+------------+--------------------+--------------+-------------+-----------+-------------+----------+--------+------+------------+---------+-
```

```sql
ALTER TABLE products MODIFY COLUMN price DECIMAL(14,2) NOT NULL, ALGORITHM=INPLACE;
```

ফল:

```text
ERROR 1846 (0A000) at line 1: ALGORITHM=INPLACE is not supported. Reason: Cannot change column type INPLACE. Try ALGORITHM=COPY.
```

এই error ভালো খবর: বিপদ আগেই ধরা পড়ল।

💡 `INSTANT` দিয়ে column যোগ-মোছা ৬৪ বার পর্যন্ত (9.1 থেকে ২৫৫)। শেষ হলে একবার `OPTIMIZE TABLE` বা `ALTER TABLE t FORCE` লাগে।

## 9.3 লুকানো ফাঁদ: metadata lock

`INSTANT`-ও আটকে যেতে পারে। কেউ ওই table-এ খোলা transaction রেখে দিলে `ALTER` অপেক্ষা করে, আর তার **পেছনে সব নতুন query লাইনে দাঁড়ায়**। Site বন্ধ মনে হয়।

তাই ALTER-এর আগে:

```sql
SET SESSION lock_wait_timeout = 5;
ALTER TABLE products ADD COLUMN weight INT NULL, ALGORITHM=INSTANT;
```

৫ সেকেন্ডে lock না পেলে ছেড়ে দেয়, পরে আবার চেষ্টা করুন। কে আটকে রেখেছে:

```sql
SELECT waiting_query, blocking_pid, sql_kill_blocking_connection
FROM sys.schema_table_lock_waits;
```

## 9.4 বড় table: gh-ost ও pt-online-schema-change

COPY লাগবে, table ৫০ GB, site বন্ধ করা যাবে না? এই tool গুলো:

1. নতুন গঠনে খালি table বানায়।
2. অল্প অল্প করে data copy করে।
3. এর মধ্যে আসা বদল নতুনটাতেও লেখে।
4. শেষে এক মুহূর্তে নাম অদলবদল করে।

```bash
sudo apt-get install -y percona-toolkit >/dev/null 2>&1 || true
cd ~/labs && sudo mysql < shop-big.sql >/dev/null
sudo pt-online-schema-change --alter "MODIFY id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT" \
  D=shop,t=big_orders --socket /var/run/mysqld/mysqld.sock --chunk-size 20000 --dry-run
sudo pt-online-schema-change --alter "MODIFY id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT" \
  D=shop,t=big_orders --socket /var/run/mysqld/mysqld.sock --chunk-size 20000 --execute | tail -5
sudo mysql -e "SHOW COLUMNS FROM shop.big_orders LIKE 'id'"
```

ফল:

```text
Operation, tries, wait:
  analyze_table, 10, 1
  copy_rows, 10, 0.25
  create_triggers, 10, 1
  drop_triggers, 10, 1
  swap_tables, 10, 1
  update_foreign_keys, 10, 1
Starting a dry run.  `shop`.`big_orders` will not be altered.  Specify --execute instead of --dry-run to alter the table.
Creating new table...
Created new table shop._big_orders_new OK.
Altering new table...
Altered `shop`.`_big_orders_new` OK.
Not creating triggers because this is a dry run.
Not copying rows because this is a dry run.
Not swapping tables because this is a dry run.
Not dropping old table because this is a dry run.
Not dropping triggers because this is a dry run.
2026-12-28T18:36:23 Dropping new table...
2026-12-28T18:36:23 Dropped new table OK.
Dry run complete.  `shop`.`big_orders` was not altered.
2026-12-28T18:36:25 Dropping old table...
2026-12-28T18:36:25 Dropped old table `shop`.`_big_orders_old` OK.
2026-12-28T18:36:25 Dropping triggers...
2026-12-28T18:36:25 Dropped triggers OK.
Successfully altered `shop`.`big_orders`.
Field	Type	Null	Key	Default	Extra
id	bigint unsigned	NO	PRI	NULL	auto_increment
```

| Tool | কীভাবে বদল ধরে | নোট |
|---|---|---|
| `pt-online-schema-change` | trigger দিয়ে | table-এ আগে থেকে trigger বা foreign key থাকলে সাবধান |
| `gh-ost` | binlog পড়ে | trigger নেই, থামানো যায়। Foreign key চলে না |

আগে সবসময় `--dry-run`, আর disk-এ table-এর সমান ফাঁকা জায়গা।

## 9.5 চলমান ALTER কতদূর

```sql
SELECT event_name, work_completed, work_estimated
FROM performance_schema.events_stages_current;
```

## 9.6 Table-এর যত্ন

```sql
ANALYZE TABLE orders;
CHECK TABLE orders;
```

ফল:

```text
+-------------+---------+----------+----------+
| Table       | Op      | Msg_type | Msg_text |
+-------------+---------+----------+----------+
| shop.orders | analyze | status   | OK       |
+-------------+---------+----------+----------+
+-------------+-------+----------+----------+
| Table       | Op    | Msg_type | Msg_text |
+-------------+-------+----------+----------+
| shop.orders | check | status   | OK       |
+-------------+-------+----------+----------+
```

| Command | কখন |
|---|---|
| `ANALYZE TABLE` | query হঠাৎ ধীর, optimizer ভুল পথ নিচ্ছে |
| `CHECK TABLE` | নষ্ট সন্দেহ হলে |
| `OPTIMIZE TABLE` | অনেক row মোছার পর disk ফেরত পেতে। Table নতুন করে বানায়, তাই রাতে |

`REPAIR TABLE` InnoDB-তে কাজ করে না। সেটা পুরনো MyISAM-এর জন্য।

## ✅ Checkpoint

1. বড় table-এ index যোগের নিরাপদ লেখা কী?
2. `INSTANT` ALTER আটকে গেল কেন?
3. `MODIFY`-এর আগে কী দেখবেন?

**উত্তর:** ১) `ALGORITHM=INPLACE, LOCK=NONE`। ২) কেউ খোলা transaction রেখেছে, metadata lock। ৩) `SHOW CREATE TABLE`।

## 🧪 Practice

দুটো terminal খুলুন। প্রথমটায় `START TRANSACTION; SELECT * FROM orders;` দিয়ে বসে থাকুন। দ্বিতীয়টায় `lock_wait_timeout = 5` দিয়ে ALTER চালান। তারপর প্রথমটায় `COMMIT` দিয়ে আবার চেষ্টা করুন।

---

[⬅ পূর্ববর্তী: JOIN](08-joins-and-reports.md) | [Course home](README.md) | [পরবর্তী: Schema Design ➡](10-schema-design.md)
