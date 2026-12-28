# Module 03: যে server-এ শিখবেন ও কাজ করবেন

[⬅ পূর্ববর্তী: কাজ নেওয়ার আগে](02-before-you-start.md) | [Course home](README.md) | [পরবর্তী: উদ্ধার ও মেরামত ➡](04-rescue-and-repair.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Lab-এর নকশা](images/lab.svg)

## 3.1 কোন কাজে কোন server ⭐

| কাজ | CPU / RAM / Disk | OS | উদাহরণ job |
|---|---|---|---|
| ছোট IVR, call forward | 1 vCPU / 2 GB / 25 GB | Debian 12 | 27, 33 |
| অফিস PBX, ৫০ ফোন | 2 vCPU / 4 GB / 50 GB | Debian 12 | 19, 21 |
| AI voice agent | 2 vCPU / 4 GB / 50 GB, **AI-এর কাছের region** | Debian 12 | 75, 76 |
| VICIdial, ১০ থেকে ২৫ agent | 4+ core / 16 GB / SSD | ViciBox 12 বা AlmaLinux 9 | 43 |
| Kamailio SBC | 2 vCPU / 2 GB / 20 GB | Debian 12 | 91 |
| FusionPBX | 2 vCPU / 4 GB / 50 GB | Debian 12 | 97 |

💡 **কণ্ঠের জন্য RAM-এর চেয়ে region বেশি জরুরি।** Server যত দূরে, কথা তত দেরিতে পৌঁছায়। Client-এর গ্রাহক যে দেশে, server সেই দেশে বা পাশে।

⚠️ সস্তা "shared" CPU-তে মাঝে মাঝে কথা কাটে। Production-এ "dedicated CPU" নিন।

---

## 3.2 শেখার জন্য: বিনা খরচে

নিজের PC-তে VirtualBox-এ একটা Debian 12 VM হলেই ১০০টার বেশিরভাগ job অনুশীলন করা যায়। Windows-এ PowerShell থেকে:

```powershell
winget install Oracle.VirtualBox
```

| অংশ | মানে |
|---|---|
| `winget` | Windows-এর নিজের app installer |
| `Oracle.VirtualBox` | কোন app: "কোম্পানি.নাম" |

Softphone হিসেবে Linphone বা MicroSIP নিন, নিজেদের website থেকে নামিয়ে।

VM-এর network **Bridged Adapter** দিন, তাহলে VM নিজের IP পায় আর ফোন সরাসরি যুক্ত হতে পারে।

---

## 3.3 Base server: ১৫ মিনিট

🟠 Debian 12, root হিসেবে:

```bash
apt update && apt -y full-upgrade
apt install -y sngrep tcpdump sox ffmpeg fail2ban nftables chrony git python3-venv
timedatectl set-timezone Asia/Dhaka
```

⚠️ Debian 12-এর নিজের repository-তে `asterisk` package **নেই**। তাই Asterisk 22 source থেকে বসান: [Asterisk Module 02](../asterisk/02-lab-and-installation.md)-এ প্রতিটা ধাপ আছে। Ubuntu-তে package আছে, কিন্তু পুরনো হতে পারে।

| Package | কাজ |
|---|---|
| `sngrep` | SIP call ছবির মতো দেখা ⭐ |
| `tcpdump` | Packet ধরা |
| `sox`, `ffmpeg` | Audio-র format বদলানো |
| `fail2ban` | ভুল password-এর আক্রমণ আটকানো |
| `chrony` | ঘড়ি ঠিক রাখা। ঘড়ি ভুল হলে TLS আর log দুটোই ভুল |

---

## 3.4 Firewall: সবার জন্য এক নমুনা

`/etc/nftables.conf`:

```
#!/usr/sbin/nft -f
flush ruleset
table inet filter {
  set trusted { type ipv4_addr; flags interval; elements = { 203.0.113.7, 198.51.100.0/24 } }
  chain input {
    type filter hook input priority 0; policy drop;
    ct state established,related accept
    iif lo accept
    ip protocol icmp accept
    tcp dport 22 ip saddr @trusted accept
    udp dport 5060 ip saddr @trusted accept
    udp dport 10000-20000 accept
  }
}
```

| Line | মানে |
|---|---|
| `policy drop` | যা লেখা নেই সব বন্ধ |
| `set trusted` | চেনা IP: আপনার বাসা, client-এর অফিস, SIP provider |
| `established,related` | আমরা যে কথা শুরু করেছি তার উত্তর আসতে দাও |
| `10000-20000` | কণ্ঠ (RTP)। `rtp.conf`-এর সাথে মিলতে হবে |

```bash
nft -c -f /etc/nftables.conf && systemctl enable --now nftables && systemctl reload nftables
```

`-c` = শুধু পরীক্ষা করো, বসিও না। ভুল থাকলে `&&`-এর পরেরটা চলবে না।

⚠️ **নিজেকে বাইরে আটকে ফেলবেন না:** আগে নিজের IP `trusted`-এ দিন। আর একটা SSH জানালা খোলা রেখে আরেকটা থেকে ঢুকে দেখুন।

---

## 3.5 এই course-এর তৈরি file ⭐

[`labs/`](labs/) folder-এ আছে, আসল Asterisk 22 ও Kamailio 5.7-এ call করে পরীক্ষা করা (VICIdial-এরটা একই নকশার database-এ):

| File | কোন job-এ |
|---|---|
| [`jobs-dialplan.conf`](labs/jobs-dialplan.conf) | 16, 27-30, 33: রাতের call, forward, IVR, ফোনে বই, PIN, tracking |
| [`pjsip-trunks.conf`](labs/pjsip-trunks.conf) | ৩ ধরনের trunk |
| [`dialer.py`](labs/dialer.py) | 35-42: অনুমতি, সময়, DNC মানা dialer |
| [`click2call.py`](labs/click2call.py) | 67, 69: CRM থেকে call |
| [`events_hub.py`](labs/events_hub.py) | 68, 70: Telegram alert, CDR JSON |
| [`verify_agi.py`](labs/verify_agi.py) | 30: PIN যাচাই |
| [`vicidial_report.py`](labs/vicidial_report.py) | 58: VICIdial-এর হিসাব |
| [`kamailio-sbc.cfg`](labs/kamailio-sbc.cfg) | 91: SBC |
| [`kamailio-edge.cfg`](labs/kamailio-edge.cfg) | 92, 94: TLS ও browser phone |
| [`kamailio-dispatcher.cfg`](labs/kamailio-dispatcher.cfg) | 93: কয়েকটা server-এ call ভাগ |

```bash
git clone https://github.com/engr-shahriar/KnowledgeBase.git
cd KnowledgeBase/asterisk-jobs/labs
python3 -m venv venv && ./venv/bin/pip install -r requirements.txt
```

---

## ✅ Checkpoint

- [ ] VM-এ Asterisk চলে, দুটো softphone-এ কথা হয়
- [ ] Firewall চালু, তবু SSH ও call চলে
- [ ] `labs/` নামিয়ে `requirements.txt` বসিয়েছি

## 🧪 Practice

VM-এর একটা snapshot নিন, নাম দিন `clean`। প্রতিটা job অনুশীলনের পর এই snapshot-এ ফিরে যান। প্রতিটা client-এর জন্য এটাই আপনার নতুন server।

---

[⬅ পূর্ববর্তী: কাজ নেওয়ার আগে](02-before-you-start.md) | [Course home](README.md) | [পরবর্তী: উদ্ধার ও মেরামত ➡](04-rescue-and-repair.md)
