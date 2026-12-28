# Module 09: VICIdial বসানো (Job 43-48)

[⬅ পূর্ববর্তী: Dialer ও voice broadcast](08-dialers.md) | [Course home](README.md) | [পরবর্তী: VICIdial-এর সমস্যা সারানো ➡](10-vicidial-repair.md)

**Level:** Advanced · **সময়:** ৭ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![VICIdial-এর অংশগুলো](images/vicidial-map.svg)

⭐ VICIdial গোড়া থেকে শিখতে, আর নিজের PC-তে পুরো VICIdial চালাতে: **[VICIdial course](../vicidial/README.md)** (৩৬ module, Docker lab সহ)।

⚠️ এই module ও পরের দুটোর তথ্য official document, forum আর source code থেকে নেওয়া। এই পাতার command-গুলো ViciBox-এ চালিয়ে দেখা হয়নি। তাই প্রথমবার নিজের VM-এ করুন, তারপর client-এর server-এ।

## 9.0 VICIdial কী, এক মিনিটে

বিনা মূল্যের call center software: dialer + agent screen + report, ভেতরে Asterisk।

| শব্দ | সহজ মানে |
|---|---|
| **Campaign** | একটা অভিযান: কোন তালিকা, কত দ্রুত, কোন নিয়মে |
| **List / Lead** | নম্বরের তালিকা / একটা নম্বর |
| **Hopper** | এখনই call হবে এমন কয়েকশো নম্বরের ছোট ঝুড়ি |
| **Phone** | Agent-এর SIP extension |
| **Carrier** | SIP trunk |
| **Dial method** | MANUAL, RATIO, ADAPT... |
| **Disposition** | Call শেষে agent-এর লেখা ফল: SALE, NI, DNC |

**Server-এর মাপ**

| Agent | CPU | RAM | Disk |
|---|---|---|---|
| ১০ থেকে ২৫ | ৪ থেকে ৮ core | ৮ থেকে ১৬ GB | SSD, recording-এর জন্য ২৫০ GB+ |
| ৫০+ | আলাদা server: database, web, dialer | | |

---

<a id="job-43"></a>

## 💼 Job 43: ১০ seat VICIdial: install থেকে প্রথম call

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/mysql/vicidial-installation-configuration) | গড় bid $210 | ⚪ শেষ | ⭐⭐ | 4 core, 16 GB, SSD, আলাদা server |

**ধাপ ১: ViciBox 13 ISO** (vicibox.com থেকে, openSUSE Leap ভিত্তিক)। আলাদা server, অন্য কিছু সাথে নয়। ViciBox 13-এ `yast`, `vicibox-express`, `vicibox-certbot` **আর নেই**, সব একটা menu-তে।

**ধাপ ২: প্রথম boot-এর পর, ক্রম মেনে**

```bash
vicibox      # Network setup, Timezone, System updates (zypper up), তারপর reboot
vicibox      # Install Express, তারপর আবার reboot
```

| `vicibox` menu | মানে (পুরনো ViciBox 12-এ) |
|---|---|
| Network setup (`yast lan`) | Static IP বসানো। ⭐ এটা আগে, কারণ IP পরে বদলালে VICIdial-ও বদলাতে হয় |
| Timezone (`vicibox-timezone`) | ঘড়ির এলাকা |
| System updates (`zypper up`) | Update। ⚠️ `zypper dup` **নয়**, সেটা OS-এর version বদলে দেয় |
| Install Express (`vicibox-express`) | এক server-এ সব (database, web, dialer) বসায় |

**ধাপ ৩: চলছে?**

```bash
screen -ls
asterisk -rx 'core show uptime'
```

`screen -ls`-এ VICIdial-এর কয়েকটা perl process (`ASTVDauto`, `ASTupdate`, `ASTsend`...) দেখা উচিত। না থাকলে dialer চলছে না।

**ধাপ ৪: ⭐ সাথে সাথে password বদলান।** `http://IP/vicidial/admin.php`, default user `6666`, password `1234`। ইন্টারনেটে খোলা রেখে এটা না বদলানোই VICIdial hack-এর এক নম্বর কারণ। Default ফোনের password-ও বদলান।

**ধাপ ৫: প্রথম call-এর ক্রম** (Admin menu-তে)

| # | কোথায় | কী |
|---|---|---|
| ১ | Carriers | Trunk (Job 44) |
| ২ | Phones | ১০টা: `cc101` থেকে `cc110`, প্রতিটায় আলাদা random password |
| ৩ | Users | ১০ জন agent, User Level 1 |
| ৪ | Campaigns → Add | `TEST`, Dial Method: MANUAL |
| ৫ | Lists → Add | List ID `1001`, Campaign `TEST`, Active Y |
| ৬ | Lists → Load New Leads | CSV: নম্বর, নাম |

**ধাপ ৬: agent login:** `/agc/vicidial.php` → Phone login → User login → Campaign। ফোন বাজবে, ধরে রাখুন: ওটাই agent-এর সারাদিনের line।

**প্রমাণ:** এক agent → manual call → কথা → disposition → recording শোনা।

---

<a id="job-44"></a>

## 💼 Job 44: VICIdial সাথে Twilio, ২০ agent

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/twilio/configure-vicidial-twilio-support) | গড় bid $104 | ⚪ শেষ | ⭐⭐ | 8 core, 16 GB |

**ধাপ ১: Twilio দিকে:** Elastic SIP Trunk → Termination URI `yourname.pstn.twilio.com` → IP ACL-এ VICIdial-এর public IP → নম্বর কিনুন।

⚠️ Twilio-তে call center বা অনেক outbound call-এর নিয়ম কড়া। আগে Twilio-কে ব্যবসার ধরন জানান, না হলে মাঝপথে account বন্ধ হতে পারে।

**ধাপ ২: VICIdial → Admin → Carriers → Add**

Account Entry:

```ini
[twilio]
type=peer
host=yourname.pstn.twilio.com
port=5060
disallow=all
allow=ulaw
dtmfmode=rfc2833
context=trunkinbound
insecure=port,invite
qualify=no
nat=force_rport,comedia
```

Dialplan Entry:

```ini
exten => _91NXXNXXXXXX,1,AGI(agi://127.0.0.1:4577/call_log)
exten => _91NXXNXXXXXX,2,Dial(SIP/twilio/+${EXTEN:1},60,To)
exten => _91NXXNXXXXXX,3,Hangup()
```

| অংশ | মানে |
|---|---|
| Protocol: SIP | পুরনো install `chan_sip` ব্যবহার করে, তাই `type=peer`। ViciBox 13-এ default PJSIP, তখন Protocol: PJSIP ([VICIdial Module 08](../vicidial/08-carrier-and-dialplan.md)) ([Asterisk Module 09](../asterisk/09-chan-sip-and-migration.md)) |
| `91NXX...` | `9` = VICIdial-এর Dial Prefix, `1` = আমেরিকা |
| `+${EXTEN:1}` | `9` বাদ দিয়ে সামনে `+`, মানে `+1...` |
| ⭐ `call_log` line | বাদ দিলে call যায়, কিন্তু VICIdial জানেই না। Report ফাঁকা, dialer আটকে যায় |
| `To` | `T` = transfer, `o` = আসল caller ID রাখো |

**ধাপ ৩:** Campaign → Dial Prefix `9`, Campaign CallerID = Twilio-তে কেনা নম্বর।

**ধাপ ৪: inbound:** Twilio Trunk → Origination → `sip:PUBLIC_IP:5060`; VICIdial → Inbound → DIDs → Add DID → `+` সহ নাকি ছাড়া, `sngrep`-এ যেটা দেখা যায় সেটাই।

**২০ agent-এর channel:** ratio ২ ধরলে ৪০টা outbound + ২০টা agent-এর নিজের line (trunk লাগে না)। তাই Twilio CPS আর channel আগে দেখুন।

**পরীক্ষা:** Reports → **Carrier Log**: `ANSWER` = ভালো, `CONGESTION` = trunk মানছে না।

---

<a id="job-45"></a>

## 💼 Job 45: ViciBox 12 শেষ করা: firewall, SSL, webphone

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/telecommunications-engineering/vicidial-finish-config-ready-now) | গড় bid $79 | ⚪ শেষ | ⭐⭐ | ViciBox 12 server |

**ধাপ ১: firewall:** বাইরে শুধু যা লাগে:

| Port | কার জন্য |
|---|---|
| 443 TCP | Agent |
| 8089 TCP | WebRTC webphone (WSS) |
| 5060 UDP | **শুধু** provider-এর IP |
| 10000-20000 UDP | Audio |
| 22, 3306, 5038 | কেউ না (22 শুধু আপনার IP) |

ViciBox-এ `firewalld` আছে:

```bash
firewall-cmd --permanent --new-ipset=carrier --type=hash:net
firewall-cmd --permanent --ipset=carrier --add-entry=54.172.60.0/30
firewall-cmd --permanent --add-rich-rule='rule source ipset=carrier port port=5060 protocol=udp accept'
firewall-cmd --reload && firewall-cmd --list-all
```

`ipset` = IP-র একটা নামওয়ালা তালিকা। Provider নতুন IP দিলে শুধু তালিকায় যোগ।

**ধাপ ২: SSL:** domain (`dial.example.com`) → server-এর IP, তারপর:

- ViciBox 13: `vicibox` → **SSL certificate** → নাম, email → **Get certificate**
- ViciBox 12: `vicibox-certbot`, না থাকলে `certbot --apache -d dial.example.com`

দুটোই Let's Encrypt certificate নেয়। বিস্তারিত: [VICIdial Module 32](../vicidial/32-ssl-and-webphone.md)।

**ধাপ ৩: webphone (ViciPhone):**

| কোথায় | মান |
|---|---|
| Admin → Servers → Web Socket URL | `wss://dial.example.com:8089/ws` |
| Admin → System Settings → Webphone URL | ViciPhone-এর https ঠিকানা |
| Templates | WebRTC template: `encryption=yes`, `avpf=yes`, `icesupport=yes`, `transport=wss`, `dtlscertfile=...` |
| Phones → `cc101` | Set As Webphone: Y, Template: ওটা |

⭐ Browser microphone দেয় শুধু **https**-এ। তাই SSL ছাড়া webphone অসম্ভব।

**প্রমাণ:** এক agent শুধু Chrome দিয়ে, কোনো softphone ছাড়া, call করছে।

---

<a id="job-46"></a>

## 💼 Job 46: VICIdial Express: production-এর জন্য তৈরি

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/o/jobs/browse/skill/vicidial/) | $200 থেকে $400 | ⚪ শেষ | ⭐⭐ | 8 core, 16 GB |

Install আছে, "production-ready" চায়। এটাই আপনার checklist:

| # | কাজ | কীভাবে |
|---|---|---|
| ১ | Default password সব শেষ | Users `6666`, সব phones, database, `/etc/astguiclient.conf` |
| ২ | Firewall | Job 45 |
| ৩ | HTTPS | Job 45 |
| ৪ | Recording mp3 ও অন্য জায়গায় | `AST_CRON_audio_*` cron, তারপর S3 বা FTP |
| ৫ | Backup প্রতি রাতে | `ADMIN_backup.pl`, আর অন্য server-এ copy |
| ৬ | Database পরিষ্কার | `AST_flush_DBqueue.pl` cron, পুরনো log archive |
| ৭ | Alert | Disk, `screen -ls`, trunk (Job 68) |
| ৮ | আইন | Drop 3%, DNC, call times, recording ঘোষণা |

```bash
crontab -l | grep -vE '^#|^$'
/usr/share/astguiclient/ADMIN_backup.pl --help
```

`crontab -l` = কোন কাজ কখন নিজে চলে। VICIdial-এর প্রাণ এই cron।

**দরদাম:** $২০০-$৪০০ fixed। উপরের ৮টা লাইনই ৮টা কাজ হিসেবে লিখে দিন।

**প্রমাণ:** একটা backup অন্য VM-এ **ফিরিয়ে তুলে** দেখানো।

---

<a id="job-47"></a>

## 💼 Job 47: Google Cloud-এ শুধু inbound VICIdial

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/google-cloud-platform/configure-vicidial-gcp-40175574) | $49/ঘণ্টা | ⚪ শেষ | ⭐⭐ | GCP, 4 vCPU, 16 GB |

**শুধু inbound**, মানে dialer নয়, in-group (queue) ই আসল।

**ধাপ ১: GCP VM:** e2-standard-4 (4 vCPU, 16 GB), **Static external IP** (Reserve করুন, না হলে restart-এ বদলায়)।

```bash
gcloud compute firewall-rules create sip-from-carrier --allow=udp:5060 --source-ranges=54.172.60.0/30 --target-tags=vici
gcloud compute firewall-rules create rtp --allow=udp:10000-20000 --source-ranges=0.0.0.0/0 --target-tags=vici
gcloud compute firewall-rules create web --allow=tcp:443,tcp:8089 --source-ranges=0.0.0.0/0 --target-tags=vici
```

| অংশ | মানে |
|---|---|
| `--allow=udp:5060` | কোন দরজা |
| `--source-ranges` | কে আসতে পারবে |
| `--target-tags=vici` | কোন VM-এ (VM-এ এই tag দিন) |

**ধাপ ২: NAT:** GCP VM নিজের public IP জানে না। VICIdial server-এর `sip.conf`-এ `externip` ও `localnet` বসান ([Asterisk Module 10](../asterisk/10-nat-codec-and-audio-quality.md))। না দিলে one-way audio।

**ধাপ ৩: install:** ISO GCP-তে ঝামেলা। AlmaLinux 9 image নিয়ে community script (`carpenox/vicidial-install-scripts`) বা official scratch install। Script চালানোর আগে পড়ুন।

**ধাপ ৪: inbound পথ**

```
DID → Call Menu (IVR) → In-Group (queue) → Agent
                              └ কেউ নেই → Voicemail / Callback
```

| কোথায় | কী |
|---|---|
| Inbound → In-Groups → Add | `SUPPORT`, Next Agent Call: `longest_wait_time` |
| Inbound → Call Menus | "Sales ১, Support ২" |
| Inbound → DIDs | DID Route: CALLMENU |
| Campaign | Allow Closers: Y, Dial Method: INBOUND_MAN, Allowed In-Groups টিক |

**প্রমাণ:** দুটো call একসাথে, এক agent: দ্বিতীয়জন music শোনে, তারপর যুক্ত হয়।

---

<a id="job-48"></a>

## 💼 Job 48: AWS-এ inbound VICIdial, CRM সহ

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freepbx/) | $400 | 🔵 তালিকায় ছিল | ⭐⭐⭐ | AWS, 4 vCPU, 16 GB |

Job 47-এর মতোই, শুধু AWS ও CRM।

**AWS-এর পার্থক্য**

| জিনিস | AWS-এ |
|---|---|
| VM | `t3.xlarge` বা `m6i.xlarge` (t সিরিজে লাগাতার চাপ দিলে গতি কমে) |
| স্থায়ী IP | **Elastic IP** |
| Firewall | Security Group |
| Recording | S3 bucket, lifecycle rule দিয়ে ৯০ দিন পরে সস্তা জায়গায় |

**CRM জোড়া: call এলে গ্রাহকের পাতা খোলা (screen pop)।** In-Group → **Web Form** বা **Script**-এ URL, VICIdial নিজে মান বসায়:

```
VARhttps://crm.example.com/search?phone=--A--phone_number--B--&agent=--A--user--B--
```

| অংশ | মানে |
|---|---|
| `--A--phone_number--B--` | এখানে নম্বর বসবে |
| **Dispo Call URL** ঘর | Agent ফল লিখলে এই URL ডাকা হয়, CRM-এ ফল লেখার পথ |

CRM দিকে এই URL-এ একটা গোপন key রাখুন, আর শুধু VICIdial server-এর IP থেকে নিন।

**প্রমাণ:** call → CRM পাতা নিজে খোলে → SALE দিলে CRM-এ SALE।

---

## ✅ Checkpoint

- [ ] Hopper, campaign, list, carrier: এক লাইনে করে বলতে পারি
- [ ] `call_log` AGI লাইন বাদ দিলে কী হয় জানি
- [ ] Default password কোথায় কোথায় আছে জানি
- [ ] Inbound ও outbound campaign-এর পার্থক্য জানি

## 🧪 Practice

VirtualBox-এ ViciBox বসিয়ে ২ জন agent, ৫টা নিজের নম্বর, এক manual campaign। প্রতিটা ধাপের screenshot রাখুন, ওটাই portfolio।

---

[⬅ পূর্ববর্তী: Dialer ও voice broadcast](08-dialers.md) | [Course home](README.md) | [পরবর্তী: VICIdial-এর সমস্যা সারানো ➡](10-vicidial-repair.md)
