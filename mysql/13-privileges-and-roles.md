# Module 13: Permission: GRANT, REVOKE ও Role

[⬅ পূর্ববর্তী: User তৈরি](12-users-and-passwords.md) | [Course home](README.md) | [পরবর্তী: Security ➡](14-security-remote-tls.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি প্রতিটা user-কে ঠিক যতটুকু দরকার ততটুকু ক্ষমতা দিতে, দেখতে ও তুলে নিতে পারবেন।

## 13.1 চার তলা বাড়ি

![Permission-এর চার তলা](images/priv-levels.svg)

| তলা | লেখা | মানে |
|---|---|---|
| Global | `ON *.*` | সব database। শুধু admin-এর |
| Database | `ON shop.*` | shop-এর সব table |
| Table | `ON shop.orders` | এক table |
| Column | `SELECT (name, city) ON shop.customers` | কয়েকটা column |

ওপরের তলার চাবি নিচের সব দরজা খোলে। তাই **সবচেয়ে নিচের যে তলায় কাজ চলে সেটাই দিন**।

## 13.2 দেওয়া, দেখা, তোলা

```sql
CREATE USER 'app'@'localhost' IDENTIFIED BY 'Boi-Mela#2026-Dhaka';
GRANT SELECT, INSERT, UPDATE, DELETE ON shop.* TO 'app'@'localhost';
SHOW GRANTS FOR 'app'@'localhost';
REVOKE DELETE ON shop.* FROM 'app'@'localhost';
SHOW GRANTS FOR 'app'@'localhost';
```

ফল:

```text
+-----------------------------------------------------------------------+
| Grants for app@localhost                                              |
+-----------------------------------------------------------------------+
| GRANT USAGE ON *.* TO `app`@`localhost`                               |
| GRANT SELECT, INSERT, UPDATE, DELETE ON `shop`.* TO `app`@`localhost` |
+-----------------------------------------------------------------------+
+---------------------------------------------------------------+
| Grants for app@localhost                                      |
+---------------------------------------------------------------+
| GRANT USAGE ON *.* TO `app`@`localhost`                       |
| GRANT SELECT, INSERT, UPDATE ON `shop`.* TO `app`@`localhost` |
+---------------------------------------------------------------+
```

| ভুল ধারণা | সত্যি |
|---|---|
| `GRANT`-এর পরে `FLUSH PRIVILEGES` লাগে | লাগে না। শুধু `mysql.user` হাতে বদলালে লাগত, সেটা করবেনই না। 9.2 থেকে command-টা deprecated |
| `GRANT ... IDENTIFIED BY` | 8.0 থেকে নেই। আগে `CREATE USER`, পরে `GRANT` |
| `ALL PRIVILEGES` দিলে ঝামেলা কম | app hack হলে সব table মুছে দিতে পারবে |

Database স্তরের `GRANT` চালু connection-এ পরের `USE` থেকে, আর global স্তরেরটা **নতুন connection** থেকে কার্যকর হয়।

## 13.3 কোন ক্ষমতা কী করে

| Privilege | কাজ | কাকে |
|---|---|---|
| `SELECT` | পড়া | report, app |
| `INSERT, UPDATE, DELETE` | data বদল | app |
| `CREATE, ALTER, DROP, INDEX, REFERENCES` | গঠন বদল | migration user |
| `EXECUTE` | procedure চালানো | app |
| `SHOW VIEW, TRIGGER, EVENT` | dump-এ লাগে | backup |
| `LOCK TABLES, RELOAD, PROCESS` | server-এর কাজ | backup, monitoring |
| `REPLICATION SLAVE` | binlog পড়া | replica |
| `FILE` | server-এর file পড়া-লেখা | ⚠️ প্রায় কাউকে নয় |
| `CREATE USER`, `GRANT OPTION`, `SUPER`, `SYSTEM_USER` | অন্যকে ক্ষমতা | শুধু DBA |

সব দেখতে: `SHOW PRIVILEGES;`

## 13.4 তৈরি ছাঁচ: copy করে নিন

```sql
-- ১. Web app: শুধু data
CREATE USER 'web'@'localhost' IDENTIFIED BY 'Web-Nodi#77-Padma';
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON shop.* TO 'web'@'localhost';

-- ২. Migration: গঠন বদলায়, শুধু deploy-এর সময়
CREATE USER 'migrator'@'localhost' IDENTIFIED BY 'Mig-Nodi#88-Jamuna';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES ON shop.* TO 'migrator'@'localhost';

-- ৩. Report: শুধু পড়া, আর একসাথে সর্বোচ্চ ৫ connection
CREATE USER 'report'@'localhost' IDENTIFIED BY 'Rep-Nodi#99-Meghna' WITH MAX_USER_CONNECTIONS 5;
GRANT SELECT ON shop.* TO 'report'@'localhost';

-- ৪. Backup (mysqldump)
CREATE USER 'backup'@'localhost' IDENTIFIED BY 'Bak-Nodi#11-Surma';
GRANT SELECT, SHOW VIEW, TRIGGER, EVENT, LOCK TABLES, RELOAD, PROCESS, SHOW_ROUTINE, REPLICATION CLIENT ON *.* TO 'backup'@'localhost';

-- ৫. Monitoring
CREATE USER 'monitor'@'localhost' IDENTIFIED BY 'Mon-Nodi#22-Tista' WITH MAX_USER_CONNECTIONS 3;
GRANT PROCESS, REPLICATION CLIENT ON *.* TO 'monitor'@'localhost';
GRANT SELECT ON performance_schema.* TO 'monitor'@'localhost';
```

যাচাই, app user হয়ে:

```bash
MYSQL_PWD='Web-Nodi#77-Padma' mysql -u web shop -e "SELECT COUNT(*) FROM orders; DROP TABLE orders;"
```

ফল:

```text
COUNT(*)
6
ERROR 1142 (42000) at line 1: DROP command denied to user 'web'@'localhost' for table 'orders'
```

`SELECT` চলল, `DROP` আটকাল (1142)। **নতুন user বানালে সবসময় এভাবে দুটোই পরীক্ষা করুন:** যা পারার কথা পারে, যা না পারার কথা পারে না।

## 13.5 Column স্তর: phone লুকানো

```sql
CREATE USER 'intern'@'localhost' IDENTIFIED BY 'Int-Nodi#33-Karnafuli';
GRANT SELECT (id, name, city) ON shop.customers TO 'intern'@'localhost';
```

```bash
MYSQL_PWD='Int-Nodi#33-Karnafuli' mysql -u intern shop -e "SELECT name, city FROM customers LIMIT 2; SELECT phone FROM customers;"
```

ফল:

```text
name	city
রহিম উদ্দিন	Dhaka
করিম শেখ	Chattogram
ERROR 1143 (42000) at line 1: SELECT command denied to user 'intern'@'localhost' for column 'phone' in table 'customers'
```

## 13.6 Role: চাবির গোছা

দশজন developer, দশবার একই `GRANT`? **Role** বানান, একবার দিন।

```sql
CREATE ROLE 'shop_read', 'shop_write';
GRANT SELECT ON shop.* TO 'shop_read';
GRANT INSERT, UPDATE, DELETE ON shop.* TO 'shop_write';
CREATE USER 'dev1'@'localhost' IDENTIFIED BY 'Dev-Nodi#44-Rupsa';
GRANT 'shop_read', 'shop_write' TO 'dev1'@'localhost';
SET DEFAULT ROLE ALL TO 'dev1'@'localhost';
SHOW GRANTS FOR 'dev1'@'localhost' USING 'shop_read', 'shop_write';
```

ফল:

```text
+------------------------------------------------------------------------+
| Grants for dev1@localhost                                              |
+------------------------------------------------------------------------+
| GRANT USAGE ON *.* TO `dev1`@`localhost`                               |
| GRANT SELECT, INSERT, UPDATE, DELETE ON `shop`.* TO `dev1`@`localhost` |
| GRANT `shop_read`@`%`,`shop_write`@`%` TO `dev1`@`localhost`           |
+------------------------------------------------------------------------+
```

⚠️ **`SET DEFAULT ROLE` ভুললে role থেকেও কাজ করে না।** User ঢুকে দেখবে কিছুই নেই, তখন `SELECT CURRENT_ROLE();` দেখায় `NONE`। সবার জন্য একবারে: `SET PERSIST activate_all_roles_on_login = ON;`

## 13.7 একটা database বাদে সব

```sql
SET PERSIST partial_revokes = ON;
CREATE USER 'support'@'localhost' IDENTIFIED BY 'Sup-Nodi#55-Teesta';
GRANT SELECT ON *.* TO 'support'@'localhost';
REVOKE SELECT ON mysql.* FROM 'support'@'localhost';
SHOW GRANTS FOR 'support'@'localhost';
```

ফল:

```text
+-------------------------------------------------------+
| Grants for support@localhost                          |
+-------------------------------------------------------+
| GRANT SELECT ON *.* TO `support`@`localhost`          |
| REVOKE SELECT ON `mysql`.* FROM `support`@`localhost` |
+-------------------------------------------------------+
```

⚠️ `partial_revokes` চালু হলে `GRANT ... ON \`shop_%\`.*`-এর `%` আর wildcard থাকে না।

## 13.8 হিসাব নেওয়া: কার হাতে বেশি ক্ষমতা

```sql
-- সব জায়গায় লেখার ক্ষমতা কার
SELECT grantee, GROUP_CONCAT(privilege_type ORDER BY privilege_type) AS privs
FROM information_schema.user_privileges
WHERE privilege_type IN ('SUPER','FILE','CREATE USER','DROP','SHUTDOWN')
  AND grantee NOT LIKE '\'mysql.%'
GROUP BY grantee;
-- shop-এ কার কী
SELECT grantee, GROUP_CONCAT(privilege_type ORDER BY privilege_type) AS privs
FROM information_schema.schema_privileges WHERE table_schema = 'shop' GROUP BY grantee;
```

ফল:

```text
+--------------------------------+--------------------------------------+
| grantee                        | privs                                |
+--------------------------------+--------------------------------------+
| 'debian-sys-maint'@'localhost' | CREATE USER,DROP,FILE,SHUTDOWN,SUPER |
| 'root'@'localhost'             | CREATE USER,DROP,FILE,SHUTDOWN,SUPER |
+--------------------------------+--------------------------------------+
+------------------------+----------------------------------------------------------------+
| grantee                | privs                                                          |
+------------------------+----------------------------------------------------------------+
| 'app'@'localhost'      | INSERT,SELECT,UPDATE                                           |
| 'migrator'@'localhost' | ALTER,CREATE,DELETE,DROP,INDEX,INSERT,REFERENCES,SELECT,UPDATE |
| 'report'@'localhost'   | SELECT                                                         |
| 'shop_read'@'%'        | SELECT                                                         |
| 'shop_write'@'%'       | DELETE,INSERT,UPDATE                                           |
| 'web'@'localhost'      | DELETE,EXECUTE,INSERT,SELECT,UPDATE                            |
+------------------------+----------------------------------------------------------------+
```

প্রতি তিন মাসে একবার চালান। চেনা না গেলে lock করুন।

## ✅ Checkpoint

1. App-কে `ALL PRIVILEGES` কেন নয়?
2. Role দিলেন, তবু কাজ করছে না। কী ভুললেন?
3. `GRANT`-এর পরে `FLUSH PRIVILEGES` লাগে?

**উত্তর:** ১) hack হলে সব যায়। ২) `SET DEFAULT ROLE`। ৩) না।

## 🧪 Practice

`accountant` user বানান: `orders` ও `order_items` পড়তে পারবে, `customers`-এর শুধু নাম দেখবে, কিছু বদলাতে পারবে না। তারপর চারটা query দিয়ে প্রমাণ করুন।

---

[⬅ পূর্ববর্তী: User তৈরি](12-users-and-passwords.md) | [Course home](README.md) | [পরবর্তী: Security ➡](14-security-remote-tls.md)
