# Module 06: PBX বানানো ও দেখাশোনা (Job 19-26)

[⬅ পূর্ববর্তী: SIP trunk](05-trunks-and-phones.md) | [Course home](README.md) | [পরবর্তী: IVR ও inbound call ➡](07-ivr-and-inbound.md)

**Level:** Intermediate · **সময়:** ৬ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![অফিস PBX-এর ছবি](images/office-pbx.svg)

## 6.0 Asterisk না FreePBX?

| | Asterisk (file লিখে) | FreePBX (web দিয়ে) |
|---|---|---|
| কে চালাবে | Technical লোক | অফিসের সাধারণ admin |
| স্বাধীনতা | সবটুকু | GUI যতটুকু দেয় |
| পরামর্শ | নিজস্ব software, AI, dialer | ⭐ সাধারণ অফিস |

Client-কে জিজ্ঞেস করুন: **"আমি চলে গেলে নতুন extension কে যোগ করবে?"** উত্তর "অফিসের কেউ" হলে FreePBX।

---

<a id="job-19"></a>

## 💼 Job 19: Asterisk server বসানো ও দেখাশোনা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/kamailio/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐⭐ | 2 vCPU, 4 GB VPS, Debian 12 |

**ধাপ ১: বসানো:** [Asterisk Module 02](../asterisk/02-lab-and-installation.md) ধরে Asterisk 22 LTS।

**ধাপ ২: চারটা extension** (`pjsip.conf`), template দিয়ে:

```ini
[phone](!)
type=endpoint
context=internal
disallow=all
allow=alaw,ulaw
direct_media=no
rewrite_contact=yes
force_rport=yes
rtp_symmetric=yes
[1001](phone)
auth=1001
aors=1001
callerid=Reception <1001>
[1001]
type=auth
auth_type=digest
username=1001
password=PUT_RANDOM_HERE
[1001]
type=aor
max_contacts=2
qualify_frequency=60
```

| অংশ | মানে |
|---|---|
| `(!)` | এটা ছাঁচ, নিজে ফোন নয় |
| `[1001](phone)` | ছাঁচের সব নাও, বাকিটা যোগ করো |
| `max_contacts=2` | Desk phone আর মোবাইল দুটোতেই একই extension |

Password বানান `openssl rand -base64 18` দিয়ে। `1001/1001` দিলে কয়েক ঘণ্টায় hack।

**ধাপ ৩: দেখাশোনার চুক্তি।** এই job-এ "maintain" আছে, মানে মাসিক আয়। প্রতি মাসে কী করবেন লিখে দিন:

| কত দিন পরপর | কাজ | Command |
|---|---|---|
| প্রতিদিন (নিজে নিজে) | Alert | Job 68 |
| সপ্তাহে | Disk, backup ফেরে কি না | `df -h`, একটা file restore |
| মাসে | Security update | `apt update && apt list --upgradable` |
| মাসে | আক্রমণের চেষ্টা | `fail2ban-client status` |

**প্রমাণ:** [Module 18](18-delivery-and-practice.md)-এর handover file।

---

<a id="job-20"></a>

## 💼 Job 20: চালু PBX ও SBC পরীক্ষা করে report

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/kamailio/) | $50 | 🔵 তালিকায় ছিল | ⭐⭐ | Client-এর server, শুধু পড়া |

⭐ **শুধু পড়বেন, কিছু বদলাবেন না।** $৫০-এ ২ ঘণ্টার audit, আর শেষে যা পাওয়া যায় সেটা ঠিক করাই পরের কাজ।

```bash
{ echo "== version"; asterisk -rx 'core show version'
  echo "== transports"; asterisk -rx 'pjsip show transports'
  echo "== endpoints"; asterisk -rx 'pjsip show endpoints'
  echo "== registrations"; asterisk -rx 'pjsip show registrations'
  echo "== guest"; asterisk -rx 'pjsip show endpoint anonymous'
  echo "== listening"; ss -lntup
  echo "== bad logins"; grep -c 'Failed to authenticate' /var/log/asterisk/messages
  echo "== disk"; df -h
} > audit-$(date +%F).txt 2>&1
```

`{ ...; } > file` = ভেতরের সব output এক file-এ, `2>&1` = error-ও।

**কী খুঁজবেন**

| দেখলেন | রঙ | মানে |
|---|---|---|
| Port 5038 বা 8088 `0.0.0.0`-তে | 🔴 | AMI/ARI পুরো দুনিয়ার সামনে |
| `anonymous` endpoint আছে | 🔴 | অচেনা কেউ call ঢোকাতে পারে; কোন context-এ যায় দেখুন |
| Outbound-এ `_X.` pattern | 🔴 | যেকোনো দেশে call, toll fraud |
| Password = extension | 🔴 | |
| `bad logins` হাজার হাজার | 🟡 | fail2ban নেই বা কাজ করে না |
| পুরনো Asterisk (16, 18) | 🟡 | আর security fix পায় না |
| Backup নেই | 🟡 | |
| SRTP/TLS নেই | 🟢 | থাকলে ভালো |

**SBC পরীক্ষা (Kamailio হলে):** `kamailio -c` (config ঠিক আছে?), `kamcmd dispatcher.list` (পেছনের PBX বেঁচে আছে?), বাইরে থেকে SDP-তে ভেতরের IP দেখা যায় কি না।

**Delivery:** ১ পাতার report: 🔴 আজই, 🟡 এই মাসে, 🟢 পরে।

---

<a id="job-21"></a>

## 💼 Job 21: DigitalOcean-এ FreePBX

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://peopleperhour.com/freelance-jobs/software-development/server-system-administration/install-freepbx-with-asterisk-on-digital-ocean-597031) | লেখা নেই | ⚪ শেষ | ⭐ | 2 vCPU, 4 GB, Debian 12 |

**ধাপ ১: Droplet:** Debian 12, 2 vCPU / 4 GB, client-এর গ্রাহকের কাছের region, SSH key দিয়ে।

**ধাপ ২: DigitalOcean Cloud Firewall** (server-এর বাইরে, আগে এটা):

| Port | কার জন্য |
|---|---|
| 22, 80, 443 TCP | শুধু আপনার ও অফিসের IP |
| 5060 UDP | Provider ও অফিস |
| 10000-20000 UDP | সবাই |

**ধাপ ৩:** Job 17-এর install script। Install-এর পর browser-এ `http://IP` → প্রথম admin account **সাথে সাথে** বানান। না হলে যে আগে ঢুকবে admin সে-ই।

**ধাপ ৪:** Firewall module-এ Responsive Firewall চালু, Certificate Management-এ Let's Encrypt, Asterisk SIP Settings → Detect Network Settings।

⚠️ DigitalOcean-এর Droplet থেকে email-এর port 25 সাধারণত বন্ধ। Voicemail email করতে port 587-এর SMTP service লাগবে।

**প্রমাণ:** দুই extension-এর কথা, inbound, outbound, voicemail email-এ এলো, `reboot`-এর পরেও চলে। শেষে Droplet snapshot।

---

<a id="job-22"></a>

## 💼 Job 22: PRI line-এর উপর FreePBX

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/av-systems/open-source-freepbx-setup-pri) | গড় bid $79 | ⚪ শেষ | ⭐⭐⭐ | অফিসে physical server, বা PRI gateway |

**PRI কী?** টেলিফোন কোম্পানির পুরনো ধরনের মোটা line: এক তারে ৩০টা কথা (E1) বা ২৩টা (T1)।

**দুই পথ**

| | PCIe card + DAHDI | PRI → SIP gateway ⭐ |
|---|---|---|
| কী | Server-এর ভেতরে card | আলাদা ছোট বাক্স (Dinstar, Grandstream…) |
| Virtual server চলে? | না | হ্যাঁ |
| ঝামেলা | Kernel update-এ driver ভাঙে | কম |

Card হলে:

```bash
dahdi_hardware
dahdi_genconf modules system chan_dahdi
systemctl restart dahdi
asterisk -rx 'pri show spans'
```

| Command | মানে |
|---|---|
| `dahdi_hardware` | Card দেখতে পাচ্ছে? |
| `dahdi_genconf` | Card দেখে নিজে config লেখো |
| `pri show spans` | চাই: `Status: Up, Active` |

`Up` না হলে provider-কে জিজ্ঞেস করুন: **framing (CRC4 আছে না নেই), switchtype (euroisdn / national), D-channel কোনটা**। ৯০% PRI সমস্যা এই তিনটায়।

⚠️ আমি এই অংশ আসল PRI line-এ পরীক্ষা করিনি; card বা gateway-এর manual সাথে রাখুন।

**প্রমাণ:** `pri show spans` Up, আর একসাথে ৫টা call।

---

<a id="job-23"></a>

## 💼 Job 23: FreePBX সাথে Android softphone

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/telecommunications-engineering/freepbx-asterisk-setup-with-android) | গড় bid $47 | ⚪ শেষ | ⭐⭐ | 2 vCPU, 4 GB |

**ধাপ ১:** FreePBX (Job 21), extension বানান: Applications → Extensions → Add PJSIP।

**ধাপ ২: মোবাইলে ঘুম সমস্যা।** ⭐ Android ব্যাটারি বাঁচাতে app ঘুম পাড়ায়, তখন ফোন বাজে না। তিন সমাধান:

| উপায় | কেমন |
|---|---|
| App-এর Battery → **Unrestricted** | সহজ, কিন্তু ব্যাটারি খায় |
| TCP/TLS transport | UDP-র চেয়ে ভালো টেকে |
| ⭐ Push notification আছে এমন app (Linphone তার নিজের server সহ, Sangoma Talk, Acrobits) | সবচেয়ে নির্ভরযোগ্য |

**ধাপ ৩: বাইরে থেকে:** TLS 5061 + SRTP ([Asterisk Module 23](../asterisk/23-tls-and-sips.md), [Asterisk Module 24](../asterisk/24-srtp.md)), বা VPN।

**ধাপ ৪: PRI/E1 থাকলে** Job 22-এর gateway-কে trunk হিসেবে দিন।

**প্রমাণ:** ফোন lock করে **২০ মিনিট** রেখে call: বাজতে হবে। ৫ মিনিটের পরীক্ষায় এই সমস্যা ধরা পড়ে না।

---

<a id="job-24"></a>

## 💼 Job 24: পুরো FreePBX design, deploy ও document

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/asterisk-pbx/freepbx-asterisk-implementation) | গড় bid $842 (NDA) | ⚪ শেষ | ⭐⭐⭐ | ২টা 4 vCPU, 8 GB |

বড় কাজ (গড় bid $৮৪২)। Code-এর আগে **কাগজ**। প্রথম milestone-ই design document:

| পাতা | কী থাকবে |
|---|---|
| ১. এখন কী আছে | নম্বর, ফোন, কে কাকে call করে |
| ২. ছবি | Provider → SBC/firewall → PBX → ফোন |
| ৩. ধারণক্ষমতা | হিসাব নিচে |
| ৪. নম্বর পরিকল্পনা | 1xxx Dhaka, 2xxx Chattogram, 6xx queue |
| ৫. নষ্ট হলে | কোনটা মরলে কী হবে |
| ৬. Cutover | কোন রাতে, কীভাবে ফেরত |

**ধারণক্ষমতার হিসাব:** ১০০ ফোন, ব্যস্ত সময়ে ২০% কথা বলে = ২০ call। প্রতি call প্রায় ৮৭ kbps এক দিকে (G.711)। ২০ × ৮৭ = **১.৮ Mbps** দুই দিকেই আলাদা করে।

**কাজের ভাগ (milestone)**

| # | কী দেব | প্রমাণ |
|---|---|---|
| ১ | Design document | Client-এর সই |
| ২ | Staging PBX | ৫ জন ব্যবহার করে দেখেছে |
| ৩ | Cutover | সব নম্বর নতুন PBX-এ |
| ৪ | Document + ২ ঘণ্টা training | Admin নিজে extension যোগ করেছে |

বসানো: Job 21, নিরাপত্তা: [Asterisk Module 21](../asterisk/21-security-and-acl.md), HA: পরের job, monitoring: [Asterisk Module 33](../asterisk/33-prometheus-grafana-monitoring.md)। NDA থাকলে portfolio-তে নাম বা screenshot দেবেন না।

---

<a id="job-25"></a>

## 💼 Job 25: অফিস + cloud Asterisk, একটা মরলে অন্যটা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/network-administration/hybrid-asterisk-pbx-setup) | গড় bid $449 | ⚪ শেষ | ⭐⭐⭐ | ১টা অফিসে, ১টা cloud-এ |

```
        অফিসের ফোন
         │      │
   ┌─────▼──┐  ┌▼────────┐
   │ অফিস   │◄►│ Cloud   │   VPN + trunk
   │Asterisk│  │ Asterisk│
   └───┬────┘  └───┬─────┘
       └─ Provider ┘   (দুই ঠিকানাই দেওয়া)
```

**ধাপ ১: ফোন নিজে বুঝুক।** Desk phone-এ **Primary SIP server** = অফিস, **Secondary** = cloud। দুই Asterisk-এ একই extension ও password।

**ধাপ ২: DNS SRV** (ফোন support করলে):

```
_sip._udp.pbx.example.com. 300 IN SRV 10 100 5060 office.example.com.
_sip._udp.pbx.example.com. 300 IN SRV 20 100 5060 cloud.example.com.
```

`10` আর `20` = priority, ছোটটা আগে। `300` = ৫ মিনিট মনে রাখো।

**ধাপ ৩: provider-এ দুই ঠিকানা।** Twilio-তে একাধিক Origination URI, priority 10 আর 20। প্রথমটা ৪ সেকেন্ড উত্তর না দিলে দ্বিতীয়টা।

**ধাপ ৪: config একই রাখা** (অফিস → cloud, প্রতি ৫ মিনিট):

```bash
rsync -a --delete /etc/asterisk/shared/ cloud:/etc/asterisk/shared/ && ssh cloud "asterisk -rx 'core reload'"
```

`-a` = permission সহ হুবহু, `--delete` = এদিকে মুছলে ওদিকেও। প্রতি server-এর নিজের জিনিস (IP) `shared/`-এর বাইরে রাখুন।

**ধাপ ৫: ভেঙে প্রমাণ ⭐**

| পরীক্ষা | ফল | কত সেকেন্ড |
|---|---|---|
| অফিসের `systemctl stop asterisk` | ফোন cloud-এ যায় | লিখুন |
| তখন inbound call | cloud হয়ে আসে | লিখুন |
| অফিস আবার চালু | ফোন ফিরে আসে | লিখুন |

⚠️ সৎ থাকুন: **চলমান call কেটে যাবে**, নতুন call চলবে। এটা আগেই লিখে দিন। আরও গভীরে: [Asterisk Module 35](../asterisk/35-kamailio-rtpengine-ha.md)।

---

<a id="job-26"></a>

## 💼 Job 26: পুরনো FreePBX নতুন version-এ তোলা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/job/Sangoma-FreePBX-v15-Issue-with-upgrade-from-v13_~015a0937ccd36ce737/) | ঘণ্টা হিসাবে | ⚪ শেষ | ⭐⭐ | নতুন Debian 12 server |

⭐ **পুরনোটার উপর upgrade নয়, পাশে নতুন বানান।** পুরনো FreePBX 13-এর OS আর কেউ সারায় না।

| ধাপ | কাজ |
|---|---|
| ১ | পুরনোতে: Admin → Backup & Restore → Full backup, file নামিয়ে রাখুন |
| ২ | নতুন Debian 12-এ FreePBX 17 (Job 17) |
| ৩ | নতুনটায় backup তুলে **Restore** |
| ৪ | দুটো পাশে রেখে মেলান (নিচে) |
| ৫ | রাতে: একটা ফোন, একটা নম্বর নতুনটায়। ঠিক হলে বাকি সব |
| ৬ | পুরনোটা **৭ দিন** বন্ধ অবস্থায় রাখুন |

⚠️ খুব পুরনো backup সরাসরি না উঠলে মাঝে FreePBX 15-এ একবার তুলে নিন। `chan_sip` extension থাকলে pjsip-এ বদলাতে হবে, কারণ Asterisk 21 থেকে `chan_sip` নেই ([Asterisk Module 09](../asterisk/09-chan-sip-and-migration.md))। Commercial module-এর licence নতুন server-এ সরাতে হয়।

**মেলানো:**

```bash
mysql asterisk -Nse 'select extension,name from users order by 1' > ext.txt
mysql asterisk -Nse 'select extension,cidnum,destination from incoming order by 1' > in.txt
diff old/ext.txt new/ext.txt && diff old/in.txt new/in.txt && echo SAME
```

`-N` = শিরোনাম নয়, `-s` = শুধু লেখা, `-e` = এই SQL চালাও। দুই server-এ চালিয়ে `diff`।

**প্রমাণ:** `SAME`, আর ৫ ধরনের call-এর তালিকা।

---

## ✅ Checkpoint

- [ ] Asterisk না FreePBX, কারণ সহ বলতে পারি
- [ ] ১০০ ফোনের bandwidth হিসাব করতে পারি
- [ ] Audit-এর 🔴 জিনিসগুলো মুখস্থ
- [ ] নিজের failover ভেঙে কত সেকেন্ড লাগে মেপেছি

## 🧪 Practice

নিজের lab PBX-এর উপর Job 20-এর audit চালিয়ে ১ পাতার ইংরেজি report লিখুন। এটাই আপনার প্রথম portfolio।

---

[⬅ পূর্ববর্তী: SIP trunk](05-trunks-and-phones.md) | [Course home](README.md) | [পরবর্তী: IVR ও inbound call ➡](07-ivr-and-inbound.md)
