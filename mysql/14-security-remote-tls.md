# Module 14: Security: দূর থেকে ঢোকা, TLS, Firewall ও Root উদ্ধার

[⬅ পূর্ববর্তী: Permission](13-privileges-and-roles.md) | [Course home](README.md) | [পরবর্তী: InnoDB ➡](15-transactions-locks-deadlocks.md)

**Level:** Intermediate → Advanced · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি অন্য server থেকে নিরাপদে ঢুকতে দেবেন, আর হারানো root ফিরে পাবেন।

## 14.1 তিনটা স্তর একসাথে

![দূর থেকে ঢোকার স্তর](images/remote-layers.svg)

দূর থেকে ঢুকতে চারটা জিনিস মিলতে হয়। একটাও না মিললে কোন error আসে:

| স্তর | না মিললে |
|---|---|
| `bind-address` | `Can't connect ... (111)`: Connection refused |
| Firewall | `Can't connect ... (110)`: অনেকক্ষণ পর timeout |
| `'user'@'host'` | `1130 Host ... is not allowed` বা `1045 Access denied` |
| TLS | `3159 Connections using insecure transport are prohibited` |

Error-এর নম্বর দেখেই বুঝবেন কোন স্তরে সমস্যা।

## 14.2 সবচেয়ে সহজ ও নিরাপদ: SSH tunnel

নিজের PC থেকে Workbench বা DBeaver দিয়ে দেখতে **port খোলার দরকারই নেই**:

```bash
ssh -N -L 3307:127.0.0.1:3306 shahin@192.168.56.11
# এখন নিজের PC-তে, আরেক terminal-এ:
mysql -h 127.0.0.1 -P 3307 -u report -p
```

`-L 3307:127.0.0.1:3306` মানে আমার 3307-এ যা আসবে, server-এর 3306-এ পৌঁছে দাও। Workbench-এ "Standard TCP/IP over SSH" একই জিনিস।

## 14.3 App server আলাদা হলে

উদাহরণ: database `db1` (192.168.56.11), app `db2` (192.168.56.12)।

📍 **db1-এ চালান:**

```bash
# db1-এ
sudo tee /etc/mysql/mysql.conf.d/z-network.cnf >/dev/null <<'EOF'
[mysqld]
bind-address             = 127.0.0.1,192.168.56.11
require_secure_transport = ON
EOF
sudo mysqld --validate-config && sudo systemctl restart mysql
sudo mysql -e "CREATE USER 'app'@'192.168.56.12' IDENTIFIED BY 'Boi-Mela#2026-Dhaka' REQUIRE SSL; GRANT SELECT, INSERT, UPDATE, DELETE ON shop.* TO 'app'@'192.168.56.12';"
```

`bind-address`-এ private IP দিন, `0.0.0.0` নয়। `require_secure_transport`: TLS ছাড়া network দিয়ে ঢোকা বন্ধ।

Firewall, শুধু app server-এর জন্য:

```bash
sudo ufw allow from 192.168.56.12 to any port 3306 proto tcp   # Ubuntu
# RHEL:
sudo firewall-cmd --permanent --add-rich-rule='rule family=ipv4 source address=192.168.56.12 port port=3306 protocol=tcp accept'
sudo firewall-cmd --reload
```

**3306 কখনো পুরো internet-এ খুলবেন না।** Cloud-এ security group-ও দেখুন। Firewall গভীরে: [Server Hardening course](../hardening/README.md)।

App server থেকে পরীক্ষা:

📍 **db2-এ চালান:**

```bash
MYSQL_PWD='Boi-Mela#2026-Dhaka' mysql -h 192.168.56.11 -u app shop -e "SELECT CURRENT_USER(), COUNT(*) FROM orders; SHOW SESSION STATUS LIKE 'Ssl_cipher';"
```

ফল:

```text
CURRENT_USER()	COUNT(*)
app@192.168.56.12	6
Variable_name	Value
Ssl_cipher	TLS_AES_128_GCM_SHA256
```

`Ssl_cipher` খালি না হলে পথ encrypted।

## 14.4 TLS: শুধু encrypted নয়, আসল server কিনা

MySQL install-এর সময় নিজেই certificate বানায় (`/var/lib/mysql/*.pem`)। এটা পথ encrypt করে, কিন্তু client default-এ দেখে না **ওপাশে সত্যিই আপনার server কিনা**। সেটা নিশ্চিত করতে client-কে `ca.pem` দিন:

📍 **db1-এ চালান:**

```bash
sudo cat /var/lib/mysql/ca.pem > ca.pem
MYSQL_PWD='x' mysql -h 127.0.0.1 -u nobody --ssl-mode=VERIFY_CA --ssl-ca=ca.pem 2>&1 || true
```

ফল:

```text
ERROR 1045 (28000): Access denied for user 'nobody'@'localhost' (using password: YES)
```

(এখানে login ব্যর্থ হওয়াই স্বাভাবিক। `SSL connection error` না এসে `Access denied` এলো মানে certificate ঠিক আছে।)

| `--ssl-mode` | কী দেখে |
|---|---|
| `PREFERRED` | default: পারলে encrypt |
| `REQUIRED` | encrypt ছাড়া নয় |
| `VERIFY_CA` | CA ঠিক কিনা |
| `VERIFY_IDENTITY` | নামও মেলে কিনা। নিজের CA দিয়ে নাম-সহ certificate বানালে |

Certificate-এর মেয়াদ:

📍 **db1-এ চালান:**

```bash
sudo openssl x509 -in /var/lib/mysql/server-cert.pem -noout -enddate
```

ফল:

```text
notAfter=Dec 25 18:23:51 2036 GMT
```

নতুন certificate বসিয়ে restart ছাড়াই চালু: `ALTER INSTANCE RELOAD TLS;`

## 14.5 Root password হারালে

Ubuntu-তে `sudo mysql` চললে এটা লাগবেই না। না চললে:

📍 **db1-এ চালান:**

```bash
sudo systemctl stop mysql
sudo install -o mysql -g mysql -m 600 /dev/null /var/lib/mysql-files/reset.sql
echo "ALTER USER 'root'@'localhost' IDENTIFIED WITH auth_socket;" | sudo tee /var/lib/mysql-files/reset.sql >/dev/null
printf '[mysqld]\ninit_file=/var/lib/mysql-files/reset.sql\n' | sudo tee /etc/mysql/mysql.conf.d/zz-reset.cnf >/dev/null
sudo systemctl start mysql
sudo rm /etc/mysql/mysql.conf.d/zz-reset.cnf /var/lib/mysql-files/reset.sql
sudo systemctl restart mysql
sudo mysql -e "SELECT CURRENT_USER()"
```

ফল:

```text
CURRENT_USER()
root@localhost
```

`init_file`-এর SQL চালু হওয়ার সময় একবার চলে। RHEL-এ `auth_socket` না থাকলে ওই লাইনে `IDENTIFIED BY 'নতুন-password'` দিন, আর `/etc/my.cnf.d/` ব্যবহার করুন।

⚠️ ইন্টারনেটের জনপ্রিয় `--skip-grant-tables` পদ্ধতিতে কিছুক্ষণ **সবাই password ছাড়া** ঢুকতে পারে। তাই ওপরেরটা ভালো।

## 14.6 বারবার ভুল password: brute force ঠেকানো

📍 **db1-এ চালান:**

```sql
INSTALL PLUGIN CONNECTION_CONTROL SONAME 'connection_control.so';
INSTALL PLUGIN CONNECTION_CONTROL_FAILED_LOGIN_ATTEMPTS SONAME 'connection_control.so';
SET PERSIST connection_control_failed_connections_threshold = 5;
SHOW VARIABLES LIKE 'connection_control%';
```

ফল:

```text
+-------------------------------------------------+------------+
| Variable_name                                   | Value      |
+-------------------------------------------------+------------+
| connection_control_exempt_unknown_users         | OFF        |
| connection_control_failed_connections_threshold | 5          |
| connection_control_max_connection_delay         | 2147483647 |
| connection_control_min_connection_delay         | 1000       |
+-------------------------------------------------+------------+
```

৫ বার ভুলের পরে প্রতিবার উত্তর দিতে দেরি করে, আক্রমণকারী হাঁপিয়ে যায়।

## 14.7 Disk-এ encryption

- সবচেয়ে সহজ: পুরো disk বা volume **LUKS** দিয়ে।
- Table স্তরে: `CREATE TABLE ... ENCRYPTION='Y'`, এর আগে keyring component বসাতে হয়। ⚠️ Keyring file হারালে data চিরতরে শেষ। সেটার আলাদা backup চাই।
- Backup file-ও encrypt করুন: Module 21।

## 14.8 Security checklist

- [ ] `ss -tlnp`-এ 3306 শুধু 127.0.0.1 বা private IP
- [ ] App user-এ `ALL` বা `ON *.*` নেই
- [ ] `'%'` host-এর user নেই বা কারণ লেখা আছে
- [ ] `require_secure_transport = ON`
- [ ] নিয়মিত `sudo apt update && sudo apt upgrade`
- [ ] App-এর code-এ **prepared statement**, নইলে SQL injection-এ সব যাবে
- [ ] `.env` ও `.my.cnf` git-এ নেই, permission 600

## ✅ Checkpoint

1. Error 111 আর 110-এর তফাত?
2. PC থেকে GUI দিয়ে ঢুকতে কি 3306 খুলতে হয়?

**উত্তর:** ১) 111: server শুনছেই না (bind-address); 110: মাঝে firewall। ২) না, SSH tunnel।

## 🧪 Practice

`db2` থেকে `--ssl-mode=DISABLED` দিয়ে ঢোকার চেষ্টা করুন, error-টা টেবিলে মেলান।

---

[⬅ পূর্ববর্তী: Permission](13-privileges-and-roles.md) | [Course home](README.md) | [পরবর্তী: InnoDB ➡](15-transactions-locks-deadlocks.md)
