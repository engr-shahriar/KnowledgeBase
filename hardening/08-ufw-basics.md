# Module 08: UFW Basics: সহজ ভাষার দারোয়ান

[⬅ পূর্ববর্তী: Packet, Port ও Netfilter](07-packets-and-netfilter.md) | [Course home](README.md) | [পরবর্তী: UFW in Depth ➡](09-ufw-in-depth.md)

**Level:** Beginner · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 08.1 UFW কী?

**UFW** = **U**ncomplicated **F**ire**w**all, "ঝামেলাহীন firewall"। আপনি সহজ ইংরেজিতে বলেন, UFW সেটা অনুবাদ করে kernel-কে বোঝায়। Ubuntu-তে আগে থেকেই থাকে (বন্ধ অবস্থায়), Debian-এ `sudo apt install ufw`।

একটাই server, কয়েকটা port? UFW-ই যথেষ্ট, এবং ভুল হওয়ার সুযোগ সবচেয়ে কম।

---

## 08.2 প্রথম firewall: ৫ command ⭐⭐

⚠️ **ক্রম গুরুত্বপূর্ণ।** SSH খোলার আগে `enable` করলে নিজেই বাইরে!

```bash
sudo ufw default deny incoming                 # ১. বাইরে থেকে আসা সব বন্ধ
sudo ufw default allow outgoing                # ২. ভেতর থেকে যাওয়া সব খোলা
sudo ufw allow 22/tcp comment 'SSH'            # ৩. SSH খোলা ⭐ আগে এটা!
sudo ufw allow 80,443/tcp comment 'Web'        # ৪. Website খোলা
sudo ufw enable                                # ৫. দারোয়ান কাজে নামো
```

প্রতিটা শব্দ:

| Command | ভাঙা অর্থ |
|---|---|
| `ufw default deny incoming` | default (যখন কোনো নিয়ম মেলে না) → deny (না) → incoming (যা ঢুকছে) |
| `ufw default allow outgoing` | default → allow (হ্যাঁ) → outgoing (যা বের হচ্ছে) |
| `ufw allow 22/tcp` | ফ্ল্যাট 22, TCP বাহনে, ঢুকতে দাও |
| `comment 'SSH'` | নিজের জন্য নোট, ছয় মাস পর কাজে লাগবে |
| `ufw allow 80,443/tcp` | একসাথে দুই port |
| `ufw enable` | এখনই চালু + প্রতি boot-এ চালু |

SSH দিয়ে ঢুকে থাকলে `enable` জিজ্ঞেস করে: `Command may disrupt existing ssh connections. Proceed (y|n)?` 22 খোলা থাকলে `y`।

---

## 08.3 অবস্থা দেখা

```bash
sudo ufw status              # সংক্ষেপে
sudo ufw status verbose      # default নীতি, logging সহ
sudo ufw status numbered     # নম্বর সহ (মুছতে লাগে)
sudo ufw show added          # যেভাবে লিখেছিলেন, enable-এর আগেও দেখায় ⭐
```

আসল output:

```
Status: active
Logging: on (low)
Default: deny (incoming), allow (outgoing), disabled (routed)
New profiles: skip

To                         Action      From
--                         ------      ----
22/tcp                     ALLOW IN    198.51.100.10              # office ssh
80/tcp                     ALLOW IN    Anywhere
443/tcp                    ALLOW IN    Anywhere                   # https
```

পড়ার নিয়ম: **"From থেকে To-তে গেলে Action।"** প্রথম লাইন: 198.51.100.10 থেকে 22/tcp-তে গেলে ঢুকতে দাও।

`disabled (routed)`: এই machine অন্যের packet পার করে না (router নয়)।

---

## 08.4 শুধু চেনা মানুষকে SSH ⭐

সবার জন্য SSH খোলা রাখার চেয়ে অনেক ভালো:

```bash
sudo ufw allow from 198.51.100.10 to any port 22 proto tcp comment 'office ssh'
```

```
sudo ufw allow  from 198.51.100.10  to any     port 22   proto tcp
         │      │                   │          │         └─ শুধু TCP
         │      │                   │          └─ কোন ফ্ল্যাট
         │      │                   └─ এই machine-এর যেকোনো IP
         │      └─ কার কাছ থেকে
         └─ ঢুকতে দাও
```

পুরো office network হলে: `from 203.0.113.0/24`। `/24` মানে শেষ সংখ্যা যা-ই হোক, 203.0.113.**0** থেকে 203.0.113.**255**, মোট ২৫৬টা ঠিকানা।

তারপর পুরনো "সবার জন্য" নিয়মটা মুছুন:

```bash
sudo ufw delete allow 22/tcp
```

⚠️ বাসার internet-এর IP প্রায়ই বদলায় (dynamic)। তখন VPN (Module 23) ভালো সমাধান।

---

## 08.5 নিয়ম মোছা: দুই উপায়

```bash
# উপায় ১: নম্বর দিয়ে
sudo ufw status numbered
sudo ufw delete 3
# ⚠️ একটা মুছলে বাকিগুলোর নম্বর বদলে যায়! প্রতিবার আবার numbered দেখুন।

# উপায় ২: যেভাবে লিখেছিলেন সেভাবে
sudo ufw delete allow 80/tcp
```

---

## 08.6 ক্রমের ফাঁদ: "deny দিলাম, তবু ঢুকছে!" ⭐⭐

একটা IP বিরক্ত করছে, block করলেন:

```bash
sudo ufw deny from 198.51.100.66
```

তবু সে website-এ ঢুকছে! কেন? তালিকা দেখুন (netlab-এ সত্যি পরীক্ষা করা):

```
[ 2] 80/tcp      ALLOW IN    Anywhere        ← hacker এখানেই মিলে গেল, ঢুকে পড়ল
[ 3] 443/tcp     ALLOW IN    Anywhere
[ 5] Anywhere    DENY IN     198.51.100.66   ← এখানে কেউ পৌঁছায় না
```

**প্রথম মিলেই শেষ।** সমাধান: নিষেধ সবার **উপরে** বসান।

```bash
sudo ufw delete deny from 198.51.100.66        # আগে পুরনোটা মুছুন ⭐
sudo ufw insert 1 deny from 198.51.100.66      # ১ নম্বর জায়গায় ঢোকাও
```

⚠️ প্রথম লাইনটা বাদ দিলে UFW বলে `Skipping inserting existing rule` এবং **কিছুই করে না**। নিয়মটা আগে থেকেই আছে, শুধু ভুল জায়গায়।

`sudo ufw prepend deny from ...` সবসময় একদম উপরে বসায়, IPv6 নিয়ম থাকলেও ঝামেলা কম।

---

## 08.7 allow, deny, reject, limit

| Action | কী করে | কখন |
|---|---|---|
| `allow` | ঢুকতে দাও | দরকারি port |
| `deny` | চুপচাপ ফেলে দাও | বাইরের দুনিয়া |
| `reject` | "না" বলে ফেরাও | ভেতরের network |
| `limit` | ঢুকতে দাও, কিন্তু বারবার নয় | SSH ⭐ |

```bash
sudo ufw limit 22/tcp comment 'SSH, slow down bots'
```

`limit`: একই IP ৩০ সেকেন্ডে ৬ বা তার বেশি নতুন connection করলে সাময়িক আটকে যায়। Password আন্দাজের bot-এর গতি শেষ।

⚠️ Ansible, rsync script বা অনেক tab একসাথে খুললে আপনিও আটকাতে পারেন। নিজের IP-র জন্য আগে (উপরে) `allow` রাখুন।

---

## 08.8 বন্ধ, শুরু, মোছা

```bash
sudo ufw disable       # বন্ধ (নিয়ম মনে থাকে)
sudo ufw enable        # আবার চালু
sudo ufw reload        # config file বদলালে
sudo ufw reset         # সব নিয়ম মুছে বন্ধ (আগে backup রাখে) ⚠️
```

---

## 08.9 সত্যিই কাজ করছে? netlab-এ দেখুন ⭐

VM-এ, `labs/` folder-এ:

```bash
sudo bash netlab.sh up
sudo ip netns exec hl-server ufw default deny incoming
sudo ip netns exec hl-server ufw allow from 198.51.100.10 to any port 22 proto tcp
sudo ip netns exec hl-server ufw allow 80,443/tcp
sudo ip netns exec hl-server ufw --force enable
sudo bash netlab.sh test
```

আসল ফল:

```
from     to                22        80        443       3306      8080      ping
hacker   198.51.100.20     timeout   open      open      timeout   timeout   yes
office   198.51.100.20     open      open      open      timeout   timeout   yes
```

Module 02-এর সাথে তুলনা করুন: hacker আর SSH বা database ছুঁতে পারছে না। 🎉

⚠️ শেষে lab-এর ভেতর থেকে বন্ধ করুন, নইলে VM-এর নিজের boot-এও UFW চালু হয়ে যাবে (config file একটাই):

```bash
sudo ip netns exec hl-server ufw --force reset
sudo bash netlab.sh down
```

---

## ✅ Checkpoint

- [ ] ৫ command-এর প্রথম firewall, সঠিক ক্রমে
- [ ] `status verbose` পড়তে পারি
- [ ] নির্দিষ্ট IP-কে SSH
- [ ] `deny` কেন মাঝে মাঝে কাজ করে না, আর `insert`/`prepend`
- [ ] `limit` ঠিক কতবারে আটকায়

## 🧪 Practice

1. নিজের VM-এ 08.2 করুন, অন্য machine থেকে `nmap -Pn -p 22,80,3306` চালান।
2. netlab-এ 08.6-এর ভুলটা নিজে করুন, তারপর ঠিক করুন।
3. `limit` দিয়ে দ্রুত ৭ বার SSH চেষ্টা করুন। কোনটায় আটকাল?
4. এই বাক্যটা ufw-তে লিখুন: "10.0.1.20 থেকে PostgreSQL (5432) খোলা, বাকি সবার জন্য বন্ধ।"

---

[⬅ পূর্ববর্তী: Packet, Port ও Netfilter](07-packets-and-netfilter.md) | [Course home](README.md) | [পরবর্তী: UFW in Depth ➡](09-ufw-in-depth.md)
