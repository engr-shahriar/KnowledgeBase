# Module 21: TLS ও SRTP: call গোপন রাখা

[⬅ পূর্ববর্তী: Database](20-xml-curl-database.md) | [Course home](README.md) | [পরবর্তী: WebRTC ➡](22-webrtc.md)

**Level:** Advanced · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![দুই তালা: TLS ও SRTP](images/tls-srtp.svg)

## 21.1 দুটো আলাদা তালা

| | কী ঢাকে | না থাকলে |
|---|---|---|
| **TLS** | SIP: কে কাকে call করল, নম্বর | Wi-Fi-র যে কেউ পড়তে পারে |
| **SRTP** | কণ্ঠ | Wireshark দিয়ে শোনা যায় |

⭐ দুটোই লাগে। SRTP-র চাবি SIP-এর ভেতরে যায়, তাই TLS ছাড়া SRTP মানে তালা দিয়ে চাবি দরজায় ঝুলিয়ে রাখা।

## 21.2 Certificate

Domain থাকলে Let's Encrypt (বিনা মূল্যে):

```bash
apt install -y certbot
certbot certonly --standalone -d pbx.example.com
```

FreeSWITCH একটাই file চায়: চাবি আর certificate **জোড়া**।

```bash
D=/etc/letsencrypt/live/pbx.example.com
cat $D/fullchain.pem $D/privkey.pem > /etc/freeswitch/tls/agent.pem
cp /etc/freeswitch/tls/agent.pem /etc/freeswitch/tls/wss.pem
cp /etc/freeswitch/tls/agent.pem /etc/freeswitch/tls/tls.pem
chown freeswitch:freeswitch /etc/freeswitch/tls/*.pem
chmod 640 /etc/freeswitch/tls/*.pem
```

| File | কার জন্য |
|---|---|
| `agent.pem` বা `tls.pem` | SIP TLS (5061) |
| `wss.pem` | Browser (7443) |
| `dtls-srtp.pem` | WebRTC-র কণ্ঠ, FreeSWITCH নিজেই বানায়, ছোঁবেন না |

কিছু না দিলে FreeSWITCH নিজে self-signed বানায়। Desk phone তাতে আপত্তি করে, browser একদমই মানে না।

## 21.3 TLS চালু

`vars.xml`:

```xml
<X-PRE-PROCESS cmd="set" data="internal_ssl_enable=true"/>
<X-PRE-PROCESS cmd="set" data="external_ssl_enable=true"/>
<X-PRE-PROCESS cmd="set" data="sip_tls_version=tlsv1.2,tlsv1.3"/>
```

⚠️ প্রতিটা **আলাদা line-এ** ([Module 03](03-folders-xml-fs-cli.md)-এর ফাঁদ), আর একই নামের পুরনো line থাকলে সেটাই বদলান।

```bash
fs_cli -x reloadxml
fs_cli -x 'sofia profile internal restart'
fs_cli -x 'sofia status' | grep 5061
```

বাইরে থেকে পরীক্ষা:

```bash
openssl s_client -connect 192.168.1.10:5061 -brief </dev/null
openssl s_client -connect 192.168.1.10:5061 -tls1 </dev/null
```

প্রথমটায় `Protocol version: TLSv1.3`, দ্বিতীয়টা **ব্যর্থ** হওয়াই চাই।

Certificate নতুন হলে (৯০ দিনে একবার) call না কেটে:

```bash
fs_cli -x reloadcert
```

⭐ `/etc/letsencrypt/renewal-hooks/deploy/freeswitch.sh`-এ উপরের `cat`, `cp` আর `reloadcert` রাখুন, আর কোনোদিন ভাবতে হবে না।

## 21.4 ফোনে

| ঘর | মান |
|---|---|
| Server | `pbx.example.com` (certificate-এর নাম, IP নয়) |
| Transport | TLS |
| Port | 5061 |
| Media encryption | **SRTP / SDES** |

⚠️ `force-register-domain` চালু থাকলে (vanilla-তে চালু) domain নামে login করা চলে, কারণ FreeSWITCH নিজের domain বসিয়ে নেয়।

## 21.5 SRTP বাধ্য করা

```xml
<action application="set" data="rtp_secure_media=mandatory"/>
<action application="export" data="nolocal:rtp_secure_media=mandatory"/>
<action application="bridge" data="user/1002@${domain_name}"/>
```

| মান | মানে |
|---|---|
| `optional` | পারলে দাও, না পারলে খোলা |
| ⭐ `mandatory` | না পারলে call-ই নয় |
| `forbidden` | কখনো নয় |

প্রথম line caller-এর leg, দ্বিতীয়টা যাকে call (`export nolocal:` মানে "শুধু পরের leg-এ")।

পুরো অফিসে বাধ্য করতে user-এর directory-তে `<variable name="rtp_secure_media" value="mandatory"/>`।

প্রমাণ, call চলার সময়:

```bash
fs_cli -x 'uuid_dump <uuid>' | grep -E 'rtp_has_crypto|secure_media_confirmed|sip_via_protocol'
```

```
variable_sip_via_protocol: tls
variable_rtp_has_crypto: AEAD_AES_256_GCM_8
variable_rtp_secure_media_confirmed: true
```

(পরীক্ষায় দুই FreeSWITCH-এর মাঝে ঠিক এটাই এসেছে।)

Provider-এর দিকে gateway-তে `<param name="register-transport" value="tls"/>`, proxy-তে `;transport=tls`, আর bridge-এ `{rtp_secure_media=mandatory}`। Provider সমর্থন করে কি না আগে জিজ্ঞেস করুন।

⚠️ TLS+SRTP এক এক ধাপের সুরক্ষা: ফোন থেকে আপনার server, তারপর provider পর্যন্ত। FreeSWITCH-এ কণ্ঠ খোলা থাকে (না হলে recording, IVR হতো না)। মাথা থেকে মাথা গোপন (end-to-end) নয়।

## 21.6 সমস্যা

| লক্ষণ | কারণ |
|---|---|
| 5061 শোনে না | `internal_ssl_enable`, বা pem file পড়ার অনুমতি নেই |
| `sslv3 alert certificate unknown` | ফোন certificate মানে না: নাম মেলে না, chain নেই (`fullchain` দিন) |
| `488 Not Acceptable Here` | এক দিক SRTP চায়, অন্য দিক পারে না |
| Login হয়, ২ মিনিট পরে call আসে না | Firewall-এ 5061-এর idle TCP কাটে: ফোনে keepalive ৩০ সেকেন্ড |
| ভুল pem দিয়ে restart, profile আর ওঠে না | পুরনো pem ফেরত রাখুন। আগে দেখুন: `openssl x509 -in tls.pem -noout -subject -enddate` |

## Practice

1. TLS ছাড়া একটা call-এ `sngrep` চালিয়ে নম্বর পড়ুন, তারপর TLS-এ একই চেষ্টা।
2. `rtp_secure_media=mandatory` দিয়ে SRTP বন্ধ ফোনে call করুন, কোন code আসে?

**Checkpoint:** SRTP আছে, TLS নেই: কেন এটা নিরাপদ নয়?

---

[⬅ পূর্ববর্তী: Database](20-xml-curl-database.md) | [Course home](README.md) | [পরবর্তী: WebRTC ➡](22-webrtc.md)
