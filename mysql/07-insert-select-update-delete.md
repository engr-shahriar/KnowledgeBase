# Module 07: Data নিয়ে কাজ: INSERT, SELECT, UPDATE, DELETE

[⬅ পূর্ববর্তী: Table ও Data Type](06-tables-and-data-types.md) | [Course home](README.md) | [পরবর্তী: JOIN ➡](08-joins-and-reports.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি data ঢোকাতে, খুঁজতে, আর **নিরাপদে** বদলাতে ও মুছতে পারবেন।

## 7.1 ঢোকানো

```sql
INSERT INTO products (name, price, stock) VALUES ('Headphone', 1800, 25);
SELECT LAST_INSERT_ID();
INSERT INTO products (name, price, stock) VALUES
  ('Speaker', 2500, 10),
  ('Mouse Pad', 150, 100);
SELECT * FROM products WHERE id > 5;
```

ফল:

```text
+------------------+
| LAST_INSERT_ID() |
+------------------+
|                6 |
+------------------+
+----+-----------+---------+-------+
| id | name      | price   | stock |
+----+-----------+---------+-------+
|  6 | Headphone | 1800.00 |    25 |
|  7 | Speaker   | 2500.00 |    10 |
|  8 | Mouse Pad |  150.00 |   100 |
+----+-----------+---------+-------+
```

অনেক row একসাথে দিলে একটা একটার চেয়ে অনেক দ্রুত।

**থাকলে বদলাও, না থাকলে ঢোকাও** (upsert):

```sql
INSERT INTO customers (name, phone, city) VALUES ('রহিম উদ্দিন', '01711000001', 'Gazipur') AS n
ON DUPLICATE KEY UPDATE city = n.city;
SELECT id, name, city FROM customers WHERE phone = '01711000001';
```

ফল:

```text
+----+---------------------------------+---------+
| id | name                            | city    |
+----+---------------------------------+---------+
|  1 | রহিম উদ্দিন                     | Gazipur |
+----+---------------------------------+---------+
```

⚠️ `REPLACE INTO` এড়িয়ে চলুন: সে পুরনো row **মুছে** নতুন ঢোকায়, না দেওয়া column হারায়।

## 7.2 খোঁজা

```sql
SELECT name, price FROM products WHERE price BETWEEN 500 AND 5000 ORDER BY price DESC;
SELECT name FROM customers WHERE city IN ('Dhaka', 'Sylhet');
SELECT name, stock FROM products WHERE name LIKE 'M%';
SELECT DISTINCT city FROM customers;
SELECT id, name FROM products ORDER BY id LIMIT 3 OFFSET 2;
```

ফল:

```text
+-----------+---------+
| name      | price   |
+-----------+---------+
| Webcam    | 3200.00 |
| Speaker   | 2500.00 |
| Headphone | 1800.00 |
| Keyboard  | 1200.00 |
| Mouse     |  600.00 |
+-----------+---------+
+---------------------------------------+
| name                                  |
+---------------------------------------+
| সালমা বেগম                            |
| নাদিয়া ইসলাম                         |
+---------------------------------------+
+-----------+-------+
| name      | stock |
+-----------+-------+
| Mouse     |    80 |
| Monitor   |    12 |
| Mouse Pad |   100 |
+-----------+-------+
+------------+
| city       |
+------------+
| Gazipur    |
| Chattogram |
| Dhaka      |
| Sylhet     |
| Khulna     |
+------------+
+----+-----------+
| id | name      |
+----+-----------+
|  3 | Monitor   |
|  4 | USB Cable |
|  5 | Webcam    |
+----+-----------+
```

| লেখা | মানে |
|---|---|
| `=`, `<>`, `>`, `<=` | সমান, সমান নয়, বড়, ছোট বা সমান |
| `AND`, `OR`, `NOT` | এবং, অথবা, নয়। মেশালে বন্ধনী দিন |
| `LIKE 'M%'` | M দিয়ে শুরু। `%` = যা খুশি, `_` = ঠিক একটা অক্ষর |
| `IS NULL` | খালি। **`= NULL` কখনো কাজ করে না** |
| `ORDER BY x DESC` | বড় থেকে ছোট |
| `LIMIT 3 OFFSET 2` | ২টা বাদ দিয়ে ৩টা |

তারিখ দিয়ে খোঁজার ভালো ও খারাপ উপায়:

```sql
SELECT id, created_at FROM orders
WHERE created_at >= '2026-07-01' AND created_at < '2026-08-01';
```

ফল:

```text
+----+---------------------+
| id | created_at          |
+----+---------------------+
|  3 | 2026-07-02 16:40:00 |
|  4 | 2026-07-20 09:00:00 |
+----+---------------------+
```

`WHERE MONTH(created_at) = 7` লিখলেও ফল আসে, কিন্তু index কাজে লাগে না, তাই বড় table-এ ধীর।

## 7.3 হাতের কাছের function

```sql
SELECT UPPER(city) AS city, LENGTH(name) AS bytes, CHAR_LENGTH(name) AS letters,
       DATE_FORMAT(created_at, '%d-%m-%Y') AS joined,
       DATEDIFF('2026-12-31', created_at) AS days
FROM customers LIMIT 3;
SELECT IFNULL(NULL, 'নেই') AS a, COALESCE(NULL, NULL, 'তৃতীয়') AS b,
       CASE WHEN 0 = 0 THEN 'শেষ' ELSE 'আছে' END AS c;
```

ফল:

```text
+------------+-------+---------+------------+------+
| city       | bytes | letters | joined     | days |
+------------+-------+---------+------------+------+
| GAZIPUR    |    31 |      11 | 05-01-2026 |  360 |
| CHATTOGRAM |    22 |       8 | 10-02-2026 |  324 |
| DHAKA      |    28 |      10 | 15-03-2026 |  291 |
+------------+-------+---------+------------+------+
+-----------+--------------------+-----------+
| a         | b                  | c         |
+-----------+--------------------+-----------+
| নেই       | তৃতীয়             | শেষ       |
+-----------+--------------------+-----------+
```

বাংলার এক অক্ষর ৩ byte, তাই `LENGTH` নয়, `CHAR_LENGTH`।

## 7.4 বদলানো ও মোছা: নিরাপদ পাঁচ ধাপ

সবচেয়ে বেশি দুর্ঘটনা হয় `WHERE` ভুলে।

![নিরাপদ UPDATE](images/safe-change.svg)

```sql
-- ১. আগে SELECT: কারা বদলাবে
SELECT id, name, price FROM products WHERE name = 'Mouse';
-- ২. Transaction শুরু
START TRANSACTION;
-- ৩. একই WHERE দিয়ে বদলানো, ৪. কয়টা বদলাল দেখা
UPDATE products SET price = 650 WHERE name = 'Mouse';
SELECT ROW_COUNT() AS changed_rows;
SELECT id, name, price FROM products;
-- ৫. ঠিক থাকলে COMMIT, ভুল হলে ROLLBACK
COMMIT;
```

ফল:

```text
+----+-------+--------+
| id | name  | price  |
+----+-------+--------+
|  2 | Mouse | 600.00 |
+----+-------+--------+
+--------------+
| changed_rows |
+--------------+
|            1 |
+--------------+
+----+-----------+----------+
| id | name      | price    |
+----+-----------+----------+
|  1 | Keyboard  |  1200.00 |
|  2 | Mouse     |   650.00 |
|  3 | Monitor   | 15500.00 |
|  4 | USB Cable |   250.00 |
|  5 | Webcam    |  3200.00 |
|  6 | Headphone |  1800.00 |
|  7 | Speaker   |  2500.00 |
|  8 | Mouse Pad |   150.00 |
+----+-----------+----------+
```

⚠️ `ROW_COUNT()` দিতে হয় `UPDATE`-এর ঠিক পরেই। মাঝে আর কিছু (এমনকি একটা `--` comment লাইন) থাকলে ভুল 0 দেখায়।

`COMMIT`-এর আগে পর্যন্ত `ROLLBACK;` লিখলে কিছুই হয়নি। তবে দেরি করবেন না: `COMMIT` না করা পর্যন্ত অন্যরা ওই row-তে আটকে থাকে।

`safe-updates` চালু থাকলে (Module 03) `WHERE` ভুললে আটকায়:

```sql
SET SESSION sql_safe_updates = 1;
DELETE FROM order_items;
```

আরেকটা রক্ষাকবচ `LIMIT`:

```sql
DELETE FROM products WHERE stock = 0 AND name = 'Nothing' LIMIT 1;
```

## 7.5 লাখ লাখ row মোছা

এক কোপে ৫০ লাখ row মুছলে table আটকে যায়, undo ফুলে ওঠে, replica পিছিয়ে পড়ে। ছোট ছোট কোপে:

```bash
cd ~/labs && sudo mysql < shop-big.sql
while :; do
  n=$(sudo mysql -BNe "DELETE FROM shop.big_orders WHERE created_at < '2025-06-01' ORDER BY id LIMIT 10000; SELECT ROW_COUNT();")
  echo "মুছলাম: $n"
  [ "$n" -eq 0 ] && break
  sleep 0.2
done
```

নিয়মিত পুরনো data মুছতে হলে partition ভালো: Module 27।

## 7.6 CSV আনা-নেওয়া

বাইরে নেওয়া (`-B` tab দিয়ে আলাদা করে):

```bash
sudo mysql -B -e "SELECT id, name, price FROM shop.products" > products.tsv
head -3 products.tsv
```

ফল:

```text
id	name	price
1	Keyboard	1200.00
2	Mouse	650.00
```

ভেতরে আনা। Server default-এ শুধু একটা folder থেকে পড়ে:

```bash
sudo mysql -BNe "SELECT @@secure_file_priv"
printf 'name,phone,city\nTania,01811000001,Rajshahi\nHasan,01811000002,Barishal\n' > new.csv
sudo install -o mysql -g mysql -m 640 new.csv /var/lib/mysql-files/new.csv
sudo mysql shop <<'EOF'
LOAD DATA INFILE '/var/lib/mysql-files/new.csv' INTO TABLE customers
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(name, phone, city);
SELECT id, name, phone, city FROM customers WHERE phone LIKE '018%';
EOF
```

ফল:

```text
/var/lib/mysql-files/
id	name	phone	city
7	Tania	01811000001	Rajshahi
8	Hasan	01811000002	Barishal
```

- `IGNORE 1 LINES`: মাথার লাইন বাদ।
- Windows-এ বানানো file হলে `'\r\n'`।
- Excel থেকে "CSV UTF-8" হিসেবে save করুন, না হলে বাংলা ভাঙবে।

## ✅ Checkpoint

1. `WHERE city = NULL` কেন ফল দেয় না?
2. `UPDATE`-এর আগে কোন দুটো কাজ?
3. ৫০ লাখ row কীভাবে মুছবেন?

**উত্তর:** ১) `IS NULL` লাগে। ২) একই `WHERE` দিয়ে `SELECT`, আর `START TRANSACTION`। ৩) `LIMIT` দিয়ে ভাগে ভাগে।

## 🧪 Practice

Transaction খুলে সব product-এর দাম ১০% বাড়ান, দেখুন, তারপর `ROLLBACK` দিয়ে ফিরিয়ে আনুন।

---

[⬅ পূর্ববর্তী: Table ও Data Type](06-tables-and-data-types.md) | [Course home](README.md) | [পরবর্তী: JOIN ➡](08-joins-and-reports.md)
