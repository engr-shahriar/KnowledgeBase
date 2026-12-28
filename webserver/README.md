# Web Server ও HTTPS: Nginx, Apache, Java (Tomcat, Spring Boot)

> কিছুই না জানলেও চলবে। ছবি দেখে বুঝুন, তারপর নিজের হাতে website চালু করুন, তারপর তালা 🔒 লাগান।

![Browser-এ shop.com লিখলে কী ঘটে](images/request-journey.svg)

---

## Module-গুলো

| # | Module | যা শিখবেন | Level |
|---|---|---|---|
| 01 | [Web server ও HTTPS: ছবিতে ধারণা](01-web-https-concepts.md) | Port, HTTP, তালা, certificate, CA, কোন server কখন | Beginner |
| 02 | [Nginx: install থেকে config](02-nginx.md) | server/location, একাধিক site, reverse proxy, load balancing, cache | Beginner → Advanced |
| 03 | [Apache: install থেকে config](03-apache.md) | VirtualHost, module, `.htaccess`, rewrite, proxy | Beginner → Advanced |
| 04 | [Certificate জোগাড় করা](04-certificates.md) | Let's Encrypt, কেনা certificate (CSR), নিজের CA, file format | Beginner → Intermediate |
| 05 | [Nginx-এ HTTPS](05-nginx-https.md) | সহজ ও হাতে করা পথ, প্রতিটা লাইনের মানে | Intermediate |
| 06 | [Apache-তে HTTPS](06-apache-https.md) | certbot, mod_ssl, একাধিক site | Intermediate |
| 07 | [Java-তে HTTPS: Tomcat, Spring Boot](07-java-https.md) | keystore, keytool, PEM, সামনে proxy, trust store | Intermediate → Expert |
| 08 | [নবায়ন, Troubleshooting ও Cheat sheet](08-renew-troubleshoot.md) | Auto-renew, expiry alert, আসল error message ও সমাধান | সব স্তর |

## কোন পথে যাবেন?

| আপনার দরকার | পড়ুন |
|---|---|
| একদম নতুন | 01 থেকে ক্রমে |
| Nginx site-এ তালা লাগাব | 04 → 05 |
| Apache site-এ তালা লাগাব | 04 → 06 |
| Tomcat / Spring Boot-এ তালা লাগাব | 04 → 07 |
| "Not secure" বা certificate error | 08 |

## Lab

[`labs/`](labs/)-এ তৈরি config file আছে: Nginx, Apache ও Tomcat-এর জন্য, আর `make-certs.sh`, যা domain ছাড়াই অনুশীলনের certificate বানায় ([Module 04](04-certificates.md))।

একটা VM নিন (Ubuntu 24.04/26.04 বা Rocky/Alma 9/10)। ⚠️ **Nginx আর Apache একসাথে একই port 80/443-এ চলে না।** একটা শিখে বন্ধ করুন, তারপর অন্যটা।

## চিহ্ন

🟠 Debian/Ubuntu · 🔴 RHEL/Rocky/Alma · ⭐ খুব জরুরি · ⚠️ সাবধান · 💡 টিপস

---

> Lab-এর config Ubuntu 26.04-এ চালিয়ে পরীক্ষা করা: Nginx 1.28, Apache 2.4.66, Tomcat 11 (Java 25)। তথ্য ডিসেম্বর ২০২৬ অনুযায়ী।
