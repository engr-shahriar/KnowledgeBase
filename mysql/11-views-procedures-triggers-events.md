# Module 11: View, Procedure, Trigger ও Event

[⬅ পূর্ববর্তী: Schema Design](10-schema-design.md) | [Course home](README.md) | [পরবর্তী: User তৈরি ➡](12-users-and-passwords.md)

**Level:** Intermediate · **সময়:** ৫০ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি database-এর ভেতরে রাখা ছোট program চিনবেন, বানাতে ও backup-এ ধরতে পারবেন।

| জিনিস | সহজ কথায় | কখন চলে |
|---|---|---|
| View | নাম দেওয়া `SELECT` | যখন পড়েন |
| Procedure | জমানো কয়েকটা command | `CALL` দিলে |
| Function | মান ফেরত দেয় | query-র ভেতরে |
| Trigger | row বদলালে নিজে চলে | `INSERT`, `UPDATE`, `DELETE`-এ |
| Event | ঘড়ি ধরে চলে | cron-এর মতো |

## 11.1 View

```sql
CREATE OR REPLACE SQL SECURITY INVOKER VIEW v_order_summary AS
SELECT o.id AS order_id, c.name, o.status, SUM(i.qty * i.price) AS total
FROM orders o
JOIN customers c ON c.id = o.customer_id
JOIN order_items i ON i.order_id = o.id
GROUP BY o.id, c.name, o.status;
SELECT * FROM v_order_summary WHERE total > 2000;
SHOW FULL TABLES WHERE table_type = 'VIEW';
```

ফল:

```text
+----------+---------------------------------------+-----------+----------+
| order_id | name                                  | status    | total    |
+----------+---------------------------------------+-----------+----------+
|        2 | রহিম উদ্দিন                           | shipped   | 15500.00 |
|        3 | করিম শেখ                              | paid      |  2450.00 |
|        4 | সালমা বেগম                            | cancelled | 15500.00 |
|        5 | সালমা বেগম                            | new       |  2400.00 |
|        6 | নাদিয়া ইসলাম                         | shipped   |  2500.00 |
+----------+---------------------------------------+-----------+----------+
+-----------------+------------+
| Tables_in_shop  | Table_type |
+-----------------+------------+
| v_order_summary | VIEW       |
+-----------------+------------+
```

View নিজে data রাখে না। দুই কাজে লাগে: লম্বা query ছোট করা, আর কাউকে phone না দেখিয়ে শুধু দরকারি column দেখানো।

## 11.2 DEFINER: সবচেয়ে সাধারণ ঝামেলা

View, procedure, trigger ও event-এর একজন **definer** (বানানেওয়ালা) থাকে।

- `SQL SECURITY DEFINER` (default): definer-এর ক্ষমতায় চলে।
- `SQL SECURITY INVOKER`: যে চালাচ্ছে তার ক্ষমতায় চলে।

অন্য server-এ restore করার পর **Error 1449: The user specified as a definer does not exist** মানে ওই user সেখানে নেই। হয় user বানান, নয় definer বদলান। কোথায় কী আছে:

```sql
SELECT 'view' AS kind, table_name AS name, definer FROM information_schema.views WHERE table_schema = 'shop'
UNION ALL
SELECT routine_type, routine_name, definer FROM information_schema.routines WHERE routine_schema = 'shop'
UNION ALL
SELECT 'trigger', trigger_name, definer FROM information_schema.triggers WHERE trigger_schema = 'shop';
```

ফল:

```text
+------+-----------------+----------------+
| kind | name            | DEFINER        |
+------+-----------------+----------------+
| view | v_order_summary | root@localhost |
+------+-----------------+----------------+
```

## 11.3 Stored procedure

```sql
DELIMITER //
CREATE PROCEDURE place_order(IN p_customer INT, IN p_product INT, IN p_qty INT, OUT p_order INT)
BEGIN
  DECLARE v_price DECIMAL(10,2);
  DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;

  START TRANSACTION;
  SELECT price INTO v_price FROM products WHERE id = p_product AND stock >= p_qty FOR UPDATE;
  IF v_price IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough stock';
  END IF;
  INSERT INTO orders (customer_id) VALUES (p_customer);
  SET p_order = LAST_INSERT_ID();
  INSERT INTO order_items VALUES (p_order, p_product, p_qty, v_price);
  UPDATE products SET stock = stock - p_qty WHERE id = p_product;
  COMMIT;
END //
DELIMITER ;
CALL place_order(5, 1, 2, @new_id);
SELECT @new_id AS order_id, stock FROM products WHERE id = 1;
```

ফল:

```text
+----------+-------+
| order_id | stock |
+----------+-------+
|        7 |    48 |
+----------+-------+
```

| অংশ | মানে |
|---|---|
| `DELIMITER //` | procedure-এর ভেতরে `;` আছে, তাই শেষের চিহ্ন সাময়িক বদল |
| `IN` / `OUT` | ভেতরে যায় / বাইরে আসে |
| `EXIT HANDLER` | কোনো error হলে সব ফিরিয়ে নাও |
| `FOR UPDATE` | এই row এখন আমার, অন্যরা অপেক্ষা করো |
| `SIGNAL` | নিজে error দাও |

Stock না থাকলে:

```sql
CALL place_order(5, 5, 1, @x);
```

## 11.4 Function

```sql
CREATE FUNCTION with_vat(p DECIMAL(10,2)) RETURNS DECIMAL(10,2) DETERMINISTIC NO SQL
RETURN ROUND(p * 1.15, 2);
SELECT name, price, with_vat(price) AS price_vat FROM products LIMIT 3;
```

ফল:

```text
+----------+----------+-----------+
| name     | price    | price_vat |
+----------+----------+-----------+
| Keyboard |  1200.00 |   1380.00 |
| Mouse    |   600.00 |    690.00 |
| Monitor  | 15500.00 |  17825.00 |
+----------+----------+-----------+
```

Error 1418 এলে `DETERMINISTIC`, `NO SQL` বা `READS SQL DATA` লেখা বাদ গেছে। Binlog চালু থাকলে এটা লাগে।

## 11.5 Trigger: নিজে নিজে হিসাব রাখা

কে কখন দাম বদলাল:

```sql
CREATE TABLE price_log (
  id INT AUTO_INCREMENT PRIMARY KEY, product_id INT UNSIGNED, old_price DECIMAL(10,2),
  new_price DECIMAL(10,2), changed_by VARCHAR(100), changed_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
DELIMITER //
CREATE TRIGGER trg_price_log AFTER UPDATE ON products FOR EACH ROW
BEGIN
  IF NEW.price <> OLD.price THEN
    INSERT INTO price_log (product_id, old_price, new_price, changed_by)
    VALUES (NEW.id, OLD.price, NEW.price, USER());
  END IF;
END //
DELIMITER ;
UPDATE products SET price = 1300 WHERE id = 1;
SELECT product_id, old_price, new_price, changed_by FROM price_log;
```

ফল:

```text
+------------+-----------+-----------+----------------+
| product_id | old_price | new_price | changed_by     |
+------------+-----------+-----------+----------------+
|          1 |   1200.00 |   1300.00 | root@localhost |
+------------+-----------+-----------+----------------+
```

⚠️ Trigger চোখে দেখা যায় না, তাই "কে এটা বদলাচ্ছে?" খুঁজতে ঘণ্টা যায়। কম ব্যবহার করুন, আর project-এর README-তে লিখে রাখুন।

## 11.6 Event: ভেতরের cron

```sql
CREATE EVENT ev_clean_price_log
ON SCHEDULE EVERY 1 DAY STARTS '2027-01-01 03:00:00'
DO DELETE FROM shop.price_log WHERE changed_at < NOW() - INTERVAL 1 YEAR LIMIT 10000;
SELECT @@event_scheduler;
SELECT event_name, status, interval_value, interval_field FROM information_schema.events WHERE event_schema = 'shop';
```

ফল:

```text
+-------------------+
| @@event_scheduler |
+-------------------+
| ON                |
+-------------------+
+--------------------+---------+----------------+----------------+
| EVENT_NAME         | STATUS  | INTERVAL_VALUE | INTERVAL_FIELD |
+--------------------+---------+----------------+----------------+
| ev_clean_price_log | ENABLED | 1              | DAY            |
+--------------------+---------+----------------+----------------+
```

⚠️ Event ব্যর্থ হলে শুধু error log-এ লেখে, কেউ জানায় না। জরুরি কাজে cron বা systemd timer ভালো।

## 11.7 দেখা, মোছা, backup

```sql
SHOW PROCEDURE STATUS WHERE db = 'shop';
SHOW CREATE PROCEDURE place_order\G
SHOW TRIGGERS;
SHOW EVENTS;
DROP PROCEDURE IF EXISTS place_order;
DROP TRIGGER IF EXISTS trg_price_log;
```

⚠️ `mysqldump` default-এ trigger ধরে, কিন্তু **procedure, function ও event ধরে না**। `--routines --events` দিন (Module 18)।

## ✅ Checkpoint

1. View কি data রাখে?
2. Error 1449 কেন হয়?
3. `mysqldump`-এ কোন দুটো option ভুললে procedure ও event হারায়?

**উত্তর:** ১) না। ২) definer user নেই। ৩) `--routines --events`।

## 🧪 Practice

একটা view বানান যেখানে customer-এর নাম আছে কিন্তু phone-এর শুধু শেষ ৪ সংখ্যা দেখা যায়। (ইঙ্গিত: `CONCAT('*******', RIGHT(phone, 4))`)

---

[⬅ পূর্ববর্তী: Schema Design](10-schema-design.md) | [Course home](README.md) | [পরবর্তী: User তৈরি ➡](12-users-and-passwords.md)
