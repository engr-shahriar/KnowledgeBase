# Module 10: Schema Design: ভালো নকশা কীভাবে করবেন

[⬅ পূর্ববর্তী: Table বদলানো](09-alter-table-online-ddl.md) | [Course home](README.md) | [পরবর্তী: View ➡](11-views-procedures-triggers-events.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি একটা সাধারণ বর্ণনা থেকে ঠিকঠাক table নকশা করতে পারবেন।

## 10.1 খারাপ নকশা দেখতে কেমন

| order_id | customer | phone | items |
|---|---|---|---|
| 1 | রহিম | 0171... | Keyboard, Mouse |
| 2 | রহিম | 0171... | Monitor |

তিনটা সমস্যা:

- রহিমের phone বদলালে অনেক জায়গায় বদলাতে হবে। একটা বাদ গেলেই গরমিল।
- `items`-এ দুটো জিনিস এক ঘরে। "কত Mouse বিক্রি হলো" বের করা কঠিন।
- শেষ order মুছলে customer-ও হারায়।

## 10.2 তিনটা নিয়ম (Normalization, সহজ কথায়)

1. **এক ঘরে এক তথ্য।** Comma দিয়ে তালিকা নয়। (1NF)
2. **প্রতি row নিজের পুরো key-র কথা বলবে**, key-র আধখানার নয়। (2NF)
3. **এক তথ্য এক জায়গায়।** Customer-এর phone শুধু `customers`-এ। (3NF)

![shop-এর ER diagram](images/er-shop.svg)

## 10.3 তিন রকম সম্পর্ক

| সম্পর্ক | উদাহরণ | কীভাবে |
|---|---|---|
| এক-অনেক | এক customer, অনেক order | "অনেক" দিকে `customer_id` |
| অনেক-অনেক | এক order-এ অনেক product, এক product অনেক order-এ | মাঝে table: `order_items` |
| এক-এক | user ও তার profile | একই primary key দুই table-এ |

অনেক-অনেক-এর নমুনা, product-এ tag:

```sql
CREATE TABLE tags (id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, name VARCHAR(50) NOT NULL UNIQUE);
CREATE TABLE product_tags (
  product_id INT UNSIGNED NOT NULL,
  tag_id     INT UNSIGNED NOT NULL,
  PRIMARY KEY (product_id, tag_id),
  KEY idx_tag (tag_id),
  FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
  FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
);
INSERT INTO tags (name) VALUES ('office'), ('gaming');
INSERT INTO product_tags VALUES (1,1), (1,2), (2,2), (3,1);
SELECT p.name, GROUP_CONCAT(t.name ORDER BY t.name) AS tags
FROM products p JOIN product_tags pt ON pt.product_id = p.id JOIN tags t ON t.id = pt.tag_id
GROUP BY p.id, p.name;
```

ফল:

```text
+----------+---------------+
| name     | tags          |
+----------+---------------+
| Keyboard | gaming,office |
| Mouse    | gaming        |
| Monitor  | office        |
+----------+---------------+
```

## 10.4 কখন ইচ্ছে করে নিয়ম ভাঙবেন

`order_items.price`-এ দাম আবার রাখা হয়েছে কেন? কারণ কাল Keyboard-এর দাম বাড়লে **পুরনো bill বদলানো চলবে না**। এটা একই তথ্য নয়, এটা "সেই দিনের দাম"।

মনে রাখুন: ইতিহাস ধরতে copy ঠিক, অলসতায় copy ভুল।

## 10.5 বর্ণনা থেকে table: পদ্ধতি

> "ক্লিনিকে doctor আছেন, patient আসেন, appointment নেন, doctor prescription লেখেন।"

1. বিশেষ্যগুলো দাগান: doctor, patient, appointment, prescription → table।
2. প্রতিটার গুণ লিখুন → column।
3. "একজনের কয়টা?" জিজ্ঞেস করুন → সম্পর্ক।
4. যা দুবার হওয়া চলবে না → `UNIQUE`।
5. যা দিয়ে খুঁজবেন → index।

```sql
CREATE DATABASE clinic;
USE clinic;
CREATE TABLE doctors  (id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL);
CREATE TABLE patients (id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL, phone VARCHAR(20) NOT NULL);
CREATE TABLE appointments (
  id         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  doctor_id  INT UNSIGNED NOT NULL,
  patient_id INT UNSIGNED NOT NULL,
  starts_at  DATETIME NOT NULL,
  UNIQUE KEY uk_doctor_time (doctor_id, starts_at),
  KEY idx_patient (patient_id, starts_at),
  FOREIGN KEY (doctor_id)  REFERENCES doctors(id),
  FOREIGN KEY (patient_id) REFERENCES patients(id)
);
SHOW TABLES;
```

ফল:

```text
+------------------+
| Tables_in_clinic |
+------------------+
| appointments     |
| doctors          |
| patients         |
+------------------+
```

`uk_doctor_time` একাই আটকে দেয় একই doctor-এর একই সময়ে দুজন।

## 10.6 নকশার checklist

- [ ] প্রতি table-এ `id` primary key
- [ ] নামের এক ধরন: table বহুবচন (`orders`), key `customer_id`
- [ ] টাকা `DECIMAL`, লেখা `utf8mb4`
- [ ] যা বাধ্যতামূলক তা `NOT NULL`
- [ ] `created_at`, আর দরকারে `updated_at`
- [ ] সম্পর্কে foreign key
- [ ] মোছার বদলে "বন্ধ" দরকার হলে `deleted_at DATETIME NULL`
- [ ] নকশার SQL git-এ (Module 23)

ছবি বানাতে: MySQL Workbench-এর Reverse Engineer, বা [dbdiagram.io](https://dbdiagram.io)। আসল data সেখানে দেবেন না, শুধু গঠন।

## ✅ Checkpoint

1. অনেক-অনেক সম্পর্ক কীভাবে রাখবেন?
2. `order_items.price` কি ভুল নকশা?

**উত্তর:** ১) মাঝখানে আরেকটা table। ২) না, বিক্রির দিনের দাম আলাদা তথ্য।

## 🧪 Practice

Module 01-এর কাগজের নকশাটা বের করে 10.6-এর checklist মিলিয়ে ঠিক করুন, তারপর আসল SQL লিখুন।

---

[⬅ পূর্ববর্তী: Table বদলানো](09-alter-table-online-ddl.md) | [Course home](README.md) | [পরবর্তী: View ➡](11-views-procedures-triggers-events.md)
