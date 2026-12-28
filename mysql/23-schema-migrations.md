# Module 23: Migration ২: Schema Migration (version ধরে গঠন বদলানো)

[⬅ পূর্ববর্তী: Migration ১](22-migration-between-servers.md) | [Course home](README.md) | [পরবর্তী: Migration ৩ ➡](24-version-upgrade.md)

**Level:** Advanced · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে table বদলানো হবে git-এর মতো: লেখা, ক্রমে, সব server-এ একই, আর site না থামিয়ে।

## 23.1 সমস্যা

"আমার laptop-এ চলছে, server-এ `Unknown column 'email'`।" কারণ কেউ হাতে `ALTER` দিয়েছিল, লিখে রাখেনি।

সমাধান: প্রতিটা বদল একটা **নম্বর দেওয়া file**। Database-এর ভেতরে একটা table মনে রাখে কোনটা চলেছে।

```text
migrations/
├── V001__add_customer_email.sql
├── V002__create_payments.sql
└── V003__index_orders_status.sql
```

## 23.2 নিজে চালান

`labs/migrate.sh` ৪০ লাইনের একটা runner, ভেতরে পড়ে দেখুন কীভাবে কাজ করে:

```bash
cd ~/labs
./migrate.sh status shop
./migrate.sh up shop
sudo mysql --table shop -e "SELECT version, name, applied_at FROM schema_migrations"
```

ফল:

```text
○ V001__add_customer_email (বাকি)
○ V002__create_payments (বাকি)
○ V003__index_orders_status (বাকি)
→ V001__add_customer_email চলছে
✓ V001__add_customer_email
→ V002__create_payments চলছে
✓ V002__create_payments
→ V003__index_orders_status চলছে
✓ V003__index_orders_status
+---------+---------------------+---------------------+
| version | name                | applied_at          |
+---------+---------------------+---------------------+
| V001    | add_customer_email  | 2026-12-28 22:11:55 |
| V002    | create_payments     | 2026-12-28 22:11:55 |
| V003    | index_orders_status | 2026-12-28 22:11:55 |
+---------+---------------------+---------------------+
```

আবার চালালে কিছুই হয় না, কারণ সব চলা শেষ:

```bash
cd ~/labs && ./migrate.sh up shop
```

ফল:

```text
✓ V001__add_customer_email
✓ V002__create_payments
✓ V003__index_orders_status
```

চালানোর পরে file বদলালে ধরে ফেলে:

```bash
cd ~/labs && echo "-- changed" >> migrations/V002__create_payments.sql
./migrate.sh up shop
```

ফল:

```text
✓ V001__add_customer_email
✗ V002__create_payments: চালানোর পরে file বদলানো হয়েছে, থামলাম
```

**নিয়ম: চলে যাওয়া file কখনো বদলাবেন না।** ভুল হলে নতুন `V004` লিখে ঠিক করুন।

## 23.3 কোন tool

| Tool | কার জন্য |
|---|---|
| Laravel, Django, Rails, Prisma-র নিজের migration | ওই framework থাকলে এটাই |
| **Flyway** | শুধু SQL file, সহজ |
| Liquibase | অনেক ধরনের database |
| Atlas, Skeema | "শেষ চেহারা" লিখলে নিজে ALTER বানায় |
| `migrate.sh` | শেখা ও ছোট project |

Flyway, Docker দিয়ে (নাম `V1__x.sql` ধরনের হতে হয়, আমাদের file-ও চলে):

```bash
docker run --rm --network host -v "$PWD/migrations:/flyway/sql" flyway/flyway \
  -url="jdbc:mysql://127.0.0.1:3306/shop?allowPublicKeyRetrieval=true" \
  -user=migrator -password='...' -baselineOnMigrate=true -baselineVersion=0 migrate
```

## 23.4 ভালো migration-এর নিয়ম

- [ ] **এক file-এ এক DDL।** MySQL-এ DDL rollback হয় না। তিনটার দ্বিতীয়টা ব্যর্থ হলে আধা অবস্থায় আটকাবেন।
- [ ] `ALGORITHM=INSTANT` বা `INPLACE, LOCK=NONE` লিখে দিন (Module 09)।
- [ ] চালানোর আগে production-এর copy-তে মহড়া, সময় মাপা।
- [ ] চালানোর আগে backup।
- [ ] আলাদা `migrator` user (Module 13)। App-এর user-এর `ALTER` নেই।
- [ ] লাখ লাখ row বদলানো আলাদা script-এ, ভাগে ভাগে।

## 23.5 Site না থামিয়ে বদলানো: Expand, Migrate, Contract

`customers.name` ভেঙে `first_name` ও `last_name` করবেন। সরাসরি `name` মুছলে চালু app তখনই ভাঙবে।

![Expand ও contract](images/expand-contract.svg)

**ধাপ ১, Expand:** নতুন column যোগ। পুরনো app কিছু টের পায় না।

```sql
ALTER TABLE customers
  ADD COLUMN first_name VARCHAR(50) NULL,
  ADD COLUMN last_name  VARCHAR(50) NULL,
  ALGORITHM=INSTANT;
```

**ধাপ ২:** App-এর নতুন version ছাড়ুন: **দুই জায়গাতেই লেখে**, পড়ে পুরনোটা থেকে।

**ধাপ ৩, Migrate:** পুরনো row ভাগে ভাগে ভরা।

```bash
while :; do
  n=$(sudo mysql shop -BNe "UPDATE customers SET first_name = SUBSTRING_INDEX(name, ' ', 1),
      last_name = SUBSTRING_INDEX(name, ' ', -1)
      WHERE first_name IS NULL ORDER BY id LIMIT 1000; SELECT ROW_COUNT()")
  echo "ভরলাম: $n"; [ "$n" -eq 0 ] && break; sleep 0.2
done
sudo mysql --table shop -e "SELECT name, first_name, last_name FROM customers LIMIT 3"
```

ফল:

```text
ভরলাম: 5
ভরলাম: 0
+---------------------------------+-----------------+--------------------+
| name                            | first_name      | last_name          |
+---------------------------------+-----------------+--------------------+
| রহিম উদ্দিন                     | রহিম            | উদ্দিন             |
| করিম শেখ                        | করিম            | শেখ                |
| সালমা বেগম                      | সালমা           | বেগম               |
+---------------------------------+-----------------+--------------------+
```

**ধাপ ৪:** App নতুন column থেকে পড়ে। কয়েক দিন দেখুন।

**ধাপ ৫, Contract:** কেউ আর `name` ব্যবহার করছে না নিশ্চিত হলে:

```sql
ALTER TABLE customers DROP COLUMN name, ALGORITHM=INSTANT;
```

প্রতিটা ধাপে পেছনে ফেরা যায়, শুধু শেষেরটা বাদে। তাই শেষেরটা দেরিতে, backup-এর পরে।

## 23.6 দুই database-এর গঠনের তফাত

Staging আর production কি এক?

```bash
sudo mysql -e "CREATE DATABASE shop_staging"
sudo mysqldump --no-data --skip-comments shop | sudo mysql shop_staging
sudo mysql -e "ALTER TABLE shop_staging.products ADD COLUMN color VARCHAR(20)"
D="sudo mysqldump --no-data --skip-comments --compact"
diff <($D shop | sed 's/ AUTO_INCREMENT=[0-9]*//') <($D shop_staging | sed 's/ AUTO_INCREMENT=[0-9]*//') || true
```

ফল:

```text
60a61
>   `color` varchar(20) DEFAULT NULL,
```

`>` দেওয়া লাইন শুধু দ্বিতীয়টায় আছে।

## 23.7 CI-তে পরীক্ষা

প্রতি pull request-এ খালি MySQL-এ সব migration চালান। GitHub Actions-এর নমুনা:

```yaml
jobs:
  migrate:
    runs-on: ubuntu-latest
    services:
      mysql:
        image: mysql:8.4
        env: { MYSQL_ROOT_PASSWORD: ci, MYSQL_DATABASE: shop }
        ports: ["3306:3306"]
        options: >-
          --health-cmd "mysqladmin ping -h 127.0.0.1 -pci" --health-interval 5s --health-retries 20
    steps:
      - uses: actions/checkout@v4
      - run: mysql -h 127.0.0.1 -uroot -pci < mysql/labs/shop.sql
      - run: MYSQL="mysql -h 127.0.0.1 -uroot -pci" ./migrate.sh up shop
        working-directory: mysql/labs
```

GitHub Actions না জানলে: [Git course-এর Module 14](../git-github/14-github-actions-cicd.md)।

## ✅ Checkpoint

1. চলে যাওয়া migration file-এ ভুল পেলে?
2. এক file-এ এক DDL কেন?
3. Column-এর নাম সরাসরি বদলানো কেন বিপজ্জনক?

**উত্তর:** ১) নতুন file লিখুন। ২) DDL rollback হয় না। ৩) চালু app পুরনো নাম খোঁজে।

## 🧪 Practice

`V004` লিখুন: `orders`-এ `delivery_address` যোগ। `status`, `up`, আবার `status` চালান। তারপর expand-contract দিয়ে `phone`-এর নাম বদলে `mobile` করার পাঁচ ধাপ কাগজে লিখুন।

---

[⬅ পূর্ববর্তী: Migration ১](22-migration-between-servers.md) | [Course home](README.md) | [পরবর্তী: Migration ৩ ➡](24-version-upgrade.md)
