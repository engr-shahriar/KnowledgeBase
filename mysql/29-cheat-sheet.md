# Module 29: Cheat Sheet: রোজকার সব Command এক পাতায়

[⬅ পূর্ববর্তী: Troubleshooting](28-troubleshooting.md) | [Course home](README.md) | [পরবর্তী: Capstone ➡](30-capstone-interview-roadmap.md)

**Level:** সব স্তর · **সময়:** সবসময় হাতের কাছে · **Hands-on:** হ্যাঁ

---

> এই পাতা print করে দেয়ালে লাগান। ⚠️ দেওয়াগুলোর আগে `SELECT @@hostname;` আর backup।

## 29.1 Service ও file

| কাজ | Command |
|---|---|
| চালু, বন্ধ, restart | `sudo systemctl start\|stop\|restart mysql` |
| অবস্থা | `systemctl status mysql` |
| Config ঠিক কিনা | `sudo mysqld --validate-config` |
| Error log | `sudo tail -f /var/log/mysql/error.log` |
| বেঁচে আছে? | `sudo mysqladmin ping` |
| Port | `sudo ss -tlnp \| grep mysqld` |
| Config (Ubuntu / RHEL) | `/etc/mysql/mysql.conf.d/` / `/etc/my.cnf.d/` |
| Data | `/var/lib/mysql/` |

## 29.2 ঢোকা ও দেখা

| কাজ | Command |
|---|---|
| Root | `sudo mysql` |
| User দিয়ে | `mysql -h HOST -u USER -p DB` |
| আমি কে, কোথায় | `SELECT CURRENT_USER(), DATABASE(), @@hostname, VERSION();` |
| Database, table | `SHOW DATABASES;` `USE db;` `SHOW TABLES;` |
| Table-এর গঠন | `DESCRIBE t;` `SHOW CREATE TABLE t\G` |
| Setting | `SHOW VARIABLES LIKE '%x%';` |
| Setting বদল (থাকবে) | `SET PERSIST x = 1;` |
| এখন কী চলছে | `SHOW FULL PROCESSLIST;` |
| থামানো | `KILL QUERY id;` / `KILL id;` |

## 29.3 Database ও table

```sql
CREATE DATABASE shop CHARACTER SET utf8mb4;
DROP DATABASE shop;                                              -- ⚠️
CREATE TABLE t (id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL);
ALTER TABLE t ADD COLUMN c INT NULL, ALGORITHM=INSTANT;
ALTER TABLE t DROP COLUMN c;                                     -- ⚠️
ALTER TABLE t MODIFY COLUMN name VARCHAR(200) NOT NULL;
ALTER TABLE t RENAME COLUMN name TO title;
ALTER TABLE t ADD INDEX idx_title (title), ALGORITHM=INPLACE, LOCK=NONE;
ALTER TABLE t DROP INDEX idx_title;
RENAME TABLE t TO t2;
CREATE TABLE t_copy LIKE t2;
INSERT INTO t_copy SELECT * FROM t2;
TRUNCATE TABLE t2;                                               -- ⚠️
DROP TABLE t2;                                                   -- ⚠️
```

## 29.4 Data

```sql
INSERT INTO t (name) VALUES ('a'), ('b');
INSERT INTO t (id, name) VALUES (1, 'x') AS n ON DUPLICATE KEY UPDATE name = n.name;
SELECT * FROM t WHERE name LIKE 'a%' ORDER BY id DESC LIMIT 10;
START TRANSACTION;
UPDATE t SET name = 'z' WHERE id = 1;
SELECT ROW_COUNT();
COMMIT;                                                          -- বা ROLLBACK;
DELETE FROM t WHERE id = 1 LIMIT 1;
```

## 29.5 User ও permission

```sql
CREATE USER 'app'@'10.0.0.5' IDENTIFIED BY 'লম্বা-password' REQUIRE SSL;
ALTER USER 'app'@'10.0.0.5' IDENTIFIED BY 'নতুন' RETAIN CURRENT PASSWORD;
ALTER USER 'app'@'10.0.0.5' DISCARD OLD PASSWORD;
ALTER USER 'app'@'10.0.0.5' ACCOUNT LOCK;                        -- বা UNLOCK
RENAME USER 'app'@'10.0.0.5' TO 'app'@'10.0.0.6';
DROP USER 'app'@'10.0.0.6';
GRANT SELECT, INSERT, UPDATE, DELETE ON shop.* TO 'app'@'10.0.0.5';
GRANT SELECT (id, name) ON shop.customers TO 'app'@'10.0.0.5';
REVOKE DELETE ON shop.* FROM 'app'@'10.0.0.5';
SHOW GRANTS FOR 'app'@'10.0.0.5';
SELECT user, host, plugin, account_locked FROM mysql.user;
CREATE ROLE 'reader'; GRANT SELECT ON shop.* TO 'reader';
GRANT 'reader' TO 'app'@'10.0.0.5'; SET DEFAULT ROLE ALL TO 'app'@'10.0.0.5';
```

## 29.6 Backup ও restore

```bash
# এক database
sudo mysqldump --single-transaction --routines --triggers --events --hex-blob --databases shop | gzip > shop.sql.gz
# সব
sudo mysqldump --single-transaction --routines --triggers --events --all-databases | gzip > all.sql.gz
# শুধু গঠন / এক table
sudo mysqldump --no-data shop > schema.sql
sudo mysqldump --single-transaction shop orders > orders.sql
# পুরো হয়েছে?
zcat shop.sql.gz | tail -1
# ফেরানো
zcat shop.sql.gz | sudo mysql
sudo mysql shop < orders.sql
# Server থেকে server
sudo mysqldump --single-transaction --routines --triggers --events --databases shop | gzip | ssh USER@NEW 'zcat | sudo mysql'
# Physical
sudo xtrabackup --backup --target-dir=/backup/full
sudo xtrabackup --prepare --target-dir=/backup/full
sudo xtrabackup --copy-back --target-dir=/backup/full --datadir=/var/lib/mysql
# PITR
mysqlbinlog --start-position=N --stop-position=M binlog.000012 | sudo mysql
```

## 29.7 মাপ ও গতি

```sql
SELECT table_schema, ROUND(SUM(data_length+index_length)/1024/1024) AS mb FROM information_schema.tables GROUP BY 1 ORDER BY 2 DESC;
EXPLAIN ANALYZE SELECT ...;
SHOW INDEX FROM t;
ANALYZE TABLE t;
SELECT query, exec_count, FORMAT_PICO_TIME(total_latency) FROM sys.x$statement_analysis ORDER BY total_latency DESC LIMIT 10;
SELECT * FROM sys.innodb_lock_waits\G
SELECT * FROM information_schema.innodb_trx ORDER BY trx_started;
SHOW ENGINE INNODB STATUS\G
SELECT * FROM sys.schema_unused_indexes;
```

## 29.8 Binlog ও replication

```sql
SHOW BINARY LOGS;
SHOW BINARY LOG STATUS;                                          -- 8.0-তে SHOW MASTER STATUS
PURGE BINARY LOGS BEFORE NOW() - INTERVAL 3 DAY;
SHOW REPLICA STATUS\G
START REPLICA; STOP REPLICA;
CHANGE REPLICATION SOURCE TO SOURCE_HOST='10.0.0.1', SOURCE_USER='repl', SOURCE_PASSWORD='...', SOURCE_AUTO_POSITION=1, SOURCE_SSL=1;
SET GLOBAL super_read_only = ON;
```

## 29.9 সংখ্যাগুলো মনে রাখুন

| জিনিস | মান |
|---|---|
| Port | 3306 (সাধারণ), 33060 (X), 33061 (group replication) |
| Router | 6446 লেখা, 6447 পড়া |
| Buffer pool | শুধু-DB server-এ RAM-এর ৬০-৭০% |
| Charset | `utf8mb4` |
| টাকা | `DECIMAL(10,2)` |
| Password plugin | `caching_sha2_password` |

---

[⬅ পূর্ববর্তী: Troubleshooting](28-troubleshooting.md) | [Course home](README.md) | [পরবর্তী: Capstone ➡](30-capstone-interview-roadmap.md)
