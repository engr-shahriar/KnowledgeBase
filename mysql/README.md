# MySQL Database Administration (Linux): শূন্য থেকে Expert

> কিছুই না জানা থেকে শুরু করে user ও permission, database, table, schema design, backup, migration, tuning, replication ও cluster পর্যন্ত। সহজ বাংলায়, ছবি দিয়ে, প্রতিটা command হাতে-কলমে।

![পুরো ছবি](images/big-picture.svg)

## কীভাবে পড়বেন

1. একটা **Ubuntu 26.04 VM** নিন ([KVM course](../kvm/README.md)), বা Docker ([Module 02](02-install-on-linux.md))।
2. ক্রমানুসারে পড়ুন। প্রতি module-এ checkpoint ও practice আছে।
3. ভাঙলে ভয় নেই: `sudo mysql < shop.sql` দিলেই নমুনা database নতুন।
4. শুধু command দরকার? সোজা [Cheat Sheet](29-cheat-sheet.md)।

| আপনার দরকার | যান |
|---|---|
| User ও permission | [12](12-users-and-passwords.md), [13](13-privileges-and-roles.md) |
| Database, table, schema | [05](05-databases-and-charset.md), [06](06-tables-and-data-types.md), [09](09-alter-table-online-ddl.md), [10](10-schema-design.md) |
| Backup ও restore | [18](18-backup-mysqldump-shell.md), [19](19-backup-xtrabackup-clone.md), [20](20-binlog-and-pitr.md), [21](21-backup-automation.md) |
| Migration | [22 (server)](22-migration-between-servers.md), [23 (schema)](23-schema-migrations.md), [24 (version)](24-version-upgrade.md) |
| এখনই সমস্যা | [28](28-troubleshooting.md) |

## Module তালিকা

| Level | # | Module |
|---|---|---|
| Beginner | 01 | [Database ও MySQL কী: একদম শুরু](01-what-is-mysql.md) |
| Beginner | 02 | [Linux-এ Install ও প্রথম নিরাপত্তা](02-install-on-linux.md) |
| Beginner | 03 | [mysql Client: রোজকার হাতিয়ার](03-mysql-client.md) |
| Beginner → Intermediate | 04 | [Server-এর ভেতর: File, Config, Log ও Service](04-config-files-logs.md) |
| Beginner | 05 | [Database ও Schema: তৈরি, দেখা, মোছা](05-databases-and-charset.md) |
| Beginner | 06 | [Table ও Data Type](06-tables-and-data-types.md) |
| Beginner | 07 | [Data নিয়ে কাজ: INSERT, SELECT, UPDATE, DELETE](07-insert-select-update-delete.md) |
| Beginner → Intermediate | 08 | [JOIN, GROUP BY ও Report](08-joins-and-reports.md) |
| Intermediate | 09 | [Table বদলানো: ALTER TABLE ও বড় Table-এ Online DDL](09-alter-table-online-ddl.md) |
| Intermediate | 10 | [Schema Design: ভালো নকশা কীভাবে করবেন](10-schema-design.md) |
| Intermediate | 11 | [View, Procedure, Trigger ও Event](11-views-procedures-triggers-events.md) |
| Intermediate | 12 | [User তৈরি, Password ও Lock](12-users-and-passwords.md) |
| Intermediate | 13 | [Permission: GRANT, REVOKE ও Role](13-privileges-and-roles.md) |
| Intermediate → Advanced | 14 | [Security: দূর থেকে ঢোকা, TLS, Firewall ও Root উদ্ধার](14-security-remote-tls.md) |
| Intermediate → Advanced | 15 | [InnoDB: Transaction, Lock ও Deadlock](15-transactions-locks-deadlocks.md) |
| Intermediate → Advanced | 16 | [Index ও EXPLAIN: ধীর query কে দ্রুত করা](16-indexes-and-explain.md) |
| Advanced | 17 | [Performance: Slow Query ধরা ও Server Tuning](17-slow-queries-and-tuning.md) |
| Intermediate | 18 | [Backup ১: mysqldump ও MySQL Shell (Logical Backup)](18-backup-mysqldump-shell.md) |
| Advanced | 19 | [Backup ২: XtraBackup ও CLONE (Physical Backup)](19-backup-xtrabackup-clone.md) |
| Advanced | 20 | [Binary Log ও Point-in-Time Recovery (PITR)](20-binlog-and-pitr.md) |
| Advanced | 21 | [Backup ৩: Automation, দূরে রাখা ও Restore Test](21-backup-automation.md) |
| Advanced | 22 | [Migration ১: এক Server থেকে আরেক Server-এ](22-migration-between-servers.md) |
| Advanced | 23 | [Migration ২: Schema Migration (version ধরে গঠন বদলানো)](23-schema-migrations.md) |
| Advanced | 24 | [Migration ৩: Version Upgrade (8.0 → 8.4 → 9.7)](24-version-upgrade.md) |
| Advanced | 25 | [Replication: একই Data দুই Server-এ](25-replication.md) |
| Expert | 26 | [High Availability: InnoDB Cluster, Router ও ProxySQL](26-high-availability-cluster.md) |
| Advanced | 27 | [রোজকার পরিচর্যা: Monitoring, Disk ও Partition](27-monitoring-and-maintenance.md) |
| Advanced | 28 | [Troubleshooting: সমস্যা ধরে সমাধান](28-troubleshooting.md) |
| সব স্তর | 29 | [Cheat Sheet: রোজকার সব Command এক পাতায়](29-cheat-sheet.md) |
| Expert | 30 | [Capstone, Interview ও পথের মানচিত্র](30-capstone-interview-roadmap.md) |

## Lab

[`labs/`](labs/): নমুনা `shop` database, ২ লাখ row-এর table, backup ও restore-test script, migration runner, health check, Docker compose, config নমুনা।

⚠️ `shop.sql` আগের `shop` database মুছে নতুন বানায়। Production-এ চালাবেন না।

## কতটা পরীক্ষিত

ডিসেম্বর ২০২৬-এ Ubuntu 26.04-এ MySQL 8.4.13 দিয়ে (container-এর ভেতরে, systemd-সহ) চালিয়ে দেখা। পাতায় দেখানো ফলগুলো ওই server-এরই। এর মধ্যে আছে backup, PITR, XtraBackup restore, দুই server-এর migration ও replication, তিন server-এর cluster ও failover, আর Docker-এ 8.0 → 8.4 → 9.7 upgrade।

**পরীক্ষা হয়নি:** RHEL/Rocky-র command, Oracle-এর নিজের repository, firewall rule, AppArmor ও SELinux, SSH দিয়ে পাঠানো, ProxySQL, semisync, gh-ost, Flyway, MariaDB থেকে আনা, GitHub Actions, in-place `apt` upgrade, `innodb_force_recovery`, cloud database।
