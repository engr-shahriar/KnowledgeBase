# Module 16: Index ও EXPLAIN: ধীর query কে দ্রুত করা

[⬅ পূর্ববর্তী: InnoDB](15-transactions-locks-deadlocks.md) | [Course home](README.md) | [পরবর্তী: Performance ➡](17-slow-queries-and-tuning.md)

**Level:** Intermediate → Advanced · **সময়:** ১ ঘণ্টা ১৫ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি EXPLAIN পড়ে ঠিক index বসাতে পারবেন, আর লাভ মাপতে পারবেন।

## 16.1 Index মানে বইয়ের শেষের সূচি

৫০০ পাতার বইয়ে "ইলিশ" খুঁজতে সব পাতা উল্টাবেন, নাকি শেষের সূচি দেখে সোজা ৩১২ পাতায় যাবেন? Index সেই সূচি।

![B-tree index](images/btree.svg)

দুই লাখ row বানাই:

```bash
cd ~/labs && sudo mysql < shop-big.sql
```

Index ছাড়া:

```sql
EXPLAIN ANALYZE SELECT * FROM big_orders WHERE customer_id = 42\G
```

ফল:

```text
*************************** 1. row ***************************
EXPLAIN: -> Filter: (big_orders.customer_id = 42)  (cost=20141 rows=19941) (actual time=1.18..45 rows=20 loops=1)
    -> Table scan on big_orders  (cost=20141 rows=199409) (actual time=0.112..37.1 rows=200000 loops=1)
```

`Table scan`, `rows=200000`: ২০টা row-র জন্য দুই লাখ পড়ল। এবার index:

```sql
CREATE INDEX idx_customer ON big_orders (customer_id);
EXPLAIN ANALYZE SELECT * FROM big_orders WHERE customer_id = 42\G
```

ফল:

```text
*************************** 1. row ***************************
EXPLAIN: -> Index lookup on big_orders using idx_customer (customer_id=42)  (cost=7 rows=20) (actual time=0.043..0.0706 rows=20 loops=1)
```

`actual time`-এর তফাত দেখুন: শত গুণ।

## 16.2 EXPLAIN পড়া

```sql
EXPLAIN SELECT id, amount FROM big_orders WHERE customer_id = 42 AND status = 'paid'\G
```

ফল:

```text
*************************** 1. row ***************************
           id: 1
  select_type: SIMPLE
        table: big_orders
   partitions: NULL
         type: ref
possible_keys: idx_customer
          key: idx_customer
      key_len: 4
          ref: const
         rows: 20
     filtered: 10.00
        Extra: Using where
```

| ঘর | দেখবেন |
|---|---|
| `type` | নিচের তালিকা, সবচেয়ে জরুরি |
| `key` | কোন index নিল। `NULL` মানে নেয়নি |
| `rows` | আন্দাজে কত row পড়বে। যত কম তত ভালো |
| `Extra` | `Using filesort`, `Using temporary` থাকলে ভাবুন; `Using index` খুব ভালো |

`type`, ভালো থেকে খারাপ:

| type | মানে |
|---|---|
| `const`, `eq_ref` | ঠিক একটা row |
| `ref` | index দিয়ে কয়েকটা |
| `range` | index-এর একটা অংশ (`BETWEEN`, `>`) |
| `index` | পুরো index পড়া |
| `ALL` | 🔴 পুরো table পড়া |

- `EXPLAIN`: পরিকল্পনা, query **চলে না**।
- `EXPLAIN ANALYZE`: query **সত্যি চলে**, আসল সময় দেখায়।

## 16.3 একসাথে কয়েকটা column: ক্রমটাই আসল

Phonebook সাজানো পদবি, তারপর নাম দিয়ে। পদবি জানলে দ্রুত। শুধু নাম জানলে সূচি বেকার। একে বলে **leftmost prefix**।

`INDEX (status, customer_id, created_at)` দিয়ে:

| WHERE | Index চলে? |
|---|---|
| `status = ?` | ✅ |
| `status = ? AND customer_id = ?` | ✅ |
| `customer_id = ?` | ❌ বাঁ দিকেরটা নেই |

**ক্রমের নিয়ম:** আগে `=` ওয়ালা, তারপর `ORDER BY`, শেষে range (`>`, `BETWEEN`)।

```sql
CREATE INDEX idx_cust_created ON big_orders (customer_id, created_at);
EXPLAIN ANALYZE SELECT id, created_at FROM big_orders WHERE customer_id = 42 ORDER BY created_at DESC LIMIT 5\G
```

ফল:

```text
*************************** 1. row ***************************
EXPLAIN: -> Limit: 5 row(s)  (cost=3.03 rows=5) (actual time=0.0131..0.0143 rows=5 loops=1)
    -> Covering index lookup on big_orders using idx_cust_created (customer_id=42) (reverse)  (cost=3.03 rows=20) (actual time=0.0121..0.013 rows=5 lo
```

আলাদা করে সাজাতে হলো না, কারণ index আগেই সাজানো। আর যা চাইলাম সব index-এই আছে, তাই table-এ যেতেও হয়নি: এর নাম **covering index**।

## 16.4 যেসব লেখা index নষ্ট করে

| ❌ ধীর | ✅ দ্রুত |
|---|---|
| `WHERE YEAR(created_at) = 2026` | `WHERE created_at >= '2026-01-01' AND created_at < '2027-01-01'` |
| `WHERE phone = 1711000001` (লেখার column-এ সংখ্যা) | `WHERE phone = '01711000001'` |
| `WHERE name LIKE '%rahim%'` | `LIKE 'rahim%'`, বা FULLTEXT index |
| `SELECT *` | শুধু দরকারি column |
| `LIMIT 20 OFFSET 100000` | `WHERE id > <শেষ id> ORDER BY id LIMIT 20` |

প্রথমটার প্রমাণ:

```sql
CREATE INDEX idx_created ON big_orders (created_at);
EXPLAIN SELECT COUNT(*) FROM big_orders WHERE DATE(created_at) = '2025-06-01'\G
EXPLAIN SELECT COUNT(*) FROM big_orders WHERE created_at >= '2025-06-01' AND created_at < '2025-06-02'\G
```

ফল:

```text
*************************** 1. row ***************************
           id: 1
  select_type: SIMPLE
        table: big_orders
   partitions: NULL
         type: index
possible_keys: NULL
          key: idx_created
      key_len: 5
          ref: NULL
         rows: 199409
     filtered: 100.00
        Extra: Using where; Using index
*************************** 1. row ***************************
           id: 1
  select_type: SIMPLE
        table: big_orders
   partitions: NULL
         type: range
possible_keys: idx_cust_created,idx_created
          key: idx_created
      key_len: 5
          ref: NULL
         rows: 288
     filtered: 100.00
        Extra: Using where; Using index
```

`rows` মেলান। Function ছাড়া উপায় না থাকলে functional index: `CREATE INDEX i ON t ((LOWER(email)));`

## 16.5 বেশি index-ও খারাপ

প্রতিটা `INSERT`-এ সব index-ও লিখতে হয়, আর disk ও RAM খায়। অপ্রয়োজনীয় খুঁজুন:

```sql
SELECT table_name, redundant_index_name, dominant_index_name FROM sys.schema_redundant_indexes WHERE table_schema = 'shop';
SELECT object_name, index_name FROM sys.schema_unused_indexes WHERE object_schema = 'shop';
```

ফল:

```text
+------------+----------------------+---------------------+
| table_name | redundant_index_name | dominant_index_name |
+------------+----------------------+---------------------+
| big_orders | idx_customer         | idx_cust_created    |
+------------+----------------------+---------------------+
+-------------+--------------------+
| object_name | index_name         |
+-------------+--------------------+
| big_orders  | idx_created        |
| big_orders  | idx_cust_created   |
| big_orders  | idx_customer       |
| order_items | fk_items_product   |
| orders      | fk_orders_customer |
+-------------+--------------------+
```

⚠️ `unused` মানে **server চালুর পর থেকে** ব্যবহার হয়নি। মাসের শেষের report-এর index-ও এখানে আসতে পারে। তাই মোছার আগে **লুকিয়ে** দেখুন:

```sql
ALTER TABLE big_orders ALTER INDEX idx_customer INVISIBLE;
-- কয়েক দিন দেখুন। সমস্যা হলে মুহূর্তে: ALTER INDEX idx_customer VISIBLE
ALTER TABLE big_orders DROP INDEX idx_customer;
```

## 16.6 বিশেষ index

| ধরন | কখন |
|---|---|
| `UNIQUE` | দুবার চলবে না, সাথে দ্রুত |
| `FULLTEXT` | লেখার ভেতরে শব্দ। বাংলার জন্য `WITH PARSER ngram` দিয়ে পরীক্ষা করুন |
| `INDEX (created_at DESC)` | মিশ্র ক্রমের `ORDER BY` |
| Prefix: `INDEX (url(50))` | লম্বা লেখা |

## ✅ Checkpoint

1. `type: ALL` মানে কী?
2. `INDEX (a, b)` কি `WHERE b = 5`-এ কাজে লাগে?
3. `EXPLAIN` আর `EXPLAIN ANALYZE`-এর তফাত?

**উত্তর:** ১) পুরো table পড়া। ২) সাধারণত না। ৩) প্রথমটা শুধু পরিকল্পনা, দ্বিতীয়টা সত্যি চালায়।

## 🧪 Practice

`status = 'cancelled'` আর ২০২৬-এর order খোঁজার query লিখুন। Index ছাড়া ও সহ সময় মাপুন। `(status, created_at)` আর `(created_at, status)` দুটোই বানিয়ে দেখুন কোনটা জেতে, কেন।

---

[⬅ পূর্ববর্তী: InnoDB](15-transactions-locks-deadlocks.md) | [Course home](README.md) | [পরবর্তী: Performance ➡](17-slow-queries-and-tuning.md)
