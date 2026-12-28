# Module 04: ViciBox 13 দিয়ে আসল server বসানো

[⬅ পূর্ববর্তী: নিজের PC-তে practice VICIdial](03-practice-lab.md) | [Course home](README.md) | [পরবর্তী: Admin panel চেনা ও প্রথম setup ➡](05-admin-panel.md)

**Level:** Beginner · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![ViciBox বসানোর ধাপ](images/vicibox.svg)

⚠️ এই module ViciBox 13.1-এর official manual থেকে লেখা। এখানে ISO চালিয়ে পরীক্ষা করা হয়নি। আগে নিজের VM-এ করে দেখুন।

## 4.1 পুরনো লেখা থেকে সাবধান

Internet-এর বেশিরভাগ লেখা ViciBox 9 থেকে 12-এর। ViciBox 13-তে অনেক কিছু বদলে গেছে:

| আগে (12 পর্যন্ত) | এখন (13) |
|---|---|
| `vicibox-express`, `vicibox-install` | `vicibox` লিখলে menu, তার ভেতরে **Install Express / Install Cluster** |
| `yast lan`, `yast firewall` | YaST নেই, menu-র **Network setup**, **Firewall** |
| `vicibox-ssl`, `vicibox-certbot` | Menu-র **SSL certificate** |
| chan_sip 5060-এ | **PJSIP 5060-এ**, chan_sip 5061-এ |
| MeetMe | **ConfBridge** |
| AppArmor | **SELinux**, enforcing |
| Password `1234` দিয়ে শুরু, বদলানো আপনার ইচ্ছা | প্রথম login-এ **বদলাতে বাধ্য** |

## 4.2 Server-এর মাপ

| কাজ | CPU | RAM | Disk |
|---|---|---|---|
| শেখা (VM) | ৪ core | ৮ GB | ১৬০ GB |
| ছোট অফিস, এক server | ৪+ core | ১৬ GB | ৫০০ GB SSD |
| Database, ১৫০ agent | ৮ core | ৩২ GB | ৫০০ GB SSD |
| Database, ৩০০ agent | ১৬ core | ৬৪ GB | ৫০০ GB NVMe |

**Express (সব এক server-এ)** আরামে চলে ১০ থেকে ১৫ agent-এ, টেনেটুনে ২০। তার বেশি হলে cluster ([Module 30](30-cluster.md))।

## 4.3 ISO: কোনটা নামাবেন

vicibox.com থেকে দুটো ISO পাওয়া যায়:

| ISO | কখন |
|---|---|
| সাধারণ | Disk একটা, অথবা hardware RAID আছে, অথবা VM |
| **MD** | দুটো সমান disk, software RAID 1 চান (একটা মরলেও server চলে) |

USB-তে লেখা: Windows-এ Rufus (DD mode), Linux-এ `dd`। VM হলে ISO সরাসরি লাগান।

## 4.4 Phase 1: OS বসানো

1. ISO থেকে boot। ⭐ Menu শুরুতে **Boot from Hard Disk**-এ থাকে, ১০ সেকেন্ড পর নিজে চলে যায়। তাই তাড়াতাড়ি নিচের তীর চেপে **Install ViciBox_V13**, তারপর Enter।
2. Disk বাছুন। ⚠️ এই disk-এর **সব মুছে যাবে**।
3. Copy শেষে নিজে চালু হবে, `login:` আসবে। User `root`, password `vicidial`।
4. প্রশ্নগুলো: ভাষা, keyboard, licence, **time zone**, নতুন root password।
5. **Welcome to ViciBox** পর্দায়: Install updates টিক রেখে `F10`।
6. **Network setup**: ⭐ এখানেই static IP বসান।

> কেন static IP এত জরুরি? VICIdial তার IP database-এর অনেক জায়গায় লিখে রাখে। পরে IP বদলালে ফোন, server, recording সব জায়গায় ঠিক করতে হয়।

7. শেষ হলে ISO খুলে `reboot`।

## 4.5 Phase 2: VICIdial বসানো

```bash
vicibox
```

নীল পর্দার menu আসবে। দরকারি key:

| Key | কাজ |
|---|---|
| তীর, `Tab` | নড়াচড়া |
| `Space` | টিক দেওয়া |
| `F10` | এগিয়ে যাও / Apply |
| `F8` বা `Esc` | এক পা পেছনে |
| `F9` | বাতিল |
| `l` | Log দেখা |

**Install Express** → ঠিক আছে কিনা দেখে `F10` → নিশ্চিত করুন → log শেষ হওয়া পর্যন্ত অপেক্ষা → `Quit` → `reboot`।

কিছু না বদলে আগে দেখতে চাইলে:

```bash
vicibox --dry-run
```

## 4.6 প্রথমবার browser-এ

`http://SERVER_IP/` খুলে admin-এ যান। User `6666`, password `1234`। সাথে সাথে **Initial Setup** পাতা আসবে, নতুন password না দিলে এগোনো যাবে না। কমপক্ষে ১০টা অক্ষর আর সংখ্যা (বিশেষ চিহ্ন VICIdial-এর password-এ চলে না)।

## 4.7 সব চলছে তো?

```bash
screen -ls
asterisk -rx 'core show uptime'
asterisk -rx 'pjsip show transports'
systemctl --failed
mariadb -e "SELECT svn_revision, db_schema_version FROM asterisk.system_settings"
```

| Command | কী দেখবেন |
|---|---|
| `screen -ls` | `asterisk`, `ASTupdate`, `ASTsend`, `ASTlisten`, `ASTVDauto` ধরনের নাম |
| `core show uptime` | Asterisk কতক্ষণ চলছে |
| `pjsip show transports` | 5060 port-এ PJSIP শুনছে |
| `systemctl --failed` | ফাঁকা হওয়া উচিত |
| `system_settings` | কোন revision-এর VICIdial |

## 4.8 Cloud-এ বসাতে চাইলে

| পথ | সুবিধা | অসুবিধা |
|---|---|---|
| Provider নিজের ISO তুলতে দেয় (অনেক VPS, KVM) | ViciBox যেমন আছে | সব provider দেয় না |
| AWS, GCP | বড় নাম | ISO থেকে boot কঠিন, তখন scratch install ([Module 35](35-scratch-install.md)) |

Cloud VM সাধারণত নিজের public IP জানে না (NAT)। তাই `vicibox` → **External IP** ঠিক করুন, না হলে একপাশের শব্দ যাবে না।

⚠️ `t` ধরনের সস্তা "burst" VM-এ call center চালাবেন না। CPU ক্রেডিট ফুরালে সবার শব্দ কেটে কেটে যাবে।

## 4.9 Update করার নিয়ম

`vicibox` → **System updates (zypper)** হলো OS-এর, আর **ViciDial update (SVN)** হলো VICIdial-এর। দুটো আলাদা। বিস্তারিত [Module 29](29-backup-and-update.md)-এ।

⚠️ কাজের দিনের মাঝে কখনো update নয়।

## ✅ Checkpoint

- [ ] ViciBox 13-তে পুরনো কোন command নেই, জানি
- [ ] Static IP আগে কেন, জানি
- [ ] Install Express আর Install Cluster-এর পার্থক্য জানি
- [ ] পাঁচটা command দিয়ে server সুস্থ কিনা দেখতে পারি

## 🧪 Practice

VirtualBox বা KVM-এ ৪ core, ৮ GB, ১৬০ GB (dynamic) দিয়ে VM বানান, network **Bridged**। ViciBox বসান, snapshot নিন ("clean install")। এরপর যত খুশি ভাঙুন, snapshot থেকে ফিরুন। KVM নতুন হলে: [KVM course](../kvm/README.md)।

---

[⬅ পূর্ববর্তী: নিজের PC-তে practice VICIdial](03-practice-lab.md) | [Course home](README.md) | [পরবর্তী: Admin panel চেনা ও প্রথম setup ➡](05-admin-panel.md)
