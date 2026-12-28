# Module 15: InnoDB: Transaction, Lock ও Deadlock

[⬅ পূর্ববর্তী: Security](14-security-remote-tls.md) | [Course home](README.md) | [পরবর্তী: Index ও EXPLAIN ➡](16-indexes-and-explain.md)

**Level:** Intermediate → Advanced · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি বুঝবেন কেন query আটকে থাকে, কে আটকেছে, আর কীভাবে ছাড়াবেন।

## 15.1 Transaction: হয় সব, নয় কিছুই না

রহিম করিমকে ৫০০ টাকা পাঠাল। দুটো কাজ: রহিমের কমানো, করিমের বাড়ানো। মাঝখানে বিদ্যুৎ গেলে? **Transaction** নিশ্চিত করে দুটোই হবে, নয়তো একটাও না।

```sql
CREATE TABLE wallet (id INT PRIMARY KEY, name VARCHAR(50), balance DECIMAL(10,2), CHECK (balance >= 0));
INSERT INTO wallet VALUES (1, 'রহিম', 1000), (2, 'করিম', 200);
START TRANSACTION;
UPDATE wallet SET balance = balance - 500 WHERE id = 1;
UPDATE wallet SET balance = balance + 500 WHERE id = 2;
COMMIT;
SELECT * FROM wallet;
```

ফল:

```text
+----+--------------+---------+
| id | name         | balance |
+----+--------------+---------+
|  1 | রহিম         |  500.00 |
|  2 | করিম         |  700.00 |
+----+--------------+---------+
```

| ACID | সহজ কথায় |
|---|---|
| **A**tomicity | হয় সব, নয় কিছুই না |
| **C**onsistency | নিয়ম (CHECK, foreign key) ভাঙবে না |
| **I**solation | একজনের আধা কাজ আরেকজন দেখবে না |
| **D**urability | `COMMIT` বললে বিদ্যুৎ গেলেও থাকবে |

`START TRANSACTION` ছাড়া প্রতিটা command নিজেই একটা transaction (`autocommit`)।

⚠️ `CREATE`, `ALTER`, `DROP` transaction-এর ভেতরে দিলে **আগের সব নিজে নিজে COMMIT হয়ে যায়**, `ROLLBACK` চলে না।

## 15.2 Isolation level

| Level | কী দেখবেন |
|---|---|
| `READ UNCOMMITTED` | অন্যের আধা কাজও। প্রায় কখনো নয় |
| `READ COMMITTED` | প্রতিবার সর্বশেষ commit হওয়া |
| `REPEATABLE READ` | **default**: transaction-এর শুরুতে যা ছিল, পুরো সময় তা-ই |
| `SERIALIZABLE` | একজনের পর একজন, সবচেয়ে ধীর |

```sql
SELECT @@transaction_isolation;
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
```

ফল:

```text
+-------------------------+
| @@transaction_isolation |
+-------------------------+
| REPEATABLE-READ         |
+-------------------------+
```

InnoDB পুরনো কপি **undo**-তে রাখে, তাই পড়তে গিয়ে লেখা আটকায় না। এটাকে MVCC বলে। দাম: একটা transaction ঘণ্টার পর ঘণ্টা খোলা থাকলে undo ফুলতে থাকে, সব ধীর হয়।

## 15.3 Lock: একই row নিয়ে টানাটানি

- সাধারণ `SELECT`: lock নেয় না।
- `UPDATE`, `DELETE`, `SELECT ... FOR UPDATE`: ওই row অন্যদের লেখার জন্য বন্ধ, `COMMIT` পর্যন্ত।
- `WHERE`-এর column-এ **index না থাকলে সব row lock হয়**। এটাই "হঠাৎ সব আটকে গেল"-র বড় কারণ।

ইচ্ছে করে আটকে দেখি:

```bash
sudo mysql shop -e "START TRANSACTION; UPDATE products SET stock = 1 WHERE id = 1; SELECT SLEEP(6); ROLLBACK;" >/dev/null &
sleep 1
sudo mysql shop -e "SET innodb_lock_wait_timeout = 3; UPDATE products SET stock = 2 WHERE id = 1;" 2>&1 &
sleep 1
sudo mysql --table -e "SELECT waiting_pid, waiting_query, blocking_pid, wait_age_secs AS secs, sql_kill_blocking_connection AS fix FROM sys.innodb_lock_waits"
wait
```

ফল:

```text
+-------------+--------------------------------------------+--------------+------+---------+
| waiting_pid | waiting_query                              | blocking_pid | secs | fix     |
+-------------+--------------------------------------------+--------------+------+---------+
|          12 | UPDATE products SET stock = 2 WHERE id = 1 |           11 |    1 | KILL 11 |
+-------------+--------------------------------------------+--------------+------+---------+
ERROR 1205 (HY000) at line 1: Lock wait timeout exceeded; try restarting transaction
```

- `sys.innodb_lock_waits`: কে কাকে আটকেছে, এমনকি **ছাড়ানোর command-ও** লিখে দেয় (`fix`)।
- Error 1205 (`Lock wait timeout exceeded`): অপেক্ষা করে হাল ছেড়েছে। Default ৫০ সেকেন্ড।

## 15.4 ভুলে যাওয়া transaction খোঁজা

```sql
SELECT trx_mysql_thread_id AS pid, trx_started, TIMESTAMPDIFF(SECOND, trx_started, NOW()) AS secs,
       trx_rows_modified AS changed, trx_query
FROM information_schema.innodb_trx ORDER BY trx_started;
```

`trx_query` NULL অথচ `secs` অনেক? কেউ transaction খুলে ঘুমাচ্ছে। `KILL <pid>;` দিলে তার কাজ rollback হয়। ⚠️ `changed` লাখের ঘরে হলে rollback-ও অনেকক্ষণ নেয়।

## 15.5 Deadlock: দুজন মুখোমুখি

![Deadlock](images/deadlock.svg)

A-র হাতে ১, চায় ২। B-র হাতে ২, চায় ১। কেউ ছাড়বে না। MySQL সাথে সাথে ধরে, একজনকে বাতিল করে (error 1213)।

```bash
t() { sudo mysql shop -e "SET autocommit=0; UPDATE wallet SET balance=balance+1 WHERE id=$1; SELECT SLEEP(1); UPDATE wallet SET balance=balance+1 WHERE id=$2; COMMIT;" 2>&1 | grep ERROR || true; }
t 1 2 & t 2 1 & wait
sudo mysql -e "SHOW ENGINE INNODB STATUS\G" | grep -A3 "LATEST DETECTED DEADLOCK"
```

ফল:

```text
ERROR 1213 (40001) at line 1: Deadlock found when trying to get lock; try restarting transaction
LATEST DETECTED DEADLOCK
------------------------
2026-12-28 18:34:09 140673535416000
*** (1) TRANSACTION:
```

Deadlock মাঝে মাঝে হওয়া **স্বাভাবিক**। করণীয়:

1. App-এ 1213 পেলে পুরো transaction আবার চালান (২-৩ বার)।
2. সব জায়গায় **একই ক্রমে** row ধরুন, যেমন ছোট id আগে।
3. Transaction ছোট রাখুন। ভেতরে API call বা email নয়।
4. `WHERE`-এর column-এ index দিন।

সব deadlock log-এ রাখতে: `SET PERSIST innodb_print_all_deadlocks = ON;`

## 15.6 বিদ্যুৎ গেলে কী হয়

1. `COMMIT` বললেই আগে **redo log**-এ লেখা হয়, আসল table file-এ পরে।
2. হঠাৎ বন্ধ হলে চালুর সময় redo থেকে বাকি লেখা শেষ করে, আধা transaction undo দিয়ে ফেরায়।
3. তাই crash-এর পর `systemctl start mysql` একটু সময় নেয়। **থামাবেন না।**

| Setting | নিরাপদ (default) | দ্রুত কিন্তু |
|---|---|---|
| `innodb_flush_log_at_trx_commit` | `1` | `2`: OS crash-এ শেষ ১ সেকেন্ড হারাতে পারে |
| `sync_binlog` | `1` | `0`: crash-এ binlog-এর শেষ অংশ হারাতে পারে |

## ✅ Checkpoint

1. কে আটকে রেখেছে দেখবেন কোথায়?
2. Deadlock পেলে app কী করবে?
3. Transaction-এর ভেতরে `ALTER TABLE` দিলে কী হয়?

**উত্তর:** ১) `sys.innodb_lock_waits`। ২) আবার চেষ্টা। ৩) আগের সব commit হয়ে যায়।

## 🧪 Practice

দুই terminal-এ হাতে deadlock বানান: প্রথমে A: id 1, B: id 2; তারপর A: id 2, B: id 1।

---

[⬅ পূর্ববর্তী: Security](14-security-remote-tls.md) | [Course home](README.md) | [পরবর্তী: Index ও EXPLAIN ➡](16-indexes-and-explain.md)
