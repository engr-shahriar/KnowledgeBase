# Module 04: Certificate জোগাড় করা

[⬅ পূর্ববর্তী: Apache](03-apache.md) | [Course home](README.md) | [পরবর্তী: Nginx-এ HTTPS ➡](05-nginx-https.md)

**Level:** Beginner → Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 4.1 কোন পথ আপনার?

| আপনার অবস্থা | পথ | খরচ | Browser মানে? |
|---|---|---|---|
| Internet-এ আসল domain | **ক) Let's Encrypt** ⭐ | বিনা মূল্যে | ✅ |
| Bank/সরকারি নিয়মে নির্দিষ্ট CA লাগে | **খ) কেনা certificate** | টাকা | ✅ |
| Office-এর ভেতরে, বা শেখার lab | **গ) নিজের CA** | বিনা মূল্যে | শুধু যেখানে root বসাবেন |

তালার জোর তিনটাতেই সমান। পার্থক্য শুধু **কে চেনে**।

## 4.2 ক) Let's Encrypt ⭐

![Let's Encrypt কীভাবে certificate দেয়](images/acme-flow.svg)

**শর্ত:** domain-এর DNS A record আপনার server-এর IP দেখায়, আর port 80 বাইরে থেকে খোলা।

```bash
dig +short shop.com                                   # আপনার server-এর IP আসছে তো?
sudo apt install -y certbot                           # 🔴 dnf install epel-release, তারপর certbot
```

| আপনার server | Command |
|---|---|
| Nginx (নিজেই config বদলায়) | `sudo apt install python3-certbot-nginx` → `sudo certbot --nginx -d shop.com -d www.shop.com` |
| Apache (নিজেই config বদলায়) | `sudo apt install python3-certbot-apache` → `sudo certbot --apache -d shop.com -d www.shop.com` |
| শুধু file চাই, server চালু থাকবে | `sudo certbot certonly --webroot -w /var/www/shop -d shop.com` |
| Port 80 খালি (শুধু Tomcat) | `sudo certbot certonly --standalone -d shop.com` |
| সব subdomain (`*.shop.com`) | DNS দিয়ে প্রমাণ: `--dns-cloudflare`-এর মতো plugin |

💡 প্রথমবার `--dry-run` দিয়ে পরীক্ষা করুন। বারবার ভুল করলে Let's Encrypt কিছু সময়ের জন্য আটকে দেয় (rate limit)।

File পাবেন এখানে:

```
/etc/letsencrypt/live/shop.com/
├── privkey.pem      🔒 গোপন চাবি
├── cert.pem         শুধু আপনার certificate
├── chain.pem        Intermediate
└── fullchain.pem    cert + chain  ⭐ প্রায় সবসময় এটাই দেবেন
```

⚠️ এগুলো symlink; নবায়নে পেছনের file বদলায়। Config-এ সবসময় `live/`-এর path দিন, `archive/`-এর নয়।

## 4.3 খ) কেনা certificate: CSR পাঠানো

```bash
umask 077                                                        # নতুন file শুধু আমি পড়তে পারব
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out shop.key
openssl req -new -key shop.key -out shop.csr \
  -subj "/C=BD/O=Shop Ltd/CN=shop.com" \
  -addext "subjectAltName=DNS:shop.com,DNS:www.shop.com"
openssl req -in shop.csr -noout -text | grep -A1 'Alternative'   # নাম ঠিক আছে?
```

| অংশ | মানে |
|---|---|
| `genpkey ... P-256` | নতুন গোপন চাবি (পুরনো system RSA চাইলে: `-algorithm RSA -pkeyopt rsa_keygen_bits:2048`) |
| `req -new` | আবেদনপত্র (CSR) |
| `subjectAltName` | ⭐ **Browser শুধু এই নামগুলো দেখে**, `CN` নয় |

`shop.csr` CA-র website-এ দিন। Domain যাচাইয়ের পর তারা দেবে আপনার certificate আর intermediate (কখনো `ca-bundle`)। জোড়া দিন, **আপনারটা আগে**:

```bash
cat shop_com.crt ca-bundle.crt > fullchain.pem
```

⚠️ `shop.key` কাউকে পাঠাবেন না, CA-কেও নয়। কেউ চাইলে সেটাই বিপদসংকেত।

## 4.4 গ) নিজের CA (office ও lab) ⭐

[`labs/make-certs.sh`](labs/make-certs.sh) এক command-এ Root CA, Intermediate CA আর website-এর certificate বানায়:

```bash
cd webserver/labs
bash make-certs.sh shop.lab
```

```
cert.pem: OK
তৈরি: .../labs/certs  (fullchain.pem, privkey.pem, web.p12, root.crt)
```

এখন যেসব PC থেকে দেখবেন, সেখানে শুধু **`root.crt`** বসান:

| কোথায় | কীভাবে |
|---|---|
| 🟠 Ubuntu/Debian | `sudo cp root.crt /usr/local/share/ca-certificates/lab-root.crt && sudo update-ca-certificates` |
| 🔴 RHEL | `sudo cp root.crt /etc/pki/ca-trust/source/anchors/ && sudo update-ca-trust` |
| Windows (admin) | `certutil -addstore -f Root root.crt` |
| Firefox | Settings → Certificates → Import (নিজের তালিকাও রাখে) |
| Java | [Module 07](07-java-https.md)-এর trust store |

⚠️ `root.key` যার হাতে, সে ওই PC-গুলোর কাছে **যেকোনো** site সাজতে পারে। অন্য কোথাও copy করবেন না। অনেক PC হলে [mkcert](https://github.com/FiloSottile/mkcert) (একজন developer) বা step-ca (পুরো office) দেখুন।

## 4.5 কোন server কোন file চায় ⭐

![একই certificate, তিন server, তিন ভাবে](images/cert-files.svg)

| Extension | ভেতরে কী |
|---|---|
| `.pem`, `.crt`, `.cer` | সাধারণত text, `-----BEGIN CERTIFICATE-----` |
| `.key` | Private key |
| `.csr` | আবেদনপত্র |
| `.p12`, `.pfx` | **PKCS12**: key + certificate + chain এক file-এ, password সহ (Java, Windows) |
| `.jks` | পুরনো Java format; নতুন কাজে PKCS12 নিন |
| `.der` | একই certificate, binary রূপে |

```bash
# PEM → PKCS12 (Java-র জন্য)
openssl pkcs12 -export -in fullchain.pem -inkey privkey.pem -name web -out web.p12
# PKCS12 → PEM (Windows থেকে পাওয়া .pfx)
openssl pkcs12 -in site.pfx -clcerts -nokeys -out cert.pem
openssl pkcs12 -in site.pfx -nocerts -noenc -out privkey.pem
```

## 4.6 হাতে পাওয়া certificate যাচাই

```bash
openssl x509 -in cert.pem -noout -subject -issuer -dates -ext subjectAltName
```

```
subject=CN=shop.lab
issuer=O=Lab, CN=Lab Intermediate CA
notBefore=Dec 28 18:21:47 2026 GMT
notAfter=Mar 28 18:21:47 2027 GMT
X509v3 Subject Alternative Name:
    DNS:shop.lab, DNS:www.shop.lab
```

**Key আর certificate জোড়া তো?** দুটো সংখ্যা হুবহু এক হতে হবে:

```bash
openssl x509 -in cert.pem -noout -pubkey   | sha256sum
openssl pkey -in privkey.pem -pubout       | sha256sum
```

## 4.7 File কোথায়, কী permission-এ

```bash
sudo mkdir -p /etc/ssl/shop
sudo cp fullchain.pem privkey.pem /etc/ssl/shop/
sudo chown root:root /etc/ssl/shop/*
sudo chmod 644 /etc/ssl/shop/fullchain.pem
sudo chmod 600 /etc/ssl/shop/privkey.pem        # ⭐ শুধু root
```

Nginx ও Apache শুরুতে root হিসেবে key পড়ে, তাই `600`-এ সমস্যা নেই। Tomcat নিজের user-এ চলে, তার নিয়ম আলাদা ([Module 07](07-java-https.md))।

---

## ✅ Checkpoint

- [ ] তিন পথের কোনটা কখন
- [ ] `fullchain.pem`-এ কী থাকে, কোন ক্রমে
- [ ] SAN কেন জরুরি
- [ ] Key ও certificate মেলানো

## 🧪 Practice

1. `make-certs.sh` চালিয়ে 4.6-এর সব command চালান।
2. `make-certs.sh blog.lab` দিয়ে আরেকটা বানান (আগেরগুলো আগে অন্য folder-এ copy করুন)।
3. `web.p12` খুলে দেখুন: `openssl pkcs12 -in certs/web.p12 -info -noenc` (lab password: `changeit`)।

---

[⬅ পূর্ববর্তী: Apache](03-apache.md) | [Course home](README.md) | [পরবর্তী: Nginx-এ HTTPS ➡](05-nginx-https.md)
