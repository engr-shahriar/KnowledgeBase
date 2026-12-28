# Module 04: উদ্ধার ও মেরামত (Job 1-10)

[⬅ পূর্ববর্তী: যে server-এ শিখবেন ও কাজ করবেন](03-servers-and-lab.md) | [Course home](README.md) | [পরবর্তী: SIP trunk ➡](05-trunks-and-phones.md)

**Level:** Intermediate · **সময়:** ৬ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![সমস্যা খোঁজার গাছ](images/rescue-tree.svg)

## 4.0 মেরামতের সোনার নিয়ম

**"কণ্ঠ" আর "call" আলাদা জিনিস।** Call লাগে SIP দিয়ে (port 5060), কণ্ঠ যায় RTP দিয়ে (10000-20000)। তাই আগে বলুন সমস্যা কোনটায়:

| লক্ষণ | কোথায় দেখবেন |
|---|---|
| ফোন register হয় না, call লাগেই না | SIP: `sngrep` |
| Call লাগে, শব্দ নেই বা একদিকে | RTP: `rtp set debug on` |
| শব্দ আছে, কিন্তু খারাপ | Codec, network, gateway |

---

<a id="job-1"></a>

## 💼 Job 1: VitalPBX বন্ধ, ফোন ও web দুটোই নেই

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/voip/restore-vitalpbx-phone-service) | গড় bid $78 | 🟢 খোলা ছিল (২৮ ডিসেম্বর) | ⭐⭐ | Client-এর চালু server (IONOS VPS) |

**Client যা বলেছে:** VitalPBX server বন্ধ, web খোলে না, Dial9 দিয়ে call হয় না, আর এটা বারবার হয়।

**ধাপ ১: server বেঁচে আছে কি না।** SSH না হলে IONOS panel-এর **Remote Console** দিয়ে ঢুকুন।

```bash
uptime; df -h; free -m
systemctl --failed
journalctl -p err -b --no-pager | tail -50
```

| অংশ | মানে |
|---|---|
| `systemctl --failed` | কোন service মরে আছে |
| `journalctl -p err` | শুধু error (`-p` = priority) |
| `-b` | এই boot থেকে। আগেরবার কেন মরেছিল দেখতে `-b -1` |

**ধাপ ২: সবচেয়ে সাধারণ তিন কারণ**

| যা দেখলেন | কারণ | সমাধান |
|---|---|---|
| `df` = 100% | Recording বা log-এ disk ভরা | নিচের ধাপ ৩ |
| `Out of memory: Killed process ... mysqld` | RAM কম | RAM বাড়ান বা swap দিন |
| `mariadb` failed | হঠাৎ বন্ধ হওয়ায় table নষ্ট | আগে `/var/lib/mysql`-এর copy, তারপর log দেখে ঠিক করা |

**ধাপ ৩: কী জায়গা খাচ্ছে**

```bash
du -xh / --max-depth=3 2>/dev/null | sort -h | tail -15
find /var/spool/asterisk/monitor -type f -mtime +90 | wc -l
```

`-x` = অন্য disk-এ যেও না, `sort -h` = 2G আর 500M ঠিকমতো সাজাও, `-mtime +90` = ৯০ দিনের পুরনো। **মুছবেন না, আগে client-কে জিজ্ঞেস করুন।** Recording রাখা অনেক দেশে আইনি বাধ্যতা।

**ধাপ ৪: চালু করা**

```bash
systemctl restart mariadb && systemctl restart apache2 asterisk
systemctl is-active mariadb apache2 asterisk
asterisk -rx 'pjsip show registrations'
```

VitalPBX-এর version ভেদে web server `apache2`, `httpd` বা `nginx` হতে পারে; `systemctl list-units | grep -E 'apache|httpd|nginx'` দিয়ে দেখে নিন।

**ধাপ ৫: যেন আর না হয় (এটাই আসল কাজ)**

```bash
cat > /etc/cron.d/pbx-watch <<'EOF'
*/5 * * * * root [ $(df --output=pcent / | tail -1 | tr -dc 0-9) -gt 85 ] && logger -p user.crit "DISK over 85 percent"
EOF
```

তারপর recording-এর retention ([Asterisk Module 13](../asterisk/13-call-recording-rotation-retention.md)) আর Telegram alert (Job 68)।

**প্রমাণ:** web খোলে, trunk `Registered`, একটা inbound আর একটা outbound call, `reboot`-এর পর সব নিজে ওঠে।

---

<a id="job-2"></a>

## 💼 Job 2: বাসা থেকে desk phone register হয় না

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/resolve-pbx-desk-phone-registration) | গড় bid $123 | ⚪ শেষ | ⭐⭐ | Client-এর PBX |

**ধাপ ১: packet আদৌ আসছে?** Server-এ:

```bash
sngrep -d any port 5060
```

ফোনটা restart দিন আর দেখুন।

| যা দেখলেন | কারণ | সমাধান |
|---|---|---|
| কিছুই আসে না | Firewall, ভুল server address, বা ISP port 5060 আটকায় | নিচের ধাপ ২ |
| `REGISTER` → `401` → আবার `REGISTER` → `401` | ভুল password বা username | ফোনে password আবার দিন |
| `403` | ACL বা fail2ban | `fail2ban-client status asterisk` |
| `200 OK`, পরে হারিয়ে যায় | Router NAT-এর পথ বন্ধ করে দেয় | ধাপ ৩ |
| ৩০ সেকেন্ডে কেটে যায় | SIP ALG packet নষ্ট করে | Router-এ SIP ALG বন্ধ |

**ধাপ ২: নিষিদ্ধ তালিকায় আছে কি না**

```bash
fail2ban-client status
fail2ban-client set asterisk unbanip 203.0.113.55
```

jail-এর নাম প্রথম command-এ দেখুন; FreePBX-এ `asterisk-iptables` হতে পারে।

**ধাপ ৩: NAT-এর তিন line** (`pjsip.conf`-এর endpoint-এ):

```ini
rewrite_contact=yes     ; ফোন যে ঠিকানা বলে সেটা নয়, যেখান থেকে এসেছে সেটা মনে রাখো
force_rport=yes         ; উত্তর সেই port-এই পাঠাও
rtp_symmetric=yes       ; কণ্ঠও যেখান থেকে আসে সেখানেই পাঠাও
```

আর aor-এ `qualify_frequency=30`: প্রতি ৩০ সেকেন্ডে একটা টোকা, যাতে router-এর পথ খোলা থাকে।

**ধাপ ৪: ISP আটকালে** TLS port 5061 ([Asterisk Module 23](../asterisk/23-tls-and-sips.md)) বা VPN দিন।

**প্রমাণ:** `pjsip show contacts`-এ `Avail`, আর ১০ মিনিট পরেও `Avail`।

---

<a id="job-3"></a>

## 💼 Job 3: মিশরের user-রা Sangoma Talk-এ কথা শোনে না

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/asterisk-pbx/expert-freepbx-asterisk-engineer-needed) | গড় bid $27 | ⚪ শেষ | ⭐⭐ | Client-এর FreePBX |

**ধাপ ১: প্রশ্ন ভাগ করুন।** শুধু মিশরের user-রা শোনে না, বাকিরা শোনে? তাহলে server ঠিক, মাঝের পথ খারাপ। কিছু দেশে VoIP-এর কণ্ঠ আটকানো হয়।

**ধাপ ২: কণ্ঠের packet দেখা**

```bash
asterisk -rx 'rtp set debug ip 197.0.2.10'
```

| যা দেখলেন | মানে |
|---|---|
| শুধু `Sent RTP packet` | ওদের কণ্ঠ আমাদের কাছে আসে না |
| শুধু `Got RTP packet` | আমাদেরটা ওদের কাছে পৌঁছায় না, বা আমরা পাঠাই না |
| দুটোই আছে | Network ঠিক, app-এর microphone permission বা codec দেখুন |

**ধাপ ৩: FreePBX-এর NAT setting:** Settings → Asterisk SIP Settings → **Detect Network Settings**। External Address-এ public IP আর Local Networks-এ অফিসের network থাকতে হবে। Submit → Apply Config।

**ধাপ ৪: firewall-এ RTP port**

```bash
fwconsole firewall list trusted
ss -lun | grep -c .
```

UDP 10000-20000 সবার জন্য খোলা কি না দেখুন (GUI: Connectivity → Firewall → Services)।

**ধাপ ৫: দেশ বা ISP আটকালে:** encrypted পথ দিন: TLS + SRTP, বা VPN। ⚠️ আগে client-কে বলুন ওই দেশের নিয়ম নিজে যাচাই করতে।

**প্রমাণ:** মিশরের একজনের সাথে ২ মিনিটের call, আর `rtp set debug`-এ দুই দিকের packet।

---

<a id="job-4"></a>

## 💼 Job 4: Kamailio আর Asterisk-এর মাঝে one-way audio

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/fix-one-way-audio-kamailio) | গড় bid $284 | ⚪ শেষ | ⭐⭐⭐ | Client-এর Kamailio + Asterisk |

**ধাপ ১: SDP-তে কার IP লেখা?** এটাই one-way audio-র ৮০% উত্তর।

```bash
tcpdump -i any -n -s0 -w /tmp/oneway.pcap 'udp port 5060 or udp portrange 10000-60000'
tshark -r /tmp/oneway.pcap -Y sdp -T fields -e ip.src -e ip.dst -e sip.Method -e sip.Status-Code -e sdp.connection_info.address -e sdp.media.port
```

| অংশ | মানে |
|---|---|
| `-s0` | পুরো packet, কেটো না |
| `-w` | File-এ রাখো |
| `-Y sdp` | শুধু যেগুলোতে কণ্ঠের ঠিকানা লেখা |
| `-e sdp.connection_info.address` | "আমাকে এই IP-তে কণ্ঠ পাঠাও" ⭐ |

যদি public দিকে `10.x`, `192.168.x` দেখেন: পাওয়া গেছে! Provider ওই ঠিকানায় পাঠাতে পারে না।

**ধাপ ২: rtpengine দুই দিকেই বসেছে?** Kamailio-তে **INVITE আর তার 200 OK, দুটোতেই** `rtpengine_manage()` লাগে। একটায় ভুললে ঠিক one-way হয়।

```
route[MEDIA] { if (has_body("application/sdp")) rtpengine_manage("replace-origin replace-session-connection"); t_on_reply("MEDIA_REPLY"); }
onreply_route[MEDIA_REPLY] { if (has_body("application/sdp")) rtpengine_manage("replace-origin replace-session-connection"); }
```

**ধাপ ৩: rtpengine ঠিক IP জানে?** দুই network হলে `/etc/rtpengine/rtpengine.conf`:

```ini
interface = internal/10.0.0.5;external/203.0.113.5
```

Cloud-এ public IP server-এর গায়ে না থাকলে: `external/10.0.0.5!203.0.113.5` (ভেতরে এটা শোনো, বাইরে ওটা লেখো)।

**ধাপ ৪: Asterisk-এ** `direct_media=no`, আর transport-এ `external_media_address` ([Asterisk Module 10](../asterisk/10-nat-codec-and-audio-quality.md))।

**প্রমাণ:** একই `tshark` command আবার: public দিকে public IP। সাথে দুই দিকের ৩০ সেকেন্ডের recording।

---

<a id="job-5"></a>

## 💼 Job 5: Ubuntu 22.04-এ Asterisk: শব্দ নেই, call কেটে যায়

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/technology-programming/programming-coding/asterisk-no-audio-issue-ubuntu-22-04-on-c-net-experienc-4371431) | $150 | ⚪ শেষ | ⭐⭐ | Ubuntu 22.04 server |

**ধাপ ১: নিয়ম মেনে তিনটা পরীক্ষা**

| Dial | কী হয় | কী প্রমাণ হয় |
|---|---|---|
| `Playback(demo-congrats)` | Server বলে, আপনি শোনেন | Server → ফোন ঠিক |
| `Echo()` | নিজের কথা ফেরত | দুই দিক ঠিক |
| অন্য ফোন | দুজনের কথা | ফোন থেকে ফোন ঠিক |

```ini
exten => 600,1,Answer()
 same => n,Echo()
```

**ধাপ ২: call কেটে যাওয়া: কত সেকেন্ডে?** ⭐

| কত পরে | কারণ |
|---|---|
| ~৩২ সেকেন্ড | `ACK` পৌঁছায় না: NAT বা SIP ALG |
| ঠিক ৩০ বা ৬০ সেকেন্ড | `rtp_timeout`: কণ্ঠ আসছে না বলে Asterisk কাটে |
| ১৫ বা ৩০ মিনিট | Session timer: re-INVITE ব্যর্থ |

**ধাপ ৩: sound file আছে?**

```bash
ls /var/lib/asterisk/sounds/en | head
grep -i 'does not exist in any format' /var/log/asterisk/messages | tail
```

`File ... does not exist` মানে Asterisk চুপচাপ এগিয়ে গেছে, তাই "শব্দ নেই"।

**ধাপ ৪:** NAT ও firewall, Job 2 ও 3-এর মতো। Client-এর C++/.NET app থাকলে আগে সাধারণ softphone দিয়ে পরীক্ষা করুন: softphone ঠিক হলে দোষ app-এর SDP-তে।

---

<a id="job-6"></a>

## 💼 Job 6: Restore-এর পর Twilio-র ১০টা call-এ ৩টা ঢোকে না

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Guru](https://www.guru.com/d/jobs/skill/asterisk/) | লেখা নেই | ⚪ শেষ | ⭐⭐ | Client-এর FreePBX |

**Client:** বিদ্যুৎ গিয়ে FreePBX restore করা হয়েছে। এখন ১০টা inbound call-এর ৩টা ঢোকে না।

⭐ **"কখনো হয়, কখনো হয় না" মানে একাধিক পথের কয়েকটা খারাপ।** Twilio একেক সময় একেক IP থেকে call পাঠায়। Restore-এ কয়েকটা IP তালিকা থেকে বাদ পড়লে ঠিক এমনই হয়।

**ধাপ ১: কোন IP ব্যর্থ**

```bash
grep -E 'No matching endpoint found' /var/log/asterisk/full | grep -oE "'[0-9.]+:[0-9]+'" | sort | uniq -c
```

| অংশ | মানে |
|---|---|
| `grep -oE` | শুধু মিলে যাওয়া অংশ দেখাও |
| `sort \| uniq -c` | একই IP কতবার |

**ধাপ ২: Twilio-র সব IP বসান।** Trunk → pjsip Settings → Advanced → **Match (Permit)**:

```
54.172.60.0/30,54.244.51.0/30,54.171.127.192/30,35.156.191.128/30,54.65.63.192/30,54.169.127.128/30,54.252.254.64/30,177.71.206.192/30
```

`/30` মানে পাশাপাশি ৪টা IP। একই তালিকা **firewall**-এও লাগবে, নইলে packet Asterisk পর্যন্ত পৌঁছাবেই না। কণ্ঠের জন্য `168.86.128.0/18`। তালিকা বদলাতে পারে, তাই [Twilio-র পাতা](https://www.twilio.com/docs/sip-trunking/ip-addresses) দেখে নিন।

**ধাপ ৩: Twilio Console-এ** Monitor → Logs → Calls। ব্যর্থ call-এর error আর SIP code client-কে দেখান।

**ধাপ ৪: Origination URI** ঠিক IP-তে? বিদ্যুৎ গেলে অফিসের public IP বদলে যেতে পারে!

**প্রমাণ:** একটানা ২০টা inbound call, ২০টাই ঢুকেছে। একটা টেবিলে সময় সহ লিখে দিন।

---

<a id="job-7"></a>

## 💼 Job 7: Kamailio-র পেছনে FreePBX trunk register হয় না

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/fix-voip-trunk-freepbx-kamailio) | গড় bid $30 | ⚪ শেষ | ⭐⭐ | FreePBX + Kamailio |

**কেন হয়:** FreePBX → Kamailio → Provider। Provider `401` দিয়ে password চায়। FreePBX-কে সেই provider-এর নামেই উত্তর দিতে হবে, আবার packet যেতে হবে Kamailio হয়ে।

**ধাপ ১: outbound proxy** (`pjsip.conf`, বা FreePBX trunk → Advanced → Outbound Proxy):

```ini
[mytrunk]
type=registration
server_uri=sip:sip.provider.example          ; আসল গন্তব্য
client_uri=sip:MYUSER@sip.provider.example
outbound_proxy=sip:10.0.0.5:5060\;lr          ; কিন্তু যাবে এই পথে
outbound_auth=mytrunk
```

| অংশ | মানে |
|---|---|
| `server_uri` | কাকে register করছি (provider) |
| `outbound_proxy` | কোন দরজা দিয়ে (Kamailio) |
| `\;` | Config-এ `;` মানে comment, তাই `\` দিয়ে বাঁচানো ⚠️ |
| `lr` | "Loose routing": Kamailio মাঝপথ, শেষ গন্তব্য নয় |

**ধাপ ২: Kamailio** যেন PBX থেকে আসা `REGISTER` নিজে না গিলে provider-কে পাঠায়:

```
if (is_method("REGISTER") && $si == "10.0.0.10") { record_route(); t_relay(); exit; }
```

**ধাপ ৩: দেখা:** Kamailio server-এ `sngrep`। ক্রম হবে: REGISTER → 401 → REGISTER → 200।

| শেষ উত্তর | কারণ |
|---|---|
| `401` বারবার | Password বা `client_uri`-র domain ভুল |
| `403` | Provider আপনার IP চেনে না: Kamailio-র public IP জানান |
| `408` বা কিছু না | Kamailio থেকে বাইরে firewall |

---

<a id="job-8"></a>

## 💼 Job 8: FreePBX UCP খুললেই "xhr poll error"

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/nodejs/fix-browser-xhr-poll-error) | গড় bid $27 | ⚪ শেষ | ⭐ | Client-এর FreePBX |

UCP হলো FreePBX-এর user panel। এটা পেছনে Node.js server-এর সাথে কথা বলে, port **8001** (HTTP) আর **8003** (HTTPS)। "xhr poll error" মানে browser সেখানে পৌঁছাতে পারছে না।

```bash
fwconsole pm2 --list
fwconsole restart ucp || fwconsole start ucp
ss -lntp | grep -E '8001|8003'
curl -skI https://127.0.0.1:8003/socket.io/ | head -3
```

| ধাপে যা পেলেন | কারণ | সমাধান |
|---|---|---|
| `ucp` stopped | Node মরে গেছে | `fwconsole restart`, তারপর `fwconsole pm2 --log ucp` |
| Port শোনে, বাইরে থেকে না | Firewall | Firewall → Services → UCP-কে দরকারি zone-এ দিন |
| HTTPS page, কিন্তু 8003-এ certificate error | Certificate মেলে না | Certificate Management-এ Let's Encrypt, default করে `fwconsole restart` |
| Module ভাঙা | অসম্পূর্ণ update | `fwconsole ma upgradeall && fwconsole chown && fwconsole reload` |

`fwconsole ma` = module admin, `chown` = file-এর মালিকানা ঠিক করো।

**প্রমাণ:** Browser-এ F12 → Network-এ আর লাল `polling` নেই।

---

<a id="job-9"></a>

## 💼 Job 9: Synway GSM gateway-তে সারাক্ষণ শোঁ শোঁ

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/fix-asterisk-gsm-noise) | গড় bid $26 | ⚪ শেষ | ⭐⭐ | Asterisk + GSM gateway |

⭐ **Noise-এর নিয়ম: মাঝখান থেকে ভাগ করুন।**

| পরীক্ষা | Noise আছে? | তাহলে দোষ |
|---|---|---|
| SIP ফোন ↔ SIP ফোন | না | Asterisk ঠিক |
| Asterisk → gateway → মোবাইল | হ্যাঁ | Gateway বা SIM-এর দিক |
| একই SIM সাধারণ ফোনে | না | Gateway |

**ধাপ ১: recording নিয়ে প্রমাণ**

```ini
same => n,MixMonitor(/tmp/n.wav,r(/tmp/from-gw.wav)t(/tmp/to-gw.wav))
```

`r(...)` = ওদিক থেকে যা **আসে**, `t(...)` = আমরা যা **পাঠাই**, আলাদা file-এ। `from-gw.wav`-এ শোঁ শোঁ থাকলে gateway-ই পাঠাচ্ছে।

**ধাপ ২: gateway-তে**

| কী | কী করবেন |
|---|---|
| Codec | দুই দিকেই `alaw` (বা দুই দিকেই `ulaw`)। একদিকে alaw, আরেকদিকে ulaw ধরলে ঠিক এমন শোঁ শোঁ হয় |
| Tx/Rx gain | ০-তে আনুন, তারপর ১ ধাপ করে |
| Antenna | Gateway থেকে দূরে, একে অন্যের থেকে দূরে |
| Power | আসল adapter, আর earthing |

**ধাপ ৩: Asterisk-এ যাচাই:** `core show channel <নাম>`-এ `NativeFormats`, `ReadFormat`, `WriteFormat` তিনটাই `alaw`।

**প্রমাণ:** আগে ও পরের দুটো ১০ সেকেন্ডের wav পাঠান। Client নিজের কানে শুনলে আর তর্ক থাকে না।

---

<a id="job-10"></a>

## 💼 Job 10: AI bot-এর outbound call-এ noise

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/voip-engineer-needed-with-experience) | গড় bid $147 | ⚪ শেষ | ⭐⭐ | Client-এর Asterisk |

**Bot-এর call-এ noise-এর চার কারণ**

| শোনায় | কারণ | সমাধান |
|---|---|---|
| জোরে খসখস, কথা বোঝা যায় না | Format ভুল: bot পাঠায় 16-bit PCM, Asterisk ধরেছে ulaw | দুই দিকে একই format |
| কথা মোটা/ধীর বা চিকন/দ্রুত | Sample rate: 24000 পাঠিয়ে 8000 ধরা | Resample |
| টুকটুক, কাটা কাটা | Bot সময়মতো পাঠাচ্ছে না | Buffer: `START_MEDIA_BUFFERING` ([Asterisk Module 40](../asterisk/40-ari-ai-agent-step-by-step.md)) |
| Bot নিজের কথা শুনে থামে | Echo | VAD-এর সীমা বাড়ান |

**ধাপ ১: bot যা পাঠায় তা file-এ রেখে তিনভাবে বাজান**

```bash
sox -t raw -r 8000 -e mu-law -b 8 -c 1 bot.raw a.wav
sox -t raw -r 16000 -e signed -b 16 -c 1 bot.raw b.wav
sox -t raw -r 24000 -e signed -b 16 -c 1 bot.raw c.wav
```

| অংশ | মানে |
|---|---|
| `-t raw` | File-এর মাথায় কোনো পরিচয় লেখা নেই |
| `-r` | সেকেন্ডে কত নমুনা |
| `-e` / `-b` | কোন ধরনের, কত bit |

যেটা পরিষ্কার শোনায় সেটাই bot-এর **আসল** format। এবার Asterisk-এর দিকটা সেটার সাথে মেলান, বা convert করুন:

```bash
sox -t raw -r 24000 -e signed -b 16 -c 1 bot.raw -t raw -r 8000 -e mu-law -b 8 -c 1 out.ulaw
```

**প্রমাণ:** পরিষ্কার recording, আর কোন format কোথায় তার এক লাইনের নোট।

---

## ✅ Checkpoint

- [ ] SIP সমস্যা আর RTP সমস্যা আলাদা করতে পারি
- [ ] SDP থেকে ভুল IP খুঁজে বের করতে পারি
- [ ] ৩২ সেকেন্ডে call কাটলে কী দেখব জানি
- [ ] `MixMonitor`-এর `r()` ও `t()` দিয়ে কার দোষ প্রমাণ করতে পারি

## 🧪 Practice

নিজের lab ভাঙুন: (ক) firewall-এ RTP বন্ধ, (খ) এক ফোনে ভুল password, (গ) `external_media_address` ভুল। প্রতিটা ১৫ মিনিটে খুঁজে বের করুন। বেশি ভাঙা উদাহরণ: [Asterisk Module 37](../asterisk/37-troubleshooting-playbook.md)।

---

[⬅ পূর্ববর্তী: যে server-এ শিখবেন ও কাজ করবেন](03-servers-and-lab.md) | [Course home](README.md) | [পরবর্তী: SIP trunk ➡](05-trunks-and-phones.md)
