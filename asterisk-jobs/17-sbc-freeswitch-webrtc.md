# Module 17: SBC, Kamailio, FreeSWITCH, WebRTC (Job 91-100)

[⬅ পূর্ববর্তী: Cloud ফোন](16-cloud-phone.md) | [Course home](README.md) | [পরবর্তী: জমা দেওয়া ➡](18-delivery-and-practice.md)

**Level:** Expert · **সময়:** ১০ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![SBC কোথায় বসে](images/sbc-map.svg)

## 17.0 তিনটা তৈরি config ⭐

| File | কাজ | কী পরীক্ষা করেছি |
|---|---|---|
| [`kamailio-sbc.cfg`](labs/kamailio-sbc.cfg) | Provider ↔ PBX | দুই দিকের call, অচেনা IP উত্তর পায় না |
| [`kamailio-edge.cfg`](labs/kamailio-edge.cfg) | বাইরে TLS/WSS, ভেতরে UDP | আসল Chrome থেকে ও Chrome-এ call, কণ্ঠ সহ; ৬ বার ভুল password-এ বন্ধ |
| [`kamailio-dispatcher.cfg`](labs/kamailio-dispatcher.cfg) | একাধিক server-এ ভাগ | দুই server-এ ৩৬টা call, মাঝখানে একটা মেরে ফেলেও একটাও ব্যর্থ নয় |

Kamailio 5.7 দিয়ে, একটা মেশিনের lab-এ পরীক্ষা। সব config-এর উপরের দিকের IP নিজের মতো বদলান, তারপর:

```bash
apt install -y kamailio kamailio-tls-modules kamailio-websocket-modules rtpengine-daemon
kamailio -c -f /etc/kamailio/kamailio.cfg
systemctl restart rtpengine-daemon kamailio
```

`-c` = শুধু পরীক্ষা করো, চালু কোরো না। ⭐ Restart-এর আগে সবসময়।

**মনে রাখুন:** Kamailio শুধু SIP সামলায়। কণ্ঠ সামলায় **rtpengine**, তাকে দুটো network চেনাতে হয় (`/etc/rtpengine/rtpengine.conf`):

```ini
[rtpengine]
interface = internal/10.0.0.5;external/203.0.113.5
listen-ng = 127.0.0.1:2223
port-min = 30000
port-max = 40000
```

⚠️ বেশিরভাগ guide-এ শুধু SIP port খোলার কথা থাকে। Firewall-এ `30000-40000/udp` না খুললে call লাগবে, কণ্ঠ আসবে না।

---

<a id="job-91"></a>

## 💼 Job 91: Provider আর PBX-এর মাঝে Kamailio SBC

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/configure-kamailio-sip-trunk-sbc) | গড় bid $351 | 🟢 খোলা ছিল (২৮ ডিসেম্বর) | ⭐⭐⭐ | 2 vCPU, 2 GB, Debian 12 |

**SBC কেন?** PBX-এর IP provider বা দুনিয়া জানবে না, channel সীমা এক জায়গায়, আক্রমণ বাইরেই থামে।

**ধাপ ১:** VPS-এ দুই ঠিকানা: public `203.0.113.5`, private `10.0.0.5`।

**ধাপ ২:** `kamailio-sbc.cfg`-এর উপরের তিন line আর দুই `listen`।

**ধাপ ৩: ভেতরে কী হচ্ছে, এক লাইনে করে**

| Config-এর অংশ | কাজ |
|---|---|
| `if ($si != PROVIDER_IP && $si != PBX_IP) ... exit;` | অচেনা হলে **উত্তরই দিও না**। `403` দিলে আক্রমণকারী বোঝে এখানে কেউ আছে |
| `topoh` | ভেতরের IP `Via`, `Contact` থেকে লুকায় |
| `get_profile_size("calls")` | ২০টার বেশি একসাথে নয় |
| `$fsn = "private"` | ভেতরের network card দিয়ে বের হও |
| `rtpengine_manage` | কণ্ঠও SBC দিয়ে যায় |

⚠️ `topoh` `To` header বদলায় না, সেখানে ভেতরের কিছু লেখা থাকতে পারে। PBX-এ `from_domain` দিয়ে সামলান।

**ধাপ ৪: PBX-এ:** trunk-এর ঠিকানা এখন `10.0.0.5`, provider নয়।

**প্রমাণ**

```bash
sngrep -d any port 5060
kamcmd dlg.stats_active
```

(ক) দুই দিকের call, (খ) অন্য IP থেকে `sipp`: কোনো উত্তর নেই, (গ) ২১তম call `503`।

---

<a id="job-92"></a>

## 💼 Job 92: বাইরে TLS, ভেতরে UDP: Kamailio edge

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/kamailio-tls-sip-edge-setup) | গড় bid $43 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 2 GB + domain |

কেন? ইন্টারনেটে SIP খোলা চিঠির মতো। ফোন থেকে edge পর্যন্ত TLS, ভেতরের নিরাপদ network-এ সাধারণ UDP।

**ধাপ ১: certificate**

```bash
certbot certonly --standalone -d sip.example.com
```

`/etc/kamailio/tls.cfg`:

```ini
[server:default]
method = TLSv1.2+
private_key = /etc/kamailio/keys/privkey.pem
certificate = /etc/kamailio/keys/fullchain.pem
```

Certbot-এর key শুধু root পড়তে পারে। তাই deploy hook দিয়ে copy করে মালিক `kamailio` করুন ([Asterisk Module 23](../asterisk/23-tls-and-sips.md)), আর `kamcmd tls.reload`।

**ধাপ ২: `kamailio-edge.cfg`,** তিনটা `listen`, `PBX`, আর REGISTER অংশের `10.0.0.5:5060`।

**ধাপ ৩: মূল কৌশল ⭐** Asterisk জানে না ফোন আসলে কোথায়। Edge তাকে বলে "এই ফোনকে পেতে **আমাকে** ডাকো", আর আসল ঠিকানা `alias`-এ লুকিয়ে রাখে:

```
ফোন পাঠায়:   Contact: <sip:1001@192.168.1.7:5061;transport=tls>
PBX দেখে:    Contact: <sip:1001@10.0.0.5:5060;alias=198.51.100.7~41022~3>
```

`3` = TLS। Call এলে edge `alias` পড়ে ঠিক ওই TLS connection-এ পাঠায়।

**ধাপ ৪: PBX-এর endpoint** একদম সাধারণ, শুধু: `rewrite_contact=no`, `direct_media=no`।

⚠️ Fail2ban PBX-এ দেখবে সব ফোনের IP = edge। তাই PBX-এ edge-এর IP **whitelist** করুন (`ignoreip = 10.0.0.5`), না হলে একজনের ভুলে সবাই বন্ধ। ভুল password গোনার কাজ edge-ই করে।

⚠️ আমি TLS-এ register আর browser-এর কণ্ঠ পরীক্ষা করেছি। TLS desk phone-এর SRTP কণ্ঠ আপনার ফোনে মিলিয়ে নিন।

---

<a id="job-93"></a>

## 💼 Job 93: Hetzner-এ ১টা Kamailio, ২টা FreeSWITCH

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/voip/kamailio-freeswitch-setup-hetzner-cloud) | গড় bid $107 | ⚪ শেষ | ⭐⭐⭐ | ৩টা VM, 2 vCPU করে |

**ধাপ ১: তিন VM,** এক private network-এ (Hetzner Network): `10.0.0.5` Kamailio, `10.0.0.11` ও `10.0.0.12` FreeSWITCH। শুধু Kamailio-র public IP।

**ধাপ ২: কারা আছে** (`/etc/kamailio/dispatcher.list`):

```
1 sip:10.0.0.11:5060 0 0
1 sip:10.0.0.12:5060 0 0
```

`1` = দলের নম্বর, তারপর ঠিকানা, flag, priority।

**ধাপ ৩: `kamailio-dispatcher.cfg`-এর মূল অংশ**

| অংশ | মানে |
|---|---|
| `flags = 2` | ⭐ Failover চালু। এটা না দিলে পরের server-এ যায় না |
| `ds_ping_interval = 5` | ৫ সেকেন্ড পরপর "বেঁচে আছ?" |
| `ds_select_dst("1", "4")` | দল 1, নিয়ম 4 = পালা করে |
| `failure_route[NEXT]` | উত্তর না এলে বা `503` হলে পরেরটায় |

**ধাপ ৪: FreeSWITCH-এ:** `external` profile, ACL-এ শুধু `10.0.0.5`:

```xml
<list name="sbc" default="deny"><node type="allow" cidr="10.0.0.5/32"/></list>
```

আর profile-এ `<param name="apply-inbound-acl" value="sbc"/>`।

⚠️ এই config SIP ভাগ করে, কণ্ঠ নয়। FreeSWITCH-এর শুধু private IP হলে কণ্ঠের জন্য rtpengine লাগবে: `kamailio-sbc.cfg`-এর `route[MEDIA]` অংশ এখানে বসান।

**ধাপ ৫: দেখা ও ভাঙা**

```bash
kamcmd dispatcher.list | grep -E 'URI|FLAGS'
```

`AP` = বেঁচে আছে, `IP` = মৃত।

**প্রমাণ:** ২০ call চলার সময় `systemctl stop freeswitch`: নতুন call সব সফল। (ওই server-এ চলমান কথা কেটে যায়, সেটা আগে জানান।)

---

<a id="job-94"></a>

## 💼 Job 94: Kamailio WebRTC proxy, JsSIP-এর জন্য

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/webrtc/kamailio-webrtc-proxy-setup) | গড় bid $443 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB + domain |

একই `kamailio-edge.cfg`, এবার port `8443`-এর WSS।

**ধাপ ১: browser কী চায়, PBX কী জানে**

| Browser | PBX | কে মেলায় |
|---|---|---|
| WSS | UDP | Kamailio |
| DTLS-SRTP | সাধারণ RTP | rtpengine |
| ICE | নেই | rtpengine |
| এক port-এ RTP + RTCP | আলাদা port | rtpengine |

Config-এ সেটাই লেখা: `UDP/TLS/RTP/SAVPF ICE=force rtcp-mux-offer` browser-এর দিকে, `RTP/AVP ICE=remove rtcp-mux-demux` PBX-এর দিকে।

**ধাপ ২: ⭐ `Origin` মেলানো:** `https://crm.example.com` নিজের website দিয়ে বদলান। না হলে অন্য কারো website আপনার proxy ব্যবহার করতে পারে।

**ধাপ ৩: JsSIP** (Job 69-এর code), শুধু ঠিকানা: `wss://sip.example.com:8443`।

**ধাপ ৪: সমস্যা খোঁজা**

| Browser console | কারণ |
|---|---|
| `WebSocket connection failed`, `404` | Origin মেলে না |
| `failed`, `426` বা সাথে সাথে বন্ধ | Certificate, বা `tcp_accept_no_cl=yes` নেই |
| Register হয়, কণ্ঠ নেই | Firewall-এ `30000-40000/udp` |
| ৩০ সেকেন্ডে কাটে | ACK পৌঁছায়নি: `sngrep` |

Chrome-এ `chrome://webrtc-internals` খুললে packet আসছে কি না দেখা যায়।

**প্রমাণ:** Chrome → 600 (echo), আর PBX থেকে Chrome-এ call, দুটোর recording।

---

<a id="job-95"></a>

## 💼 Job 95: FreeSWITCH install ও SignalWire

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/install-freeswitch-integrate-signalwire) | গড় bid $50 | ⚪ শেষ | ⭐⭐ | 2 vCPU, 4 GB, Debian 12 |

**ধাপ ১: token:** FreeSWITCH-এর package এখন SignalWire-এর repo-তে, বিনা মূল্যের **Personal Access Token** লাগে (id.signalwire.com)।

```bash
TOKEN=pat_xxx
apt update && apt install -y gnupg2 wget lsb-release
wget --http-user=signalwire --http-password=$TOKEN -O /usr/share/keyrings/signalwire-freeswitch-repo.gpg https://freeswitch.signalwire.com/repo/deb/debian-release/signalwire-freeswitch-repo.gpg
echo "machine freeswitch.signalwire.com login signalwire password $TOKEN" > /etc/apt/auth.conf
chmod 600 /etc/apt/auth.conf
echo "deb [signed-by=/usr/share/keyrings/signalwire-freeswitch-repo.gpg] https://freeswitch.signalwire.com/repo/deb/debian-release/ $(lsb_release -sc) main" > /etc/apt/sources.list.d/freeswitch.list
apt update && apt install -y freeswitch-meta-all
systemctl enable --now freeswitch && fs_cli -x status
```

**ধাপ ২: ⭐ default password বদলান।** `conf/vars.xml`-এ `default_password=1234`। না বদলালে FreeSWITCH নিজেই প্রতি call-এ দেরি করে সতর্ক করে, আর hacker এক ঘণ্টায় আসে।

**ধাপ ৩: SignalWire gateway:** Job 18-এর XML, `register=true`, username/password/`proxy` SignalWire-এর SIP endpoint থেকে।

**ধাপ ৪:**

```bash
fs_cli -x 'sofia status gateway signalwire'
```

চাই `State REGED`। তারপর inbound dialplan `conf/dialplan/public/`-এ, outbound `default/`-এ।

| Asterisk | FreeSWITCH |
|---|---|
| `asterisk -rvvv` | `fs_cli` |
| `pjsip show endpoints` | `sofia status profile internal reg` |
| `core show channels` | `show channels` |
| `dialplan reload` | `reloadxml` |

---

<a id="job-96"></a>

## 💼 Job 96: FusionPBX-এ SIP trunk

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/connect-fusionpbx-sip) | গড় bid $108 | ⚪ শেষ | ⭐⭐ | Client-এর FusionPBX |

FusionPBX = FreeSWITCH + web panel।

⭐ FreeSWITCH শুরু থেকে শিখতে: [FreeSWITCH course](../freeswitch/README.md) (আসল call দিয়ে পরীক্ষা করা labs সহ)।

**ধাপ ১:** Accounts → Gateways → Add: Gateway (নাম), Username, Password, Proxy, Register: True/False, Context `public`, Profile `external`।

**ধাপ ২:** Dialplan → **Outbound Routes** → Gateway বাছুন, pattern `11d` (আমেরিকা), CallerID।

**ধাপ ৩:** Dialplan → **Destinations** → নম্বর → extension।

**ধাপ ৪: inbound আসে না?**

```bash
fs_cli -x 'sofia global siptrace on'
fs_cli
```

| যা দেখলেন | কারণ | সমাধান |
|---|---|---|
| INVITE আসে, `403` | ⭐ ACL-এ provider-এর IP নেই | Advanced → Access Controls → `providers`-এ যোগ, তারপর Status → SIP Status → Reload ACL |
| INVITE আসে, `404` | Destination-এর নম্বরের format আলাদা (`+1` আছে না নেই) | INVITE-এর নম্বরের সাথে হুবহু মেলান |
| কিছুই না | Firewall, বা provider ভুল IP-তে পাঠায় | |

শেষে `sofia global siptrace off`।

---

<a id="job-97"></a>

## 💼 Job 97: FusionPBX: IVR, শেষে মোবাইলে

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/fusionpbx-customer-support-forwarding) | গড় bid $110 | ⚪ শেষ | ⭐⭐ | 2 vCPU, 4 GB, Debian 12 |

**ধাপ ১: install** (Debian 12, ফাঁকা server):

```bash
wget -O - https://raw.githubusercontent.com/fusionpbx/fusionpbx-install.sh/master/debian/pre-install.sh | sh
cd /usr/src/fusionpbx-install.sh/debian && ./install.sh
```

শেষে admin-এর নাম ও password ছাপা হয়, **তখনই** রাখুন। প্রথমে domain দিয়ে https করুন।

**ধাপ ২: IVR:** Applications → IVR Menus → Add:

| ঘর | মান |
|---|---|
| Name, Extension | Main, `5000` |
| Greet Long | Recording (Applications → Recordings) |
| Options | `1` → Ring group Sales, `2` → Support |
| Timeout, Exit Action | ৫ সেকেন্ড, Ring group |

**ধাপ ৩: শেষে মোবাইলে:** Ring Groups → Destinations-এ: extension `101` (delay 0), মোবাইল `017...` (delay 15, **Prompt: Confirm**) ⭐। Confirm মানে মোবাইলে "১ চাপুন", তাই মোবাইলের voicemail call খায় না।

**ধাপ ৪:** Destination: DID → IVR 5000।

**প্রমাণ:** ১ → কেউ না ধরে → ১৫ সেকেন্ডে মোবাইল → ১ চাপা → কথা।

---

<a id="job-98"></a>

## 💼 Job 98: এক server-এ অনেক কোম্পানির PBX

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/expert-voip-engineer-needed-multi) | গড় bid $532 | ⚪ শেষ | ⭐⭐⭐ | 4 vCPU, 8 GB |

**Multi-tenant** = এক server, অনেক কোম্পানি, কেউ কাউকে দেখে না।

FusionPBX-এ প্রতিটা **Domain** একটা কোম্পানি: `abc.pbx.example.com`, `xyz.pbx.example.com`। দুজনেরই extension `101` থাকতে পারে।

| ধাপ | কোথায় |
|---|---|
| ১. Wildcard DNS `*.pbx.example.com` ও wildcard certificate | DNS provider, certbot DNS challenge |
| ২. Advanced → Domains → Add | প্রতি গ্রাহক |
| ৩. Group `admin` (superadmin **নয়**) | গ্রাহকের admin |
| ৪. প্রতি domain-এ limit | Default Settings → limit: extensions, destinations |
| ৫. প্রতি domain-এর outbound channel সীমা | Dialplan-এ `limit` |

**⭐ আলাদা থাকার পরীক্ষা, delivery-র আগে:**

- [ ] ABC-র admin XYZ-এর recording-এর link জানলেও খুলতে পারে না
- [ ] ABC-র `101` থেকে `101` ডাকলে নিজেরটাই, XYZ-এর নয়
- [ ] ABC-র channel ভরে গেলেও XYZ call করতে পারে
- [ ] ABC মুছলে XYZ-এর কিছু হয় না

**হিসাব ও bill:** CDR → domain ধরে filter, export। **ব্যবসা:** ফোন সেবা বিক্রি করতে বেশিরভাগ দেশে লাইসেন্স লাগে (বাংলাদেশে IPTSP)। Client-কে মনে করিয়ে দিন।

**Disaster:** সব ডিম এক ঝুড়িতে। রাতের backup অন্য server-এ, আর দ্বিতীয় server-এ restore-এর মহড়া।

---

<a id="job-99"></a>

## 💼 Job 99: WhatsApp Calling Asterisk-এ আনা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/kamailio/) | $300 | 🔵 তালিকায় ছিল | ⭐⭐⭐ | 2 vCPU, 4 GB, domain, TLS |

গ্রাহক WhatsApp-এ call চাপে, আপনার Asterisk-এ ফোন বাজে।

**লাগবে:** WhatsApp Business (Cloud API) নম্বর, domain `wa-sbc.example.com`, আসল certificate, port 5061 TLS।

**ধাপ ১: Meta-কে SIP server জানানো**

```bash
curl -X POST "https://graph.facebook.com/$VERSION/$PHONE_NUMBER_ID/settings" \
  -H "Authorization: Bearer $WA_TOKEN" -H "Content-Type: application/json" \
  -d '{"calling":{"status":"ENABLED","srtp_key_exchange_protocol":"SDES",
       "sip":{"status":"ENABLED","servers":[{"hostname":"wa-sbc.example.com","port":5061}]}}}'
```

| অংশ | মানে |
|---|---|
| `srtp_key_exchange_protocol: SDES` | ⭐ Asterisk-এ সহজ। না দিলে WebRTC ধরনের (DTLS + ICE) লাগে |
| `servers` | Meta call এখানে পাঠাবে |

**ধাপ ২: password আনা** (WhatsApp থেকে বাইরে call করলে লাগে):

```bash
curl -s "https://graph.facebook.com/$VERSION/$PHONE_NUMBER_ID/settings?include_sip_credentials=true" -H "Authorization: Bearer $WA_TOKEN"
```

উত্তরের `sip_user_password`; username = আপনার business নম্বর।

**ধাপ ৩: Asterisk:** Job 90-এর মতো TLS transport, endpoint-এ `media_encryption=sdes`, `allow=opus`, AOR contact `sip:wa.meta.vc:5061;transport=tls`, context `from-whatsapp`।

`codec_opus` না থাকলে Asterisk opus-কে ulaw-তে বদলাতে পারে না: `core show translation | grep opus` দিয়ে দেখুন ([Asterisk Module 10](../asterisk/10-nat-codec-and-audio-quality.md))।

**ধাপ ৪: নিয়ম:** গ্রাহককে আপনি call করতে হলে আগে তার **অনুমতি** (call permission) লাগে। গ্রাহক নিজে call করলে লাগে না।

Meta-র নিজের [Asterisk ও FreeSWITCH উদাহরণ](https://developers.facebook.com/documentation/business-messaging/whatsapp/calling/integration-examples) পাশে রাখুন, `match` করার IP-ও সেখান থেকে নিন। আসল WhatsApp নম্বরে এটা চালিয়ে দেখিনি।

---

<a id="job-100"></a>

## 💼 Job 100: ৫০০ call-এর SIP/RTP load test

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/looking-for-voip-engineer-set) | $18/ঘণ্টা | ⚪ শেষ | ⭐⭐ | ২টা 4 vCPU |

⚠️ **শুধু নিজের বা client-এর server-এ, লিখিত অনুমতি নিয়ে।** Provider-এর দিকে load test পাঠালে account যায়।

**ধাপ ১: দুই VM:** এক থেকে SIPp, অন্যটা পরীক্ষার PBX। একই VM থেকে করলে SIPp-ই CPU খেয়ে ফেলে।

**ধাপ ২: PBX-এ echo:** `exten => 600,1,Answer()`, তারপর `Echo()`।

**ধাপ ৩: ধাপে ধাপে বাড়ান**

```bash
ulimit -n 65535
for n in 50 100 200 300 400 500; do
  sipp -sn uac_pcap -s 600 10.0.0.10 -l $n -r 20 -d 60000 -m $((n*2)) -trace_stat -stf run-$n.csv -bg
  sleep 90
  ssh pbx "uptime; asterisk -rx 'core show channels count'" | tee pbx-$n.txt
  sleep 60
done
```

| অংশ | মানে |
|---|---|
| `uac_pcap` | কণ্ঠ-সহ call। ⭐ শুধু SIP পাঠালে ফল মিথ্যা ভালো দেখায় |
| `-l 500` | একসাথে সর্বোচ্চ |
| `-r 20` | সেকেন্ডে নতুন ২০টা |
| `-d 60000` | প্রতিটা ৬০ সেকেন্ড |
| `-m` | মোট কয়টা |
| `-trace_stat` | সংখ্যা CSV-তে |

**ধাপ ৪: কোথায় থামবে?** যেটা আগে আসে:

| সীমা | কীভাবে দেখবেন |
|---|---|
| CPU ৭০%-এর উপর | `top` |
| ব্যর্থ call ১%-এর উপর | CSV |
| RTP loss ১%-এর উপর | `rtp set stats on`, বা SIPp-এর পাশে tshark ([Asterisk Module 30](../asterisk/30-tcpdump-wireshark-tshark.md)) |
| Bandwidth | ৫০০ × ৮৭ kbps = **৪৪ Mbps** দুই দিকেই |

**ধাপ ৫: Report:** একটা table (৫০ → ৫০০), একটা গ্রাফ, আর এক লাইন:

> *"Your server handles 350 calls safely (CPU 68%, loss 0.2%). At 420 the audio starts to break. I recommend a limit of 300 and a second server for growth."*

বিস্তারিত: [Asterisk Module 31](../asterisk/31-sipp-load-testing.md)।

---

## ✅ Checkpoint

- [ ] SBC অচেনা IP-কে কেন উত্তর দেয় না জানি
- [ ] `alias` দিয়ে edge কীভাবে ফোন খুঁজে পায় বুঝি
- [ ] rtpengine-এর port না খুললে কী হয় জানি
- [ ] Load test-এ কণ্ঠ কেন লাগে জানি

## 🧪 Practice

৩টা ছোট VM-এ Job 93 বানান। call চলার সময় এক server বন্ধ করুন। কয়টা নতুন call ব্যর্থ হলো লিখুন। লক্ষ্য শূন্য।

---

[⬅ পূর্ববর্তী: Cloud ফোন](16-cloud-phone.md) | [Course home](README.md) | [পরবর্তী: জমা দেওয়া ➡](18-delivery-and-practice.md)
