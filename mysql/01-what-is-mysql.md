# Module 01: Database ও MySQL কী: একদম শুরু

[Course home](README.md) | [পরবর্তী: Linux-এ Install ও প্রথম নিরাপত্তা ➡](02-install-on-linux.md)

**Level:** Beginner · **সময়:** ৪০ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি বলতে পারবেন database, table, row, server আর client কী, আর কোন MySQL version ব্যবহার করবেন।

## 1.1 একটা দোকানের খাতা থেকে শুরু

ধরুন আপনার একটা দোকান আছে। একটা খাতায় লেখা customer-দের নাম, আরেকটায় জিনিসের দাম, আরেকটায় কে কী কিনল। খাতা বড় হলে সমস্যা শুরু হয়:

- একটা নাম খুঁজতে পুরো খাতা উল্টাতে হয়।
- দুজন একসাথে একই পাতায় লিখতে পারে না।
- চা পড়ে গেলে সব শেষ।
- যে কেউ খাতা খুলে সব পড়তে পারে।

**Database** হলো গুছিয়ে রাখা খাতার আলমারি, আর **MySQL** হলো সেই আলমারির দায়িত্বে থাকা কর্মচারী। আপনি নিজে আলমারিতে হাত দেন না। কর্মচারীকে বলেন, সে এনে দেয়, লিখে রাখে, আর দেখে আপনার অনুমতি আছে কিনা।

![App থেকে row পর্যন্ত](images/big-picture.svg)

| শব্দ | খাতার ভাষায় | MySQL-এ |
|---|---|---|
| Server | দায়িত্বে থাকা কর্মচারী | `mysqld` নামের program, সবসময় চলে |
| Client | যে কর্মচারীকে কিছু বলে | `mysql` command, আপনার website, phpMyAdmin |
| Database (বা schema) | এক আলমারি | `shop` |
| Table | এক খাতা | `customers` |
| Column | খাতার ঘর | `name`, `phone` |
| Row | এক লাইন লেখা | রহিম উদ্দিন, 01711000001 |
| Query | কর্মচারীকে বলা একটা কথা | `SELECT * FROM customers;` |

💡 MySQL-এ **database আর schema একই জিনিস**। PostgreSQL বা Oracle-এ দুটো আলাদা। তবে "schema" বলতে অনেকে table-গুলোর নকশাও বোঝায়, যেমন "schema change" মানে table-এর গঠন বদলানো।

## 1.2 SQL কী

**SQL** হলো database-এর সাথে কথা বলার ভাষা। পড়তে প্রায় ইংরেজির মতো:

```sql
SELECT name, city FROM customers WHERE city = 'Dhaka';
```

ফল:

```text
+---------------------------------+-------+
| name                            | city  |
+---------------------------------+-------+
| রহিম উদ্দিন                     | Dhaka |
| সালমা বেগম                      | Dhaka |
+---------------------------------+-------+
```

মানে: customers table থেকে name আর city দাও, যাদের city Dhaka।

SQL চার দলে ভাগ করা যায়:

| দল | কাজ | উদাহরণ | Module |
|---|---|---|---|
| DDL | গঠন বানানো ও বদলানো | `CREATE`, `ALTER`, `DROP` | 05, 06, 09 |
| DML | data নিয়ে কাজ | `SELECT`, `INSERT`, `UPDATE`, `DELETE` | 07, 08 |
| DCL | অনুমতি | `GRANT`, `REVOKE` | 12, 13 |
| TCL | কয়েকটা কাজ একসাথে | `COMMIT`, `ROLLBACK` | 15 |

## 1.3 Database Administrator (DBA) কী করে

Developer data ব্যবহার করে। DBA দেখে data যেন **থাকে**, **নিরাপদ থাকে** আর **তাড়াতাড়ি পাওয়া যায়**।

| দায়িত্ব | সহজ কথায় | Module |
|---|---|---|
| Install ও config | কর্মচারী নিয়োগ ও নিয়ম ঠিক করা | 02, 04 |
| User ও permission | কে কোন আলমারি খুলবে | 12, 13, 14 |
| Backup ও restore | খাতার photocopy রাখা, আর ফেরত আনতে পারা | 18 থেকে 21 |
| Migration | এক বাসা থেকে আরেক বাসায় সব নেওয়া | 22, 23, 24 |
| Performance | খোঁজা তাড়াতাড়ি করা | 16, 17 |
| সবসময় চালু রাখা | একজন অসুস্থ হলে আরেকজন | 25, 26 |

মনে রাখুন: সব ভুলের ক্ষমা আছে, **backup না থাকার ক্ষমা নেই**।

## 1.4 কোন version নেবেন

MySQL-এ দুই ধারা আছে:

- **LTS** (Long-Term Support): বছরের পর বছর শুধু ঠিক করা হয়, আচরণ বদলায় না। **আসল কাজে এটাই নিন।**
- **Innovation**: নতুন জিনিস আগে আসে, কিন্তু support পরের release পর্যন্ত। শেখা ও পরীক্ষার জন্য।

ডিসেম্বর ২০২৬-এর অবস্থা:

| Version | ধারা | অবস্থা |
|---|---|---|
| 5.7 | পুরনো | support শেষ (অক্টোবর ২০২৩) |
| 8.0 | পুরনো | support শেষ (এপ্রিল ২০২৬)। Ubuntu 24.04-এর নিজের package Ubuntu আলাদাভাবে patch করে |
| **8.4** | LTS | চালু, ২০৩২ পর্যন্ত। **এই course এটাতেই** |
| 9.7 | LTS | চালু, ২০৩৪ পর্যন্ত। নতুন project-এ নিতে পারেন |
| 26.7, 26.10 | Innovation | বছর.মাস দিয়ে নতুন নামকরণ। Production-এ নয় |

**MariaDB** হলো MySQL থেকে ২০০৯ সালে আলাদা হওয়া একটা ভাই। বেশিরভাগ রোজকার command এক, কিন্তু user, replication ও backup-এ তফাত আছে। একটার data folder অন্যটায় বসাবেন না।

## 1.5 এই course-এর নমুনা দোকান

সব module-এ একটাই database ব্যবহার করব: `shop`।

| Table | কী আছে |
|---|---|
| `customers` | কে কেনে |
| `products` | কী বিক্রি হয়, দাম, কত আছে |
| `orders` | কোন customer কবে order দিল |
| `order_items` | এক order-এ কী কী জিনিস |

## ✅ Checkpoint

1. `mysqld` আর `mysql`-এর তফাত কী?
2. MySQL-এ database আর schema-র তফাত কী?
3. Production-এ LTS না Innovation?

**উত্তর:** ১) `mysqld` server, সবসময় চলে; `mysql` client, আপনি কথা বলেন। ২) কোনো তফাত নেই। ৩) LTS।

## 🧪 Practice

কাগজে আপনার চেনা একটা জায়গার (স্কুল, ফার্মেসি) তিনটা table আঁকুন: নাম, column, আর দুটো নমুনা row। Module 10-এ এটা নিজে ঠিক করবেন।

---

[Course home](README.md) | [পরবর্তী: Linux-এ Install ও প্রথম নিরাপত্তা ➡](02-install-on-linux.md)
