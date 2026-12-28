# Module 05: Nginx-এ HTTPS

[⬅ পূর্ববর্তী: Certificate](04-certificates.md) | [Course home](README.md) | [পরবর্তী: Apache-তে HTTPS ➡](06-apache-https.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 5.1 সহজ পথ: certbot সব করে দেয়

আসল domain থাকলে, আর `server_name shop.com www.shop.com;` সহ port 80-র site চললে ([Module 02](02-nginx.md)):

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d shop.com -d www.shop.com
curl -I https://shop.com
```

Certificate আনা, config বদলানো, HTTP → HTTPS redirect আর auto-renew, সব শেষ। নিচের অংশ পড়ুন, যেন **কী বদলেছে** বোঝেন।

## 5.2 হাতে করা: পুরো config ⭐

দুটো দরজা: 80 শুধু পথ দেখায়, 443 আসল কাজ করে। File: [`labs/nginx/shop.conf`](labs/nginx/shop.conf)

```nginx
# /etc/nginx/conf.d/shop.conf

# দরজা ১: port 80, শুধু HTTPS-এ পাঠানোর জন্য
server {
    listen 80;
    listen [::]:80;
    server_name shop.lab www.shop.lab;

    location /.well-known/acme-challenge/ { root /var/www/shop; }   # Let's Encrypt-এর পরীক্ষা
    location / { return 301 https://$host$request_uri; }
}

# দরজা ২: port 443, আসল site
server {
    listen 443 ssl;
    listen [::]:443 ssl;
    http2 on;
    server_name shop.lab www.shop.lab;

    ssl_certificate     /etc/ssl/shop/fullchain.pem;    # certificate + intermediate
    ssl_certificate_key /etc/ssl/shop/privkey.pem;      # গোপন চাবি
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 1d;

    root /var/www/shop;
    index index.html;
    location / { try_files $uri $uri/ =404; }

    location /app/ {                                    # Java app (Tomcat) পেছনে
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Let's Encrypt হলে path দুটো `/etc/letsencrypt/live/shop.com/fullchain.pem` ও `privkey.pem`।

### প্রতিটা লাইন কেন

| লাইন | সহজ কথা |
|---|---|
| `return 301 https://...` | "এই দরজা নয়, পাশের তালা-দেওয়া দরজায় যান" |
| `acme-challenge` | নবায়নের সময় Let's Encrypt port 80-তে এখানে আসে |
| `listen 443 ssl` | এই দরজায় তালা চালু। `ssl` ভুললে site ভাঙবে |
| `http2 on` | এক connection-এ অনেক file, দ্রুত। (1.25.1-এর আগের version-এ: `listen 443 ssl http2;`) |
| `ssl_certificate` | ⭐ `fullchain.pem`, `cert.pem` নয় |
| `ssl_protocols` | পুরনো দুর্বল তালা (TLS 1.0, 1.1) বাদ |
| `ssl_prefer_server_ciphers off` | Browser নিজের জন্য দ্রুততমটা বাছুক |
| `ssl_session_cache` | ফিরে আসা visitor-এর তালা তাড়াতাড়ি লাগে |

💡 `ssl_ciphers` লিখিনি ইচ্ছা করেই: নতুন Nginx/OpenSSL-এর default ভালো। Internet থেকে পুরনো লম্বা cipher তালিকা copy করলে নিরাপত্তা বরং কমতে পারে।

## 5.3 চালু ও প্রমাণ

```bash
cd webserver/labs && bash make-certs.sh shop.lab
sudo mkdir -p /etc/ssl/shop /var/www/shop
sudo cp certs/fullchain.pem certs/privkey.pem /etc/ssl/shop/ && sudo chmod 600 /etc/ssl/shop/privkey.pem
sudo cp site/index.html /var/www/shop/
sudo cp nginx/shop.conf /etc/nginx/conf.d/
echo '127.0.0.1 shop.lab www.shop.lab' | sudo tee -a /etc/hosts
sudo nginx -t && sudo systemctl reload nginx

curl -I 'http://shop.lab/a?x=1'                    # redirect হয়?
curl --cacert certs/root.crt https://shop.lab/     # তালা সহ page আসে?
```

```
HTTP/1.1 301 Moved Permanently
Location: https://shop.lab/a?x=1          ← ঠিকানা ও ?x=1 অক্ষত
```

ভেতরটা দেখুন:

```bash
echo | openssl s_client -connect shop.lab:443 -servername shop.lab -CAfile certs/root.crt 2>/dev/null \
  | grep -E ' s:| i:|group|^New|Verify return'
```

```
 0 s:CN=shop.lab                          ← আপনার certificate
   i:O=Lab, CN=Lab Intermediate CA
 1 s:O=Lab, CN=Lab Intermediate CA        ← chain-ও পাঠাচ্ছে ✅
   i:O=Lab, CN=Lab Root CA
Negotiated TLS1.3 group: X25519MLKEM768   ← quantum কম্পিউটারের যুগের তালা (OpenSSL 3.5+), নিজে থেকেই
New, TLSv1.3, Cipher is TLS_AES_256_GCM_SHA384
Verify return code: 0 (ok)
```

## 5.4 একাধিক HTTPS site

প্রতিটা site-এর আলাদা file, আলাদা `server_name`, আলাদা certificate। IP ও port 443 একই। Nginx SNI দেখে ঠিক certificate দেয়।

অচেনা নামে এলে ভুল site না দেখিয়ে দরজা বন্ধ করুন:

```nginx
# /etc/nginx/conf.d/00-default.conf
server {
    listen 443 ssl default_server;
    server_name _;
    ssl_reject_handshake on;        # certificate-ই দেখাব না
}
```

## 5.5 HSTS: "সবসময় HTTPS-এ এসো"

সব ঠিক চললে 443-এর `server`-এ যোগ করুন:

```
add_header Strict-Transport-Security "max-age=300" always;
```

⚠️ ছোট থেকে শুরু: ৩০০ সেকেন্ড → ১ সপ্তাহ → ১ বছর (`31536000`)। এই সময়ে HTTPS ভাঙলে visitor "তবু যাও" চাপতেও পারবে না। `includeSubDomains` দেওয়ার আগে নিশ্চিত হোন সব subdomain-এ HTTPS আছে।

---

## ✅ Checkpoint

- [ ] দুই `server { }`-এর কাজ আলাদা করে বলতে পারি
- [ ] `s_client`-এ 0 আর 1, দুটোই দেখি
- [ ] HSTS কেন ছোট থেকে শুরু

## 🧪 Practice

1. `fullchain.pem`-এর জায়গায় `cert.pem` দিয়ে `curl` ও `s_client` চালান। কী error? ([Module 08](08-renew-troubleshoot.md))
2. `blog.lab` নামে দ্বিতীয় HTTPS site যোগ করুন।
3. `/app/`-এর পেছনে কিছু বসান: `mkdir -p /tmp/w/app && echo hi > /tmp/w/app/index.html && python3 -m http.server 8080 --bind 127.0.0.1 -d /tmp/w`, তারপর `https://shop.lab/app/` খুলুন।

---

[⬅ পূর্ববর্তী: Certificate](04-certificates.md) | [Course home](README.md) | [পরবর্তী: Apache-তে HTTPS ➡](06-apache-https.md)
