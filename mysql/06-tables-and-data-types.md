# Module 06: Table ও Data Type

[⬅ পূর্ববর্তী: Database ও Schema](05-databases-and-charset.md) | [Course home](README.md) | [পরবর্তী: Data নিয়ে কাজ ➡](07-insert-select-update-delete.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি ঠিক data type, key ও নিয়ম দিয়ে table বানাতে পারবেন।

## 6.1 একটা table-এর শরীর

![Table-এর অংশ](images/table-anatomy.svg)

```sql
CREATE TABLE suppliers (
  id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  name       VARCHAR(100) NOT NULL,
  phone      VARCHAR(20)  NOT NULL,
  balance    DECIMAL(12,2) NOT NULL DEFAULT 0.00,
  is_active  BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uk_suppliers_phone (phone),
  KEY idx_suppliers_name (name),
  CONSTRAINT chk_balance CHECK (balance >= -100000)
) COMMENT = 'যাদের কাছ থেকে জিনিস কিনি';
DESCRIBE suppliers;
```

ফল:

```text
+------------+---------------+------+-----+-------------------+-----------------------------------------------+
| Field      | Type          | Null | Key | Default           | Extra                                         |
+------------+---------------+------+-----+-------------------+-----------------------------------------------+
| id         | int unsigned  | NO   | PRI | NULL              | auto_increment                                |
| name       | varchar(100)  | NO   | MUL | NULL              |                                               |
| phone      | varchar(20)   | NO   | UNI | NULL              |                                               |
| balance    | decimal(12,2) | NO   |     | 0.00              |                                               |
| is_active  | tinyint(1)    | NO   |     | 1                 |                                               |
| created_at | datetime      | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED                             |
| updated_at | datetime      | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED on update CURRENT_TIMESTAMP |
+------------+---------------+------+-----+-------------------+-----------------------------------------------+
```

| অংশ | মানে |
|---|---|
| `NOT NULL` | খালি রাখা যাবে না |
| `AUTO_INCREMENT` | নিজে নিজে পরের সংখ্যা |
| `DEFAULT` | কিছু না দিলে এটা |
| `PRIMARY KEY` | প্রতি row-এর একমাত্র পরিচয় |
| `UNIQUE KEY` | একই phone দুবার নয় |
| `KEY` | তাড়াতাড়ি খোঁজার index |
| `CHECK` | নিয়ম না মানলে ঢুকতে দেয় না |
| `ON UPDATE CURRENT_TIMESTAMP` | row বদলালে সময় নিজে বদলায় |

## 6.2 কোন data-র কোন type

| কী রাখবেন | Type | ভুল করবেন না |
|---|---|---|
| id, সংখ্যা | `INT UNSIGNED` (৪২৯ কোটি পর্যন্ত), খুব বড় হলে `BIGINT UNSIGNED` | |
| **টাকা** | `DECIMAL(10,2)` | `FLOAT` নয়, পয়সা মেলে না |
| ছোট লেখা | `VARCHAR(100)` | সব জায়গায় `VARCHAR(255)` নয় |
| বড় লেখা | `TEXT` | |
| **Phone** | `VARCHAR(20)` | `INT` নয়: শুরুর 0 হারায় |
| তারিখ | `DATE` | লেখা হিসেবে নয় |
| তারিখ ও সময় | `DATETIME` | |
| হ্যাঁ/না | `BOOLEAN` (আসলে `TINYINT(1)`) | |
| কয়েকটা নির্দিষ্ট মান | `ENUM('new','paid')` | মান ঘন ঘন বদলালে আলাদা table |
| নমনীয় গঠন | `JSON` | যা দিয়ে রোজ খোঁজেন তা JSON-এ নয় |
| ছবি, PDF | disk বা object storage-এ, table-এ শুধু path | `BLOB`-এ রাখলে backup ভারী |
| Password | app-এর hash (bcrypt, argon2), `VARCHAR(255)` | সরাসরি password কখনো নয় |

`FLOAT` কেন নয়, নিজে দেখুন:

```sql
CREATE TEMPORARY TABLE money_test (f FLOAT, d DECIMAL(10,2));
INSERT INTO money_test VALUES (16777217.10, 16777217.10);
SELECT f, d FROM money_test;
```

ফল:

```text
+----------+-------------+
| f        | d           |
+----------+-------------+
| 16777200 | 16777217.10 |
+----------+-------------+
```

### DATETIME না TIMESTAMP

- `DATETIME`: যা লিখলেন তা-ই থাকে। ৯৯৯৯ সাল পর্যন্ত।
- `TIMESTAMP`: ভেতরে UTC-তে রাখে, দেখানোর সময় `time_zone` অনুযায়ী বদলায়। **২০৩৮ সালে শেষ।**

সহজ নিয়ম: `DATETIME` নিন, আর app থেকে সবসময় UTC লিখুন।

## 6.3 Primary key: প্রতিটা table-এ চাই

InnoDB data-কে primary key-র ক্রমে সাজিয়ে রাখে। Key না থাকলে replication ধীর হয়, আর InnoDB Cluster চলেই না। Server-কে দিয়ে বাধ্য করান:

```sql
SET SESSION sql_require_primary_key = ON;
CREATE TABLE bad_table (name VARCHAR(50));
```

UUID লাগলে `UUID()` লেখা হিসেবে নয়, `BINARY(16)` ও `UUID_TO_BIN(UUID(), 1)`:

```sql
CREATE TABLE tokens (
  id BINARY(16) NOT NULL DEFAULT (UUID_TO_BIN(UUID(), 1)) PRIMARY KEY,
  label VARCHAR(50) NOT NULL
);
INSERT INTO tokens (label) VALUES ('প্রথম');
SELECT LENGTH(id) AS bytes, label FROM tokens;
```

ফল:

```text
+-------+-----------------+
| bytes | label           |
+-------+-----------------+
|    16 | প্রথম           |
+-------+-----------------+
```

## 6.4 Foreign key: সম্পর্কের পাহারা

`orders.customer_id` এমন customer-কে দেখাতে পারবে না যে নেই:

```sql
INSERT INTO orders (customer_id) VALUES (999);
```

Parent মুছলে child-এর কী হবে:

| নিয়ম | কী হয় | কখন |
|---|---|---|
| `RESTRICT` (default) | মুছতে দেয় না | টাকা, order: প্রায় সবসময় |
| `CASCADE` | child-ও মুছে যায় | order মুছলে তার item |
| `SET NULL` | child-এর ঘর NULL | লেখক গেলেও post থাকুক |

## 6.5 Generated column: হিসাব করা ঘর

```sql
CREATE TABLE invoice (
  id INT AUTO_INCREMENT PRIMARY KEY,
  qty INT NOT NULL,
  price DECIMAL(10,2) NOT NULL,
  total DECIMAL(12,2) GENERATED ALWAYS AS (qty * price) STORED
);
INSERT INTO invoice (qty, price) VALUES (3, 250.00);
SELECT * FROM invoice;
```

ফল:

```text
+----+-----+--------+--------+
| id | qty | price  | total  |
+----+-----+--------+--------+
|  1 |   3 | 250.00 | 750.00 |
+----+-----+--------+--------+
```

`STORED` = disk-এ রাখে, `VIRTUAL` = পড়ার সময় হিসাব করে।

JSON column-এর ভেতরের মান `->>` দিয়ে:

```sql
CREATE TABLE specs (product_id INT PRIMARY KEY, data JSON NOT NULL);
INSERT INTO specs VALUES (3, '{"size": 24, "color": "black"}');
SELECT product_id, data->>'$.color' AS color FROM specs WHERE data->>'$.size' = '24';
```

ফল:

```text
+------------+-------+
| product_id | color |
+------------+-------+
|          3 | black |
+------------+-------+
```

## 6.6 দেখা, নকল, খালি, মোছা

```sql
CREATE TABLE products_copy LIKE products;
INSERT INTO products_copy SELECT * FROM products;
SELECT COUNT(*) FROM products_copy;
TRUNCATE TABLE products_copy;
SELECT COUNT(*) FROM products_copy;
RENAME TABLE products_copy TO products_old;
DROP TABLE IF EXISTS products_old;
```

ফল:

```text
+----------+
| COUNT(*) |
+----------+
|        5 |
+----------+
+----------+
| COUNT(*) |
+----------+
|        0 |
+----------+
```

| Command | কী মোছে | ফেরত আসে? |
|---|---|---|
| `DELETE FROM t` | row, একটা একটা করে | transaction-এর ভেতরে `ROLLBACK` করা যায় |
| `TRUNCATE TABLE t` | সব row, মুহূর্তে | না |
| `DROP TABLE t` | table-সহ সব | না |

⚠️ `CREATE TABLE ... LIKE` column ও index আনে, **foreign key আনে না**। `CREATE TABLE x AS SELECT` index-ও আনে না।

## ✅ Checkpoint

1. দাম রাখতে কোন type?
2. Phone কেন `INT` নয়?
3. `TRUNCATE` আর `DROP`-এর তফাত?

**উত্তর:** ১) `DECIMAL`। ২) শুরুর 0 আর `+880` হারায়। ৩) `TRUNCATE` খালি করে, table থাকে; `DROP` পুরোটা মোছে।

## 🧪 Practice

`employees` table বানান: নাম, phone (unique), বেতন (ঋণাত্মক হবে না), যোগদানের তারিখ, active কিনা। তারপর একটা ভুল row দিয়ে প্রতিটা নিয়ম পরীক্ষা করুন।

---

[⬅ পূর্ববর্তী: Database ও Schema](05-databases-and-charset.md) | [Course home](README.md) | [পরবর্তী: Data নিয়ে কাজ ➡](07-insert-select-update-delete.md)
