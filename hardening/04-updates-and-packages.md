# Module 04: Update ও Package নিরাপত্তা: সবচেয়ে সস্তা, সবচেয়ে শক্তিশালী ঢাল

[⬅ পূর্ববর্তী: প্রথম স্বাস্থ্য পরীক্ষা](03-first-audit.md) | [Course home](README.md) | [পরবর্তী: User, Password ও sudo ➡](05-users-passwords-sudo.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 04.1 কেন এটাই এক নম্বর কাজ?

Software-এ ভুল পাওয়া গেলে company ঠিক করা version ছাড়ে এবং **কী ভুল ছিল সেটাও প্রকাশ করে**। সেই মুহূর্ত থেকে দৌড় শুরু: আপনি আগে update দেবেন, না hacker আগে ঢুকবে?

উপমা: পত্রিকায় ছাপা হলো "XYZ কোম্পানির তালা চুলের ক্লিপ দিয়ে খোলে।" আপনি যদি এখনও সেই তালা না বদলান, দোষ কার?

---

## 04.2 হাতে update

🟠 **Debian/Ubuntu**

```bash
sudo apt update                      # তালিকা আনো
apt list --upgradable                # কী কী বাকি
sudo apt upgrade                     # বসাও (কোনো package মুছবে না)
sudo apt full-upgrade                # দরকারে পুরনো package মুছেও বসাও
sudo apt autoremove --purge          # আর লাগে না এমন package সরাও
```

🔴 **RHEL/Rocky/Alma**

```bash
sudo dnf check-update
sudo dnf upgrade --security          # শুধু security
sudo dnf upgrade                     # সব
sudo dnf updateinfo list --security  # কোন advisory, কোন package
```

### Update হয়েছে, কিন্তু পুরনোটাই চলছে? ⚠️

Program চালু থাকলে memory-তে পুরনো কপি থাকে। File বদলালেও চলমান program বদলায় না।

```bash
ls /var/run/reboot-required          # 🟠 file থাকলে reboot বাকি
sudo needrestart -r l                # 🟠 কোন service restart বাকি (l = শুধু তালিকা)
sudo dnf needs-restarting -r         # 🔴 reboot লাগবে কি না
uname -r                             # চলমান kernel; নতুন kernel শুধু reboot-এর পর
```

---

## 04.3 স্বয়ংক্রিয় security update ⭐

মানুষ ভুলে যায়, machine ভোলে না।

🟠 **Debian/Ubuntu**

```bash
sudo apt install unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades      # "Yes" বাছুন
cat /etc/apt/apt.conf.d/20auto-upgrades
```

```
APT::Periodic::Update-Package-Lists "1";     # প্রতি ১ দিনে তালিকা আনো
APT::Periodic::Unattended-Upgrade "1";       # প্রতি ১ দিনে security update বসাও
```

`/etc/apt/apt.conf.d/50unattended-upgrades`-এ দরকারি লাইন (শুরুর `//` মুছে চালু করুন):

```
Unattended-Upgrade::Mail "admin@example.com";
Unattended-Upgrade::MailReport "only-on-error";
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "04:00";
```

| লাইন | মানে |
|---|---|
| `Mail` | কাকে জানাবে (server থেকে mail পাঠানোর ব্যবস্থা লাগবে) |
| `only-on-error` | শুধু সমস্যা হলে |
| `Automatic-Reboot` | দরকার হলে নিজেই reboot। একটাই server থাকলে ভেবে নিন |
| `Automatic-Reboot-Time` | রাত ৪টায় (server-এর time zone) |

পরীক্ষা:

```bash
sudo unattended-upgrade --dry-run --debug
systemctl list-timers 'apt-*'
less /var/log/unattended-upgrades/unattended-upgrades.log
```

🔴 **RHEL 9/10**

```bash
sudo dnf install dnf-automatic
sudo sed -i 's/^upgrade_type.*/upgrade_type = security/; s/^apply_updates.*/apply_updates = yes/' /etc/dnf/automatic.conf
sudo systemctl enable --now dnf-automatic.timer
```

---

## 04.4 Reboot ছাড়া kernel patch (livepatch)

| কোথায় | কী |
|---|---|
| Ubuntu | `sudo pro attach <token>` তারপর `sudo pro enable livepatch` (ব্যক্তিগত ব্যবহারে ৫টা machine পর্যন্ত বিনামূল্যে) |
| RHEL | `kpatch` |

Livepatch গুরুত্বপূর্ণ ফুটো বন্ধ করে সময় কিনে দেয়। Reboot একদিন করতেই হবে।

---

## 04.5 Package কোথা থেকে আসছে? (Supply chain)

রাস্তার অচেনা লোকের দেওয়া খাবার খান না। অচেনা জায়গার package-ও না।

```bash
# 🟠 কোন কোন দোকান (repository) থেকে কিনছি
grep -rhE '^(deb|URIs)' /etc/apt/sources.list /etc/apt/sources.list.d/
# 🔴
dnf repolist

# এই package কোন দোকান থেকে?
apt policy nginx
```

নিরাপদ অভ্যাস:

| করুন | করবেন না |
|---|---|
| Distro-র নিজের repository আগে | ব্লগের লেখা দেখে অচেনা PPA |
| Vendor repo দিলে `Signed-By` key সহ | `[trusted=yes]` (signature পরীক্ষা বন্ধ!) |
| Script আগে নামিয়ে পড়ে তারপর চালান | `curl ... \| sudo bash` চোখ বুজে |

```bash
curl -fsSLo install.sh https://example.com/install.sh   # আগে নামান
less install.sh                                         # পড়ুন
sudo bash install.sh                                    # তারপর চালান
```

| curl option | মানে |
|---|---|
| `-f` | Server error দিলে ব্যর্থ হও (error পাতা save কোরো না) |
| `-sS` | চুপচাপ, কিন্তু error দেখাও |
| `-L` | Redirect অনুসরণ করো |
| `-o file` | এই নামে রাখো |

### Install করা file কেউ বদলেছে?

```bash
sudo apt install debsums && sudo debsums -cs    # 🟠 শুধু বদলে যাওয়া file
sudo rpm -Va | grep '^..5'                      # 🔴 5 = checksum আলাদা
```

`/etc`-এর config বদলানো স্বাভাবিক। `/usr/bin`-এর program বদলানো **ভয়ংকর**।

---

## 04.6 মেয়াদ শেষ OS

Update-ই না এলে সব পরামর্শ বৃথা। নিজের OS-এর শেষ তারিখ জানুন:

| OS | Security support (মোটামুটি) |
|---|---|
| Ubuntu 22.04 LTS | এপ্রিল ২০২৭ (Pro/ESM-এ আরও) |
| Ubuntu 24.04 LTS | ২০২৯ (Pro/ESM-এ আরও) |
| Ubuntu 26.04 LTS | ২০৩১ (Pro/ESM-এ আরও) |
| Debian 12 / 13 | প্রধান support-এর পর LTS, মোট প্রায় ৫ বছর |
| RHEL/Rocky/Alma 9 / 10 | ২০৩২ / ২০৩৫ |

```bash
pro security-status        # 🟠 Ubuntu: কোন package support-এর বাইরে
```

---

## 04.7 জরুরি bug-এর দিন কী করবেন?

খবরে এল "Linux-এ ভয়ংকর bug!" মাথা ঠান্ডা রেখে:

1. **CVE নম্বর** খুঁজুন।
2. আপনার distro-র পাতা দেখুন: `ubuntu.com/security/CVE-...`, `security-tracker.debian.org`, `access.redhat.com/security/cve/...`
3. **আমি আক্রান্ত?** `dpkg -l openssh-server` বা `rpm -q openssh-server`। ⚠️ Distro পুরনো version নম্বরেই ঠিক করা patch ঢোকায় (**backport**)। তাই "OpenSSH 9.6 দেখাচ্ছে, মানে দুর্বল" কথাটা ভুল হতে পারে; পুরো version (`1:9.6p1-3ubuntu13.x`) মেলান।
4. Patch আছে → update + restart/reboot।
5. Patch নেই → সাময়িক বাধা (firewall-এ বন্ধ, module blacklist), advisory যা বলে।

**উদাহরণ:** Copy Fail (CVE-2026-31431)। সমাধান: distro-র নতুন kernel + reboot। যারা সাথে সাথে পারেনি, তাদের জন্য পরামর্শ ছিল আক্রান্ত অংশটা (`algif_aead`) বন্ধ রাখা; কোন distro-তে কীভাবে, সেটা vendor-এর advisory দেখে।

---

## ✅ Checkpoint

- [ ] `update`, `upgrade`, `full-upgrade`-এর পার্থক্য
- [ ] স্বয়ংক্রিয় security update চালু ও পরীক্ষিত
- [ ] Update-এর পর restart/reboot কেন লাগে
- [ ] Backport কী, কেন version নম্বর দেখে ঘাবড়াব না
- [ ] `curl | bash`-এর বিপদ

## 🧪 Practice

1. `unattended-upgrade --dry-run --debug` চালিয়ে কোন package বসত দেখুন।
2. `debsums -cs` চালান। কিছু দেখালে কেন, খুঁজুন।
3. একটা সাম্প্রতিক CVE বেছে আপনার distro-র পাতায় "fixed in" version খুঁজে নিজের version-এর সাথে মেলান।
4. আপনার প্রতিটা server-এর OS ও মেয়াদ শেষের তারিখের একটা তালিকা বানান।

---

[⬅ পূর্ববর্তী: প্রথম স্বাস্থ্য পরীক্ষা](03-first-audit.md) | [Course home](README.md) | [পরবর্তী: User, Password ও sudo ➡](05-users-passwords-sudo.md)
