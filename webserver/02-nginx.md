# Module 02: Nginx: install থেকে config

[⬅ পূর্ববর্তী: ধারণা](01-web-https-concepts.md) | [Course home](README.md) | [পরবর্তী: Apache ➡](03-apache.md)

**Level:** Beginner → Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 2.1 Install

```bash
# 🟠 Debian/Ubuntu
sudo apt update && sudo apt install -y nginx
# 🔴 RHEL/Rocky/Alma
sudo dnf install -y nginx

sudo systemctl enable --now nginx     # এখনই চালু + boot-এও চালু
curl -I http://localhost              # HTTP/1.1 200 OK দেখলেই সফল
```

Firewall-এ দরজা খুলুন:

```bash
sudo ufw allow 'Nginx Full'                                                   # 🟠 80 ও 443
sudo firewall-cmd --permanent --add-service={http,https} && sudo firewall-cmd --reload   # 🔴
```

⚠️ Cloud VM (AWS, Azure...) হলে সেখানকার **security group**-এও 80 ও 443 খুলতে হবে।

## 2.2 কোন file কোথায়

| কী | 🟠 Ubuntu | 🔴 RHEL |
|---|---|---|
| মূল config | `/etc/nginx/nginx.conf` | একই |
| আপনার site | `/etc/nginx/conf.d/*.conf` বা `sites-available/` + `sites-enabled/` | `/etc/nginx/conf.d/*.conf` |
| Default page | `/var/www/html` | `/usr/share/nginx/html` |
| Log | `/var/log/nginx/access.log`, `error.log` | একই |
| চলে কোন user-এ | `www-data` | `nginx` |

💡 এই course-এ `conf.d/` ব্যবহার করব, দুই পরিবারেই একই।

## 2.3 Config কীভাবে সাজানো ⭐

![Nginx config = বাক্সের ভেতরে বাক্স](images/nginx-config.svg)

তিনটা নিয়ম:

1. প্রতিটা নির্দেশ **`;`** দিয়ে শেষ।
2. `{ }` = একটা বাক্স। বাইরের নিয়ম ভেতরেও চলে।
3. বদলানোর পর সবসময়: **পরীক্ষা, তারপর reload**।

```bash
sudo nginx -t && sudo systemctl reload nginx
#          │        └─ চলমান visitor-দের না কেটে নতুন config
#          └─ test: ভুল থাকলে কোন file-এর কোন line, বলে দেবে
```

## 2.4 প্রথম site

```bash
sudo mkdir -p /var/www/shop
echo '<h1>Hello Shop</h1>' | sudo tee /var/www/shop/index.html
```

```nginx
# /etc/nginx/conf.d/first.conf
server {
    listen 80;                          # কোন দরজায়
    server_name first.lab www.first.lab; # কোন নামে ডাকলে সাড়া দেব
    root /var/www/shop;                 # file কোন folder-এ
    index index.html;                   # folder চাইলে কোন file

    location / {
        try_files $uri $uri/ =404;      # file আছে? folder আছে? নইলে 404
    }

    access_log /var/log/nginx/first.access.log;
    error_log  /var/log/nginx/first.error.log;
}
```

```bash
sudo nginx -t && sudo systemctl reload nginx
curl -H 'Host: first.lab' http://localhost      # DNS ছাড়াই পরীক্ষা
```

নিজের PC-র browser-এ দেখতে hosts file-এ লিখুন: `SERVER_IP first.lab` (Linux/macOS `/etc/hosts`, Windows `C:\Windows\System32\drivers\etc\hosts`)।

**একাধিক site:** আরেকটা file, আরেকটা `server { }`, আলাদা `server_name`। IP একই থাকবে; Nginx `Host` নাম দেখে ঠিক করে। কোনো নাম না মিললে `listen 80 default_server;` লেখা site-টা সাড়া দেয়।

## 2.5 `location`: কোন ঠিকানায় কী হবে

![Request এলে Nginx কোন location বাছে](images/nginx-location.svg)

```nginx
# /etc/nginx/conf.d/locations.conf
server {
    listen 80;
    server_name loc.lab;
    root /var/www/shop;

    location = /health { default_type text/plain; return 200 "ok\n"; }   # হুবহু /health
    location ^~ /static/ { expires 30d; }                       # regex না দেখেই এটা
    location ~* \.(png|jpg|css|js)$ { expires 7d; }             # ~* = বড়/ছোট হাতের সব
    location ~ /\.(?!well-known) { deny all; }                  # .env, .git লুকাও ⭐
    location / { try_files $uri $uri/ =404; }
}
```

**`root` বনাম `alias`** (`/docs/a.html` চাইলে):

| লিখলেন | খোঁজে |
|---|---|
| `location /docs/ { root /srv; }` | `/srv/docs/a.html` (নামটা জুড়ে যায়) |
| `location /docs/ { alias /srv/manual/; }` | `/srv/manual/a.html` (নামটা বদলে যায়) |

## 2.6 Reverse proxy: পেছনে Java, Node বা Python ⭐

```nginx
# /etc/nginx/conf.d/proxy.conf
server {
    listen 80;
    server_name app.lab;

    location / {
        proxy_pass http://127.0.0.1:8080;                              # আসল app এখানে
        proxy_set_header Host              $host;                      # visitor কোন নামে এসেছে
        proxy_set_header X-Real-IP         $remote_addr;               # visitor-এর আসল IP
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;                    # http নাকি https ⭐
        proxy_read_timeout 60s;                                        # app কত সময় পাবে
    }
}
```

`X-Forwarded-Proto` না দিলে app ভাবে সবাই HTTP-তে এসেছে: ভুল link, বা অসীম redirect।

**শেষের `/`-এর ফাঁদ** (`/app/user` চাইলে):

| `location /app/`-এ লিখলেন | App পায় |
|---|---|
| `proxy_pass http://127.0.0.1:8080;` | `/app/user` |
| `proxy_pass http://127.0.0.1:8080/;` | `/user` (`/app/` কেটে যায়) |

🔴 RHEL-এ 502 আর log-এ `Permission denied`? SELinux: `sudo setsebool -P httpd_can_network_connect 1`

## 2.7 Load balancing, WebSocket, গতি ও সুরক্ষা

```nginx
# /etc/nginx/conf.d/advanced.conf
upstream shop_app {
    least_conn;                                   # যার কাজ কম, তাকে দাও
    server 127.0.0.1:8081 max_fails=3 fail_timeout=30s;
    server 127.0.0.1:8082 max_fails=3 fail_timeout=30s;
    server 127.0.0.1:8083 backup;                 # বাকিরা মরলে তবেই
}
map $http_upgrade $connection_upgrade { default upgrade; '' close; }
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;       # প্রতি IP মিনিটে ৫ বার
limit_req_status 429;                             # বেশি হলে "Too Many Requests" (default 503)

server {
    listen 80;
    server_name big.lab;
    server_tokens off;                            # version লুকাও
    client_max_body_size 20m;                     # upload সীমা (default 1m → 413 error)
    gzip_types text/css application/javascript application/json image/svg+xml;

    location / { proxy_pass http://shop_app; }

    location /ws/ {                               # WebSocket
        proxy_pass http://shop_app;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
    }

    location /login {
        limit_req zone=login burst=5 nodelay;     # password অনুমান ঠেকাও
        proxy_pass http://shop_app;
    }

    location /admin/ {
        allow 192.168.10.0/24;                    # শুধু office
        deny all;
        proxy_pass http://shop_app;
    }
}
```

## 2.8 সমস্যা হলে

| দেখলেন | মানে | করণীয় |
|---|---|---|
| `bind() to 0.0.0.0:80 failed (98: Address already in use)` | অন্য কেউ (প্রায়ই Apache) দরজা দখল করেছে | `sudo ss -tlnp \| grep ':80 '` |
| 403 | File পড়ার অনুমতি নেই, বা index নেই | `namei -l /var/www/shop/index.html` |
| 404 | `root` ভুল | error.log-এ যে path খুঁজেছে, দেখুন |
| 502 | পেছনের app বন্ধ | নিচে |
| 504 | App ধীর | App-এর log, `proxy_read_timeout` |
| ভুল site খোলে | `server_name` মেলেনি | `sudo nginx -T \| grep server_name` |

Lab-এ Tomcat বন্ধ রেখে `/app/` চাইলে error.log আসলে যা লেখে:

```
connect() failed (111: Connection refused) while connecting to upstream, ... upstream: "http://127.0.0.1:8080/app/"
```

---

## ✅ Checkpoint

- [ ] `nginx -t` তারপর `reload`, অভ্যাস হয়েছে
- [ ] দুটো site একই IP-তে
- [ ] `=`, `^~`, `~`, prefix-এর ক্রম
- [ ] Proxy-র চারটা header কেন লাগে

## 🧪 Practice

1. `first.lab` ও `second.lab` নামে দুটো site বানান, আলাদা লেখা সহ।
2. `python3 -m http.server 8080` চালিয়ে তার সামনে `app.lab` proxy বসান। Python বন্ধ করে 502 দেখুন, log পড়ুন।
3. ইচ্ছা করে একটা `;` মুছে `nginx -t`-র বার্তা পড়ুন।

---

[⬅ পূর্ববর্তী: ধারণা](01-web-https-concepts.md) | [Course home](README.md) | [পরবর্তী: Apache ➡](03-apache.md)
