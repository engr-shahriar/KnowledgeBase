# Module 18: Install থেকে Uninstall: পাঁচ Tool-এর পূর্ণ জীবনচক্র

[⬅ পূর্ববর্তী: nftables Advanced](17-nftables-advanced.md) | [Course home](README.md) | [পরবর্তী: তুলনা ও সিদ্ধান্ত ➡](19-firewall-comparison.md)

**Level:** Intermediate · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (VM-এ)

---

## 18.1 সাতটা শব্দ, যা মানুষ গুলিয়ে ফেলে ⭐⭐

দারোয়ান ভাড়া করার উপমা:

| শব্দ | দারোয়ানের গল্পে | Command-এর ধরন |
|---|---|---|
| **Install** | লোকটাকে চাকরি দেওয়া (এখনও ঘুমাচ্ছে) | `apt install` |
| **Start** | আজ, এখন, ডিউটিতে দাঁড়াও | `systemctl start` |
| **Enable** | প্রতিদিন সকালে (boot-এ) নিজে এসো | `systemctl enable` |
| **Persist** | নিয়মের খাতা আলমারিতে রাখো, যাতে কাল মনে থাকে | `netfilter-persistent save` |
| **Stop** | এখন বিশ্রাম (কাল আবার আসবে) | `systemctl stop` |
| **Disable** | কাল থেকে নিজে এসো না (আজ কিন্তু দাঁড়িয়ে আছে!) | `systemctl disable` |
| **Uninstall** | চাকরি শেষ | `apt purge` |

⭐ `enable` আর `start` আলাদা। দুটো একসাথে: `enable --now`। উল্টোটা: `disable --now`।

**সবচেয়ে বড় ভুল বোঝা:** নিয়ম থাকে **kernel-এর RAM-এ**, program-এ নয়। তাই কিছু tool-এর service বন্ধ করলেও নিয়ম চলতেই থাকে, কিছুর বেলায় সাথে সাথে সব মুছে দরজা হাট করে খোলে। কোনটা কোন দলে:

| Service | `systemctl stop` করলে নিয়মের কী হয়? | চলমান program আছে? |
|---|---|---|
| `ufw` | ufw-র নিয়ম উঠে যায়, **সব খোলা** | না (একবার চলে) |
| `netfilter-persistent` 🟠 | **কিছুই হয় না**, নিয়ম থাকে | না |
| `iptables` 🔴 | নিয়ম মুছে যায়, **সব খোলা** | না |
| `nftables` | `nft flush ruleset`: **সবার** সব নিয়ম মোছে, Docker-সহ ⚠️ | না |
| `firewalld` | নিজের নিয়ম সরায়, **সব খোলা** | হ্যাঁ, daemon |
| `ipset` 🔴 | তালিকা মুছতে চেষ্টা করে | না |

---

## 18.2 শুরু করার আগে: কে এখন কাজ করছে?

```bash
systemctl is-active  ufw firewalld nftables iptables netfilter-persistent
systemctl is-enabled ufw firewalld nftables iptables netfilter-persistent
sudo ufw status
sudo nft list ruleset | grep -E '^table'
iptables -V
```

⚠️ `ufw.service`-এর `active` মানে ufw **চালু নয়**, শুধু service একবার চলেছে। আসল উত্তর `ufw status`-এ।

`nft list ruleset`-এ যা দেখবেন:

| Table-এর নাম | মালিক |
|---|---|
| `ip filter`, `ip6 filter`, `ip nat` | iptables-nft: ufw, Docker, fail2ban বা আপনি |
| `inet firewalld` | firewalld |
| `inet fw` (বা আপনার দেওয়া নাম) | আপনার nftables |
| `inet f2b-table` | fail2ban |

**এক server, এক প্রধান।** দুটো একসাথে enable থাকলে boot-এ কে জিতবে তা ভাগ্যের খেলা।

---

## 18.3 ufw

| ধাপ | Command | কী হয় |
|---|---|---|
| Install | `sudo apt install ufw` | Ubuntu-তে আগে থেকেই থাকে, কিন্তু inactive |
| 🔴 | `sudo dnf install epel-release && sudo dnf install ufw` | EPEL লাগে; Red Hat-এ firewalld-ই স্বাভাবিক |
| আগে SSH! | `sudo ufw allow 22/tcp` | না দিলে নিজেই বাইরে ⚠️ |
| চালু + boot-এ | `sudo ufw enable` | এক command-এ start ও enable দুটোই |
| Persist | (কিছু লাগে না) | প্রতিটা নিয়ম সাথে সাথে `/etc/ufw/user.rules`-এ লেখা হয় |
| আবার পড়া | `sudo ufw reload` | file হাতে বদলালে |
| সাময়িক বন্ধ | `sudo ufw disable` | নিয়ম মনে থাকে, boot-এও বন্ধ থাকবে |
| আবার চালু | `sudo ufw enable` | সব নিয়ম ফেরে |
| শূন্য থেকে | `sudo ufw reset` | backup রেখে সব মোছে, বন্ধ করে |
| Uninstall | `sudo ufw disable && sudo apt purge ufw` | purge = config-সহ |

Uninstall-এর পর প্রমাণ: `sudo iptables-save | grep -c ufw` → `0`। শূন্য না হলে একবার reboot, বা Module 11-এর 11.9 অংশের পরিষ্কার।

---

## 18.4 iptables

### Install

```bash
sudo apt install iptables                          # 🟠 প্রায় সবখানে আগে থেকেই
sudo dnf install iptables-nft                      # 🔴 RHEL 9 (command-গুলো)
```

iptables-এর কোনো "চালু" অবস্থা নেই। প্রথম নিয়ম লিখলেই কাজ শুরু।

### Persist ও Enable

🟠 **Debian/Ubuntu**

```bash
sudo ufw disable                                   # ufw থাকলে আগে বন্ধ
sudo apt install iptables-persistent               # ⚠️ ufw package সরিয়ে দেবে
sudo netfilter-persistent save                     # RAM → /etc/iptables/rules.v4, rules.v6
sudo systemctl enable netfilter-persistent
```

| Command | কাজ |
|---|---|
| `netfilter-persistent save` | এখনকার নিয়ম file-এ। **প্রতি বদলের পর!** |
| `netfilter-persistent start` বা `reload` | file → RAM |
| `netfilter-persistent stop` | কিছু মোছে **না** (ইচ্ছাকৃত, নিরাপদ) |
| `netfilter-persistent flush` | সব নিয়ম মোছে ⚠️ |

🔴 **RHEL পরিবার**

| Version | Package |
|---|---|
| RHEL/Rocky/Alma 7, 8 | `iptables-services` |
| RHEL/Rocky/Alma 9, 10 | `iptables-nft-services` |

```bash
sudo systemctl disable --now firewalld
sudo dnf install iptables-nft-services
sudo iptables-save  | sudo tee /etc/sysconfig/iptables  > /dev/null
sudo ip6tables-save | sudo tee /etc/sysconfig/ip6tables > /dev/null
sudo systemctl enable --now iptables ip6tables
```

⚠️ RHEL 9-এ EPEL থেকেও `iptables-services` নামের আরেকটা package পাওয়া যায়; সেটা পরে `dnf upgrade`-এ ঝামেলা করে বলে bug report আছে। Red Hat-এর নিজেরটা নিন।

🔧 **যেকোনো distro: নিজের systemd service** (বাড়তি package ছাড়া)

`/etc/systemd/system/my-iptables.service`:

```ini
[Unit]
Description=My iptables firewall
Wants=network-pre.target
Before=network-pre.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/sbin/iptables-restore /etc/my-fw/rules.v4
ExecStart=/usr/sbin/ip6tables-restore /etc/my-fw/rules.v6

[Install]
WantedBy=multi-user.target
```

| লাইন | মানে |
|---|---|
| `Before=network-pre.target` | network ওঠার **আগেই** firewall। নইলে boot-এর কয়েক সেকেন্ড খোলা |
| `Type=oneshot` | একবার চলে শেষ |
| `RemainAfterExit=yes` | তবু "active" দেখাও |

ipset থাকলে সবার আগে আরেকটা: `ExecStart=/bin/sh -c '/usr/sbin/ipset restore -exist < /etc/my-fw/ipsets'`।

তারপর `sudo systemctl daemon-reload && sudo systemctl enable --now my-iptables`।

### সাময়িক বন্ধ (disable)

iptables-এ "pause" বোতাম নেই। নিজে বানান:

```bash
sudo iptables-save > /root/fw-pause.v4           # ১. মনে রাখো (root shell-এ)
sudo iptables -P INPUT ACCEPT                    # ২. আগে policy খোলো
sudo iptables -P FORWARD ACCEPT
sudo iptables -P OUTPUT ACCEPT
sudo iptables -F                                 # ৩. filter খালি। Docker থাকলে এরপর docker restart
sudo iptables-restore < /root/fw-pause.v4        # ৪. পরীক্ষা শেষে ফেরত!
```

IPv6-এর জন্য একই জিনিস `ip6tables` দিয়ে।

### Uninstall

```bash
sudo systemctl disable --now netfilter-persistent    # boot-এ আর load নয়
sudo netfilter-persistent flush                      # নিয়ম ও ipset মোছা ⚠️ এখন সব খোলা
sudo apt purge iptables-persistent ipset-persistent netfilter-persistent
```

🚫 **`apt remove iptables` করবেন না।** Ubuntu 24.04-এ পরীক্ষা করে দেখা: সাথে `ufw` **ও `docker-ce`-ও মুছে যায়**। Command থাকলে ক্ষতি নেই; নিয়ম না থাকলেই সে নিষ্ক্রিয়।

---

## 18.5 ipset

| ধাপ | 🟠 Debian/Ubuntu | 🔴 RHEL |
|---|---|---|
| Install | `apt install ipset` | `dnf install ipset` |
| Persist package | `apt install ipset-persistent` | `dnf install ipset-service` |
| Save | `netfilter-persistent save` | `ipset save > /etc/sysconfig/ipset` |
| Boot-এ | `netfilter-persistent` service | `systemctl enable --now ipset` |
| সাময়িক বন্ধ | যে iptables নিয়ম তালিকা দেখে সেটা `-D` দিয়ে তুলুন | একই |
| সব মোছা | আগে নিয়ম, তারপর `ipset destroy` | একই |
| Uninstall | `apt purge ipset-persistent ipset` | `dnf remove ipset-service` |

🔴 `dnf remove ipset`-এর আগে তালিকাটা পড়ুন: firewalld তার উপর নির্ভর করতে পারে। বিস্তারিত ও ufw-সহ কায়দা Module 14-এ।

---

## 18.6 nftables

```bash
# Install
sudo apt install nftables                          # 🔴 sudo dnf install nftables

# File লিখুন: 🟠 /etc/nftables.conf   🔴 /etc/sysconfig/nftables.conf (বা include)
sudo nft -c -f /etc/nftables.conf                  # পরীক্ষা, কিছু বদলায় না

# চালু + boot-এ
sudo systemctl disable --now ufw                   # 🔴 firewalld
sudo systemctl enable --now nftables
```

| কাজ | Command | সাবধানতা |
|---|---|---|
| file বদলের পর | `sudo systemctl reload nftables` | ⭐ এক ধাক্কায় বদল, মাঝে ফাঁক নেই |
| ❌ `restart` | আগে stop (সব মোছা), পরে start | মাঝে এক মুহূর্ত **খোলা**, Docker-এর নিয়মও যায় |
| হাতে লেখা নিয়ম persist | `sudo nft list ruleset > f` তারপর file-এ গুছিয়ে | শুরুতে `flush ruleset` লাগবে; Docker থাকলে তার নিয়ম কপি করবেন না |
| সাময়িক বন্ধ, শুধু নিজেরটা | `sudo nft delete table inet fw` | ⭐ অন্যদের নিয়ম অক্ষত |
| ঘুম পাড়ানো | `sudo nft add table inet fw '{ flags dormant; }'` | নিয়ম থাকে, কাজ করে না |
| জাগানো | `sudo nft add table inet fw` | |
| পুরো বন্ধ | `sudo systemctl disable --now nftables` | সবার নিয়ম মোছে |
| Uninstall | `sudo systemctl disable --now nftables` যথেষ্ট | 🚫 package মুছলে `docker-ce`-ও যেতে পারে |

💡 `dormant` (ঘুমন্ত) শুধু nftables-এই আছে: "firewall-ই দোষী কি না" এক সেকেন্ডে পরীক্ষা, আবার এক সেকেন্ডে ফেরত।

---

## 18.7 firewalld

```bash
sudo dnf install firewalld                          # 🟠 sudo apt install firewalld (আগে: sudo ufw disable)
sudo systemctl enable --now firewalld
sudo firewall-cmd --state                           # running
```

⚠️ Default zone `public`-এ শুধু `ssh` ও `dhcpv6-client` (RHEL-এ `cockpit`-ও) খোলা। চালু করলেই website বন্ধ, যতক্ষণ না `--add-service=https` দেন।

**দুই খাতা:** *runtime* (এখন) আর *permanent* (file)। এটাই firewalld-এর persist:

| চাই | Command |
|---|---|
| শুধু এখন, পরীক্ষা | `firewall-cmd --add-service=https` |
| ৫ মিনিটের জন্য | `firewall-cmd --add-service=https --timeout=5m` |
| স্থায়ী + এখন | `firewall-cmd --permanent --add-service=https && firewall-cmd --reload` |
| পরীক্ষা ঠিক, এবার সব স্থায়ী করো ⭐ | `firewall-cmd --runtime-to-permanent` |
| স্থায়ীটায় ভুল আছে? | `firewall-cmd --check-config` |

| ধাপ | Command | কী হয় |
|---|---|---|
| সাময়িক বন্ধ | `systemctl stop firewalld` | নিয়ম সরে, **খোলা**; boot-এ ফিরবে |
| স্থায়ী বন্ধ | `systemctl disable --now firewalld` | |
| কেউ যেন জাগাতে না পারে | `systemctl mask --now firewalld` | অন্য program-ও চালু করতে পারবে না। উল্টো: `unmask` |
| জরুরি, **সব** network বন্ধ | `firewall-cmd --panic-on` | ⚠️ আপনার SSH-ও। শুধু console থেকে |
| শূন্য থেকে | `firewall-cmd --reset-to-defaults` | নতুন version-এ; config হারাবে |
| Uninstall | `systemctl disable --now firewalld` তারপর `dnf remove firewalld` | 🟠 `apt purge firewalld` |

⭐ firewalld-এর service file-এ লেখা আছে সে `iptables`, `ip6tables`, `ipset` ও `nftables` service-এর **শত্রু** (`Conflicts=`): একটা চালু হলে অন্যটা নিজে বন্ধ হয়। কিন্তু **`ufw` সেই তালিকায় নেই**, আর `apt install firewalld` ufw-কে সরায়ও না! তাই ufw নিজে হাতে বন্ধ করুন, নইলে দুই দারোয়ান একসাথে।

---

## 18.8 এক টেবিলে সব ⭐⭐

| | ufw | iptables | ipset | nftables | firewalld |
|---|---|---|---|---|---|
| Install 🟠 | আগে থেকেই | আগে থেকেই | `apt install ipset` | `apt install nftables` | `apt install firewalld` |
| চালু | `ufw enable` | নিয়ম লিখলেই | নিয়ম তালিকা দেখলেই | `nft -f file` | `systemctl start` |
| Boot-এ | `ufw enable`-ই যথেষ্ট | `netfilter-persistent` | একই | `systemctl enable nftables` | `systemctl enable firewalld` |
| Save | নিজে থেকেই | হাতে save ⚠️ | হাতে save ⚠️ | file-ই মূল | `--permanent` |
| সাময়িক বন্ধ | `ufw disable` | save → policy ACCEPT → `-F` | নিয়ম তোলা | `dormant` | `stop` |
| Config কোথায় | `/etc/ufw/` | `/etc/iptables/` | `/etc/iptables/ipsets` | `/etc/nftables.conf` | `/etc/firewalld/` |
| Uninstall | `apt purge ufw` | শুধু persistent package | `apt purge ipset` | service disable | `apt purge firewalld` |

---

## 18.9 এক firewall থেকে আরেকটায় যাওয়া ⚠️⭐

বাড়ির দারোয়ান বদলের সময় দরজা এক মুহূর্তও ফাঁকা রাখা যাবে না।

| ধাপ | উদাহরণ: ufw → nftables |
|---|---|
| ১. Snapshot, console পরীক্ষা, দ্বিতীয় SSH খোলা | |
| ২. পুরনোর নকশা রাখা | `sudo ufw status numbered \| tee old.txt; sudo iptables-save \| sudo tee /root/old.v4` |
| ৩. নতুনটা লেখা ও syntax | `sudo nft -c -f /etc/nftables.conf` |
| ৪. Lab বা VM-এ পরীক্ষা | `netlab.sh test` |
| ৫. ফেরার জাল দিয়ে নতুনটা **আগে** চালু | `sudo bash safe-apply.sh -t 60 -- nft -f /etc/nftables.conf` |
| ৬. নতুনটা boot-এ, পুরনোটা বন্ধ | `sudo systemctl enable nftables; sudo ufw disable; sudo systemctl disable ufw` |
| ৭. নিয়ম এখনও ঠিক? | `sudo nft list ruleset`, আর বাইরে থেকে `nmap` |
| ৮. Fail2ban/Docker restart | `sudo systemctl restart docker fail2ban` |
| ৯. ⭐ **Reboot**, আবার বাইরে থেকে `nmap` | |
| ১০. এক সপ্তাহ পর পুরনোটা uninstall | `sudo apt purge ufw` |

---

## 18.10 Reboot-প্রমাণ: persist সত্যিই হয়েছে?

"Save করেছি" প্রমাণ নয়। আগে ও পরের ছবি মেলান:

```bash
snap() { sudo nft -s list ruleset > "$1"; sudo ipset save 2>/dev/null | sed 's/ initval 0x[0-9a-f]*//' | sort > "$1.set"; }
snap ~/before; sudo reboot
# ফিরে এসে (snap আবার লিখে নিন)
snap ~/after; diff ~/before ~/after && diff ~/before.set ~/after.set && echo "হুবহু এক ✅"
```

`-s` = stateless: packet গণনা বাদ, নইলে সবসময় আলাদা দেখাবে। fail2ban বা Docker থাকলে তাদের অংশে সামান্য পার্থক্য স্বাভাবিক।

---

## ✅ Checkpoint

- [ ] start, enable, persist-এর পার্থক্য গল্প দিয়ে বলতে পারি
- [ ] কোন service `stop` করলে দরজা খোলে, কোনটায় খোলে না
- [ ] iptables-এ নিয়ম বদলে save ভুললে কী হয়
- [ ] nftables-এ `reload` কেন, `restart` কেন নয়
- [ ] firewalld-এর runtime ও permanent
- [ ] কেন `apt remove iptables` নয়
- [ ] দারোয়ান বদলের ১০ ধাপ

## 🧪 Practice (VM-এ, snapshot নিয়ে)

1. প্রতিটা tool-এ একই নিয়ম দিন (22 ও 80 খোলা), reboot দিন, কোনটা ফিরল লিখুন। প্রথমবার persist **ছাড়া** করুন।
2. nftables চালিয়ে `systemctl stop nftables` দিন, সাথে সাথে বাইরে থেকে `nmap`। কী দেখলেন?
3. ufw থাকা অবস্থায় `apt-get -s install iptables-persistent` চালান (`-s` = শুধু অভিনয়)। `Remv` লাইনটা খুঁজুন।
4. ufw → nftables বদল ১০ ধাপে করুন, `nmap` চালু রেখে দেখুন মাঝে কোনো দরজা খুলেছিল কি না।

---

[⬅ পূর্ববর্তী: nftables Advanced](17-nftables-advanced.md) | [Course home](README.md) | [পরবর্তী: তুলনা ও সিদ্ধান্ত ➡](19-firewall-comparison.md)
