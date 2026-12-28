# Module 12: User তৈরি, Password ও Lock

[⬅ পূর্ববর্তী: View](11-views-procedures-triggers-events.md) | [Course home](README.md) | [পরবর্তী: Permission ➡](13-privileges-and-roles.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি user বানাতে, password-এর নিয়ম বসাতে, বন্ধ করতে ও মুছতে পারবেন।

## 12.1 নাম একা যথেষ্ট নয়: `'user'@'host'`

MySQL-এ পরিচয় দুই ভাগে: **কে** আর **কোথা থেকে**।

![Login-এর দুই দরজা](images/login-doors.svg)

| Account | কোথা থেকে ঢুকবে |
|---|---|
| `'app'@'localhost'` | শুধু এই server থেকে |
| `'app'@'192.168.56.20'` | শুধু ওই IP থেকে |
| `'app'@'192.168.56.%'` | ওই network-এর যে কেউ |
| `'app'@'%'` | পৃথিবীর যেকোনো জায়গা। ⚠️ এড়িয়ে চলুন |

⚠️ `'app'@'localhost'` আর `'app'@'%'` **দুজন আলাদা মানুষ**: আলাদা password, আলাদা permission। "Permission দিলাম, তবু ঢুকছে না"-র সবচেয়ে সাধারণ কারণ এটাই।

দুটোই মিললে বেশি নির্দিষ্টটা জেতে। কোনটায় ঢুকলেন: `SELECT USER(), CURRENT_USER();`

## 12.2 তৈরি ও দেখা

```sql
CREATE USER 'app'@'localhost' IDENTIFIED BY 'Boi-Mela#2026-Dhaka';
CREATE USER 'kamal'@'192.168.56.%' IDENTIFIED BY RANDOM PASSWORD;
SELECT user, host, plugin, account_locked, password_expired FROM mysql.user ORDER BY user;
SHOW CREATE USER 'app'@'localhost'\G
```

ফল:

```text
+-------+--------------+----------------------+-------------+
| user  | host         | generated password   | auth_factor |
+-------+--------------+----------------------+-------------+
| kamal | 192.168.56.% | A/T:9O:t7wlsx%SN-ZoZ |           1 |
+-------+--------------+----------------------+-------------+
+------------------+--------------+-----------------------+----------------+------------------+
| user             | host         | plugin                | account_locked | password_expired |
+------------------+--------------+-----------------------+----------------+------------------+
| app              | localhost    | caching_sha2_password | N              | N                |
| debian-sys-maint | localhost    | auth_socket           | N              | N                |
| kamal            | 192.168.56.% | caching_sha2_password | N              | N                |
| mysql.infoschema | localhost    | caching_sha2_password | Y              | N                |
| mysql.session    | localhost    | caching_sha2_password | Y              | N                |
| mysql.sys        | localhost    | caching_sha2_password | Y              | N                |
| root             | localhost    | auth_socket           | N              | N                |
+------------------+--------------+-----------------------+----------------+------------------+
*************************** 1. row ***************************
CREATE USER for app@localhost: CREATE USER `app`@`localhost` IDENTIFIED WITH 'caching_sha2_password' AS '$A$005$UU@v\Z\'Y59/quz`[<9CHJE1yOxBqiUWQd
```

- `IDENTIFIED BY RANDOM PASSWORD`: MySQL নিজে শক্ত password বানিয়ে **একবার** দেখায়। তখনই নিরাপদ জায়গায় রাখুন।
- নতুন user-এর permission শূন্য (`USAGE`): ঢুকতে পারে, কিছু দেখতে পারে না।

💡 নিজের terminal-এ `CREATE USER ... IDENTIFIED BY` লিখলে `~/.mysql_history`-তে রাখে না, এই ধরনের লাইন client নিজেই বাদ দেয়। কিন্তু `mysql -e "..."` লিখলে shell history-তে থেকে যায়।

## 12.3 Password বদলানো

```sql
ALTER USER 'app'@'localhost' IDENTIFIED BY 'Notun-Boi#2027-Sylhet';
```

নিজেরটা বদলাতে: `ALTER USER USER() IDENTIFIED BY '...';`

### App না থামিয়ে বদলানো: দুই password একসাথে

```sql
ALTER USER 'app'@'localhost' IDENTIFIED BY 'Tritiyo-Boi#2027-Khulna' RETAIN CURRENT PASSWORD;
-- এখন পুরনো ও নতুন দুটোই চলে। App-এর config বদলান, তারপর:
ALTER USER 'app'@'localhost' DISCARD OLD PASSWORD;
```

## 12.4 Password-এর নিয়ম

```sql
INSTALL COMPONENT 'file://component_validate_password';
SHOW VARIABLES LIKE 'validate_password%';
```

ফল:

```text
+-------------------------------------------------+--------+
| Variable_name                                   | Value  |
+-------------------------------------------------+--------+
| validate_password.changed_characters_percentage | 0      |
| validate_password.check_user_name               | ON     |
| validate_password.dictionary_file               |        |
| validate_password.length                        | 8      |
| validate_password.mixed_case_count              | 1      |
| validate_password.number_count                  | 1      |
| validate_password.policy                        | MEDIUM |
| validate_password.special_char_count            | 1      |
+-------------------------------------------------+--------+
```

```sql
CREATE USER 'weak'@'localhost' IDENTIFIED BY '12345';
```

মেয়াদ, পুরনো password আবার না নেওয়া, আর ভুল চেষ্টায় lock:

```sql
ALTER USER 'kamal'@'192.168.56.%'
  PASSWORD EXPIRE INTERVAL 180 DAY
  PASSWORD HISTORY 5
  FAILED_LOGIN_ATTEMPTS 5 PASSWORD_LOCK_TIME 1;
SELECT user, password_lifetime, password_reuse_history, user_attributes FROM mysql.user WHERE user = 'kamal';
```

ফল:

```text
+-------+-------------------+------------------------+----------------------------------------------------------------------------------+
| user  | password_lifetime | password_reuse_history | user_attributes                                                                  |
+-------+-------------------+------------------------+----------------------------------------------------------------------------------+
| kamal |               180 |                      5 | {"Password_locking": {"failed_login_attempts": 5, "password_lock_time_days": 1}} |
+-------+-------------------+------------------------+----------------------------------------------------------------------------------+
```

৫ বার ভুল করলে ১ দিন বন্ধ। ⚠️ App-এর user-এ মেয়াদ দেবেন না, একদিন হঠাৎ site বন্ধ হবে।

## 12.5 বন্ধ, খোলা, নাম বদল, মোছা

```sql
ALTER USER 'kamal'@'192.168.56.%' ACCOUNT LOCK;
ALTER USER 'kamal'@'192.168.56.%' ACCOUNT UNLOCK;
ALTER USER 'kamal'@'192.168.56.%' PASSWORD EXPIRE;
RENAME USER 'kamal'@'192.168.56.%' TO 'kamal'@'localhost';
DROP USER IF EXISTS 'kamal'@'localhost';
SELECT user, host FROM mysql.user WHERE user NOT LIKE 'mysql.%';
```

ফল:

```text
+------------------+-----------+
| user             | host      |
+------------------+-----------+
| app              | localhost |
| debian-sys-maint | localhost |
| root             | localhost |
+------------------+-----------+
```

কেউ চাকরি ছাড়লে: আগে `ACCOUNT LOCK`, এক সপ্তাহ দেখুন কিছু ভাঙে কিনা, তারপর `DROP`।

⚠️ `LOCK` বা `DROP` করলে **এখন ঢুকে থাকা connection কাটে না**। দেখুন ও কাটুন:

```sql
SHOW PROCESSLIST;
KILL 42;
```

⚠️ `DROP USER`-এর আগে দেখুন সে কোনো view বা procedure-এর definer কিনা (Module 11)।

## 12.6 Authentication plugin

| Plugin | কী | অবস্থা |
|---|---|---|
| `caching_sha2_password` | default, শক্ত | ✅ এটাই নিন |
| `auth_socket` | Linux user-এর নামে, password ছাড়া | ✅ server-এর ভেতরের admin ও script |
| `mysql_native_password` | পুরনো, দুর্বল | 8.4-এ default-এ বন্ধ, **9.0 থেকে নেই** |
| `sha256_password` | পুরনো | উঠে যাচ্ছে |

`auth_socket` দিয়ে নিজের Linux account:

```bash
sudo mysql -e "CREATE USER 'shahin'@'localhost' IDENTIFIED WITH auth_socket; GRANT SELECT ON shop.* TO 'shahin'@'localhost';"
mysql -e "SELECT CURRENT_USER()"
```

ফল:

```text
CURRENT_USER()
shahin@localhost
```

Linux user `shahin` password ছাড়াই ঢুকল, অন্য কেউ পারবে না। Backup script-এর জন্য দারুণ।

**"Plugin 'mysql_native_password' is not loaded"** (error 1524) এলে user পুরনো। App-এর driver নতুন করুন, তারপর:

```sql
ALTER USER 'oldapp'@'%' IDENTIFIED WITH caching_sha2_password BY 'নতুন-password';
```

**"Authentication requires secure connection"** (error 2061) এলে client TLS ছাড়া network দিয়ে আসছে। সমাধান TLS চালু করা (Module 14), পুরনো plugin-এ ফেরা নয়।

## 12.7 Access denied (1045): কোথায় খুঁজবেন

1. Message পড়ুন: `Access denied for user 'app'@'web1'`। এই **host**-এর account আছে?
2. `using password: NO` মানে password পাঠানোই হয়নি।
3. `~/.my.cnf`-এ পুরনো password আছে?
4. `SELECT user, host, account_locked FROM mysql.user WHERE user = 'app';`

## ✅ Checkpoint

1. `'a'@'localhost'` আর `'a'@'%'` কি এক?
2. App না থামিয়ে password বদলানো কীভাবে?
3. User lock করলে কি সে সাথে সাথে বেরিয়ে যায়?

**উত্তর:** ১) না। ২) `RETAIN CURRENT PASSWORD`, পরে `DISCARD OLD PASSWORD`। ৩) না, connection `KILL` করতে হয়।

## 🧪 Practice

নিজের Linux নামে `auth_socket` user বানান, আর ৩ বার ভুলে lock হয় এমন একটা `student` user। ইচ্ছে করে ৩ বার ভুল করে error 3955 দেখুন, তারপর `ACCOUNT UNLOCK`।

---

[⬅ পূর্ববর্তী: View](11-views-procedures-triggers-events.md) | [Course home](README.md) | [পরবর্তী: Permission ➡](13-privileges-and-roles.md)
