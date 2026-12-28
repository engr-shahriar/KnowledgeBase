-- shop: পুরো course-এর নমুনা database (ছোট একটা online দোকান)
-- চালান: sudo mysql < shop.sql
-- ⚠️ আগের shop database থাকলে মুছে নতুন করে বানায়।
DROP DATABASE IF EXISTS shop;
CREATE DATABASE shop CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE shop;

CREATE TABLE customers (
  id         INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  name       VARCHAR(100) NOT NULL,
  phone      VARCHAR(20)  NOT NULL UNIQUE,
  city       VARCHAR(50)  NOT NULL DEFAULT 'Dhaka',
  created_at DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE products (
  id    INT UNSIGNED  NOT NULL AUTO_INCREMENT PRIMARY KEY,
  name  VARCHAR(100)  NOT NULL,
  price DECIMAL(10,2) NOT NULL,
  stock INT           NOT NULL DEFAULT 0,
  CHECK (price >= 0),
  CHECK (stock >= 0)
);

CREATE TABLE orders (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  customer_id INT UNSIGNED NOT NULL,
  status      ENUM('new','paid','shipped','cancelled') NOT NULL DEFAULT 'new',
  created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers(id)
);

CREATE TABLE order_items (
  order_id   INT UNSIGNED  NOT NULL,
  product_id INT UNSIGNED  NOT NULL,
  qty        INT UNSIGNED  NOT NULL DEFAULT 1,
  price      DECIMAL(10,2) NOT NULL,
  PRIMARY KEY (order_id, product_id),
  CONSTRAINT fk_items_order   FOREIGN KEY (order_id)   REFERENCES orders(id) ON DELETE CASCADE,
  CONSTRAINT fk_items_product FOREIGN KEY (product_id) REFERENCES products(id)
);

INSERT INTO customers (name, phone, city, created_at) VALUES
  ('রহিম উদ্দিন', '01711000001', 'Dhaka',      '2026-01-05 10:00:00'),
  ('করিম শেখ',   '01711000002', 'Chattogram', '2026-02-10 11:30:00'),
  ('সালমা বেগম',  '01711000003', 'Dhaka',      '2026-03-15 09:15:00'),
  ('নাদিয়া ইসলাম', '01711000004', 'Sylhet',     '2026-04-20 18:45:00'),
  ('জামাল হোসেন', '01711000005', 'Khulna',     '2026-05-25 14:20:00');

INSERT INTO products (name, price, stock) VALUES
  ('Keyboard', 1200.00, 50),
  ('Mouse',     600.00, 80),
  ('Monitor', 15500.00, 12),
  ('USB Cable', 250.00, 200),
  ('Webcam',   3200.00, 0);

INSERT INTO orders (customer_id, status, created_at) VALUES
  (1, 'paid',      '2026-06-01 10:05:00'),
  (1, 'shipped',   '2026-06-15 12:00:00'),
  (2, 'paid',      '2026-07-02 16:40:00'),
  (3, 'cancelled', '2026-07-20 09:00:00'),
  (3, 'new',       '2026-08-11 20:10:00'),
  (4, 'shipped',   '2026-09-03 13:25:00');

INSERT INTO order_items (order_id, product_id, qty, price) VALUES
  (1, 1, 1, 1200.00), (1, 2, 1, 600.00),
  (2, 3, 1, 15500.00),
  (3, 4, 5, 250.00), (3, 2, 2, 600.00),
  (4, 3, 1, 15500.00),
  (5, 1, 2, 1200.00),
  (6, 4, 10, 250.00);
