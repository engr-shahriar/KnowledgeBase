# Module 03: Apache: install থেকে config

[⬅ পূর্ববর্তী: Nginx](02-nginx.md) | [Course home](README.md) | [পরবর্তী: Certificate ➡](04-certificates.md)

**Level:** Beginner → Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 3.1 Install

⚠️ একই machine-এ Nginx থাকলে আগে `sudo systemctl disable --now nginx`।

```bash
# 🟠 Debian/Ubuntu: নাম apache2
sudo apt update && sudo apt install -y apache2
sudo systemctl enable --now apache2
sudo ufw allow 'Apache Full'

# 🔴 RHEL/Rocky/Alma: নাম httpd
sudo dnf install -y httpd mod_ssl
sudo systemctl enable --now httpd
sudo firewall-cmd --permanent --add-service={http,https} && sudo firewall-cmd --reload

curl -I http://localhost
```

## 3.2 দুই পরিবারের বড় পার্থক্য ⭐

| কী | 🟠 Ubuntu | 🔴 RHEL |
|---|---|---|
| Service | `apache2` | `httpd` |
| মূল config | `/etc/apache2/apache2.conf` | `/etc/httpd/conf/httpd.conf` |
| আপনার site | `/etc/apache2/sites-available/shop.conf` + `a2ensite` | `/etc/httpd/conf.d/shop.conf` |
| Module | `a2enmod ssl` | package install (`mod_ssl`), তারপর নিজেই চালু |
| Log | `/var/log/apache2/` | `/var/log/httpd/` |
| User | `www-data` | `apache` |
| পরীক্ষা | `sudo apache2ctl configtest` | `sudo apachectl configtest` |

![Apache config: Ubuntu-র সুইচ বোর্ড](images/apache-config.svg)

| সুইচ | ON | OFF |
|---|---|---|
| Site | `sudo a2ensite shop` | `sudo a2dissite 000-default` |
| Module | `sudo a2enmod headers` | `sudo a2dismod status` |
| Config | `sudo a2enconf security` | `sudo a2disconf charset` |

## 3.3 প্রথম site: VirtualHost ⭐

**VirtualHost** = এক বাড়িতে একাধিক দোকান। কোন নামে ডাকা হয়েছে (`ServerName`) দেখে Apache দোকান বাছে।

```bash
sudo mkdir -p /var/www/shop
echo '<h1>Hello Apache</h1>' | sudo tee /var/www/shop/index.html
```

```apache
# /etc/apache2/sites-available/first.conf
<VirtualHost *:80>
    ServerName  first.lab
    ServerAlias www.first.lab
    DocumentRoot /var/www/shop

    <Directory /var/www/shop>
        Options -Indexes +FollowSymLinks
        AllowOverride None
        Require all granted
    </Directory>

    ErrorLog  ${APACHE_LOG_DIR}/first.error.log
    CustomLog ${APACHE_LOG_DIR}/first.access.log combined
</VirtualHost>
```

🔴 RHEL-এ file-টা `/etc/httpd/conf.d/first.conf`, আর `${APACHE_LOG_DIR}`-এর জায়গায় `/var/log/httpd`।

| লাইন | মানে |
|---|---|
| `# ...` | মন্তব্য। ⚠️ Apache-তে মন্তব্য **আলাদা লাইনে** লিখতে হয়, নির্দেশের পরে একই লাইনে নয় (Nginx-এ দুটোই চলে) |
| `*:80` | যেকোনো IP, port 80 |
| `ServerName` / `ServerAlias` | আসল নাম / বাড়তি নাম |
| `DocumentRoot` | File কোথায় |
| `-Indexes` | index না থাকলে file-এর তালিকা দেখিও না ⭐ |
| `AllowOverride None` | `.htaccess` উপেক্ষা (দ্রুত ও নিরাপদ) |
| `Require all granted` | সবাই ঢুকতে পারে |

```bash
sudo a2ensite first && sudo a2dissite 000-default      # 🟠
sudo apache2ctl configtest && sudo systemctl reload apache2
curl -H 'Host: first.lab' http://localhost
sudo apache2ctl -S                                     # ⭐ কোন নামে কোন file, এক নজরে
```

Lab-এ `-S`-এর আসল উত্তর:

```
*:80                   shop.lab (/etc/apache2/sites-enabled/shop.conf:4)
*:443                  shop.lab (/etc/apache2/sites-enabled/shop.conf:12)
```

কোনো নাম না মিললে **তালিকার প্রথম** VirtualHost সাড়া দেয়।

## 3.4 Module: দরকারি ক্ষমতা

| Module | কাজ |
|---|---|
| `ssl` | HTTPS |
| `http2` | HTTP/2 (দ্রুত) |
| `headers` | Header যোগ/বাদ |
| `rewrite` | URL বদলানো |
| `proxy`, `proxy_http` | পেছনের app |
| `proxy_balancer`, `lbmethod_byrequests` | Load balancing |
| `deflate`, `expires` | ছোট করে পাঠানো, cache |

```bash
sudo a2enmod ssl http2 headers rewrite proxy proxy_http && sudo systemctl restart apache2   # 🟠
apache2ctl -M        # চালু module-এর তালিকা   (🔴 httpd -M)
```

## 3.5 Rewrite, redirect ও `.htaccess`

```apache
# /etc/apache2/sites-available/rewrite.conf
<VirtualHost *:80>
    ServerName rw.lab
    ServerAlias www.rw.lab
    DocumentRoot /var/www/shop

    # সহজ কাজে Redirect-ই যথেষ্ট
    Redirect permanent /old-page /new-page

    # জটিল কাজে rewrite
    RewriteEngine On
    # শর্ত: নাম www দিয়ে শুরু
    RewriteCond %{HTTP_HOST} ^www\.(.+)$ [NC]
    # www ছাড়া নামে পাঠাও
    RewriteRule ^ http://%1%{REQUEST_URI} [R=301,L]

    <FilesMatch "^\.(env|git)">
        Require all denied
    </FilesMatch>
    RedirectMatch 404 "/\.git"
</VirtualHost>
```

`[NC]` = বড়/ছোট হাতের সমান, `[R=301]` = স্থায়ী redirect, `[L]` = এখানেই শেষ।

**`.htaccess`** = কোনো folder-এ রাখা ছোট config। WordPress এটা ব্যবহার করে। কাজ করাতে সেই `<Directory>`-তে `AllowOverride All` লাগে। নিজের server হলে VirtualHost-এই লিখুন: প্রতি request-এ Apache-কে folder-এ folder-এ `.htaccess` খুঁজতে হয় না।

## 3.6 Reverse proxy ও load balancing

```apache
# /etc/apache2/sites-available/proxy.conf
<VirtualHost *:80>
    ServerName app.lab
    # আসল Host নাম পাঠাও
    ProxyPreserveHost On
    # 443-এর VirtualHost-এ "https"
    RequestHeader set X-Forwarded-Proto "http"
    ProxyPass        / http://127.0.0.1:8080/
    # app-এর redirect ঠিক করে
    ProxyPassReverse / http://127.0.0.1:8080/
</VirtualHost>
```

```apache
# /etc/apache2/sites-available/balancer.conf
# লাগবে: a2enmod proxy_balancer lbmethod_byrequests
<Proxy "balancer://shop">
    BalancerMember "http://127.0.0.1:8081"
    BalancerMember "http://127.0.0.1:8082"
    BalancerMember "http://127.0.0.1:8083" status=+H
</Proxy>
<VirtualHost *:80>
    ServerName big.lab
    ProxyPass        / "balancer://shop/"
    ProxyPassReverse / "balancer://shop/"
</VirtualHost>
```

`status=+H` = hot standby, বাকিরা মরলে তবেই। 🔴 RHEL-এ SELinux: `sudo setsebool -P httpd_can_network_connect 1`

⚠️ `ProxyPass`-এর দুই পাশে `/`-এর মিল রাখুন: দুটোতেই থাকবে, বা কোনোটাতেই নয়।

## 3.7 Password দিয়ে ঢোকা

```bash
sudo apt install -y apache2-utils        # 🔴 httpd-tools
sudo htpasswd -c -B /etc/apache2/.htpasswd rahim      # -c শুধু প্রথমবার! আবার দিলে file মুছে নতুন হয়
```

```apache
# /etc/apache2/conf-available/admin-auth.conf
<Location /admin>
    AuthType Basic
    AuthName "Office only"
    AuthUserFile /etc/apache2/.htpasswd
    Require valid-user
</Location>
```

⚠️ Basic auth password প্রায় খোলা অবস্থায় পাঠায়। **শুধু HTTPS-এর উপর** ব্যবহার করুন।

## 3.8 সমস্যা হলে

| দেখলেন | মানে |
|---|---|
| `Invalid command 'ProxyPass'...` / `'RequestHeader'` | Module চালু নেই: `a2enmod proxy proxy_http` / `headers` |
| `... has too many arguments` / `takes one argument` | নির্দেশের একই লাইনে `#` মন্তব্য, বা quote বাদ পড়েছে |
| `AH00558: Could not reliably determine the server's fully qualified domain name` | ক্ষতি নেই; `ServerName localhost` লিখলে চলে যায় |
| `(98)Address already in use: AH00072` | Port দখল: `ss -tlnp` |
| 403 + `AH01630: client denied by server configuration` | `Require all granted` নেই |
| 403 + `Permission denied` | Folder-এর permission, বা 🔴 SELinux: `sudo restorecon -Rv /var/www/shop` |
| 503 | পেছনের app বন্ধ |

Lab-এ Tomcat বন্ধ রেখে `/app/` চাইলে (Nginx দেয় 502, Apache দেয় 503):

```
(111)Connection refused: AH00957: http: attempt to connect to 127.0.0.1:8080 (127.0.0.1:8080) failed
```

---

## ✅ Checkpoint

- [ ] `a2ensite`, `a2enmod` কী করে (symlink)
- [ ] VirtualHost-এর প্রতিটা লাইন
- [ ] `apache2ctl -S` পড়তে পারি
- [ ] 🟠 ও 🔴-এর path পার্থক্য

## 🧪 Practice

1. দুটো VirtualHost বানান, `-S` দিয়ে মিলান।
2. `a2dismod headers` করে proxy site-এর error দেখুন, তারপর ঠিক করুন।
3. একই site Nginx-এ আর Apache-তে বানিয়ে config পাশাপাশি রাখুন।

---

[⬅ পূর্ববর্তী: Nginx](02-nginx.md) | [Course home](README.md) | [পরবর্তী: Certificate ➡](04-certificates.md)
