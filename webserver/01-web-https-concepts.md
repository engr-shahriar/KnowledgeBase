# Module 01: Web Server ও HTTPS: ছবিতে ধারণা

[Course home](README.md) | [পরবর্তী: Nginx ➡](02-nginx.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা

---

## 1.1 Web server কী?

**Web server** = একটা দোকানের কর্মচারী। Browser এসে বলে "এই page-টা দিন", সে এনে দেয়।

![Browser-এ shop.com লিখলে কী ঘটে](images/request-journey.svg)

| ধাপ | কী হয় |
|---|---|
| ১ | আপনি `shop.com` লিখলেন |
| ২ | DNS বলল: এই নামের ঠিকানা (IP) `203.0.113.10` |
| ৩ | Browser ওই ঠিকানার **দরজা 443**-এ গেল। Web server file দিল, বা পেছনের app থেকে উত্তর এনে দিল |

**Port = দরজার নম্বর।** এক server-এ অনেক দরজা:

| Port | কে |
|---|---|
| 80 | HTTP (তালা ছাড়া) |
| 443 | HTTPS (তালা সহ) |
| 8080, 8443 | Java app (Tomcat, Spring Boot)-এর চেনা দরজা |

## 1.2 তিন ধরনের server, তিন কাজ

| | Nginx | Apache httpd | Tomcat / Spring Boot |
|---|---|---|---|
| আসল কাজ | File দেওয়া, সামনে দাঁড়ানো (proxy) | File দেওয়া, PHP, `.htaccess` | **Java code চালানো** |
| উপমা | চটপটে রিসেপশনিস্ট | সব পারা ম্যানেজার | রান্নাঘর |
| কখন | নতুন site, বেশি visitor, app-এর সামনে | WordPress/PHP, shared hosting, পুরনো system | Java/JSP/Spring app |

![দুই রেস্তোরাঁ: Nginx আর Apache](images/nginx-vs-apache.svg)

💡 "কোনটা ভালো" নয়, "কোনটা মানায়"। আর Java app-এর **সামনে** Nginx বা Apache বসানোই সবচেয়ে প্রচলিত।

⚠️ নাম গুলাবেন না: **Apache httpd** আর **Apache Tomcat** আলাদা software। দুটোই Apache সংস্থার।

## 1.3 HTTP বনাম HTTPS

![HTTP পোস্টকার্ড, HTTPS তালা দেওয়া খাম](images/http-vs-https.svg)

HTTPS = HTTP + **TLS** (তালা)। "SSL" হলো TLS-এর পুরনো নাম; মানুষ এখনো SSL বলে, কিন্তু চলে TLS 1.2 ও 1.3।

HTTPS ছাড়া browser লেখে **"Not secure"**, আর camera, location, HTTP/2-র মতো অনেক কিছু কাজ করে না।

## 1.4 Certificate = পরিচয়পত্র

| জিনিস | উপমা | গোপন? |
|---|---|---|
| **Private key** (`privkey.pem`) | আপনার সিল-মোহর | 🔒 কাউকে নয় |
| **Certificate** (`cert.pem`) | ছবিসহ পাসপোর্ট: নাম, মেয়াদ, কে দিয়েছে | সবাই দেখে |
| **CA** (Certificate Authority) | পাসপোর্ট অফিস | |
| **CSR** | পাসপোর্টের আবেদনপত্র | না |

![বিশ্বাসের শিকল](images/chain-of-trust.svg)

Browser Root CA-দের আগে থেকেই চেনে। Root সই করেছে Intermediate-কে, Intermediate সই করেছে আপনাকে। তাই আপনিও বিশ্বস্ত।

## 1.5 তালা লাগে কীভাবে?

![TLS 1.3 handshake](images/tls-handshake.svg)

- **SNI:** browser শুরুতেই বলে সে কোন নামের site চায়। তাই এক IP-তে ১০০টা HTTPS site চলে।
- **ধাপ ৩-এর তিন প্রশ্ন** মনে রাখুন। প্রায় সব certificate error এই তিনটার একটা:

| প্রশ্ন | "না" হলে browser বলে |
|---|---|
| নাম মেলে? | `ERR_CERT_COMMON_NAME_INVALID` |
| মেয়াদ আছে? | `ERR_CERT_DATE_INVALID` |
| CA চেনা, শিকল পুরো? | `ERR_CERT_AUTHORITY_INVALID` |

⚠️ তালা মানে **"পথ নিরাপদ"**, "site-টা সৎ" নয়। প্রতারকও certificate নিতে পারে।

---

## ✅ Checkpoint

- [ ] 80 আর 443-এর পার্থক্য
- [ ] Private key আর certificate কোনটা গোপন
- [ ] Browser-এর তিন প্রশ্ন
- [ ] Apache httpd আর Tomcat এক জিনিস নয়

## 🧪 Practice

1. যেকোনো HTTPS site-এ তালা/site information icon-এ click করে certificate দেখুন: কার নামে, কে দিয়েছে, মেয়াদ কবে।
2. `curl -v https://example.com 2>&1 | grep -E 'subject|issuer|expire|SSL connection'` চালিয়ে একই তথ্য খুঁজুন।

---

[Course home](README.md) | [পরবর্তী: Nginx ➡](02-nginx.md)
