# Module 03: mysql Client: রোজকার হাতিয়ার

[⬅ পূর্ববর্তী: Linux-এ Install ও প্রথম নিরাপত্তা](02-install-on-linux.md) | [Course home](README.md) | [পরবর্তী: Server-এর ভেতর ➡](04-config-files-logs.md)

**Level:** Beginner · **সময়:** ৫০ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি `mysql`-এ ঢুকে স্বচ্ছন্দে ঘুরতে, file চালাতে ও password নিরাপদে রাখতে পারবেন।

## 3.1 ঢোকা ও বের হওয়া

```bash
sudo mysql                                  # root হিসেবে, server-এর ভেতর থেকে
mysql -u app -p shop                        # app user, shop database, password জিজ্ঞেস করবে
mysql -h 192.168.56.11 -P 3306 -u app -p    # অন্য server-এ
```

| Option | মানে | মনে রাখার উপায় |
|---|---|---|
| `-u` | user | **u**ser |
| `-p` | password জিজ্ঞেস করো | ছোট হাতের **p** |
| `-P` | port | বড় হাতের **P** |
| `-h` | কোন server | **h**ost |
| `-e` | একটা কথা বলে বেরিয়ে আসো | **e**xecute |

⚠️ `-pMyPass` (একসাথে password) লিখবেন না। Shell history-তে থেকে যায়। শুধু `-p` দিন।

⚠️ `-h localhost` দিলে Linux-এ **socket file** দিয়ে ঢোকে, `-h 127.0.0.1` দিলে **network** দিয়ে। একটায় কাজ করে অন্যটায় না করলে এটাই কারণ।

বের হতে `exit` বা `Ctrl+D`।

## 3.2 প্রথম দশটা কথা

প্রতিটা লাইন `;` দিয়ে শেষ। `;` ভুলে গেলে `->` দেখিয়ে বসে থাকে, তখন শুধু `;` দিয়ে Enter।

```sql
SELECT USER(), CURRENT_USER();
SELECT DATABASE();
SHOW TABLES;
DESCRIBE customers;
```

ফল:

```text
+----------------+----------------+
| USER()         | CURRENT_USER() |
+----------------+----------------+
| root@localhost | root@localhost |
+----------------+----------------+
+------------+
| DATABASE() |
+------------+
| shop       |
+------------+
+----------------+
| Tables_in_shop |
+----------------+
| customers      |
| order_items    |
| orders         |
| products       |
+----------------+
+------------+--------------+------+-----+-------------------+-------------------+
| Field      | Type         | Null | Key | Default           | Extra             |
+------------+--------------+------+-----+-------------------+-------------------+
| id         | int unsigned | NO   | PRI | NULL              | auto_increment    |
| name       | varchar(100) | NO   |     | NULL              |                   |
| phone      | varchar(20)  | NO   | UNI | NULL              |                   |
| city       | varchar(50)  | NO   |     | Dhaka             |                   |
| created_at | datetime     | NO   |     | CURRENT_TIMESTAMP | DEFAULT_GENERATED |
+------------+--------------+------+-----+-------------------+-------------------+
```

| Command | কী দেখায় |
|---|---|
| `SHOW DATABASES;` | সব database |
| `USE shop;` | এখন থেকে shop-এ কাজ |
| `SHOW TABLES;` | এই database-এর table |
| `DESCRIBE customers;` | table-এর column |
| `SHOW CREATE TABLE customers\G` | table বানানোর পুরো SQL |
| `USER()` | আপনি কী নামে এসেছেন |
| `CURRENT_USER()` | MySQL আপনাকে কোন account হিসেবে ধরেছে |

### `\G`: চওড়া ফল লম্বা করে দেখা

```sql
SELECT * FROM customers WHERE id = 1\G
```

ফল:

```text
*************************** 1. row ***************************
        id: 1
      name: রহিম উদ্দিন
     phone: 01711000001
      city: Dhaka
created_at: 2026-01-05 10:00:00
```

`;`-এর বদলে `\G`। Column বেশি হলে এটা ছাড়া পড়া যায় না।

## 3.3 Client-এর ভেতরের ছোট command

| লিখুন | কাজ |
|---|---|
| `\c` | লেখা বাতিল করো |
| `\s` | connection-এর অবস্থা |
| `\. file.sql` বা `source file.sql` | file চালাও |
| `\! ls` | Linux command চালাও |
| `\T out.txt` / `\t` | সব ফল file-এ লেখা শুরু / বন্ধ |
| `pager less -S` | বড় ফল পাশে স্ক্রল করে দেখা |
| `nopager` | আগের মতো |
| `Ctrl+C` | চলমান query থামাও |
| `↑` | আগের command |

⚠️ MySQL 9.4 থেকে (তাই 9.7-এও) script বা `-e`-তে `\G`, `source`, `\!` default-এ বন্ধ: `Unknown command '\G'` দেখায়। তখন লিখুন `mysql --commands -e "...\G"`। হাতে বসে লিখলে আগের মতোই চলে।

## 3.4 Script থেকে চালানো

```bash
sudo mysql -e "SELECT COUNT(*) AS total FROM shop.orders"
sudo mysql -BNe "SELECT name, price FROM shop.products" > products.tsv
cat products.tsv
```

ফল:

```text
total
6
Keyboard	1200.00
Mouse	600.00
Monitor	15500.00
USB Cable	250.00
Webcam	3200.00
```

| Option | কাজ |
|---|---|
| `-B` | ঘর ছাড়া, tab দিয়ে আলাদা (**b**atch) |
| `-N` | column-এর নাম বাদ |
| `-t` | script-এও ঘর এঁকে দেখাও |

File চালানো আর সময় মাপা:

```bash
echo "SELECT status, COUNT(*) FROM orders GROUP BY status;" > report.sql
sudo mysql shop < report.sql
```

⚠️ `mysql < file.sql` প্রথম error-এই থামে। `--force` দিলে error পেরিয়ে চলে, restore-এর সময় এটা বিপজ্জনক।

## 3.5 Password নিরাপদে রাখা

বারবার password লেখা এড়াতে `~/.my.cnf`:

```bash
sudo mysql -e "CREATE USER IF NOT EXISTS 'report'@'localhost' IDENTIFIED BY 'Rp#92-kolom-Nodi'; GRANT SELECT ON shop.* TO 'report'@'localhost';"
cat > ~/.my.cnf <<'EOF'
[client]
user=report
password="Rp#92-kolom-Nodi"
EOF
chmod 600 ~/.my.cnf
mysql -e "SELECT CURRENT_USER()"
```

- `chmod 600`: শুধু আপনি পড়তে পারবেন। বাদ দিলে সবাই password দেখবে।
- Password-এ `#` থাকলে **quote অবশ্যই** দিন। না হলে `#`-এর পরের অংশ comment হয়ে যায়।

অনেক server-এর জন্য `mysql_config_editor`:

```bash
mysql_config_editor set --login-path=prod --host=192.168.56.11 --user=report --password
mysql --login-path=prod
mysql_config_editor print --all
```

⚠️ এই file (`~/.mylogin.cnf`) শুধু ঘোলা করা, সত্যিকারের encrypted নয়। File-টা যে পাবে সে password বের করতে পারবে।

## 3.6 নিরাপদ প্রম্পট

কোন server-এ আছেন ভুলে গেলে সর্বনাশ। `~/.my.cnf`-এ যোগ করুন:

```ini
[mysql]
prompt="\\u@\\h [\\d]> "
safe-updates
```

- `prompt`: `report@localhost [shop]>` দেখাবে।
- `safe-updates`: `WHERE` ছাড়া `UPDATE` বা `DELETE` আটকে দেয়। **আজই চালু করুন।**

## 3.7 অন্য client

| Client | কখন |
|---|---|
| `mysqlsh` (MySQL Shell) | দ্রুত dump, cluster, JavaScript/Python। Module 18, 26 |
| MySQL Workbench, DBeaver | নিজের PC থেকে ছবিতে দেখা |
| phpMyAdmin | web থেকে। Internet-এ খোলা রাখবেন না |

GUI থেকে নিরাপদে ঢুকতে SSH tunnel: Module 14।

## ✅ Checkpoint

1. `-p` আর `-P`-এর তফাত?
2. ফল অনেক চওড়া হলে কী দেবেন?
3. `localhost` আর `127.0.0.1` কি এক?

**উত্তর:** ১) password আর port। ২) `\G`। ৩) না: socket আর network।

## 🧪 Practice

`products`-এর নাম ও দাম একটা `.tsv` file-এ বের করুন, তারপর Excel বা LibreOffice-এ খুলুন।

---

[⬅ পূর্ববর্তী: Linux-এ Install ও প্রথম নিরাপত্তা](02-install-on-linux.md) | [Course home](README.md) | [পরবর্তী: Server-এর ভেতর ➡](04-config-files-logs.md)
