# Module 08: JOIN, GROUP BY ও Report

[⬅ পূর্ববর্তী: Data নিয়ে কাজ](07-insert-select-update-delete.md) | [Course home](README.md) | [পরবর্তী: Table বদলানো ➡](09-alter-table-online-ddl.md)

**Level:** Beginner → Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি কয়েকটা table জুড়ে আসল report বানাতে পারবেন।

## 8.1 কেন JOIN

`orders`-এ শুধু `customer_id = 1` লেখা, নাম নেই। নাম আছে `customers`-এ। দুই খাতা পাশাপাশি রেখে মেলানোই **JOIN**।

![JOIN-এর ধরন](images/joins.svg)

```sql
SELECT o.id AS order_id, c.name, o.status
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
ORDER BY o.id;
```

ফল:

```text
+----------+---------------------------------------+-----------+
| order_id | name                                  | status    |
+----------+---------------------------------------+-----------+
|        1 | রহিম উদ্দিন                           | paid      |
|        2 | রহিম উদ্দিন                           | shipped   |
|        3 | করিম শেখ                              | paid      |
|        4 | সালমা বেগম                            | cancelled |
|        5 | সালমা বেগম                            | new       |
|        6 | নাদিয়া ইসলাম                         | shipped   |
+----------+---------------------------------------+-----------+
```

- `AS o`: ছোট ডাকনাম।
- `ON`: কোন ঘর কোন ঘরের সাথে মেলে। **`ON` ভুললে** প্রতিটা row প্রতিটার সাথে জোড়া লাগে, লাখ লাখ ভুল row আসে।

## 8.2 LEFT JOIN: যারা মেলেনি তারাও

```sql
SELECT c.name, o.id AS order_id
FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
ORDER BY c.id, o.id;
```

ফল:

```text
+---------------------------------------+----------+
| name                                  | order_id |
+---------------------------------------+----------+
| রহিম উদ্দিন                           |        1 |
| রহিম উদ্দিন                           |        2 |
| করিম শেখ                              |        3 |
| সালমা বেগম                            |        4 |
| সালমা বেগম                            |        5 |
| নাদিয়া ইসলাম                         |        6 |
| জামাল হোসেন                           |     NULL |
+---------------------------------------+----------+
```

যে কখনো order দেয়নি তার পাশে `NULL`। শুধু তাদের চাইলে:

```sql
SELECT c.name FROM customers AS c
LEFT JOIN orders AS o ON o.customer_id = c.id
WHERE o.id IS NULL;
```

ফল:

```text
+---------------------------------+
| name                            |
+---------------------------------+
| জামাল হোসেন                     |
+---------------------------------+
```

⚠️ `LEFT JOIN`-এর ডান দিকের table-এর শর্ত `WHERE`-এ দিলে সেটা আবার সাধারণ `JOIN` হয়ে যায়। শর্ত `ON`-এ দিন।

## 8.3 GROUP BY: গোনা ও যোগ

```sql
SELECT c.name, COUNT(DISTINCT o.id) AS orders_count, SUM(i.qty * i.price) AS total
FROM customers AS c
JOIN orders AS o ON o.customer_id = c.id
JOIN order_items AS i ON i.order_id = o.id
WHERE o.status <> 'cancelled'
GROUP BY c.id, c.name
HAVING total > 1000
ORDER BY total DESC;
```

ফল:

```text
+---------------------------------------+--------------+----------+
| name                                  | orders_count | total    |
+---------------------------------------+--------------+----------+
| রহিম উদ্দিন                           |            2 | 17300.00 |
| নাদিয়া ইসলাম                         |            1 |  2500.00 |
| করিম শেখ                              |            1 |  2450.00 |
| সালমা বেগম                            |            1 |  2400.00 |
+---------------------------------------+--------------+----------+
```

- `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`: দলের হিসাব।
- `WHERE`: দল বানানোর **আগে** ছাঁকে। `HAVING`: **পরে** ছাঁকে।
- `DISTINCT` কেন? এক order-এ দুটো item থাকলে order দুবার গোনা হতো।

Error 1055 (`only_full_group_by`) এলে: `SELECT`-এর প্রতিটা column হয় `GROUP BY`-তে, নয় হিসাবের ভেতরে রাখুন। `sql_mode` বন্ধ করে পালাবেন না।

## 8.4 Subquery ও CTE

গড়ের চেয়ে দামি product:

```sql
SELECT name, price FROM products WHERE price > (SELECT AVG(price) FROM products);
```

ফল:

```text
+---------+----------+
| name    | price    |
+---------+----------+
| Monitor | 15500.00 |
+---------+----------+
```

বড় query ভাগ করতে **CTE** (`WITH`), পড়তে সহজ:

```sql
WITH order_total AS (
  SELECT order_id, SUM(qty * price) AS total FROM order_items GROUP BY order_id
)
SELECT o.id, c.name, t.total
FROM order_total AS t
JOIN orders AS o ON o.id = t.order_id
JOIN customers AS c ON c.id = o.customer_id
WHERE t.total > 2000;
```

ফল:

```text
+----+---------------------------------------+----------+
| id | name                                  | total    |
+----+---------------------------------------+----------+
|  2 | রহিম উদ্দিন                           | 15500.00 |
|  3 | করিম শেখ                              |  2450.00 |
|  4 | সালমা বেগম                            | 15500.00 |
|  5 | সালমা বেগম                            |  2400.00 |
|  6 | নাদিয়া ইসলাম                         |  2500.00 |
+----+---------------------------------------+----------+
```

আছে কিনা দেখতে `EXISTS`:

```sql
SELECT name FROM products AS p
WHERE NOT EXISTS (SELECT 1 FROM order_items AS i WHERE i.product_id = p.id);
```

ফল:

```text
+--------+
| name   |
+--------+
| Webcam |
+--------+
```

## 8.5 Window function: দল না ভেঙে হিসাব

```sql
WITH m AS (
  SELECT DATE_FORMAT(o.created_at, '%Y-%m') AS month, SUM(i.qty * i.price) AS sale
  FROM orders o JOIN order_items i ON i.order_id = o.id
  WHERE o.status <> 'cancelled' GROUP BY month
)
SELECT month, sale,
       SUM(sale) OVER (ORDER BY month) AS running_total,
       RANK() OVER (ORDER BY sale DESC) AS best_rank
FROM m ORDER BY month;
```

ফল:

```text
+---------+----------+---------------+-----------+
| month   | sale     | running_total | best_rank |
+---------+----------+---------------+-----------+
| 2026-06 | 17300.00 |      17300.00 |         1 |
| 2026-07 |  2450.00 |      19750.00 |         3 |
| 2026-08 |  2400.00 |      22150.00 |         4 |
| 2026-09 |  2500.00 |      24650.00 |         2 |
+---------+----------+---------------+-----------+
```

| Function | কাজ |
|---|---|
| `ROW_NUMBER()` | ১, ২, ৩ |
| `RANK()` | সমান হলে একই নম্বর |
| `LAG(x)` | আগের row-র মান |
| `SUM(x) OVER (ORDER BY ...)` | চলমান যোগফল |

## 8.6 UNION: দুই ফল এক করা

```sql
SELECT 'customer' AS kind, COUNT(*) AS total FROM customers
UNION ALL
SELECT 'product', COUNT(*) FROM products;
```

ফল:

```text
+----------+-------+
| kind     | total |
+----------+-------+
| customer |     5 |
| product  |     5 |
+----------+-------+
```

`UNION` একই row বাদ দেয় (একটু ধীর), `UNION ALL` সব রাখে।

## ✅ Checkpoint

1. যে customer কখনো কেনেনি, কোন JOIN?
2. `WHERE` আর `HAVING`-এর তফাত?

**উত্তর:** ১) `LEFT JOIN` আর `WHERE o.id IS NULL`। ২) `WHERE` দলের আগে, `HAVING` পরে।

## 🧪 Practice

প্রতি শহরে মোট কত টাকার বিক্রি (cancelled বাদে), বড় থেকে ছোট। যে শহরে বিক্রি নেই সেটাও 0 দিয়ে দেখান। (ইঙ্গিত: `LEFT JOIN` আর `COALESCE`)

---

[⬅ পূর্ববর্তী: Data নিয়ে কাজ](07-insert-select-update-delete.md) | [Course home](README.md) | [পরবর্তী: Table বদলানো ➡](09-alter-table-online-ddl.md)
