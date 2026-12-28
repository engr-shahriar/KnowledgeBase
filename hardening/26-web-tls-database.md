# Module 26: Web Server, TLS ও Database: খোলা দরজাগুলো শক্ত করা

[⬅ পূর্ববর্তী: SELinux ও AppArmor](25-selinux-apparmor.md) | [Course home](README.md) | [পরবর্তী: VPN, Bastion ও Zero Trust ➡](27-vpn-bastion-zero-trust.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 26.1 খোলা দরজাই সবচেয়ে বিপদের

Firewall 80/443 খোলা রাখে, রাখতেই হবে। তাই আজকের বেশিরভাগ হামলা আসে **website দিয়েই**: পুরনো WordPress plugin, দুর্বল login, খোলা admin panel। Firewall এখানে সাহায্য করতে পারে না, খামের ভেতরের চিঠি সে পড়ে না।

```
Internet ─► nginx (443, TLS) ─► app (127.0.0.1:8000) ─► DB (127.0.0.1:5432)
             একমাত্র খোলা দরজা      বাইরে থেকে অদৃশ্য         বাইরে থেকে অদৃশ্য
```

---

## 26.2 nginx hardening

```nginx
# /etc/nginx/conf.d/00-hardening.conf   (http অংশে)
server_tokens off;
client_max_body_size 10m;
client_body_timeout 15s;
client_header_timeout 15s;
send_timeout 15s;

limit_req_zone  $binary_remote_addr zone=login:10m rate=5r/m;
limit_req_zone  $binary_remote_addr zone=general:10m rate=20r/s;
limit_conn_zone $binary_remote_addr zone=perip:10m;
limit_req_status 429;
```

| লাইন | মানে |
|---|---|
| `server_tokens off` | version নম্বর ঘোষণা কোরো না |
| `client_max_body_size` | ১০ MB-র বড় upload নয় |
| `*_timeout` | কচ্ছপের মতো ধীরে পাঠিয়ে লাইন আটকে রাখা (Slowloris) বন্ধ |
| `limit_req_zone ... rate=5r/m` | প্রতি IP মিনিটে ৫ request, login পাতার জন্য |
| `zone=login:10m` | হিসাবের খাতা, ১০ MB |

```nginx
server {
    listen 443 ssl;
    server_name example.com;

    ssl_certificate     /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_session_tickets off;

    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "frame-ancestors 'self'" always;

    limit_conn perip 50;

    location / {
        limit_req zone=general burst=40 nodelay;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    location = /login {
        limit_req zone=login burst=3;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    location /admin/ {
        allow 198.51.100.10;
        deny all;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }
    location ~ /\.(?!well-known) { deny all; }
}

server {
    listen 80 default_server;
    server_name _;
    return 301 https://example.com$request_uri;
}
```

| অংশ | মানে |
|---|---|
| `ssl_protocols` | শুধু আধুনিক TLS |
| `Strict-Transport-Security` | Browser এক বছর শুধু HTTPS-ই ব্যবহার করবে ⚠️ আগে HTTPS নিশ্চিত করুন |
| `nosniff` | Browser file-এর ধরন আন্দাজ করবে না |
| `frame-ancestors 'self'` | অন্য site আপনার site-কে লুকানো ফ্রেমে বসাতে পারবে না (clickjacking) |
| `location ~ /\.` | `.git`, `.env` কাউকে নয় ⭐ (Let's Encrypt-এর `.well-known` বাদে) |

⚠️ nginx-এ কোনো `location`-এর ভেতরে নিজের `add_header` থাকলে উপরের `add_header` গুলো সেখানে আর আসে না।

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -sI https://example.com | grep -iE 'server|strict|content'
```

---

## 26.3 TLS certificate (Let's Encrypt)

> 📘 ছবিসহ বিস্তারিত, আর Apache ও Java (Tomcat, Spring Boot)-তে HTTPS: [Web Server ও HTTPS course](../webserver/README.md)।

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d example.com
sudo certbot renew --dry-run
systemctl list-timers | grep certbot
```

⭐ **মেয়াদ ছোট হচ্ছে:** এখন ৯০ দিন; ১০ ফেব্রুয়ারি ২০২৭ থেকে default ৬৪ দিন, ২০২৮-এ ৪৫ দিন। নিজের cron-এ "৬০ বা ৮০ দিন পর renew" লেখা থাকলে ভাঙবে। Certbot-এর নিজের timer-কে কাজ করতে দিন, আর মেয়াদ নিয়ে alert রাখুন:

```bash
echo | openssl s_client -connect example.com:443 -servername example.com 2>/dev/null | openssl x509 -noout -enddate
```

পুরো পরীক্ষা: [SSL Labs](https://www.ssllabs.com/ssltest/) বা নিজের machine থেকে `testssl.sh`।

---

## 26.4 WAF: চিঠিও পড়ে যে দারোয়ান

**WAF** (Web Application Firewall) request-এর ভেতরটা দেখে: `' OR 1=1 --` (SQL injection) বা `<script>` থাকলে আটকায়।

| পথ | কার জন্য |
|---|---|
| Cloudflare / AWS WAF | সবচেয়ে সহজ, DDoS-ও সামলায় |
| ModSecurity বা Coraza + OWASP CRS | নিজের server-এ |
| CrowdSec AppSec | CrowdSec থাকলে |

শুরু করুন **শুধু দেখো (detection only)** mode-এ, কয়েক সপ্তাহ log দেখে তারপর আটকাও। WAF app-এর bug সারায় না, সময় কিনে দেয়।

⚠️ Cloudflare ব্যবহার করলে firewall-এ 443 শুধু [Cloudflare-এর IP](https://www.cloudflare.com/ips/)-র জন্য খুলুন। নইলে hacker আসল IP খুঁজে পাশ কাটিয়ে যাবে।

---

## 26.5 Database: কখনো রাস্তায় নয় ⭐⭐

| Database | File | লাইন |
|---|---|---|
| MariaDB/MySQL | `/etc/mysql/mariadb.conf.d/50-server.cnf` | `bind-address = 127.0.0.1` |
| PostgreSQL | `postgresql.conf` | `listen_addresses = 'localhost'` |
| Redis/Valkey | `redis.conf` | `bind 127.0.0.1 -::1`, `protected-mode yes`, ACL/`requirepass` |
| MongoDB | `mongod.conf` | `bindIp: 127.0.0.1`, `authorization: enabled` |
| Elasticsearch | `elasticsearch.yml` | `network.host: 127.0.0.1`, security চালু |

App আলাদা machine-এ হলে private IP-তে bind + firewall-এ শুধু app server।

App-এর user-কে কম ক্ষমতা:

```sql
CREATE USER 'shop'@'10.0.1.20' IDENTIFIED BY 'লম্বা-এলোমেলো-password';
GRANT SELECT, INSERT, UPDATE, DELETE ON shopdb.* TO 'shop'@'10.0.1.20';
-- DROP, FILE, SUPER, GRANT কিছুই না
```

PostgreSQL-এর `pg_hba.conf`: `hostssl shopdb shop 10.0.1.20/32 scram-sha-256`। কোথাও `trust` থাকলে মানে password ছাড়াই ঢুকতে দাও!

```bash
sudo mariadb-secure-installation       # খালি user, test DB সরানো
sudo ss -tlnp | grep -E '3306|5432|6379|27017'    # শুধু 127.0.0.1 বা private IP
```

দূর থেকে GUI দিয়ে দেখতে port খুলবেন না, SSH tunnel:

```bash
ssh -L 15432:127.0.0.1:5432 rahim@web1     # laptop-এর 15432 → server-এর ভেতরের 5432
```

(এর জন্য sshd-তে আপনার group-এর `AllowTcpForwarding local` লাগবে, Module 06।)

---

## 26.6 ভুলে যাওয়া দরজা

- phpMyAdmin, Adminer, Jenkins, Grafana, Portainer, Webmin: VPN-এর পেছনে
- `/server-status`, `/metrics`, `/debug`, `/actuator`: ভেতরের IP শুধু
- Backup file: `site.zip`, `db.sql` web folder-এ রাখবেন না
- Docker API (2375) কখনো network-এ নয়: এটা পাওয়া মানে root পাওয়া

---

## ✅ Checkpoint

- [ ] শুধু nginx বাইরে, app ও DB ভেতরে
- [ ] Login-এ rate limit
- [ ] `.git`, `.env` বন্ধ, প্রমাণসহ
- [ ] Certificate-এর নতুন মেয়াদ ও alert
- [ ] DB user-এর least privilege

## 🧪 Practice

1. `python3 -m http.server 8000 --bind 127.0.0.1`-এর সামনে nginx বসান, `/.env` চেয়ে 403 দেখুন।
2. `for i in $(seq 10); do curl -s -o /dev/null -w '%{http_code}\n' https://site/login; done` দিয়ে 429 ধরুন।
3. `nmap -Pn -p 3306,5432,6379,27017` দিয়ে বাইরে থেকে প্রমাণ করুন DB অদৃশ্য।

---

[⬅ পূর্ববর্তী: SELinux ও AppArmor](25-selinux-apparmor.md) | [Course home](README.md) | [পরবর্তী: VPN, Bastion ও Zero Trust ➡](27-vpn-bastion-zero-trust.md)
