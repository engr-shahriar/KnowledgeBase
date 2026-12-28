# Module 08: নবায়ন, Troubleshooting ও Cheat sheet

[⬅ পূর্ববর্তী: Java-তে HTTPS](07-java-https.md) | [Course home](README.md)

**Level:** সব স্তর · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 8.1 কেন auto-renew ছাড়া উপায় নেই

![Certificate-এর মেয়াদ ছোট হচ্ছে](images/validity-timeline.svg)

"বছরে একবার হাতে বদলাব" আর চলবে না। সূত্র: [CA/Browser Forum SC-081](https://cabforum.org/2025/04/11/ballot-sc081v3-introduce-schedule-of-reducing-validity-and-data-reuse-periods/), [Let's Encrypt](https://letsencrypt.org/2025/12/02/from-90-to-45.html)।

## 8.2 Certbot-এর নবায়ন

```bash
systemctl list-timers | grep certbot      # নিজে নিজে চলার ঘড়ি আছে?  (🔴 না থাকলে: sudo systemctl enable --now certbot-renew.timer)
sudo certbot renew --dry-run              # ⭐ মহড়া: সত্যি নবায়ন হবে তো?
sudo certbot certificates                 # মেয়াদ
```

**নতুন file এলেও server পুরনোটা মাথায় রাখে, reload না দেওয়া পর্যন্ত।** `--nginx`/`--apache` দিয়ে নিলে certbot নিজেই reload দেয়। `certonly` দিয়ে নিলে একটা hook লাগে:

```bash
# /etc/letsencrypt/renewal-hooks/deploy/reload.sh     (sudo chmod +x)
#!/bin/sh
systemctl reload nginx          # বা apache2 / httpd
```

Tomcat সরাসরি HTTPS দিলে, একই জায়গায়:

```bash
# /etc/letsencrypt/renewal-hooks/deploy/tomcat.sh     (sudo chmod +x)
#!/bin/sh
set -e
for f in cert chain privkey; do
  install -o root -g tomcat -m 640 "/etc/letsencrypt/live/shop.com/$f.pem" /etc/tomcat11/ssl/
done
systemctl restart tomcat11
```

`/etc/letsencrypt/live` শুধু root পড়তে পারে, তাই Tomcat-এর জন্য copy করতে হয়। PKCS12 ব্যবহার করলে copy-র জায়গায় `openssl pkcs12 -export` চালান।

## 8.3 মেয়াদের alarm

নবায়ন চুপচাপ ভাঙতে পারে। তাই বাইরে থেকে পাহারা:

```bash
# ১৪ দিনের কম বাকি থাকলে সতর্ক করে (1209600 = ১৪ × ৮৬৪০০ সেকেন্ড)
echo | openssl s_client -connect shop.com:443 -servername shop.com 2>/dev/null \
  | openssl x509 -noout -checkend 1209600 || echo "⚠️ shop.com-এর certificate শেষ হতে চলেছে!"
```

cron-এ বসান, বা Uptime Kuma / Prometheus blackbox exporter ব্যবহার করুন।

## 8.4 সমস্যা খোঁজার ছবি

![HTTPS চলছে না? উপর থেকে নিচে দেখুন](images/trouble-tree.svg)

## 8.5 সবচেয়ে কাজের command ⭐

```bash
echo | openssl s_client -connect shop.com:443 -servername shop.com 2>/dev/null | grep -E ' s:|Verify return'
#                                              └─ SNI: না দিলে ভুল site-এর certificate দেখতে পারেন
```

| দেখলেন | মানে |
|---|---|
| `0 s:` ও `1 s:` দুটোই, code `0 (ok)` | ✅ ঠিক |
| শুধু `0 s:`, code `21 (unable to verify the first certificate)` | Chain নেই → `fullchain.pem` দিন |
| code `10 (certificate has expired)` | নবায়ন হয়নি, বা reload হয়নি |
| code `18` / `19` (self-signed) | নিজের CA, root বসানো নেই |
| `s:`-এ অন্য নাম | ভুল `server_name` / VirtualHost |

Load balancer/CDN এড়িয়ে নির্দিষ্ট server পরীক্ষা: `curl --resolve shop.com:443:203.0.113.10 https://shop.com/`

## 8.6 Error → কারণ → সমাধান

`Lab` চিহ্নের বার্তাগুলো এই course-এর lab-এ সত্যি ঘটিয়ে নেওয়া।

| Error | কারণ | সমাধান |
|---|---|---|
| Lab: `curl: (60) ... unable to get local issuer certificate (20)` | CA অচেনা, **অথবা chain নেই** | 8.5 দিয়ে আলাদা করুন |
| Lab: `curl: (60) SSL: no alternative certificate subject name matches target hostname` | SAN-এ এই নাম নেই | নাম যোগ করে নতুন certificate |
| Lab (Nginx): `SSL_CTX_use_PrivateKey(...) failed ... key values mismatch` | Key আর certificate জোড়া নয় | [4.6](04-certificates.md) |
| Lab (Apache): `AH02565: Certificate and private key ... do not match` | একই | একই |
| Lab (Nginx): `400 The plain HTTP request was sent to HTTPS port` | 443-এ `http://` | `https://` দিন |
| Lab (Apache): `You're speaking plain HTTP to an SSL-enabled server port` | একই | একই |
| `ERR_SSL_PROTOCOL_ERROR` / `wrong version number` | 443-এ তালা চালু নেই | `listen 443 ssl` / `SSLEngine on` |
| `ERR_TOO_MANY_REDIRECTS` | App ভাবছে সে HTTP-তে | `X-Forwarded-Proto` + [7.2](07-java-https.md); Cloudflare-এ "Full (strict)" |
| তালা আছে, কিন্তু ছবি/CSS আসে না (**mixed content**) | Page-এ `http://` link | `https://` বা `/path` করুন |
| PC-তে চলে, ফোনে/Java-তে নয় | Chain নেই (PC-র browser নিজে জোগাড় করে নিয়েছিল) | `fullchain.pem` |
| Java: `PKIX path building failed` | CA বা chain | [7.7](07-java-https.md) |
| Java: `keystore password was incorrect` | ভুল password | `keytool -list -keystore web.p12` |
| certbot: `Timeout during connect` | Port 80 বাইরে থেকে বন্ধ | Firewall, security group |
| certbot: `unauthorized` / `404` | DNS অন্য server-এ, বা ভুল webroot | `dig +short shop.com` |

## 8.7 Cheat sheet

| কাজ | Nginx | Apache 🟠 (🔴) | Tomcat 🟠 |
|---|---|---|---|
| Config পরীক্ষা | `nginx -t` | `apache2ctl configtest` (`apachectl`) | চালু করে log দেখুন |
| Config প্রয়োগ | `systemctl reload nginx` | `systemctl reload apache2` (`httpd`) | `systemctl restart tomcat11` |
| কোন site চলছে | `nginx -T \| grep server_name` | `apache2ctl -S` (`httpd -S`) | `server.xml` |
| Error log | `/var/log/nginx/error.log` | `/var/log/apache2/error.log` (`httpd/`) | `journalctl -u tomcat11` |
| Certificate | `fullchain.pem` + key | `fullchain.pem` + key | PEM বা `web.p12` |

```bash
openssl x509 -in cert.pem -noout -dates -ext subjectAltName        # মেয়াদ ও নাম
openssl verify -CAfile root.crt -untrusted chain.pem cert.pem      # শিকল ঠিক?
sudo ss -tlnp | grep -E ':(80|443|8080|8443) '                     # কে শুনছে
curl -vI https://shop.com 2>&1 | grep -E 'subject|issuer|expire|HTTP/'
```

Public site হলে শেষে [SSL Labs](https://www.ssllabs.com/ssltest/)-এ পরীক্ষা করুন।

## 8.8 চালু করার আগে শেষ মিল

- [ ] `http://` নিজে থেকে `https://`-এ যায়
- [ ] `www` সহ ও ছাড়া, দুটোই চলে
- [ ] `s_client`-এ `0 (ok)`, chain সহ
- [ ] `privkey.pem` `600` (Tomcat-এ `640`, group `tomcat`), Git-এ নেই
- [ ] `certbot renew --dry-run` সফল
- [ ] মেয়াদের alarm আছে
- [ ] App-এর 8080 বাইরে থেকে বন্ধ

## 🧪 Practice

1. Chain ছাড়া, ভুল নাম, ভুল key: তিনটা ভুল নিজে করুন, 8.6-এর সাথে মিলান।
2. Lab-এর certificate-এ `-checkend 7776001` চালান (৯০ দিনের চেয়ে ১ সেকেন্ড বেশি): alarm বাজে?

### আরও

[Web server hardening](../hardening/26-web-tls-database.md) · [Network tool ও tcpdump](../linux/27-network-tools-practical.md) · [Container-এ web server](../containers/12-migrate-web-db.md) · [SIP-এর জন্য TLS](../asterisk/23-tls-and-sips.md)

---

[⬅ পূর্ববর্তী: Java-তে HTTPS](07-java-https.md) | [Course home](README.md)
