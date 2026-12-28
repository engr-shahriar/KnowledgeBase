# Module 30: Capstone, Interview ও পথের মানচিত্র

[⬅ পূর্ববর্তী: Cheat Sheet](29-cheat-sheet.md) | [Course home](README.md)

**Level:** Expert · **সময়:** ১ দিন · **Hands-on:** হ্যাঁ

---

> সব এক করে একটা আসল কাজ, তারপর চাকরির প্রস্তুতি।

![শেখার পথ](images/roadmap.svg)

## 30.1 Capstone: "দোকান বড় হচ্ছে"

আপনি একটা online দোকানের প্রথম DBA। এখন: এক server, সব root দিয়ে চলে, backup নেই। দুই VM দিয়ে করুন।

| ধাপ | কাজ | Module | প্রমাণ |
|---|---|---|---|
| ১ | Install, config, `shop` ভরা | 02, 04 | `--validate-config` ঠিক |
| ২ | `web`, `migrator`, `report`, `backup` user | 12, 13 | `web` দিয়ে `DROP` করলে 1142 |
| ৩ | App server থেকে TLS দিয়ে ঢোকা | 14 | `Ssl_cipher` খালি নয় |
| ৪ | রাতের backup + timer + দূরে copy | 18, 21 | `restore-test.sh` পাস |
| ৫ | ভুল `DROP TABLE` থেকে PITR | 20 | কত মিনিটে, লিখুন |
| ৬ | `payments` table, migration file দিয়ে | 23 | `schema_migrations`-এ লেখা |
| ৭ | ২ লাখ row-এ ধীর report দ্রুত করা | 16, 17 | আগে-পরে `EXPLAIN ANALYZE` |
| ৮ | Replica বসানো, পরিকল্পিত failover | 25 | কত সেকেন্ড লেখা বন্ধ |
| ৯ | Health script ও alert | 27 | ইচ্ছে করে ভেঙে খবর পাওয়া |
| ১০ | এক পাতার runbook | 28 | বন্ধু পড়ে restore করতে পারে |

দশটার প্রমাণ (command ও ফল) একটা git repository-তে রাখুন। **এটাই আপনার portfolio।** Password বা আসল customer-এর data দেবেন না।

## 30.2 Interview-এর ২০ প্রশ্ন

1. **InnoDB কেন, MyISAM নয়?** Transaction, row lock, foreign key, crash থেকে নিজে সেরে ওঠা।
2. **Clustered index কী?** InnoDB table নিজেই primary key-র ক্রমে সাজানো। অন্য index-এ primary key রাখা থাকে।
3. **`DELETE`, `TRUNCATE`, `DROP`?** Row একে একে ও rollback হয়; সব মুহূর্তে; table-সহ।
4. **`CHAR` ও `VARCHAR`?** নির্দিষ্ট মাপ, আর যতটুকু লেখা ততটুকু।
5. **Isolation level কয়টা, default কোনটা?** চারটা, `REPEATABLE READ`।
6. **Deadlock হলে?** MySQL একজনকে বাতিল করে (1213), app আবার চেষ্টা করে। একই ক্রমে lock নিন।
7. **`WHERE` ও `HAVING`?** দল বানানোর আগে, পরে।
8. **Composite index-এর ক্রম?** Leftmost prefix; `=` আগে, range শেষে।
9. **Covering index?** সব দরকারি column index-এই, table-এ যেতে হয় না।
10. **ধীর query খুঁজবেন কীভাবে?** Slow log বা `sys.statement_analysis`, তারপর `EXPLAIN ANALYZE`।
11. **Logical ও physical backup?** SQL লেখা, আর file-এর copy।
12. **`--single-transaction` কী করে?** Lock ছাড়া এক মুহূর্তের ছবি, শুধু InnoDB-তে।
13. **PITR?** Backup + binlog, ঠিক মুহূর্ত পর্যন্ত।
14. **RPO, RTO?** কতটা data হারানো যাবে, কতক্ষণ বন্ধ থাকা যাবে।
15. **GTID-র লাভ?** Failover-এ file ও position গুনতে হয় না।
16. **Replica কি backup?** না, ভুল `DROP`-ও copy হয়।
17. **Replication lag-এর কারণ?** বড় transaction, primary key নেই, ধীর disk।
18. **বড় table-এ column যোগ?** `ALGORITHM=INSTANT`, আর `lock_wait_timeout` ছোট।
19. **Cluster-এ কেন ৩টা?** ভোটে অর্ধেকের বেশি চাই, split brain ঠেকাতে।
20. **8.0 থেকে 9.7?** 8.0 → 8.4 → 9.7। আগে upgrade checker ও native password user।

মুখস্থ নয়: প্রতিটার সাথে "আমি lab-এ এটা করেছি" বলার একটা গল্প রাখুন।

## 30.3 এরপর কী

| পথ | কী শিখবেন |
|---|---|
| Cloud DBA | AWS RDS/Aurora, Cloud SQL |
| বড় scale | Vitess, sharding, ProxySQL |
| Automation | [Ansible](../devops/README.md) দিয়ে server বানানো, Terraform |
| অন্য database | PostgreSQL, Redis |
| Security | [Server Hardening course](../hardening/README.md) |
| Freelancing | [Upwork course](../upwork/README.md): "MySQL slow query", "backup setup", "database migration" ছোট শুরুর কাজ |

Certificate চাইলে Oracle-এর MySQL Database Administrator পরীক্ষা আছে। এখনকার exam-এর নাম ও দাম Oracle University-র সাইটে দেখে নিন, এগুলো বদলায়।

## 30.4 ভরসার জায়গা

- [MySQL 8.4 Reference Manual](https://dev.mysql.com/doc/refman/8.4/en/): শেষ কথা
- [MySQL Release Notes](https://dev.mysql.com/doc/relnotes/mysql/9.7/en/): কী বদলাল
- [Percona Blog](https://www.percona.com/blog/): বাস্তব সমস্যা
- `help ALTER TABLE;`: `mysql`-এর ভেতরেই

## 30.5 শেষ কথা

ভালো DBA সেই জন নয় যে সব command মুখস্থ জানে। ভালো DBA সেই জন যার **backup ফেরে**, যে **বদলানোর আগে মাপে**, আর যে **ভুল হলে লুকায় না, লিখে রাখে**।

---

[⬅ পূর্ববর্তী: Cheat Sheet](29-cheat-sheet.md) | [Course home](README.md)
