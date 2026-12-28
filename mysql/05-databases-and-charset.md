# Module 05: Database ও Schema: তৈরি, দেখা, মোছা

[⬅ পূর্ববর্তী: Server-এর ভেতর](04-config-files-logs.md) | [Course home](README.md) | [পরবর্তী: Table ও Data Type ➡](06-tables-and-data-types.md)

**Level:** Beginner · **সময়:** ৪৫ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি ঠিক charset দিয়ে database বানাতে, মাপ দেখতে ও নিরাপদে মুছতে পারবেন।

![Server, database, table, column](images/hierarchy.svg)

## 5.1 তৈরি ও ব্যবহার

```sql
CREATE DATABASE library;
CREATE DATABASE IF NOT EXISTS library;
SHOW DATABASES;
SHOW CREATE DATABASE library\G
```

ফল:

```text
+--------------------+
| Database           |
+--------------------+
| information_schema |
| library            |
| mysql              |
| performance_schema |
| shop               |
| sys                |
+--------------------+
*************************** 1. row ***************************
       Database: library
Create Database: CREATE DATABASE `library` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci */ /*!80016 DEFAULT ENCRYPTION='N' */
```

`IF NOT EXISTS`: আগে থাকলে error নয়, শুধু সতর্কতা। Script-এ সবসময় দিন।

`CREATE SCHEMA` লিখলেও একই কাজ হয়।

Install-এর সাথে আসা চারটা, এগুলো মুছবেন না:

| Database | কাজ |
|---|---|
| `mysql` | user, permission, ভেতরের তথ্য |
| `information_schema` | সব table ও column-এর তালিকা, শুধু পড়া যায় |
| `performance_schema` | এখন কী হচ্ছে তার মাপ |
| `sys` | ওপরেরটাই সহজ করে দেখানো |

## 5.2 নামের নিয়ম

- ছোট হাতের অক্ষর ও `_`: `my_shop`। Linux-এ `Shop` আর `shop` **দুটো আলাদা** database, table-এর নামেও তাই।
- ফাঁকা জায়গা, `-`, বাংলা নাম এড়িয়ে চলুন। `my-shop` লিখলে প্রতিবার backtick লাগবে: `` `my-shop` ``।
- নামের ভেতরে `order`, `group`, `key`-এর মতো SQL-এর নিজের শব্দ নয়।

## 5.3 Charset ও Collation: বাংলার জন্য জরুরি

- **Charset**: অক্ষর কীভাবে জমা হয়। সবসময় **`utf8mb4`**। বাংলা, ইংরেজি, emoji সব ধরে।
- **Collation**: তুলনা ও সাজানোর নিয়ম। যেমন `A` আর `a` এক কিনা।

| Collation | মানে |
|---|---|
| `utf8mb4_0900_ai_ci` | MySQL 8-এর default। `ai` = accent এক ধরে, `ci` = বড়-ছোট এক ধরে |
| `utf8mb4_0900_as_cs` | সব আলাদা ধরে |
| `utf8mb4_bin` | byte মিলিয়ে, একদম হুবহু |
| `utf8mb4_unicode_ci` | পুরনো project ও MariaDB-র সাথে মিলতে |

⚠️ পুরনো `utf8` (আসল নাম `utf8mb3`) emoji রাখতে পারে না। নতুন কাজে নেবেন না।

```sql
CREATE DATABASE blog CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
SELECT schema_name, default_character_set_name AS charset, default_collation_name AS collation
FROM information_schema.schemata
WHERE schema_name IN ('shop', 'library', 'blog');
SELECT 'Dhaka' = 'dhaka' AS ci_same, 'Dhaka' = 'dhaka' COLLATE utf8mb4_bin AS bin_same;
```

ফল:

```text
+-------------+---------+--------------------+
| SCHEMA_NAME | charset | collation          |
+-------------+---------+--------------------+
| shop        | utf8mb4 | utf8mb4_0900_ai_ci |
| library     | utf8mb4 | utf8mb4_0900_ai_ci |
| blog        | utf8mb4 | utf8mb4_unicode_ci |
+-------------+---------+--------------------+
+---------+----------+
| ci_same | bin_same |
+---------+----------+
|       1 |        0 |
+---------+----------+
```

বদলানো:

```sql
ALTER DATABASE blog COLLATE utf8mb4_0900_ai_ci;
```

⚠️ এটা শুধু **এর পরে বানানো** table-এ লাগে। পুরনো table বদলানো Module 22-এ।

বাংলা `????` বা `à¦°` দেখালে data নষ্ট নাও হতে পারে, হয়তো শুধু client ভুল charset-এ দেখাচ্ছে। দেখুন: `SHOW VARIABLES LIKE 'character_set%';`

## 5.4 কত বড়, কী কী আছে

রোজ লাগে এমন চারটা query:

```sql
-- প্রতি database কত MB
SELECT table_schema AS db, ROUND(SUM(data_length + index_length)/1024/1024, 2) AS mb, COUNT(*) AS tables_count
FROM information_schema.tables
WHERE table_schema NOT IN ('mysql','sys','information_schema','performance_schema')
GROUP BY table_schema ORDER BY mb DESC;

-- সবচেয়ে বড় table
SELECT table_name, table_rows AS approx_rows, ROUND((data_length + index_length)/1024/1024, 2) AS mb
FROM information_schema.tables WHERE table_schema = 'shop' ORDER BY mb DESC, table_name LIMIT 10;

-- phone নামের column কোথায় কোথায় আছে
SELECT table_schema, table_name, column_type FROM information_schema.columns WHERE column_name = 'phone';

-- কোন table কার সাথে জোড়া
SELECT table_name, column_name, referenced_table_name AS points_to
FROM information_schema.key_column_usage
WHERE table_schema = 'shop' AND referenced_table_name IS NOT NULL;
```

ফল:

```text
+------+------+--------------+
| db   | mb   | tables_count |
+------+------+--------------+
| shop | 0.11 |            4 |
+------+------+--------------+
+-------------+-------------+------+
| TABLE_NAME  | approx_rows | mb   |
+-------------+-------------+------+
| customers   |           5 | 0.03 |
| order_items |           8 | 0.03 |
| orders      |           6 | 0.03 |
| products    |           5 | 0.02 |
+-------------+-------------+------+
+--------------+------------+-------------+
| TABLE_SCHEMA | TABLE_NAME | COLUMN_TYPE |
+--------------+------------+-------------+
| shop         | customers  | varchar(20) |
+--------------+------------+-------------+
+-------------+-------------+-----------+
| TABLE_NAME  | COLUMN_NAME | points_to |
+-------------+-------------+-----------+
| order_items | order_id    | orders    |
| order_items | product_id  | products  |
| orders      | customer_id | customers |
+-------------+-------------+-----------+
```

💡 `table_rows` আন্দাজ, আর এই সংখ্যাগুলো ২৪ ঘণ্টা পর্যন্ত পুরনো হতে পারে। তাজা মান: আগে `SET SESSION information_schema_stats_expiry = 0;`। ঠিক সংখ্যা: `SELECT COUNT(*)`।

## 5.5 মোছা

```sql
DROP DATABASE IF EXISTS blog;
```

⚠️ **কোনো "Are you sure?" নেই, কোনো Recycle Bin নেই।** মোছার আগে তিন ধাপ:

1. `SELECT @@hostname;` দিয়ে দেখুন ঠিক server-এ আছেন কিনা।
2. Backup নিন: `sudo mysqldump --databases blog > blog.sql`
3. তারপর `DROP`।

## 5.6 Database-এর নাম বদলানো

MySQL-এ `RENAME DATABASE` নেই। উপায়: নতুন database বানিয়ে table গুলো সরানো।

```sql
CREATE DATABASE library_new;
CREATE TABLE library.books (id INT PRIMARY KEY, title VARCHAR(100));
RENAME TABLE library.books TO library_new.books;
SHOW TABLES FROM library_new;
DROP DATABASE library;
```

ফল:

```text
+-----------------------+
| Tables_in_library_new |
+-----------------------+
| books                 |
+-----------------------+
```

`RENAME TABLE` মুহূর্তের কাজ, data copy হয় না। তবে view, trigger ও user-এর permission নিজে নিজে সরে না। এগুলো থাকলে dump করে নতুন নামে restore করা সহজ (Module 22)।

## 5.7 শুধু পড়া যাবে এমন করা

Migration-এর সময় কাজে লাগে:

```sql
ALTER DATABASE shop READ ONLY = 1;
INSERT INTO shop.customers (name, phone) VALUES ('Test', '000');
```

```sql
ALTER DATABASE shop READ ONLY = 0;
```

## ✅ Checkpoint

1. বাংলা ও emoji দুটোর জন্য কোন charset?
2. `ALTER DATABASE ... COLLATE` কি পুরনো table বদলায়?
3. `DROP DATABASE`-এর আগে কী কী?

**উত্তর:** ১) `utf8mb4`। ২) না। ৩) hostname দেখা, backup, তারপর drop।

## 🧪 Practice

`school` নামে database বানান, মাপ দেখুন, নাম বদলে `school_bd` করুন, তারপর নিরাপদ তিন ধাপে মুছুন।

---

[⬅ পূর্ববর্তী: Server-এর ভেতর](04-config-files-logs.md) | [Course home](README.md) | [পরবর্তী: Table ও Data Type ➡](06-tables-and-data-types.md)
