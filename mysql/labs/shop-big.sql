-- shop database-এ ২ লাখ row-এর big_orders table: index ও tuning শেখার জন্য
-- চালান: sudo mysql < shop-big.sql   (আগে shop.sql)
USE shop;
DROP TABLE IF EXISTS big_orders;
CREATE TABLE big_orders (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  customer_id INT UNSIGNED NOT NULL,
  status      VARCHAR(10)  NOT NULL,
  amount      DECIMAL(10,2) NOT NULL,
  created_at  DATETIME     NOT NULL,
  note        VARCHAR(100) NOT NULL
);
SET SESSION cte_max_recursion_depth = 200000;
INSERT INTO big_orders (customer_id, status, amount, created_at, note)
WITH RECURSIVE seq AS (SELECT 1 AS n UNION ALL SELECT n + 1 FROM seq WHERE n < 200000)
SELECT 1 + (n * 7919) % 10000,
       ELT(1 + n % 20, 'new','paid','paid','paid','paid','paid','paid','paid','paid','paid',
           'shipped','shipped','shipped','shipped','shipped','shipped','shipped','shipped','shipped','cancelled'),
       100 + (n * 31) % 9900,
       '2025-01-01' + INTERVAL (n * 5) MINUTE,
       CONCAT('order note ', n)
FROM seq;
ANALYZE TABLE big_orders;
