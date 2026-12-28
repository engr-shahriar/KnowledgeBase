# Module 02: Linux-এ Install ও প্রথম নিরাপত্তা

[⬅ পূর্ববর্তী: Database ও MySQL কী](01-what-is-mysql.md) | [Course home](README.md) | [পরবর্তী: mysql Client ➡](03-mysql-client.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনার নিজের Linux server-এ MySQL 8.4 চলবে, আর নমুনা `shop` database ভরা থাকবে।

## 2.1 কোথায় শিখবেন

| পথ | কার জন্য |
|---|---|
| **Ubuntu 26.04 VM** (VirtualBox, KVM) | সবচেয়ে ভালো। এই course-এর সব command এখানেই চালিয়ে দেখা |
| WSL2-তে Ubuntu | Windows-এ তাড়াতাড়ি শুরু |
| Docker | VM ছাড়া practice, দেখুন 2.7 |

VM বানাতে না জানলে: [KVM course](../kvm/README.md)। Linux নতুন হলে আগে [Linux course](../linux/README.md)-এর প্রথম কয়েকটা module।

## 2.2 Ubuntu-তে install

```bash
sudo apt update
sudo apt install mysql-server
```

| অংশ | মানে |
|---|---|
| `sudo` | admin হিসেবে চালাও |
| `apt update` | দোকানের নতুন তালিকা আনো |
| `mysql-server` | server ও client দুটোই আসে |

Ubuntu 26.04-এ আসে MySQL 8.4, Ubuntu 24.04-এ আসে 8.0।

চলছে কিনা দেখুন:

```bash
systemctl status mysql --no-pager
mysql --version
```

ফল:

```text
● mysql.service - MySQL Community Server
     Loaded: loaded (/usr/lib/systemd/system/mysql.service; enabled; preset: enabled)
     Active: active (running) since Mon 2026-12-28 18:30:36 UTC; 113ms ago
 Invocation: 8dbb8d74e7bb47ca9ccca6cf96cf628a
    Process: 176 ExecStartPre=/usr/share/mysql/mysql-systemd-start pre (code=exited, status=0/SUCCESS)
   Main PID: 185 (mysqld)
...
```

`active (running)` মানে চলছে।

### 🔴 RHEL, Rocky, AlmaLinux হলে

```bash
# RHEL 10
sudo dnf install mysql8.4-server
# RHEL 9
sudo dnf module install mysql:8.4/server
# দুটোতেই
sudo systemctl enable --now mysqld
```

| বিষয় | 🟠 Ubuntu/Debian | 🔴 RHEL |
|---|---|---|
| Service-এর নাম | `mysql` | `mysqld` |
| Install-এর পরে | নিজেই চালু | `enable --now` লাগে |
| Config | `/etc/mysql/mysql.conf.d/` | `/etc/my.cnf.d/` |
| Error log | `/var/log/mysql/error.log` | `/var/log/mysql/mysqld.log` |
| নিরাপত্তা স্তর | AppArmor | SELinux |

⚠️ Debian-এ `apt install default-mysql-server` দিলে আসলে MariaDB আসে।

### Oracle-এর নিজের repository থেকে (9.7 চাইলে)

1. [MySQL APT repository page](https://dev.mysql.com/downloads/repo/apt/) থেকে `mysql-apt-config_..._all.deb` নামান। RHEL-এর জন্য [Yum repository page](https://dev.mysql.com/downloads/repo/yum/)।
2. বসান, আর পর্দায় `mysql-9.7-lts` বা `mysql-8.4-lts` বাছুন:

```bash
sudo dpkg -i mysql-apt-config_*_all.deb
sudo apt update
sudo apt install mysql-server
```

## 2.3 প্রথম login

```bash
sudo mysql -e "SELECT CURRENT_USER(), VERSION();"
```

ফল:

```text
CURRENT_USER()	VERSION()
root@localhost	8.4.13-0ubuntu0.26.04.1
```

Password চায়নি কেন? Ubuntu-তে MySQL-এর `root` user **`auth_socket`** দিয়ে চেনে: Linux-এর root হলে তবেই MySQL-এর root। তাই `sudo` লাগে, password লাগে না। এটা দুর্বলতা নয়, বরং ভালো: বাইরে থেকে অনুমান করার মতো কোনো password-ই নেই।

⚠️ অনেক পুরনো tutorial `ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password ...` করতে বলে। **করবেন না।** App-এর জন্য আলাদা user বানাবেন (Module 12)।

## 2.4 mysql_secure_installation

```bash
sudo mysql_secure_installation
```

| প্রশ্ন | উত্তর | কেন |
|---|---|---|
| VALIDATE PASSWORD component? | `y`, তারপর `1` | দুর্বল password আটকায় |
| Remove anonymous users? | `y` | নাম ছাড়া কেউ ঢুকবে না |
| Disallow root login remotely? | `y` | root শুধু server-এর ভেতর থেকে |
| Remove test database? | `y` | দরকার নেই |
| Reload privilege tables? | `y` | এখনই কার্যকর |

`auth_socket`-এর root-এ password চাওয়া ধাপটা নিজেই বাদ যায়।

## 2.5 বাইরে থেকে খোলা কিনা

```bash
sudo ss -tlnp | grep mysqld
```

ফল:

```text
LISTEN 0      151        127.0.0.1:3306       0.0.0.0:*    users:(("mysqld",pid=185,fd=23))
LISTEN 0      70         127.0.0.1:33060      0.0.0.0:*    users:(("mysqld",pid=185,fd=21))
```

`127.0.0.1:3306` মানে শুধু এই server-এর ভেতর থেকে ঢোকা যায়। `0.0.0.0:3306` বা `*:3306` মানে সব দিক থেকে। Default নিরাপদ, আপাতত এভাবেই রাখুন। দূর থেকে ঢোকা: Module 14।

`33060` হলো X Protocol, MySQL Shell-এর নতুন পথ। `3306` হলো সাধারণ পথ।

## 2.6 নমুনা database ভরুন

```bash
git clone https://github.com/engr-shahriar/KnowledgeBase.git
cp -r KnowledgeBase/mysql/labs ~/labs
cd ~/labs
```

```bash
cd ~/labs
sudo mysql < shop.sql
sudo mysql -e "SHOW TABLES FROM shop; SELECT * FROM shop.products;"
```

ফল:

```text
Tables_in_shop
customers
order_items
orders
products
id	name	price	stock
1	Keyboard	1200.00	50
2	Mouse	600.00	80
3	Monitor	15500.00	12
4	USB Cable	250.00	200
5	Webcam	3200.00	0
```

`<` মানে file-এর ভেতরের সব কথা `mysql`-কে শোনাও। কিছু নষ্ট হলে `sudo mysql < shop.sql` আবার চালান, `shop` নতুন হয়ে যাবে।

## 2.7 VM নেই? Docker দিয়ে

```bash
cd ~/labs
docker compose up -d
docker compose exec db1 sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" < /labs/shop.sql'
docker compose exec db1 mysql -uroot -p
```

তিনটা server চলে: `db1` ও `db2` (8.4, replication শেখার জন্য) আর `db97` (9.7)। Password `compose.yml`-এ, শুধু lab-এর জন্য। Docker-এ `sudo mysql`-এর জায়গায় সবসময় শেষের command-টা দিন। `systemctl` ও `/etc/mysql`-এর অংশগুলো Docker-এ মিলবে না।

## 2.8 মুছে ফেলা

```bash
sudo apt remove mysql-server        # program যায়, data থাকে
sudo apt purge 'mysql-server*'      # config যায়, data মুছবে কিনা জিজ্ঞেস করে
```

⚠️ Data থাকে `/var/lib/mysql`-এ। ওটা মোছার আগে backup নিন (Module 18)।

## ✅ Checkpoint

- `systemctl is-active mysql` লেখে `active`
- `sudo mysql -e "SELECT COUNT(*) FROM shop.customers"` লেখে `5`

## 🧪 Practice

`sudo systemctl stop mysql` দিন, তারপর `sudo mysql` চালিয়ে error-টা পড়ুন। এই error (2002) জীবনে অনেকবার দেখবেন: মানে server চলছে না। আবার `start` করুন।

---

[⬅ পূর্ববর্তী: Database ও MySQL কী](01-what-is-mysql.md) | [Course home](README.md) | [পরবর্তী: mysql Client ➡](03-mysql-client.md)
