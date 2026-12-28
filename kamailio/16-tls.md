# Module 16: TLS: SIP-এর তালা

[⬅ পূর্ববর্তী: নিরাপত্তা](15-security.md) | [Course home](README.md) | [পরবর্তী: WebRTC ➡](17-webrtc.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা

---

## 16.1 কী লুকায়, কী লুকায় না

![TLS ও SRTP কোনটা কী ঢাকে](images/tls.svg)

সাধারণ SIP খোলা পোস্টকার্ড: মাঝপথে যে কেউ পড়ে, কে কাকে call করল, এমনকি password-এর hash। TLS সেটাকে সিল করা খামে ভরে।

| | কী ঢাকে | কে করে |
|---|---|---|
| **TLS** (5061/TCP) | SIP: নম্বর, header, login | Kamailio |
| **SRTP** | কণ্ঠ | ফোন, PBX বা rtpengine |

⚠️ শুধু TLS দিলে কণ্ঠ **খোলা** থাকে। আর SRTP-র চাবি থাকে SDP-র ভেতরে, তাই TLS ছাড়া SRTP মানে তালার সাথে চাবি ঝুলিয়ে রাখা। দুটো একসাথে লাগে।

বাড়তি লাভ: SIP ALG ভেতরটা পড়তে পারে না, আর TCP বলে বড় message ভাঙে না।

---

## 16.2 Certificate

| কোথায় | কী |
|---|---|
| Lab | নিজে বানানো (`tools/mkcert.sh`), ফোনে "verify" বন্ধ |
| আসল server | Let's Encrypt: বিনা মূল্যে, ৯০ দিন |

```bash
sudo apt install certbot
sudo certbot certonly --standalone -d sip.example.com
```

Kamailio চলে `kamailio` user হয়ে, `/etc/letsencrypt` পড়তে পারে না। তাই নবায়নের পর copy করে reload:

`/etc/letsencrypt/renewal-hooks/deploy/kamailio.sh`:

```bash
#!/bin/sh
set -e
d=/etc/letsencrypt/live/sip.example.com
install -o root -g kamailio -m 640 "$d/fullchain.pem" /etc/kamailio/tls/cert.pem
install -o root -g kamailio -m 640 "$d/privkey.pem"   /etc/kamailio/tls/key.pem
kamcmd tls.reload
```

⭐ `fullchain.pem` দিন, `cert.pem` নয়। মাঝের certificate না থাকলে কিছু ফোন চলে, কিছু চলে না: খুব বিভ্রান্তিকর। Let's Encrypt-এর এই ধাপ lab-এ চালানো হয়নি (আসল domain লাগে)।

`tls.cfg`:

```ini
[server:default]
method = TLSv1.2+
private_key = /etc/kamailio/tls/key.pem
certificate = /etc/kamailio/tls/cert.pem
verify_certificate = no
require_certificate = no

[client:default]
method = TLSv1.2+
verify_certificate = yes
require_certificate = yes
ca_list = /etc/ssl/certs/ca-certificates.crt
```

| অংশ | কখন |
|---|---|
| `server` | কেউ আমার কাছে আসছে |
| `client` | আমি কারও কাছে যাচ্ছি (provider)। এখানে যাচাই চালু রাখুন, নইলে মাঝখানে কেউ provider সেজে বসতে পারে |

অনেক domain-এ আলাদা certificate: `[server:0.0.0.0:5061]` অংশে `server_name = red.example.com`।

---

## 16.3 পুরো config, `cfg/16-tls.cfg`

```cfg
#!KAMAILIO
# TLS ফোন (5061) ও পুরনো UDP ফোন একসাথে
#!trydef MY_IP "172.30.0.5"
enable_tls=yes
tls_threads_mode=2
tcp_connection_lifetime=3605
tcp_children=4
loadmodule "tls.so"                             # ⭐ সবার আগে
modparam("tls", "config", "/lab/etc/tls/tls.cfg")
listen=tls:MY_IP:5061
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "tcpops.so"
loadmodule "nathelper.so"
modparam("nathelper|registrar", "received_avp", "$avp(RECEIVED)")

request_route {
    route(REQINIT);
    if ($proto == "tls") { if (is_method("REGISTER")) fix_nated_register(); else if (is_first_hop()) set_contact_alias(); }
    if (has_totag() && loose_route()) { if (!isdsturiset()) handle_ruri_alias(); route(RELAY); }
    route(WITHINDLG);
    route(AUTH);
    if (is_method("REGISTER")) {
        if ($proto == "tls") {
            tcp_keepalive_enable("30", "3", "10");                         # মাঝের router যেন না কাটে
            xlog("L_INFO", "$fU TLS: $tls_version $tls_cipher_info\n");
        }
        save("location");
        exit;
    }
    if (is_method("INVITE")) record_route();
    if (!lookup("location")) { sl_send_reply("404", "User not online"); exit; }
    t_on_reply("FIX");
    route(RELAY);
}
onreply_route[FIX] { if ($proto == "tls") set_contact_alias(); }

include_file "common/routes.cfg"
```

| Line | কেন |
|---|---|
| `loadmodule "tls.so"` সবার আগে | OpenSSL-কে ঠিকমতো শুরু করাতে, অন্য কোনো module (যেমন database) ছোঁয়ার আগে |
| `tls_threads_mode=2` | OpenSSL 3 ও অনেক process একসাথে নিরাপদে |
| `tcp_connection_lifetime=3605` | Register-এর মেয়াদ (3600) থেকে একটু বেশি। কম হলে ফোন registered, অথচ call যায় না ⭐ |
| `set_contact_alias()` | TLS ফোনে নতুন connection খোলা যায় না, পুরনোটাতেই পাঠাতে হয় |
| `tcp_keepalive_enable` | চুপ থাকলেও router connection না কাটে |

---

## 16.4 চালিয়ে দেখা

```bash
./lab.sh use 16
./lab.sh test 16
```

```text
✅ TLS ও UDP ফোন register
✅ TLS → UDP
✅ UDP → TLS
```

হাতে পরীক্ষা:

```bash
docker exec ua sh -c 'openssl s_client -connect 172.30.0.5:5061 </dev/null 2>/dev/null | grep -E "Protocol|Cipher|subject"'
./lab.sh cmd tls.list
./lab.sh cmd core.tcp_list
```

⚠️ `$tls_version`-এর মতো variable শুধু TLS message-এ ব্যবহার করুন। UDP message-এ পড়লে log-এ ERROR আসে। তাই config-এ `if ($proto == "tls")`।

---

## 16.5 TLS call debug করা

Wireshark আর sngrep এখন আবোলতাবোল দেখবে। উপায়:

| উপায় | কখন |
|---|---|
| `xlog("$mb")` | সাময়িক: পুরো message log-এ |
| `siptrace` → Homer | ⭐ নিয়মিত। Kamailio খোলার পরের message পাঠায় ([Module 24](24-monitoring.md)) |
| TLS key log | 6.1-এর নতুন সুবিধা: চাবি file-এ লিখে Wireshark-এ খোলা। শুধু পরীক্ষায় |

---

## 16.6 সমস্যা

| Log বা লক্ষণ | কারণ |
|---|---|
| `certificate verify failed` | ফোনে CA নেই, বা `fullchain` নয় |
| `wrong version number` | TLS port-এ সাধারণ SIP, বা উল্টো |
| `no shared cipher`, পুরনো ফোন | ফোন শুধু TLS 1.0 জানে। Firmware update; সেই ফোনের জন্য আলাদা port |
| Register হয়, কিছুক্ষণ পর call আসে না | `tcp_connection_lifetime` কম |
| `477 Unfortunately error on sending` | ওই connection আর নেই, খাতায় পুরনো contact |
| ৯০ দিন পর সব বন্ধ | নবায়নের পর reload হয়নি |

মেয়াদের alarm:

```bash
echo | openssl s_client -connect sip.example.com:5061 2>/dev/null | openssl x509 -noout -checkend 1209600 || echo "১৪ দিনের কম বাকি!"
```

---

## ✅ Checkpoint

- [ ] TLS আর SRTP-র পার্থক্য বলতে পারি
- [ ] Certificate reload করতে পারি, restart ছাড়া
- [ ] `tcp_connection_lifetime` কেন register-এর চেয়ে বড় জানি

## 🧪 Practice

1. `tcp_connection_lifetime=30` দিয়ে register করে এক মিনিট পর ওই ফোনে call দিন।
2. TLS connection-এ sngrep খুলে দেখুন কী দেখা যায়।
3. Linphone দিয়ে lab-এ TLS-এ register করুন।

---

[⬅ পূর্ববর্তী: নিরাপত্তা](15-security.md) | [Course home](README.md) | [পরবর্তী: WebRTC ➡](17-webrtc.md)
