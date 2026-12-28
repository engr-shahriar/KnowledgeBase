# Module 14: ipset গভীরে: হাজার ঠিকানা, এক নিয়ম

[⬅ পূর্ববর্তী: iptables Advanced](13-iptables-advanced.md) | [Course home](README.md) | [পরবর্তী: nftables Basics ➡](15-nftables-basics.md)

**Level:** Intermediate → Expert · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ (netlab-এ)

---

## 14.1 সমস্যাটা কী? ⭐

দারোয়ানের হাতে ১০,০০০ দুষ্টু লোকের তালিকা। iptables-এ প্রতি জনের জন্য এক লাইন লিখলে, প্রতিটা অতিথির জন্য দারোয়ান ১০,০০০ লাইন পড়বে। ভালো অতিথি? তাকেও পুরো ১০,০০০ লাইন পড়ার পর ঢুকতে দেবে!

**ipset** হলো সূচিপত্রওয়ালা খাতা: নাম দেখেই সোজা ঠিক পাতায়, "আছে" বা "নেই"। তালিকা ১০ জনের হোক বা ১ লাখের, সময় প্রায় একই।

আমাদের Lab-এ মাপা (৫০০০ ping, তালিকায় ১০,০০০ IP):

| Firewall | মোট সময় | গড় দেরি |
|---|---|---|
| খালি | ১২ ms | 0.001 ms |
| iptables-এ ১০,০০০ আলাদা নিয়ম | **২৩৮ ms** | 0.046 ms |
| ipset + ১টা নিয়ম | **১২ ms** | 0.001 ms |

আরও লাভ:

- **চলন্ত firewall-এ বদল:** নিয়ম না ছুঁয়েই তালিকায় নাম যোগ/বাদ।
- **নিজে মুছে যাওয়া:** "একে ১ ঘণ্টা আটকাও"।
- **দ্রুত load:** ১ লাখ IP ০.১৭ সেকেন্ডে ঢুকেছে, জায়গা লেগেছে ২.৬ MB।

⭐ **সবচেয়ে জরুরি কথা:** ipset **নিজে firewall নয়**, শুধু একটা **তালিকা**। সে কাউকে আটকায় না। আটকায় iptables-এর নিয়ম, যেটা তালিকা দেখে। তালিকা বানিয়ে নিয়ম না দিলে কিছুই হয় না।

---

## 14.2 Install ও প্রথম তালিকা

```bash
sudo apt install ipset           # 🔴 sudo dnf install ipset
```

Lab-এ (`sudo ip netns exec hl-server bash`):

```bash
ipset create badguys hash:net
ipset add badguys 198.51.100.66
ipset add badguys 203.0.113.0/24
iptables -I INPUT -m set --match-set badguys src -j DROP
```

```
ipset    create   badguys    hash:net
│        │        │          │
│        │        │          └─ ধরন: IP ও পুরো network রাখা যাবে
│        │        └─ তালিকার নাম (৩১ অক্ষর পর্যন্ত)
│        └─ নতুন তালিকা বানাও
└─ তালিকার কেরানি

iptables -I INPUT   -m set    --match-set badguys   src    -j DROP
│                   │         │                     │      │
│                   │         │                     │      └─ মিললে ফেলে দাও
│                   │         │                     └─ packet-এর কোন অংশ মেলাব: source (প্রেরক)
│                   │         └─ কোন তালিকা
│                   └─ "set" নামের বাড়তি বাক্স খোলো
└─ INPUT খাতার শুরুতে
```

`src` বদলে `dst` দিলে গন্তব্য মেলায় (যেমন OUTPUT-এ "এই ঠিকানাগুলোতে যেও না")।

অন্য terminal-এ `sudo bash netlab.sh test`: hacker সব `timeout`, office সব `open`।

---

## 14.3 প্রতিদিনের সব command

| কাজ | Command | মনে রাখুন |
|---|---|---|
| সব তালিকা দেখা | `ipset list` | নাম, ধরন, সদস্য |
| শুধু নাম | `ipset list -n` | |
| সদস্য ছাড়া সারাংশ | `ipset list badguys -t` | বড় তালিকায় এটা ⭐ |
| আছে কি? | `ipset test badguys 203.0.113.9` | |
| যোগ | `ipset add badguys 192.0.2.7` | |
| আগে থেকে থাকলেও চুপ | `ipset add badguys 192.0.2.7 -exist` | script-এ ⭐ |
| বাদ | `ipset del badguys 192.0.2.7` | |
| সব সদস্য মোছা, তালিকা থাক | `ipset flush badguys` | |
| তালিকাই মোছা | `ipset destroy badguys` | আগে নিয়ম মুছুন |
| নাম বদল | `ipset rename old new` | নিয়মে ব্যবহার হলে হয় না |
| অদলবদল | `ipset swap a b` | 14.7 |
| file-এ রাখা | `ipset save > f` | |
| file থেকে আনা | `ipset restore < f` | |

⚠️ `ipset flush` বা `ipset destroy` নাম **ছাড়া** লিখলে **সব** তালিকায় চলে।

`test`-এর উত্তর (আসল): `203.0.113.9 is in set badguys.` দেখলেন? আমরা শুধু `203.0.113.0/24` দিয়েছিলাম, সে ভেতরের IP নিজে চেনে।

---

## 14.4 তালিকার ধরন ⭐⭐

নামের দুই ভাগ: **রাখার কায়দা** : **কী রাখি**।

| কায়দা | মানে | কখন |
|---|---|---|
| `hash` | সূচিপত্র, যেকোনো ঠিকানা | প্রায় সবসময় |
| `bitmap` | টিক-চিহ্নের খাতা, সীমা আগে বলতে হয় | ছোট, ধারাবাহিক জিনিস (port, এক /16-এর ভেতর) |
| `list` | তালিকার তালিকা | কয়েকটা set একসাথে |

| ধরন | কী রাখে | উদাহরণ সদস্য | কোথায় লাগে |
|---|---|---|---|
| `hash:ip` | একক IP | `198.51.100.10` | office-এর IP, auto-ban |
| `hash:net` ⭐ | IP ও network | `203.0.113.0/24` | blocklist, দেশ |
| `hash:ip,port` ⭐ | IP + port | `10.0.0.50,tcp:80` | "এই server-এর এই port" |
| `hash:net,port` | network + port | `198.51.100.0/24,tcp:22` | "এই office শুধু SSH" |
| `hash:ip,port,ip` | তিন জিনিস | `10.0.0.5,tcp:22,198.51.100.10` | কে → কোথায় → কোন port |
| `hash:ip,port,net` | তিন জিনিস | `10.0.0.5,tcp:22,198.51.100.0/24` | একই, network সহ |
| `hash:net,net` | দুই network | `10.0.1.0/24,10.0.2.0/24` | branch থেকে branch |
| `hash:net,port,net` | network, port, network | `10.0.1.0/24,tcp:5432,10.0.2.0/24` | বড় router |
| `hash:net,iface` | network + card | `10.0.0.0/24,lan0` | নকল ঠিকানা ধরা |
| `hash:mac` | card-এর MAC | `02:00:00:00:00:01` | একই LAN-এর যন্ত্র |
| `hash:ip,mac` | IP + MAC জোড়া | `10.0.0.5,02:00:00:00:00:01` | IP চুরি ধরা |
| `hash:ip,mark` | IP + রঙ | `10.0.0.5,0x10` | mangle-এর MARK-এর সাথে |
| `bitmap:port` | port | `8000-8010` | port-এর তালিকা |
| `bitmap:ip` | এক সীমার IP | `range 10.0.0.0/24` | ছোট LAN |
| `bitmap:ip,mac` | এক সীমার IP + MAC | `range 10.0.0.0/24` | ছোট LAN |
| `list:set` | অন্য set-এর নাম | `office` | দলের দল |

⚠️ `hash:ip`-এ `/24` দিলে সে ২৫৬টা আলাদা IP যোগ করে। Network রাখতে `hash:net`।

### দুই বা তিন অংশের set: `src,dst` লেখার নিয়ম ⭐

যত অংশ, তত দিক লিখবেন, একই ক্রমে:

```bash
ipset create webapps hash:ip,port
ipset add webapps 10.0.0.50,tcp:80
ipset add webapps 10.0.0.51,8000-8002        # তিনটা port নিজে আলাদা হয়ে যাবে
iptables -A FORWARD -m set --match-set webapps dst,dst -j ACCEPT
```

`dst,dst` পড়ুন: *প্রথম অংশ (IP) = packet-এর গন্তব্য IP; দ্বিতীয় অংশ (port) = গন্তব্য port।*

আরেকটা: "কোন office কোন port-এ ঢুকতে পারে":

```bash
ipset create access hash:net,port
ipset add access 198.51.100.10,tcp:22
ipset add access 0.0.0.0/1,tcp:443 ; ipset add access 128.0.0.0/1,tcp:443    # সবাই (দুই অর্ধেক মিলে)
iptables -A INPUT -m set --match-set access src,dst -j ACCEPT
```

`src,dst` = *IP মেলাও প্রেরকের সাথে, port মেলাও গন্তব্যের সাথে।* **নিয়ম একটা, অনুমতির তালিকা যত খুশি।** এটাই ipset-এর সবচেয়ে সুন্দর ব্যবহার।

---

## 14.5 বাড়তি ক্ষমতা: timeout, comment, counters, nomatch

```bash
ipset create ban hash:net timeout 3600 counters comment
ipset add ban 192.0.2.7   timeout 60 comment "ssh brute force"
ipset add ban 203.0.113.0/24 timeout 0 comment "spam network"
ipset add ban 203.0.113.50 nomatch
ipset list ban
```

| অংশ | মানে |
|---|---|
| `timeout 3600` (create-এ) | default আয়ু ১ ঘণ্টা, তারপর নিজে মুছে যায় |
| `timeout 60` (add-এ) | শুধু এই জন ৬০ সেকেন্ড |
| `timeout 0` | চিরকাল |
| `comment` | কেন আটকালাম, লিখে রাখা। ৬ মাস পরে নিজেকে ধন্যবাদ দেবেন |
| `counters` | প্রতি সদস্যের packet ও byte গণনা |
| `nomatch` ⭐ | ব্যতিক্রম: পুরো পাড়া বন্ধ, শুধু এই বাড়ি বাদে |

আসল ফল:

```
192.0.2.7 timeout 59 packets 0 bytes 0 comment "ssh brute force"
203.0.113.0/24 timeout 0 packets 0 bytes 0 comment "spam network"
203.0.113.50 timeout 0 nomatch packets 0 bytes 0
```

`ipset test ban 203.0.113.50` → `is NOT in set`। ✅

⚠️ `timeout`, `comment`, `counters` চাইলে **create-এর সময়ই** বলতে হবে, পরে যোগ করা যায় না।

---

## 14.6 নিজে নিজে ban: ফাঁদ পাতা দরজা 🪤⭐⭐

আপনার server-এ telnet (23) বা RDP (3389) নেই। তাহলে ওখানে যে টোকা দেয় সে নিশ্চয়ই scanner। **টোকা দিলেই ৫ মিনিট পুরো server থেকে বাদ:**

```bash
ipset create trap hash:ip timeout 300
iptables -A INPUT -m set --match-set trap src -j DROP                                             # ১
iptables -A INPUT -p tcp -m multiport --dports 23,3389 -j SET --add-set trap src --exist          # ২
iptables -A INPUT -p tcp -m multiport --dports 23,3389 -j DROP                                    # ৩
```

| লাইন | বাংলায় |
|---|---|
| ১ | ফাঁদের খাতায় নাম থাকলে সোজা বিদায়। **সবার উপরে** |
| ২ | ফাঁদ-দরজায় টোকা? খাতায় নাম তোলো। `SET` **থামে না**, পরের লাইনে যায় |
| `--add-set trap src` | প্রেরকের IP `trap` তালিকায় যোগ |
| `--exist` | আগে থেকে থাকলে সময়টা আবার ৩০০ থেকে শুরু |
| ৩ | আর এই packet-টাও ফেলে দাও |

Lab-এ hacker একবার 23-এ টোকা দিল:

```
Members:
198.51.100.66 timeout 299

hacker   198.51.100.20     timeout   timeout   timeout   timeout   timeout   no
office   198.51.100.20     open      open      open      open      open      yes
```

বাদ দেওয়ার উল্টোটা: `-j SET --del-set trap src`।

⚠️ **সাবধান:** UDP বা শুধু SYN-এ প্রেরকের ঠিকানা **নকল** করা যায়। দুষ্টু লোক আপনার office-এর IP নকল করে টোকা দিলে office আটকে যাবে! তাই office-এর ACCEPT লাইন ১-এর **উপরে** রাখুন, আর timeout ছোট রাখুন।

---

## 14.7 চলন্ত অবস্থায় তালিকা বদল: swap ⭐⭐ (professional উপায়)

প্রতিদিন নতুন blocklist নামান। `flush` করে আবার ভরলে মাঝের সময়টুকু **দরজা খোলা**। সঠিক উপায়: পাশে নতুন তালিকা বানিয়ে চোখের পলকে অদলবদল, যেমন দেয়ালের বোর্ড খুলে আগে থেকে লেখা নতুন বোর্ড ঝোলানো।

```bash
ipset create badguys-new hash:net
ipset add    badguys-new 198.18.0.0/15       # ... নতুন সবগুলো
ipset swap   badguys-new badguys             # এক মুহূর্তে বদল; iptables কিছু টেরই পায় না
ipset destroy badguys-new                    # এখন এর ভেতরে পুরনো তালিকা, ফেলে দিন
```

⚠️ দুই set-এর ধরন এক হতে হবে।

তৈরি script: [`labs/ipset-refresh.sh`](labs/ipset-refresh.sh)। সে মন্তব্য ও ভুল লাইন বাদ দেয়, private ঠিকানা বাদ দেয় (নইলে নিজের LAN আটকে যেতে পারে), আর file খালি এলে **পুরনো তালিকাই রেখে দেয়**:

```bash
sudo bash ipset-refresh.sh blocklist /root/blocklist.txt
sudo iptables -I INPUT -m set --match-set blocklist src -j DROP      # শুধু প্রথমবার
```

রোজ একবার নামাতে cron বা systemd timer-এ:

```bash
curl -fsS -m 30 -o /root/drop.txt https://www.spamhaus.org/drop/drop.txt \
  && MIN=100 bash /usr/local/sbin/ipset-refresh.sh blocklist /root/drop.txt
```

| অংশ | মানে |
|---|---|
| `-f` | server error দিলে ব্যর্থ হও, error পাতা file-এ লিখো না |
| `-m 30` | ৩০ সেকেন্ডের বেশি অপেক্ষা নয় |
| `MIN=100` | ১০০-র কম ঠিকানা এলে সন্দেহজনক, বদলাবে না |

Blocklist-এ ভরসা কম রাখুন: ভালো মানুষও কখনো তালিকায় ওঠে, আর তালিকার লাইসেন্স ও নামানোর নিয়ম পড়ে নিন।

---

## 14.8 তালিকার তালিকা

```bash
ipset create all-bad list:set
ipset add all-bad badguys
ipset add all-bad ban
iptables -I INPUT -m set --match-set all-bad src -j DROP
```

প্রথমে `badguys`, না পেলে `ban` খোঁজে। আলাদা উৎস আলাদা set-এ রাখুন, নিয়ম থাকুক একটাই।

---

## 14.9 IPv6, মাপ ও সীমা

```bash
ipset create badguys6 hash:net family inet6
ipset add badguys6 2001:db8::/32
ip6tables -I INPUT -m set --match-set badguys6 src -j DROP
```

IPv4 আর IPv6 এক set-এ থাকে **না** (`family inet6` লাগবে)। আর IPv6-এ একজন মানুষের হাতেই কোটি কোটি ঠিকানা থাকে, তাই একটা IP নয়, `/64` আটকান।

| Error বা লক্ষণ | কারণ | ওষুধ |
|---|---|---|
| `Hash is full, cannot add more elements` | default `maxelem` 65536 | `create ... maxelem 200000` |
| `Set cannot be destroyed: it is in use by a kernel component` | কোনো নিয়ম ধরে আছে | `iptables-save \| grep নাম`, আগে নিয়ম মুছুন |
| `Set ban doesn't exist` (iptables-restore-এ) | নিয়ম আগে, তালিকা পরে | আগে ipset (14.10) |
| `Element cannot be added to the set: it's already added` | দুবার যোগ | `-exist` |
| `Kernel error received: set type not supported` | kernel-এ ওই module নেই | ছোট/cloud kernel; অন্য ধরন নিন |
| `resolving to IPv4 address failed` | IPv4 set-এ IPv6 | `family inet6` |

`hashsize` (default 1024) নিজে থেকে বাড়ে। আগে থেকে লাখো জানলে শুরুতেই `hashsize 32768` দিন, load মসৃণ হয়।

---

## 14.10 Reboot-এর পরেও থাকুক ⭐⭐

ipset থাকে RAM-এ। Reboot = সব তালিকা শেষ। আর **ক্রম** জীবন-মরণ: তালিকা **আগে**, নিয়ম **পরে**। উল্টো হলে `iptables-restore` থেমে যায় আর **পুরো firewall-ই বসে না**, শুধু ওই লাইন নয়।

🟠 **Debian/Ubuntu: সবচেয়ে সহজ**

```bash
sudo apt install ipset-persistent iptables-persistent      # ⚠️ ufw সরে যাবে
sudo netfilter-persistent save
```

| File | কী | কখন load |
|---|---|---|
| `/etc/iptables/ipsets` | সব তালিকা | আগে (plugin `10-ipset`) |
| `/etc/iptables/rules.v4` | IPv4 নিয়ম | পরে (`15-ip4tables`) |
| `/etc/iptables/rules.v6` | IPv6 নিয়ম | শেষে (`25-ip6tables`) |

নম্বর দিয়েই ক্রম ঠিক করা। ⚠️ `ipset add` করার পর **আবার** `netfilter-persistent save`, নইলে reboot-এ নতুনগুলো নেই।

🔴 **RHEL পরিবার**

```bash
sudo dnf install ipset-service iptables-nft-services
sudo systemctl disable --now firewalld
sudo ipset save | sudo tee /etc/sysconfig/ipset > /dev/null
sudo iptables-save | sudo tee /etc/sysconfig/iptables > /dev/null
sudo systemctl enable --now ipset iptables
```

`ipset.service`-এ লেখাই আছে সে `iptables.service`-এর আগে চলবে। RHEL-এ ipset নিজে থেকে save হয় না; চাইলে `/etc/sysconfig/ipset-config`-এ `IPSET_SAVE_ON_STOP="yes"`। (RHEL 9 থেকে `ipset` package deprecated: চলে, কিন্তু নতুন কাজে firewalld বা nftables set নিন।)

🟠 **ufw-এর সাথে ipset** ⭐

ufw-র একটা কম-জানা দরজা আছে: `/etc/ufw/before.init`। Firewall চালুর **ঠিক আগে** চলে, তাই তালিকা বানানোর আদর্শ জায়গা।

⓪ এখনকার জন্য তালিকাটা একবার হাতে বানান (`ufw reload` শুধু নিয়ম আবার পড়ে, `before.init` চলে boot বা `ufw enable`-এ):

```bash
sudo ipset create badguys hash:net -exist
sudo ipset add badguys 198.51.100.66 -exist
```

① `before.init`-এর `start)` অংশে:

```text
start)
    ipset create -exist badguys hash:net
    if [ -f /etc/ufw/badguys.ipset ]; then ipset restore -exist < /etc/ufw/badguys.ipset; fi
    ;;
```

② চালানোর অনুমতি দিন আর তালিকা রাখুন:

```bash
sudo chmod 755 /etc/ufw/before.init
sudo ipset save badguys | sudo tee /etc/ufw/badguys.ipset
```

③ `/etc/ufw/before.rules`-এ `# End required lines`-এর ঠিক নিচে:

```
-A ufw-before-input -m set --match-set badguys src -j DROP
```

④ `sudo ufw reload`। Lab-এ: শুধু 80 খোলা ufw-তে hacker 80-তেও `timeout`, office-এর 80 `open`। IPv6-এর জন্য `badguys6` আর `before6.rules`।

⚠️ তালিকা ছাড়া reload দিলে নিয়ম বসবে না। দূর থেকে করলে `safe-apply.sh`-এর অভ্যাস।

---

## 14.11 অন্য tool-এর সাথে ipset

| Tool | কীভাবে |
|---|---|
| **fail2ban** | `banaction = iptables-ipset` (নতুন version) বা `iptables-ipset-proto6`: প্রতি ban-এ আলাদা নিয়ম নয়, তালিকায় নাম। আপনার version-এ কোন নাম: `ls /etc/fail2ban/action.d \| grep ipset` |
| **firewalld** | নিজের ভেতরেই ipset আছে (নিচে) |
| **nftables** | ipset **পড়তে পারে না**, লাগেও না: নিজের `set` আছে |
| **Docker** | `iptables -I DOCKER-USER -m set --match-set badguys src -j DROP` ⭐ (published port-ও আটকায়) |

### firewalld-এর ipset

```bash
sudo firewall-cmd --permanent --new-ipset=badnets --type=hash:net
sudo firewall-cmd --permanent --ipset=badnets --add-entry=203.0.113.0/24
sudo firewall-cmd --permanent --zone=drop --add-source=ipset:badnets
sudo firewall-cmd --reload
```

| অংশ | মানে |
|---|---|
| `--new-ipset=badnets` | তালিকা, থাকে `/etc/firewalld/ipsets/badnets.xml`-এ, তাই reboot-এও থাকে |
| `--add-entry` | সদস্য। file থেকে: `--add-entries-from-file=list.txt` |
| `--zone=drop --add-source=ipset:badnets` | এই তালিকার সবাই "সব ফেলে দাও" এলাকার বাসিন্দা |

পরীক্ষায় দেখা: ভেতরে firewalld এটাকে nftables-এর `set` বানায়, kernel-এর ipset নয়। তাই `ipset list`-এ দেখবেন না; দেখুন `firewall-cmd --info-ipset=badnets`।

---

## 14.12 nftables-এ চলে যাওয়া

`ipset-translate` তৈরি অনুবাদক:

```bash
ipset save badguys > bad.ipset
ipset-translate restore < bad.ipset
```

```
add table inet global
add set inet global badguys { type ipv4_addr; counter; timeout 0s; size 65536; flags interval; }
add element inet global badguys { 198.18.0.0/15 counter packets 0 bytes 0 timeout 0s }
```

| ipset | nftables set |
|---|---|
| `hash:ip` | `type ipv4_addr;` |
| `hash:net` | `type ipv4_addr; flags interval;` |
| `hash:ip,port` | `type ipv4_addr . inet_proto . inet_service;` |
| `timeout 300` | `flags timeout; timeout 5m;` |
| `-j SET --add-set` | `add @trap { ip saddr }` |
| `swap` | এক file-এ `flush set` + `add element`, `nft -f` সব একসাথে বসায় |
| `--match-set X src` | `ip saddr @X` |

---

## 14.13 কখন ipset, কখন নয়

| পরিস্থিতি | নিন |
|---|---|
| iptables আছে, ২০টার বেশি IP | ✅ ipset |
| Docker host-এ blocklist | ✅ ipset + `DOCKER-USER` |
| ufw আছে, একটা blocklist দরকার | ✅ `before.init` কায়দা |
| ৩টা IP | ❌ সাধারণ নিয়মই যথেষ্ট |
| নতুন server, nftables | ❌ নিজের set |
| firewalld | ❌ তার নিজের `--new-ipset` |

---

## ✅ Checkpoint

- [ ] ipset কেন নিজে firewall নয়
- [ ] `hash:ip`, `hash:net`, `hash:ip,port`: কখন কোনটা
- [ ] `src,dst` আর `dst,dst` পড়তে পারি
- [ ] `timeout`, `nomatch`, `-exist`
- [ ] Trap-এর তিন লাইন ও নকল IP-র ঝুঁকি
- [ ] `flush` নয়, `swap` কেন
- [ ] Boot-এ তালিকা আগে, নিয়ম পরে; উল্টো হলে কী হয়

## 🧪 Practice (netlab)

1. `timeout 20` দিয়ে hacker-কে ban করুন, `watch -n1 ipset list` দিয়ে সময় কমতে দেখুন, শেষে `test`।
2. 14.4-এর `access` set দিয়ে পুরো firewall বানান (loopback, ESTABLISHED, এক `access` নিয়ম, policy DROP)। তারপর নিয়ম না ছুঁয়ে office-কে 8080 দিন।
3. `ipset-refresh.sh` দিয়ে এমন file দিন যাতে hacker আছে, পরে নেই। প্রতিবার `test`। শেষে খালি file দিন: কী বলল?
4. `ipset destroy` চালিয়ে "in use" error আনুন, তারপর ঠিক ক্রমে মুছুন।
5. Set ছাড়া `iptables-restore` চালিয়ে দেখুন, একটা অনুপস্থিত তালিকার জন্য কতগুলো নিয়ম বসল।

---

[⬅ পূর্ববর্তী: iptables Advanced](13-iptables-advanced.md) | [Course home](README.md) | [পরবর্তী: nftables Basics ➡](15-nftables-basics.md)
