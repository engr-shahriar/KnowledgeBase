# Module 04: Server-এর ভেতর: File, Config, Log ও Service

[⬅ পূর্ববর্তী: mysql Client](03-mysql-client.md) | [Course home](README.md) | [পরবর্তী: Database ও Schema ➡](05-databases-and-charset.md)

**Level:** Beginner → Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনি জানবেন MySQL-এর কোন file কোথায়, আর config বদলে নিরাপদে restart করতে পারবেন।

## 4.1 একটা query-র ভেতরের পথ

![Server-এর ভেতরের স্তর](images/architecture.svg)

- **Connection**: কে এলো, password ঠিক কিনা।
- **Parser**: লেখাটা ঠিক SQL কিনা।
- **Optimizer**: কোন পথে খুঁজলে তাড়াতাড়ি।
- **InnoDB**: আসল পড়া-লেখা। প্রায় সব table এই engine-এ।
- **Buffer pool**: RAM-এ রাখা গরম data। এখানে পেলে disk ধরতে হয় না।

## 4.2 কোন file কোথায়

![File-এর মানচিত্র](images/files-map.svg)

```bash
sudo ls -1 /var/lib/mysql
```

ফল:

```text
#ib_16384_0.dblwr
#ib_16384_1.dblwr
#innodb_redo
#innodb_temp
auto.cnf
binlog.000001
binlog.000002
binlog.index
ca-key.pem
ca.pem
client-cert.pem
client-key.pem
db1.pid
debian-5.7.flag
ib_buffer_pool
ibdata1
ibtmp1
mysql
mysql.ibd
mysql_upgrade_history
performance_schema
private_key.pem
public_key.pem
server-cert.pem
server-key.pem
...
```

| File | কী |
|---|---|
| `shop/` | প্রতি database-এর folder |
| `shop/orders.ibd` | orders table-এর data ও index |
| `#innodb_redo/` | redo log: হঠাৎ বন্ধ হলে এখান থেকে সামলায় |
| `undo_001`, `undo_002` | rollback-এর পুরনো কপি |
| `binlog.000001` | প্রতিটা বদলের খাতা। PITR ও replication-এর মূল |
| `mysql.ibd` | user, permission আর table-এর তালিকা |
| `ib_buffer_pool` | গরম page-এর তালিকা, restart-এর পর RAM ভরতে |
| `auto.cnf` | server-এর নিজস্ব UUID |
| `*.pem` | নিজে বানানো TLS certificate |

⚠️ এই folder-এর কিছু **কখনো হাতে মুছবেন না**। Disk ভরলে binlog মোছার সঠিক পথ আছে (Module 20)।

⚠️ VM clone করলে `auto.cnf` একই থাকে, তখন replication চলে না। Clone-এর পরে server বন্ধ করে `auto.cnf` মুছে চালু করুন, নতুন UUID হবে। এটাই একমাত্র ব্যতিক্রম।

## 4.3 Service চালানো

```bash
sudo systemctl start mysql      # চালু
sudo systemctl stop mysql       # বন্ধ
sudo systemctl restart mysql    # বন্ধ করে চালু: সব connection কাটে
sudo systemctl enable mysql     # PC চালু হলে নিজে চালু
```

⚠️ `kill -9` দেবেন না। Stop হতে সময় লাগলে RAM-এর লেখা disk-এ নামছে, অপেক্ষা করুন।

## 4.4 Config কোথায় ও কোনটা জেতে

Ubuntu-তে পড়ার ক্রম: `/etc/mysql/my.cnf` → `conf.d/*.cnf` → `mysql.conf.d/*.cnf`। **একই জিনিস দুবার থাকলে শেষেরটা জেতে।** Folder-এর ভেতরে নামের ক্রমে পড়ে।

তাই Ubuntu-র `mysqld.cnf`-এ হাত না দিয়ে নিজের file বানান, নাম `z` দিয়ে শুরু, যাতে শেষে পড়ে:

```bash
sudo tee /etc/mysql/mysql.conf.d/z-server.cnf >/dev/null <<'EOF'
[mysqld]
max_connections     = 200
slow_query_log      = ON
slow_query_log_file = /var/log/mysql/slow.log
long_query_time     = 1
EOF
sudo mysqld --validate-config && echo "config ঠিক আছে"
sudo systemctl restart mysql
sudo mysql -e "SELECT @@max_connections, @@slow_query_log, @@long_query_time"
```

ফল:

```text
config ঠিক আছে
@@max_connections	@@slow_query_log	@@long_query_time
200	1	1.000000
```

- `[mysqld]`: server-এর জন্য। `[client]`: সব client। `[mysql]`: শুধু mysql command।
- **`--validate-config` restart-এর আগে সবসময়।** বানান ভুল হলে server চালুই হবে না, এটা আগেই ধরে।

## 4.5 চালু অবস্থায় বদলানো

```sql
SHOW VARIABLES LIKE 'max_conn%';
SET GLOBAL max_connections = 250;
SET PERSIST long_query_time = 0.5;
SELECT variable_name, variable_value FROM performance_schema.persisted_variables;
```

ফল:

```text
+--------------------+-------+
| Variable_name      | Value |
+--------------------+-------+
| max_connect_errors | 100   |
| max_connections    | 200   |
+--------------------+-------+
+-----------------+----------------+
| variable_name   | variable_value |
+-----------------+----------------+
| long_query_time | 0.500000       |
+-----------------+----------------+
```

| Command | কতক্ষণ থাকে |
|---|---|
| `SET SESSION x = ...` | শুধু আপনার এই connection |
| `SET GLOBAL x = ...` | restart পর্যন্ত, নতুন connection-এ |
| `SET PERSIST x = ...` | restart-এর পরেও। লেখে `mysqld-auto.cnf`-এ |
| `SET PERSIST_ONLY x = ...` | এখন নয়, পরের restart থেকে |
| config file | restart লাগে |

⚠️ `SET PERSIST` config file-কেও হারায়। "config-এ বদলাচ্ছি, কাজ করছে না" হলে `persisted_variables` দেখুন। তোলা:

```sql
RESET PERSIST long_query_time;
```

কোন মান কোথা থেকে এলো:

```sql
SELECT variable_name, variable_source, variable_path
FROM performance_schema.variables_info
WHERE variable_name IN ('max_connections', 'bind_address', 'long_query_time', 'port');
```

ফল:

```text
+-----------------+-----------------+------------------------------------+
| variable_name   | variable_source | variable_path                      |
+-----------------+-----------------+------------------------------------+
| bind_address    | GLOBAL          | /etc/mysql/mysql.conf.d/mysqld.cnf |
| long_query_time | DYNAMIC         |                                    |
| max_connections | DYNAMIC         |                                    |
| port            | COMPILED        |                                    |
+-----------------+-----------------+------------------------------------+
```

## 4.6 শুরুর ভালো config

৮ GB RAM-এর, শুধু database চলে এমন server-এর নমুনা `labs/conf/z-server.cnf`-এ। সবচেয়ে জরুরি পাঁচটা:

| Setting | মান | কেন |
|---|---|---|
| `innodb_buffer_pool_size` | RAM-এর ৬০-৭০% | default মাত্র 128M, সবচেয়ে বড় লাভ এখানে |
| `innodb_redo_log_capacity` | 1G থেকে 4G | বেশি লেখা হলে মসৃণ চলে |
| `max_connections` | 200 | বেশি দিলে RAM শেষ হতে পারে |
| `binlog_expire_logs_seconds` | 604800 (৭ দিন) | default ৩০ দিন, disk ভরে |
| `slow_query_log` | ON | ধীর query ধরতে |

⚠️ একই server-এ website-ও চললে buffer pool RAM-এর ২৫-৪০% রাখুন।

## 4.7 Log পড়া

```bash
sudo tail -n 5 /var/log/mysql/error.log
```

ফল:

```text
2026-12-28T18:30:41.880388Z 1 [System] [MY-013577] [InnoDB] InnoDB initialization has ended.
2026-12-28T18:30:42.065369Z 0 [Warning] [MY-010068] [Server] CA certificate ca.pem is self signed.
2026-12-28T18:30:42.065391Z 0 [System] [MY-013602] [Server] Channel mysql_main configured to support TLS. Encrypted connections are now supported for 
2026-12-28T18:30:42.080935Z 0 [System] [MY-010931] [Server] /usr/sbin/mysqld: ready for connections. Version: '8.4.13-0ubuntu0.26.04.1'  socket: '/var
2026-12-28T18:30:42.080931Z 0 [System] [MY-011323] [Server] X Plugin ready for connections. Bind-address: '127.0.0.1' port: 33060, socket: /var/run/my
```

| Log | কী পাবেন | Default |
|---|---|---|
| Error log | চালু, বন্ধ, crash, সতর্কতা | চালু |
| Slow log | ধীর query | বন্ধ |
| General log | প্রতিটা query | বন্ধ। মিনিটখানেকের বেশি চালাবেন না |
| Binary log | প্রতিটা বদল | চালু |

General log অল্প সময়ের জন্য:

```sql
SET GLOBAL general_log = ON;
SELECT COUNT(*) FROM orders;
SET GLOBAL general_log = OFF;
SELECT @@general_log_file;
```

**Server চালু না হলে সবার আগে error log-এর শেষ ২০ লাইন।** Log-এ কিছু না থাকলে `journalctl -u mysql -n 50`।

## ✅ Checkpoint

1. Config বদলে restart-এর আগে কী চালাবেন?
2. `SET GLOBAL` restart-এর পরে থাকে?
3. Buffer pool কোথায়: RAM না disk?

**উত্তর:** ১) `sudo mysqld --validate-config`। ২) না, `SET PERSIST` থাকে। ৩) RAM।

## 🧪 Practice

`z-server.cnf`-এ ইচ্ছে করে `max_conections = 5` (ভুল বানান) লিখে `--validate-config` চালান। কী বলে দেখুন, তারপর ঠিক করুন।

---

[⬅ পূর্ববর্তী: mysql Client](03-mysql-client.md) | [Course home](README.md) | [পরবর্তী: Database ও Schema ➡](05-databases-and-charset.md)
