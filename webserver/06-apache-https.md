# Module 06: Apache-তে HTTPS

[⬅ পূর্ববর্তী: Nginx-এ HTTPS](05-nginx-https.md) | [Course home](README.md) | [পরবর্তী: Java-তে HTTPS ➡](07-java-https.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 6.1 সহজ পথ: certbot

`ServerName shop.com` সহ port 80-র VirtualHost চললে ([Module 03](03-apache.md)):

```bash
sudo apt install -y certbot python3-certbot-apache      # 🔴 EPEL থেকে: certbot python3-certbot-apache mod_ssl
sudo certbot --apache -d shop.com -d www.shop.com
curl -I https://shop.com
```

Certbot পাশে একটা `shop-le-ssl.conf` বানায়, আর পুরনোটায় redirect বসায়।

## 6.2 হাতে করা: পুরো config ⭐

File: [`labs/apache/shop.conf`](labs/apache/shop.conf)

```apache
# 🟠 /etc/apache2/sites-available/shop.conf    🔴 /etc/httpd/conf.d/shop.conf

# দরজা ১: port 80, শুধু HTTPS-এ পাঠানোর জন্য
<VirtualHost *:80>
    ServerName shop.lab
    ServerAlias www.shop.lab
    DocumentRoot /var/www/shop
    RedirectMatch permanent "^/(?!\.well-known/acme-challenge/)(.*)" "https://shop.lab/$1"
</VirtualHost>

# দরজা ২: port 443, আসল site
<VirtualHost *:443>
    ServerName shop.lab
    ServerAlias www.shop.lab
    DocumentRoot /var/www/shop
    Protocols h2 http/1.1

    SSLEngine on
    SSLCertificateFile    /etc/ssl/shop/fullchain.pem
    SSLCertificateKeyFile /etc/ssl/shop/privkey.pem
    SSLProtocol -all +TLSv1.2 +TLSv1.3
    SSLHonorCipherOrder off

    <Directory /var/www/shop>
        Options -Indexes +FollowSymLinks
        AllowOverride None
        Require all granted
    </Directory>

    # Java app (Tomcat) পেছনে
    ProxyPreserveHost On
    RequestHeader set X-Forwarded-Proto "https"
    ProxyPass        /app/ http://127.0.0.1:8080/app/
    ProxyPassReverse /app/ http://127.0.0.1:8080/app/
</VirtualHost>
```

Java app না থাকলে শেষের proxy অংশ বাদ দিন।

### প্রতিটা লাইন কেন

| লাইন | সহজ কথা |
|---|---|
| `RedirectMatch ... (?!...)` | Let's Encrypt-এর পরীক্ষার ঠিকানা ছাড়া সবাইকে HTTPS-এ পাঠাও |
| `Protocols h2 http/1.1` | HTTP/2, না পারলে 1.1 |
| `SSLEngine on` | এই VirtualHost-এ তালা চালু |
| `SSLCertificateFile` | ⭐ `fullchain.pem`। Apache 2.4.8+ এক file-এই chain পড়ে; পুরনো `SSLCertificateChainFile` লাগে না |
| `SSLCertificateKeyFile` | গোপন চাবি |
| `SSLProtocol -all +TLSv1.2 +TLSv1.3` | সব বাদ, তারপর শুধু এই দুটো |

## 6.3 চালু ও প্রমাণ

```bash
cd webserver/labs && bash make-certs.sh shop.lab
sudo mkdir -p /etc/ssl/shop /var/www/shop
sudo cp certs/fullchain.pem certs/privkey.pem /etc/ssl/shop/ && sudo chmod 600 /etc/ssl/shop/privkey.pem
sudo cp site/index.html /var/www/shop/
echo '127.0.0.1 shop.lab www.shop.lab' | sudo tee -a /etc/hosts

# 🟠 Ubuntu
sudo cp apache/shop.conf /etc/apache2/sites-available/
sudo a2enmod ssl http2 headers proxy proxy_http
sudo a2ensite shop && sudo a2dissite 000-default
sudo apache2ctl configtest && sudo systemctl restart apache2

# 🔴 RHEL
sudo cp apache/shop.conf /etc/httpd/conf.d/
sudo restorecon -Rv /etc/ssl/shop /var/www/shop
sudo apachectl configtest && sudo systemctl restart httpd

curl -I 'http://shop.lab/a?x=1'
curl --cacert certs/root.crt https://shop.lab/ -o /dev/null -w '%{http_code} HTTP/%{http_version}\n'
```

```
HTTP/1.1 301 Moved Permanently
Location: https://shop.lab/a?x=1
200 HTTP/2
```

⚠️ **`Syntax OK` মানে certificate ঠিক, তা নয়।** Lab-এ ভুল key দিয়েও `configtest` বলেছে `Syntax OK`, তারপর Apache চালুই হয়নি; কারণ লেখা ছিল শুধু error.log-এ:

```
AH02565: Certificate and private key shop.lab:443:0 from /etc/ssl/shop/fullchain.pem and /etc/ssl/shop/privkey.pem do not match
```

তাই restart-এর আগে [Module 04](04-certificates.md)-এর key মেলানোর পরীক্ষা করুন। (Nginx-এর `nginx -t` এটা আগেই ধরে।)

## 6.4 একাধিক site ও HSTS

- আরেক site = আরেক `<VirtualHost *:443>`, আলাদা `ServerName` ও certificate। SNI বাকিটা সামলায়।
- কোন নামে কোন VirtualHost: `sudo apache2ctl -S`
- HSTS: `Header always set Strict-Transport-Security "max-age=300"`, ছোট থেকে শুরু (কারণ [Module 05](05-nginx-https.md))।

## 6.5 Nginx ও Apache পাশাপাশি

| কাজ | Nginx | Apache |
|---|---|---|
| তালা চালু | `listen 443 ssl;` | `SSLEngine on` |
| Certificate | `ssl_certificate` | `SSLCertificateFile` |
| Key | `ssl_certificate_key` | `SSLCertificateKeyFile` |
| Version | `ssl_protocols TLSv1.2 TLSv1.3;` | `SSLProtocol -all +TLSv1.2 +TLSv1.3` |
| HTTP/2 | `http2 on;` | `Protocols h2 http/1.1` |
| Redirect | `return 301 https://$host$request_uri;` | `Redirect permanent / https://shop.com/` |
| App-এ পাঠানো | `proxy_pass` | `ProxyPass` + `ProxyPassReverse` |

---

## ✅ Checkpoint

- [ ] HTTPS-এর জন্য কোন কোন module লাগে
- [ ] `Syntax OK`-এর সীমা
- [ ] `apache2ctl -S`-এ 443 দেখি

## 🧪 Practice

1. `a2dismod headers` করে `configtest` চালান; বার্তা পড়ে ঠিক করুন।
2. ইচ্ছা করে অন্য key দিন, error.log-এ `AH02565` খুঁজুন।

---

[⬅ পূর্ববর্তী: Nginx-এ HTTPS](05-nginx-https.md) | [Course home](README.md) | [পরবর্তী: Java-তে HTTPS ➡](07-java-https.md)
