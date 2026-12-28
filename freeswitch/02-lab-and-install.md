# Module 02: Lab তৈরি ও Install

[⬅ পূর্ববর্তী: FreeSWITCH কী](01-what-is-freeswitch.md) | [Course home](README.md) | [পরবর্তী: Folder ➡](03-folders-xml-fs-cli.md)

**Level:** Beginner · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Lab-এর ছবি](images/lab.svg)

## 2.1 কী লাগবে

| জিনিস | কতটুকু |
|---|---|
| একটা Linux VM | 2 vCPU, 2-4 GB RAM, 20 GB disk। Debian 13/12 বা Ubuntu 24.04 |
| Network | VM-এর IP যেন আপনার PC আর মোবাইল থেকে পাওয়া যায় (VirtualBox-এ **Bridged Adapter**) |
| দুটো softphone | PC-তে একটা, মোবাইলে একটা: Linphone, Zoiper, MicroSIP |

VM বানানো না জানলে [KVM course](../kvm/README.md) বা [Linux course](../linux/README.md)-এর Module 01 দেখুন।

⚠️ শেখার lab **internet-এ খুলবেন না**। নতুন SIP server মিনিটের মধ্যে আক্রমণ পায়।

এই course-এ server-এর IP ধরা হয়েছে `192.168.1.10`। নিজেরটা দেখুন:

```bash
ip -br addr
```

## 2.2 দুই পথে install

| | পথ ক: Package | পথ খ: Source |
|---|---|---|
| সময় | ৫ মিনিট | ১০-২০ মিনিট |
| লাগে | SignalWire-এর বিনা মূল্যের **token** | কিছু না |
| কার জন্য | Production, সহজ update | শেখা, বা নিজের module |

### পথ ক: Package (token দিয়ে)

FreeSWITCH-এর তৈরি package থাকে SignalWire-এর repo-তে।

**ধাপ ১:** [signalwire.com](https://signalwire.com)-এ account খুলুন, তারপর উপরে ডানের menu থেকে **Personal Access Tokens**, নতুন token। এটা password-এর মতো, কাউকে দেবেন না।

**ধাপ ২:**

```bash
apt update && apt install -y curl
curl -sSL https://freeswitch.org/fsget -o fsget.sh
less fsget.sh
bash fsget.sh pat_আপনার_TOKEN release install
```

| অংশ | মানে |
|---|---|
| `-o fsget.sh` | আগে file-এ রাখো, সরাসরি চালিও না |
| `less` | চালানোর আগে একবার চোখ বুলান (`q` চেপে বের হন) |
| `release` | স্থির version। `prerelease` হলো পরীক্ষামূলক |
| `install` | `freeswitch-meta-all` package বসাও, মানে সব module |

এই script নিজের token দিয়ে চালিয়ে দেখিনি, FreeSWITCH-এর নিজের [নির্দেশনা](https://github.com/signalwire/freeswitch/tree/master/scripts/packaging) থেকে নেওয়া।

**ধাপ ৩:** `/etc/freeswitch` খালি বা অসম্পূর্ণ হলে নমুনা config আনুন:

```bash
ls /etc/freeswitch
cp -a /usr/share/freeswitch/conf/vanilla/. /etc/freeswitch/
chown -R freeswitch:freeswitch /etc/freeswitch
systemctl restart freeswitch
```

**Vanilla** মানে FreeSWITCH-এর সাথে আসা নমুনা config: ২০টা user, voicemail, conference সব তৈরি। পুরো course এর উপরেই।

### পথ খ: Source (token ছাড়া)

Course-এর script সব ধাপ একসাথে করে। Ubuntu 24.04-এ পরীক্ষিত:

```bash
git clone https://github.com/engr-shahriar/KnowledgeBase.git
cd KnowledgeBase/freeswitch/labs/ops
less build-from-source.sh
sudo ./build-from-source.sh
```

ভেতরে যা হয়:

1. দরকারি library ও compiler বসে (`apt install`)
2. তিনটা আলাদা অংশ বানায়: `libks`, `sofia-sip` (SIP), `spandsp` (fax, DTMF)
3. `freeswitch` v1.11.5 নামায়, কয়েকটা বাড়তি module চালু করে (`mod_callcenter`, `mod_xml_curl`...)
4. `./bootstrap.sh`, `./configure`, `make`, `make install`
5. ইংরেজি কণ্ঠ আর hold music নামায়
6. `freeswitch` নামে user আর systemd service

⚠️ **1.11-এ নতুন:** `libsrtp2-dev`, `libminiupnpc-dev`, `libnatpmp-dev` আলাদা লাগে। পুরনো guide দেখে build করলে `./configure` এখানেই থামে: `Library requirements (miniupnpc >= 2.1) not met`।

## 2.3 চলছে তো?

```bash
systemctl status freeswitch
fs_cli -x status
```

যা দেখবেন:

```
UP 0 years, 0 days, 0 hours, 0 minutes, 9 seconds, ...
FreeSWITCH (Version 1.11.5-release git 4bd5e80 ...) is ready
0 session(s) since startup
0 session(s) per Sec out of max 30, peak 0, last 5min 0
1000 session(s) max
```

⭐ `is ready` মানে সব ঠিক। `out of max 30` মানে সেকেন্ডে ৩০টার বেশি নতুন call নেবে না ([Module 27](27-performance-load-test.md))।

## 2.4 Course-এর lab config বসানো

```bash
cd KnowledgeBase/freeswitch/labs
less install.sh
sudo ./install.sh
sudo systemctl restart freeswitch
sudo cat /root/freeswitch-lab.txt
```

এটা কী কী করে:

| ধাপ | কেন |
|---|---|
| `/etc/freeswitch`-এর backup | ভাঙলে ফেরার পথ |
| ⭐ `default_password=1234` বদলে লম্বা random | 1234 থাকলে প্রতিটা call-এ FreeSWITCH **১০ সেকেন্ড** থেমে সতর্ক করে, আর hacker ঢোকে |
| Event Socket-এর password বদল, শুধু `127.0.0.1` | এই দরজা দিয়ে পুরো server চালানো যায় |
| STUN বন্ধ, LAN-এর IP ব্যবহার | ঘরের lab-এ public IP লাগে না |
| Lab-এর extension 7000-7700 | পরের module-গুলোর জন্য |
| ২০২৬-এর security setting | [Module 24](24-security.md)-এ প্রতিটার মানে |

**ফেরত যেতে:** backup folder-এর নাম script-ই ছাপে, সেটা আবার `/etc/freeswitch` নামে বসান।

## 2.5 Firewall (একই LAN-এর lab)

```bash
ufw allow from 192.168.1.0/24 to any port 5060 proto udp
ufw allow from 192.168.1.0/24 to any port 5060:5061 proto tcp
ufw allow from 192.168.1.0/24 to any port 16384:32768 proto udp
```

| Port | কী |
|---|---|
| 5060 udp/tcp | `internal` profile: ভেতরের ফোন |
| 5061 tcp | TLS দিয়ে SIP |
| 5080 | `external` profile: provider |
| **16384-32768 udp** | ⭐ RTP, কণ্ঠ। ভুললে call লাগে, শব্দ আসে না |
| 5066, 7443 | Browser phone (WS, WSS) |
| 8021 | Event Socket। **কখনো বাইরে খুলবেন না** |

## 2.6 সমস্যা হলে

| দেখলেন | কারণ | সমাধান |
|---|---|---|
| `fs_cli: Error Connecting []` | FreeSWITCH বন্ধ, বা password মেলে না | `systemctl status freeswitch`; `/etc/fs_cli.conf` দেখুন |
| FreeSWITCH চলছে, তবু `Error Connecting` | Vanilla Event Socket `::` (IPv6)-তে শোনে। Server-এ IPv6 বন্ধ থাকলে `Could not listen on :::8021` | `event_socket.conf.xml`-এ `listen-ip` = `127.0.0.1` (`install.sh` করে দেয়) |
| `Cannot Initialize [[error near line 6328]...` | XML ভুল | শেষ যে file বদলেছেন সেটা দেখুন ([Module 03](03-folders-xml-fs-cli.md)) |
| `Error Creating SIP UA for profile: internal-ipv6` | Server-এ IPv6 নেই | সমস্যা নয়। চাইলে `sip_profiles/*-ipv6.xml` সরিয়ে রাখুন |
| চালু হতে অনেক দেরি | STUN server-এ যেতে পারছে না | `install.sh`-এর ধাপ ২ এটাই ঠিক করে |

## Practice

1. `fs_cli -x status` আর `fs_cli -x 'sofia status'` চালিয়ে output নিজের খাতায় রাখুন।
2. VM-এর একটা **snapshot** নিন, নাম দিন `fresh`। পুরো course-এ ভাঙতে ভয় থাকবে না।

**Checkpoint:** `sofia status`-এ `internal` আর `external` দুটোই `RUNNING`।

---

[⬅ পূর্ববর্তী: FreeSWITCH কী](01-what-is-freeswitch.md) | [Course home](README.md) | [পরবর্তী: Folder ➡](03-folders-xml-fs-cli.md)
