# Module 12: Web, App ও Database সরানো

[⬅ পূর্ববর্তী](11-migration-planning.md) | [Course home](README.md) | [পরবর্তী ➡](13-migrate-asterisk.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা

## ১. Web server (nginx/Apache)

```bash
# পুরনো VM থেকে নতুন host-এ
rsync -avz user@oldvm:/etc/nginx/ ./web/old-nginx/
rsync -avz user@oldvm:/var/www/ ./web/html/
```

`-a` = অনুমতি ও সময়সহ, `-v` = দেখাও, `-z` = compress; উৎসের শেষে `/` = ভেতরের জিনিস।

Config-এ বদলাতে হবে:

| VM-এ | Container-এ |
|---|---|
| `proxy_pass http://127.0.0.1:8000;` | `proxy_pass http://app:8000;` |
| `fastcgi_pass unix:/run/php/php-fpm.sock;` | `fastcgi_pass php:9000;` |
| log file path | stdout (official image আগে থেকেই করে) |

যাচাই: `docker compose exec web nginx -t`। TLS certificate volume/bind দিয়ে দিন, আর renew-এর ব্যবস্থা ভুলবেন না।

## ২. Application

- একই language **version** নিন, dependency file বানান (`pip freeze`, `package-lock.json`)
- Config file-এর hard-coded `localhost` → environment variable (`DB_HOST`)
- Upload folder → volume; session → database/Redis
- cron job → আলাদা container, বা host cron থেকে `docker compose exec -T app ...`

## ৩. PostgreSQL

**Version মিলান:** VM-এ `psql --version`; প্রথমে একই major-এ যান, upgrade পরে।

```bash
# পুরনো VM-এ
sudo -u postgres pg_dumpall --globals-only > globals.sql   # user ও role
sudo -u postgres pg_dump -Fc shop > shop.dump

# নতুন host-এ (db container চালু, shop database ফাঁকা)
docker compose cp shop.dump db:/tmp/shop.dump
docker compose exec -T db pg_restore -U shop -d shop --no-owner --clean --if-exists /tmp/shop.dump
docker compose exec -T db psql -U shop -d shop -c '\dt'
```

| অংশ | মানে |
|---|---|
| `-Fc` | custom compressed format |
| `--globals-only` | শুধু role ইত্যাদি (দেখে প্রয়োজনমতো প্রয়োগ করুন) |
| `--no-owner` | পুরনো মালিকানা আরোপ নয় |
| `--clean --if-exists` | আগে থাকলে মুছে বানাও |

⚠️ Lab-এর `db/01-init.sql` নতুন ফাঁকা volume-এ `visits` table বানায়। নিজের data আনার সময় ঐ file সরিয়ে দিন। init script শুধু **প্রথমবার** (volume ফাঁকা থাকলে) চলে।

### MySQL/MariaDB হলে

```bash
mysqldump --single-transaction --routines --triggers shop > shop.sql
docker compose exec -T db sh -c 'mariadb -u root -p"$MARIADB_ROOT_PASSWORD" shop' < shop.sql
```

`--single-transaction` = InnoDB-তে table lock ছাড়া সামঞ্জস্যপূর্ণ dump।

## ৪. Data মিলিয়ে দেখা

দুই দিকে গুরুত্বপূর্ণ table-এর `SELECT count(*)` ও সর্বশেষ id মেলান।

## ৫. Cutover-এর সময়

শেষ dump-এর পর পুরনো DB-তে লেখা হলে তা হারাবে। তাই: app বন্ধ (বা maintenance page) → শেষ dump → restore → যাচাই → traffic ঘোরান। Downtime শূন্য চাইলে replication (logical replication) লাগে; আলাদা পরিকল্পনা করুন।

## 🧪 Practice

পরীক্ষা VM থেকে পুরো dump/restore করে সময় মাপুন; সেটাই আসল downtime-এর ধারণা।

---

[⬅ পূর্ববর্তী](11-migration-planning.md) | [Course home](README.md) | [পরবর্তী ➡](13-migrate-asterisk.md)
