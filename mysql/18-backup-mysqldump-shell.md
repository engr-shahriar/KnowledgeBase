# Module 18: Backup ১: mysqldump ও MySQL Shell (Logical Backup)

[⬅ পূর্ববর্তী: Performance](17-slow-queries-and-tuning.md) | [Course home](README.md) | [পরবর্তী: Backup ২ ➡](19-backup-xtrabackup-clone.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা ১৫ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি পুরো server, এক database বা এক table-এর backup নিতে ও **ফিরিয়ে আনতে** পারবেন।

## 18.1 দুই ধরনের backup

![Backup-এর ধরন](images/backup-types.svg)

| | Logical (এই module) | Physical (Module 19) |
|---|---|---|
| কী রাখে | SQL লেখা: "এই table বানাও, এই row ঢোকাও" | আসল file-এর copy |
| Tool | `mysqldump`, `mysqlsh` | `xtrabackup`, CLONE |
| ভালো দিক | অন্য version-এ যায়, এক table ফেরানো সহজ | অনেক দ্রুত restore |
| কখন | ৫০ GB পর্যন্ত, migration | বড় database |

## 18.2 সেই একটা command, যেটা মুখস্থ রাখবেন

```bash
sudo mysqldump --single-transaction --routines --triggers --events --hex-blob \
  --databases shop | gzip > shop_$(date +%F).sql.gz
ls -lh shop_*.sql.gz
```

| Option | কেন |
|---|---|
| `--single-transaction` | site বন্ধ না করে এক মুহূর্তের ছবি (InnoDB) |
| `--routines` | procedure ও function। **default-এ আসে না** |
| `--events` | event। **default-এ আসে না** |
| `--triggers` | default-এ আসে, তবু লিখে রাখা ভালো |
| `--hex-blob` | binary data নিরাপদ |
| `--databases` | `CREATE DATABASE` আর `USE` লাইনসহ |
| `gzip` | ছোট করে। দ্রুত চাইলে `zstd` |

⚠️ Dump চলার সময় `ALTER TABLE` চালাবেন না, dump ভেঙে যেতে পারে।

⚠️ `mysqldump ... | gzip`-এ dump ব্যর্থ হলেও gzip সফল দেখায়। Script-এ `set -o pipefail` দিন, আর **শেষ লাইন** দেখুন:

```bash
zcat shop_*.sql.gz | tail -1
```

ফল:

```text
-- Dump completed on 2026-12-28 22:11:55
```

এই লাইন না থাকলে backup আধা।

## 18.3 দরকার অনুযায়ী ছাঁট

```bash
sudo mysqldump --single-transaction shop orders order_items > two_tables.sql   # দুটো table
sudo mysqldump --no-data shop > schema_only.sql                               # শুধু গঠন
sudo mysqldump --single-transaction --no-create-info shop > data_only.sql     # শুধু data
sudo mysqldump --single-transaction shop orders --where="created_at >= '2026-07-01'" > july.sql
sudo mysqldump --single-transaction --ignore-table=shop.products shop > without_products.sql
sudo mysqldump --single-transaction --routines --events --all-databases > full.sql  # সব, user-সহ
ls -1 *.sql
```

⚠️ `--databases` ছাড়া নিলে `CREATE DATABASE` থাকে না। সেটা ভালোও: অন্য নামে ফেরানো যায়।

## 18.4 ফেরানো (restore)

**পুরো database:**

```bash
sudo mysql -e "DROP DATABASE shop"      # দুর্ঘটনার অভিনয়
zcat shop_*.sql.gz | sudo mysql
sudo mysql -e "SELECT COUNT(*) FROM shop.orders"
```

**অন্য নামে, পাশাপাশি** (এটাই সবচেয়ে নিরাপদ অভ্যাস):

```bash
sudo mysqldump --single-transaction --routines --triggers shop > shop_plain.sql
sudo mysql -e "CREATE DATABASE shop_restore"
sudo mysql shop_restore < shop_plain.sql
sudo mysql -e "SELECT COUNT(*) FROM shop_restore.orders"
```

ফল:

```text
COUNT(*)
6
```

**ভুলে মোছা কয়েকটা row ফেরানো:** পুরোটা না ফিরিয়ে পাশের copy থেকে শুধু ওগুলো আনুন:

```sql
DELETE FROM order_items WHERE order_id = 6;
INSERT INTO shop.order_items
SELECT r.* FROM shop_restore.order_items r
LEFT JOIN shop.order_items s USING (order_id, product_id)
WHERE s.order_id IS NULL;
SELECT * FROM order_items WHERE order_id = 6;
DROP DATABASE shop_restore;
```

ফল:

```text
+----------+------------+-----+--------+
| order_id | product_id | qty | price  |
+----------+------------+-----+--------+
|        6 |          4 |  10 | 250.00 |
+----------+------------+-----+--------+
```

**বড় dump থেকে এক table:**

```bash
sed -n '/^-- Table structure for table `products`/,/^-- Table structure for table /p' shop_plain.sql > products_only.sql
grep -c "INSERT INTO" products_only.sql
```

ফল:

```text
1
```

বড় restore কতদূর গেল দেখতে: `sudo apt install pv`, তারপর `pv shop.sql.gz | zcat | sudo mysql`।

## 18.5 User ও permission-এর backup

এক database-এর dump-এ user থাকে না! আলাদা করে নিন:

```bash
sudo mysql -e "CREATE USER 'app'@'localhost' IDENTIFIED BY 'Boi-Mela#2026-Dhaka'; GRANT SELECT ON shop.* TO 'app'@'localhost'"
sudo mysql -BNre "SET print_identified_with_as_hex = ON; SHOW CREATE USER 'app'@'localhost'; SHOW GRANTS FOR 'app'@'localhost'" | sed 's/$/;/' | cut -c1-110
```

ফল:

```text
CREATE USER `app`@`localhost` IDENTIFIED WITH 'caching_sha2_password' AS 0x244124303035244A752879201C66190C757
GRANT USAGE ON *.* TO `app`@`localhost`;
GRANT SELECT ON `shop`.* TO `app`@`localhost`;
```

সব user একবারে `labs/mysql-backup.sh` নিজেই করে (Module 21)।

## 18.6 MySQL Shell: বড় database-এ অনেক দ্রুত

`mysqldump` এক হাতে কাজ করে, `mysqlsh` অনেক হাতে (thread):

```bash
sudo apt install mysql-shell
```

```bash
sudo mkdir -p /backup && sudo chown "$USER" /backup
sudo mysqlsh --socket=/var/run/mysqld/mysqld.sock -u root --no-password --py \
  -e 'util.dump_schemas(["shop"], "/backup/shop-dump", {"threads": 4})' 2>&1 | tail -12
sudo ls /backup/shop-dump | head -5
```

ফল:

```text
Starting data dump
Dump duration: 00:00:00s
Total duration: 00:00:00s
Schemas dumped: 1
Tables dumped: 4
Uncompressed data size: 760 bytes
Compressed data size: 515 bytes
Compression ratio: 1.5
Rows written: 24
Bytes written: 515 bytes
Average uncompressed throughput: 760.00 B/s
Average compressed throughput: 515.00 B/s
@.done.json
@.json
@.post.sql
@.sql
shop.json
```

ফেরানো:

```bash
sudo mysql -e "SET GLOBAL local_infile = ON; DROP DATABASE shop"
sudo mysqlsh --socket=/var/run/mysqld/mysqld.sock -u root --no-password --py \
  -e 'util.load_dump("/backup/shop-dump", {"threads": 4})' 2>&1 | tail -4
sudo mysql -e "SET GLOBAL local_infile = OFF; SELECT COUNT(*) FROM shop.orders"
```

ফল:

```text
5 DDL files were executed in 0 sec.
Data load duration: 0 sec
Total duration: 0 sec
0 warnings were reported during the load.
COUNT(*)
6
```

| `mysqlsh` (Python নাম) | কাজ |
|---|---|
| `util.dump_instance(dir)` | সব database, user-সহ |
| `util.dump_schemas([...], dir)` | কয়েকটা database |
| `util.dump_tables("shop", ["orders"], dir)` | কয়েকটা table |
| `util.load_dump(dir)` | ফেরানো। থেমে গেলে আবার চালালে বাকি থেকে শুরু করে |
| `{"dryRun": True}` | আগে মহড়া |
| `{"schema": "shop2"}` (load_dump-এ) | অন্য নামে |

💡 Ubuntu-র নিজের `mysql-shell` package-এ JavaScript নেই (`JavaScript is not supported`), তাই এখানে `--py`। Oracle-এর package-এ JavaScript-ও আছে: সেখানে নামগুলো `util.dumpSchemas`, `util.loadDump`।

## 18.7 যেসব ভুলে মানুষ data হারায়

| ভুল | ঠিক |
|---|---|
| Restore কখনো পরীক্ষা করেনি | মাসে একবার আসল restore |
| Backup একই disk-এ | আরেক জায়গায় (Module 21) |
| `--routines --events` নেই | সবসময় দিন |
| `mysql --force` দিয়ে restore | Error দেখুন, এড়াবেন না |
| ভুল server-এ restore | `DROP TABLE` লাইন dump-এ থাকে! আগে `SELECT @@hostname` |

## ✅ Checkpoint

1. `--single-transaction` কেন?
2. Dump পুরো হয়েছে বুঝবেন কীভাবে?
3. এক database-এর dump-এ কি user থাকে?

**উত্তর:** ১) lock ছাড়া এক মুহূর্তের ছবি। ২) শেষে `-- Dump completed`। ৩) না।

## 🧪 Practice

`shop` dump করুন, `products` table drop করুন, শুধু ওই table-টা dump থেকে ফিরিয়ে আনুন। (ইঙ্গিত: `SET foreign_key_checks = 0`)

---

[⬅ পূর্ববর্তী: Performance](17-slow-queries-and-tuning.md) | [Course home](README.md) | [পরবর্তী: Backup ২ ➡](19-backup-xtrabackup-clone.md)
