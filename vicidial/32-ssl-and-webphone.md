# Module 32: SSL আর ViciPhone: browser-ই ফোন

[⬅ পূর্ববর্তী: Performance](31-performance.md) | [Course home](README.md) | [পরবর্তী: VICIdial-এর সাথে AI ➡](33-ai-with-vicidial.md)

**Level:** Expert · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![ViciPhone-এর পথ: HTTPS, WSS, SRTP](images/webphone.svg)

> SSL আর ViciPhone আমাদের lab-এ চালানো হয়নি (আসল domain লাগে)। এই module ViciBox 13-এর manual আর VICIdial-এর setting-এর help থেকে লেখা।

## 32.1 কেন

দূরের ২০ জন agent-এর PC-তে softphone বসানো, setting, update, সবই ঝামেলা। **ViciPhone** browser-এর ভেতরেই ফোন: login করলেই headset তৈরি।

কিন্তু browser **HTTPS ছাড়া microphone দেয় না**। তাই আগে আসল certificate।

## 32.2 আগে যা থাকতে হবে

- [ ] একটা নাম: `dial.example.com`, DNS server-এর public IP-তে
- [ ] `http://dial.example.com` খোলে
- [ ] Certificate নেওয়ার সময় port **80** internet থেকে পৌঁছায় (whitelist থাকলে ViciBox নিজেই কয়েক সেকেন্ড খোলে)
- [ ] Geo block Let's Encrypt-কে আটকাতে পারে, তারা কয়েকটা দেশ থেকে পরীক্ষা করে

Cluster হলে প্রতিটা dialer-এর নিজের নাম (`dial1.example.com`...), অথবা একটা wildcard certificate।

## 32.3 ViciBox 13-এ certificate

1. `vicibox` → **SSL certificate**
2. **Server DNS name (FQDN)**, **Email**
3. **Get certificate**
4. সব ঠিক চললে আবার ঢুকে **Redirect all HTTP traffic to HTTPS**

এটা একসাথে Apache, dynamic portal, Asterisk-এর WebSocket আর TLS, সব জায়গায় বসায়, আর Server-এর **Web Socket URL**-ও লিখে দেয়। ৯০ দিনের মেয়াদ, নিজে নবায়ন হয় (log: `/var/log/acme-renew.log`)।

যাচাই:

```bash
asterisk -rx "http show status"
echo | openssl s_client -connect dial.example.com:443 -servername dial.example.com 2>/dev/null | openssl x509 -noout -subject -enddate
echo | openssl s_client -connect dial.example.com:8089 -servername dial.example.com 2>/dev/null | openssl x509 -noout -enddate
```

⚠️ শেষ দুটোর তারিখ আলাদা হলে: Apache নতুন certificate পেয়েছে, Asterisk পুরনোটায় আছে। তিন মাস পর একদিন সকালে "সব webphone মরে গেছে"-র কারণ এটাই। Asterisk restart লাগে।

অন্য কোম্পানির certificate হলে `/etc/pki/ssl/vicibox.crt` (chain সহ) আর `vicibox.key` বদলে `restorecon -R /etc/pki/ssl`, তারপর Apache reload আর Asterisk restart।

## 32.4 ViciPhone চালু

| কোথায় | ঘর | মান |
|---|---|---|
| Admin → Servers | **Web Socket URL** | `wss://dial.example.com:8089/ws` |
| Admin → System Settings | **Webphone URL** | ViciPhone-এর ঠিকানা (ViciBox-এ বসানো থাকে) |
| Admin → Phones | **Set As Webphone** | `Y` |
| Admin → Phones | **Template ID** | WebRTC template |
| Admin → Phones | **Webphone Auto-Answer** | `Y` ⭐, না হলে প্রতি login-এ ধরতে হয় |

সব নতুন ফোনের জন্য: System Settings → **Default Webphone** = `1`।

Firewall-এ agent-এর IP থেকে: TCP `443`, `8089`, UDP `10000-20000`।

## 32.5 কাজ না করলে

Chrome-এ `F12` → Console:

| কী দেখছেন | কারণ |
|---|---|
| Microphone-এর popup-ই আসে না | HTTPS নয়, অথবা আগে Block চাপা (তালার চিহ্নে ঠিক করুন) |
| `WebSocket connection to 'wss://...' failed` | 8089 বন্ধ, বা certificate-এর নাম আলাদা। `https://dial.example.com:8089/ws` browser-এ খুলুন: certificate-এর সতর্কতা এলে ওটাই কারণ; `Upgrade Required` এলে ঠিক আছে |
| **Reg. Failed** | Phone-এর password, বা template ভুল |
| Registered, কিন্তু "no one is in your session" | Auto-answer বন্ধ |
| সংযোগ হয়, শব্দ নেই | UDP `10000-20000`, বা server-এর external IP ভুল (`vicibox` → External IP) |
| অফিসের net-এ চলে না, mobile hotspot-এ চলে | অফিসের firewall UDP আটকায়: TURN server লাগবে |

WebRTC-র ভেতরের কথা: [Asterisk Module 25](../asterisk/25-webrtc-and-wss.md), আর SRTP: [Asterisk Module 24](../asterisk/24-srtp.md)।

## 32.6 Agent-এর জন্য এক পাতা

1. Chrome বা Edge, নতুন version
2. USB headset (Bluetooth-এ কথা দেরিতে যায়, mic-এর মান পড়ে)
3. প্রথমবার microphone **Allow**
4. VICIdial-এর tab বন্ধ বা refresh করবেন না, refresh মানেই call কাটা
5. একটাই VICIdial tab

## ✅ Checkpoint

- [ ] HTTPS ছাড়া webphone কেন চলে না জানি
- [ ] 443 আর 8089, দুটোর certificate মেলাতে পারি
- [ ] "Registered কিন্তু শব্দ নেই" কোথায় খুঁজব জানি

## 🧪 Practice

যেকোনো চলা website-এর উপর `openssl s_client`-এর লাইনটা চালিয়ে মেয়াদ দেখুন। তারপর একটা cron লিখুন যা নিজের `dial.example.com`-এর মেয়াদ ১৪ দিনের কম হলে জানায়।

---

[⬅ পূর্ববর্তী: Performance](31-performance.md) | [Course home](README.md) | [পরবর্তী: VICIdial-এর সাথে AI ➡](33-ai-with-vicidial.md)
