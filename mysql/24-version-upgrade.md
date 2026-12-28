# Module 24: Migration ৩: Version Upgrade (8.0 → 8.4 → 9.7)

[⬅ পূর্ববর্তী: Migration ২](23-schema-migrations.md) | [Course home](README.md) | [পরবর্তী: Replication ➡](25-replication.md)

**Level:** Advanced · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি MySQL-এর version নিরাপদে বাড়াতে পারবেন, আর আগে থেকেই জানবেন কী ভাঙবে।

## 24.1 লাফানো যায় না

![Upgrade-এর পথ](images/upgrade-path.svg)

- এক LTS থেকে **ঠিক পরের** LTS: 5.7 → 8.0 → 8.4 → 9.7। মাঝেরটা বাদ দেওয়া যায় না।
- একই LTS-এর ভেতরে (8.4.5 → 8.4.13) সহজ, নিয়মিত করুন।
- **নিচে নামা যায় না।** ফেরার পথ একটাই: backup, বা পুরনো version-এর replica।

## 24.2 কী কী উঠে গেছে

| পুরনো | নতুন | কবে গেছে |
|---|---|---|
| `mysql_native_password` | `caching_sha2_password` | 8.4-এ বন্ধ, 9.0-তে নেই |
| `SHOW SLAVE STATUS` | `SHOW REPLICA STATUS` | 8.4 |
| `SHOW MASTER STATUS` | `SHOW BINARY LOG STATUS` | 8.4 |
| `CHANGE MASTER TO` | `CHANGE REPLICATION SOURCE TO` | 8.4 |
| `mysqlpump` | `mysqldump` বা `mysqlsh` | 8.4 |
| `mysql_upgrade` | লাগে না, server নিজে করে | 8.4 |
| `expire_logs_days` | `binlog_expire_logs_seconds` | 8.4 |
| `default_authentication_plugin` | `authentication_policy` | 8.4 |
| `innodb_log_file_size` | `innodb_redo_log_capacity` | 9.3 |
| `query_cache_size` | নেই | 8.0 |

⚠️ Config-এ উঠে যাওয়া setting থাকলে নতুন server **চালুই হয় না**। এটাই upgrade ব্যর্থ হওয়ার এক নম্বর কারণ।

8.4-এ কিছু default-ও বদলেছে, যেমন `innodb_io_capacity` 200 থেকে 10000, `innodb_adaptive_hash_index` ON থেকে OFF, `innodb_change_buffering` all থেকে none। SSD-তে এগুলো ভালো।

## 24.3 আগে পরীক্ষা: Upgrade Checker

```bash
mysqlsh root@192.168.56.11 -- util check-for-server-upgrade --target-version=8.4.8
```

`--target-version` `mysqlsh`-এর নিজের version-এর বেশি হতে পারে না। তাই যত নতুন version-এ যাবেন, `mysqlsh`-ও অন্তত তত নতুন চাই।

একটা 8.0 server-এ পুরনো ধরনের user রেখে চালালে আসে (আসল ফল, ছোট করা):

```text
5) Check for deprecated or invalid user authentication methods.
   Warning: The following users are using the 'mysql_native_password' authentication method ...
   - oldapp@%
11) Checks for user privileges that will be removed (invalidPrivileges)
   Notice: ... SET_USER_ID privilege which will be removed ...
Errors:   0
Warnings: 21
Notices:  2
```

**Errors শূন্য না হওয়া পর্যন্ত এগোবেন না।**

⚠️ কিন্তু শুধু `Errors: 0` দেখে খুশি হবেন না! `oldapp` এখানে শুধু **Warning**। অথচ upgrade-এর পরে আমরা ওই user দিয়ে ঢুকতে গিয়ে পেয়েছি `ERROR 1524: Plugin 'mysql_native_password' is not loaded`। মানে upgrade সফল, কিন্তু site বন্ধ। **প্রতিটা Warning পড়ুন।** সমাধান Module 12-তে, upgrade-এর আগেই করুন।

নিজে হাতে তিনটা দেখা:

```sql
SELECT user, host, plugin FROM mysql.user WHERE plugin = 'mysql_native_password';
SELECT table_schema, table_name, engine FROM information_schema.tables
WHERE engine NOT IN ('InnoDB', 'PERFORMANCE_SCHEMA') AND table_schema NOT IN ('mysql','sys','information_schema','performance_schema');
SELECT table_schema, table_name FROM information_schema.tables
WHERE table_collation LIKE 'utf8mb3%' AND table_schema NOT IN ('mysql','sys','information_schema','performance_schema');
```

## 24.4 In-place upgrade: একই server-এ

```bash
# ১. Backup, আর সেটা ফেরে কিনা পরীক্ষা
sudo mysql-backup.sh
# ২. আস্তে ও পুরোপুরি বন্ধ
sudo mysql -e "SET GLOBAL innodb_fast_shutdown = 0"
sudo systemctl stop mysql
# ৩. বন্ধ অবস্থায় folder-এর copy: সবচেয়ে দ্রুত ফেরার পথ
sudo cp -a /var/lib/mysql /var/lib/mysql.before
# ৪. নতুন version (repository বদলে, Module 02)
sudo apt update && sudo apt install mysql-server
# ৫. দেখুন
sudo tail -50 /var/log/mysql/error.log
sudo mysql -e "SELECT VERSION()"
```

চালু হওয়ার সময় server নিজেই ভেতরের table গুলো নতুন করে নেয়। Log-এ `Server upgrade from '80046' to '80413' completed` দেখবেন।

⚠️ Ubuntu-তে `do-release-upgrade` (24.04 → 26.04) MySQL-ও 8.0 → 8.4 করে দেয়। তাই OS upgrade-এর **আগেই** 24.3 করুন।

ফেরা: server বন্ধ, পুরনো package, `mysql.before` ফিরিয়ে আনা। তবে upgrade-এর পরে লেখা data হারাবে।

## 24.5 Docker-এ মহড়া

আসল upgrade-এর আগে নিজের dump দিয়ে এক ঘণ্টার মহড়া:

```bash
docker volume create up
docker run -d --name up80 -v up:/var/lib/mysql -e MYSQL_ROOT_PASSWORD=x mysql:8.0
# ... dump ঢোকান ...
docker exec up80 mysql -uroot -px -e "SET GLOBAL innodb_fast_shutdown=0"
docker stop up80 && docker rm up80
docker run -d --name up84 -v up:/var/lib/mysql mysql:8.4
docker logs up84 2>&1 | grep -i upgrade
```

একইভাবে `mysql:9.7`। তিন ধাপেই আমরা এটা চালিয়ে দেখেছি:

```text
8.0.46  orders = 6
Server upgrade from '80046' to '80413' completed.
8.4.13  orders = 6
Server upgrade from '80413' to '90704' completed.
9.7.4   orders = 6
```

## 24.6 Site প্রায় না থামিয়ে

1. নতুন version-এর একটা **replica** বানান। পুরনো source → নতুন replica চলে (এক LTS ওপরে)।
2. App-এর শুধু-পড়া কাজ সেখানে পাঠান, এক সপ্তাহ দেখুন।
3. Cutover: Module 22-এর "Replication দিয়ে" অংশের মতোই।

উল্টো দিক (নতুন source → পুরনো replica) ভরসার নয়, তাই **আগে replica, শেষে source** upgrade করুন।

## 24.7 Upgrade-এর পরে

- [ ] `SELECT VERSION();`
- [ ] Error log-এ `[ERROR]` নেই, `deprecated` warning গুলো লিখে রাখা
- [ ] App-এর login, একটা লেখা, একটা report
- [ ] সবচেয়ে ভারী ৫টা query-র `EXPLAIN` আগের সাথে মেলানো
- [ ] `ANALYZE TABLE` বড় table-এ
- [ ] **নতুন backup** নতুন version-এর tool দিয়ে
- [ ] XtraBackup-এর version বদলানো

## ✅ Checkpoint

1. 8.0 থেকে সরাসরি 9.7?
2. Upgrade-এর পরে server চালু হচ্ছে না, প্রথম সন্দেহ?
3. নিচে নামা যায়?

**উত্তর:** ১) না, মাঝে 8.4। ২) config-এ উঠে যাওয়া setting। ৩) না, শুধু backup থেকে।

## 🧪 Practice

24.5-এর মহড়া `shop.sql` দিয়ে করুন: 8.0 → 8.4 → 9.7। প্রতি ধাপে `SELECT COUNT(*) FROM shop.orders` মেলান।

---

[⬅ পূর্ববর্তী: Migration ২](23-schema-migrations.md) | [Course home](README.md) | [পরবর্তী: Replication ➡](25-replication.md)
