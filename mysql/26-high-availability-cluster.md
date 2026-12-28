# Module 26: High Availability: InnoDB Cluster, Router ও ProxySQL

[⬅ পূর্ববর্তী: Replication](25-replication.md) | [Course home](README.md) | [পরবর্তী: রোজকার পরিচর্যা ➡](27-monitoring-and-maintenance.md)

**Level:** Expert · **সময়:** ১ ঘণ্টা ৩০ মিনিট · **Hands-on:** হ্যাঁ

---

> এই module শেষে আপনার তিন server-এর cluster থাকবে: একটা মরলে আরেকটা নিজে দায়িত্ব নেবে।

## 26.1 ছবিতে পুরোটা

![InnoDB Cluster](images/cluster.svg)

| অংশ | কাজ |
|---|---|
| **Group Replication** | তিন server একে অন্যকে সব বদল জানায়, ভোটে ঠিক করে কে মূল |
| **MySQL Shell** | cluster বানানো ও দেখা |
| **MySQL Router** | App শুধু Router-কে চেনে। কে এখন মূল, Router জানে |

**কেন তিনটা, দুটো নয়?** ভোটে অর্ধেকের বেশি লাগে। দুজনের একজন মরলে বাকি একজন জানে না সে একা, নাকি network কেটেছে। তাই সে থেমে যায়। তিনটার একটা মরলে দুই ভোট থাকে, চলতে থাকে।

| Server | কয়টা মরলে চলে |
|---|---|
| ৩ | ১ |
| ৫ | ২ |

## 26.2 প্রতিটা server তৈরি করা

তিনটাতেই, শুধু IP ও `server_id` বদলে (11, 12, 13):

📍 **db1-এ চালান:**

```bash
IP=192.168.56.11; ID=11
sudo tee /etc/mysql/mysql.conf.d/z-cluster.cnf >/dev/null <<EOF
[mysqld]
bind-address             = 127.0.0.1,$IP
report_host              = $IP
server_id                = $ID
gtid_mode                = ON
enforce_gtid_consistency = ON
EOF
sudo systemctl restart mysql
sudo mysql -e "SET sql_log_bin=0; CREATE USER 'cadmin'@'%' IDENTIFIED BY 'Clu-Nodi#2026'; GRANT ALL ON *.* TO 'cadmin'@'%' WITH GRANT OPTION; SET sql_log_bin=1"
```

📍 **db2-এ চালান:**

```bash
IP=192.168.56.12; ID=12
sudo tee /etc/mysql/mysql.conf.d/z-cluster.cnf >/dev/null <<EOF
[mysqld]
bind-address             = 127.0.0.1,$IP
report_host              = $IP
server_id                = $ID
gtid_mode                = ON
enforce_gtid_consistency = ON
EOF
sudo systemctl restart mysql
sudo mysql -e "SET sql_log_bin=0; CREATE USER 'cadmin'@'%' IDENTIFIED BY 'Clu-Nodi#2026'; GRANT ALL ON *.* TO 'cadmin'@'%' WITH GRANT OPTION; SET sql_log_bin=1"
```

📍 **db3-এ চালান:**

```bash
IP=192.168.56.13; ID=13
sudo tee /etc/mysql/mysql.conf.d/z-cluster.cnf >/dev/null <<EOF
[mysqld]
bind-address             = 127.0.0.1,$IP
report_host              = $IP
server_id                = $ID
gtid_mode                = ON
enforce_gtid_consistency = ON
EOF
sudo systemctl restart mysql
sudo mysql -e "SET sql_log_bin=0; CREATE USER 'cadmin'@'%' IDENTIFIED BY 'Clu-Nodi#2026'; GRANT ALL ON *.* TO 'cadmin'@'%' WITH GRANT OPTION; SET sql_log_bin=1"
```

- `sql_log_bin=0`: এই user বানানোটা binlog-এ না লেখা, যাতে তিন server-এর ইতিহাস না গুলিয়ে যায়।
- Port: তিন server-এর মধ্যে 3306 ও **33061** (Group Replication) খোলা চাই, শুধু নিজেদের জন্য।
- প্রতি table-এ primary key বাধ্যতামূলক, আর সব InnoDB।
- Lab-এ সহজ করতে `'%'`। আসলে `'192.168.56.%'` দিন।

## 26.3 Cluster বানানো

📍 **db1-এ চালান:**

```bash
cat > cluster.py <<'EOF'
P = "cadmin:Clu-Nodi%232026@192.168.56."
for n in ("11", "12", "13"):
    dba.configure_instance(P + n, {"restart": False})
shell.connect(P + "11")
c = dba.create_cluster("shopCluster")
for n in ("12", "13"):
    c.add_instance(P + n, {"recoveryMethod": "clone"})
EOF
mysqlsh --py -f cluster.py 2>&1 | tail -5
```

ফল:

```text
State recovery already finished for '192.168.56.13:3306'
The instance '192.168.56.13:3306' was successfully added to the cluster.
```

Password-এর `#` এখানে `%23` লেখা, কারণ URL-এ `#`-এর আলাদা মানে আছে।

📍 **db1-এ চালান:**

```bash
sleep 5
mysqlsh --py cadmin:Clu-Nodi%232026@192.168.56.11 -e 'print(dba.get_cluster().status())' 2>/dev/null \
  | python3 -m json.tool | grep -E '"(clusterName|primary|status|statusText|memberRole|address)"'
```

ফল:

```text
    "clusterName": "shopCluster",
        "primary": "192.168.56.11:3306",
        "status": "OK",
        "statusText": "Cluster is ONLINE and can tolerate up to ONE failure.",
                "address": "192.168.56.11:3306",
                "memberRole": "PRIMARY",
                "status": "ONLINE",
                "address": "192.168.56.12:3306",
                "memberRole": "SECONDARY",
                "status": "ONLINE",
                "address": "192.168.56.13:3306",
                "memberRole": "SECONDARY",
                "status": "ONLINE",
```

`"status": "OK"` মানে একটা server হারালেও চলবে। `OK_NO_TOLERANCE` মানে আর একটাও হারানো চলবে না।

## 26.4 Router: App-এর একটাই ঠিকানা

Router সাধারণত **app server-এই** বসে:

```bash
sudo apt install mysql-router
```

📍 **db1-এ চালান:**

```bash
sudo useradd -r -s /usr/sbin/nologin mrouter 2>/dev/null || true
echo 'Clu-Nodi#2026' | sudo mysqlrouter --bootstrap cadmin@192.168.56.11:3306 --directory /opt/router --user=mrouter --force 2>&1 | tail -18
sudo /opt/router/start.sh >/dev/null 2>&1 &
sleep 4
for i in 1 2 3; do MYSQL_PWD='Clu-Nodi#2026' mysql -h 127.0.0.1 -P 6447 -u cadmin -BNe "SELECT 'read', @@report_host"; done
MYSQL_PWD='Clu-Nodi#2026' mysql -h 127.0.0.1 -P 6446 -u cadmin -BNe "SELECT 'write', @@report_host"
```

ফল:

```text
After this MySQL Router has been started with the generated configuration
    $ mysqlrouter -c /opt/router/mysqlrouter.conf
InnoDB Cluster 'shopCluster' can be reached by connecting to:
## MySQL Classic protocol
- Read/Write Connections: localhost:6446
- Read/Only Connections:  localhost:6447
- Read/Write Split Connections: localhost:6450
## MySQL X protocol
- Read/Write Connections: localhost:6448
- Read/Only Connections:  localhost:6449
read	192.168.56.12
read	192.168.56.13
read	192.168.56.12
write	192.168.56.11
```

| Port | কোথায় যায় |
|---|---|
| `6446` | মূল server: লেখা ও পড়া |
| `6447` | বাকিরা: শুধু পড়া |
| `6450` | নিজে বোঝে পড়া না লেখা, আলাদা পাঠায় (8.2 থেকে) |

App-এ শুধু `DB_HOST=127.0.0.1`, `DB_PORT=6446`।

## 26.5 আসল পরীক্ষা: মূল server মেরে ফেলা

📍 **db1-এ চালান:**

```bash
sudo systemctl stop mysql
sleep 12
MYSQL_PWD='Clu-Nodi#2026' mysql -h 127.0.0.1 -P 6446 -u cadmin -BNe "SELECT 'নতুন মূল:', @@report_host; INSERT INTO shop.products (name, price, stock) VALUES ('After failover', 1, 1); SELECT COUNT(*) FROM shop.products"
```

ফল:

```text
নতুন মূল:	192.168.56.12
6
```

App-এর config না বদলেই লেখা চলল। পুরনোটা ফিরিয়ে আনলে নিজে cluster-এ যোগ দেয়:

📍 **db1-এ চালান:**

```bash
sudo systemctl start mysql
sleep 12
mysqlsh --py cadmin:Clu-Nodi%232026@192.168.56.12 -e 'print(dba.get_cluster().status())' 2>/dev/null \
  | python3 -m json.tool | grep -E '"(primary|status|memberRole|address)"'
```

ফল:

```text
        "primary": "192.168.56.12:3306",
        "status": "OK",
                "address": "192.168.56.11:3306",
                "memberRole": "SECONDARY",
                "status": "ONLINE",
                "address": "192.168.56.12:3306",
                "memberRole": "PRIMARY",
                "status": "ONLINE",
                "address": "192.168.56.13:3306",
                "memberRole": "SECONDARY",
                "status": "ONLINE",
```

⚠️ Failover-এর মুহূর্তে চলমান transaction হারায়, app error পায়। App-এ **আবার চেষ্টা** (retry) থাকতে হবে।

## 26.6 রোজকার cluster command

| কাজ | `mysqlsh --py`-তে |
|---|---|
| অবস্থা | `dba.get_cluster().status()` |
| মূল বদলানো | `c.set_primary_instance("192.168.56.11:3306")` |
| বাদ দেওয়া | `c.remove_instance("...")` |
| ছিটকে যাওয়া একজন ফেরানো | `c.rejoin_instance("...")` |
| **তিনটাই বন্ধ হয়েছিল** | `dba.reboot_cluster_from_complete_outage()` |
| ভোট হারালে (২টা মরেছে) | `c.force_quorum_using_partition_of("...")` ⚠️ বাকিরা সত্যিই মৃত নিশ্চিত হয়ে |

## 26.7 কোন পথ কার জন্য

| পথ | ভালো দিক | খারাপ দিক |
|---|---|---|
| এক server + ভালো backup | সহজ। **বেশিরভাগ ছোট site-এ যথেষ্ট** | মরলে ঘণ্টাখানেক বন্ধ |
| Source + replica, হাতে failover | সহজ, সস্তা | মানুষ লাগে |
| **InnoDB Cluster** | নিজে failover, Oracle-এর নিজের | ৩ server, কম দেরির network |
| InnoDB ClusterSet | আরেক শহরে তৈরি copy | বেশি জটিল |
| Percona XtraDB Cluster (Galera) | সবটাতে লেখা যায় | বড় transaction-এ সমস্যা |
| Cloud (RDS, Cloud SQL) | প্রায় কিছুই করতে হয় না | দাম, কম স্বাধীনতা |

## 26.8 ProxySQL কখন

Router সহজ। **ProxySQL** আরও পারে: connection কমানো (pooling), query দেখে আলাদা server-এ পাঠানো, খারাপ query আটকানো, ফল cache করা। হাজার হাজার connection হলে দেখুন। এর admin দরজা port 6032-এ, আর config বদলে `LOAD ... TO RUNTIME` ও `SAVE ... TO DISK` দুটোই লাগে:

```sql
INSERT INTO mysql_servers (hostgroup_id, hostname, port) VALUES (10, '192.168.56.11', 3306), (20, '192.168.56.12', 3306);
INSERT INTO mysql_users (username, password, default_hostgroup) VALUES ('app', '...', 10);
INSERT INTO mysql_query_rules (rule_id, active, match_digest, destination_hostgroup, apply)
VALUES (1, 1, '^SELECT.*FOR UPDATE', 10, 1), (2, 1, '^SELECT', 20, 1);
LOAD MYSQL SERVERS TO RUNTIME; SAVE MYSQL SERVERS TO DISK;
LOAD MYSQL USERS TO RUNTIME; SAVE MYSQL USERS TO DISK;
LOAD MYSQL QUERY RULES TO RUNTIME; SAVE MYSQL QUERY RULES TO DISK;
```

## ✅ Checkpoint

1. কেন তিন server?
2. Cluster থাকলে backup লাগে?
3. তিনটাই একসাথে বন্ধ হয়েছিল, এখন?

**উত্তর:** ১) ভোটে অর্ধেকের বেশি লাগে। ২) অবশ্যই, `DROP` সবখানেই যায়। ৩) `reboot_cluster_from_complete_outage()`।

## 🧪 Practice

একটা loop চালান যা Router-এ প্রতি সেকেন্ডে একটা row লেখে। মূল server বন্ধ করুন। কয় সেকেন্ড লেখা বন্ধ থাকল গুনুন।

---

[⬅ পূর্ববর্তী: Replication](25-replication.md) | [Course home](README.md) | [পরবর্তী: রোজকার পরিচর্যা ➡](27-monitoring-and-maintenance.md)
