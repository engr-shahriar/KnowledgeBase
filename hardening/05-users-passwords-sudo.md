# Module 05: User, Password ও sudo: কার হাতে কোন চাবি

[⬅ পূর্ববর্তী: Update ও Package নিরাপত্তা](04-updates-and-packages.md) | [Course home](README.md) | [পরবর্তী: SSH Hardening ➡](06-ssh-hardening.md)

**Level:** Beginner · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 05.1 root দিয়ে কাজ করবেন না কেন?

`root` হলো বাড়ির মালিক, যে দেয়ালও ভাঙতে পারে। root হয়ে একটা ভুল `rm` মানে পুরো বাড়ি শেষ। তার উপর সবাই জানে user-এর নাম "root", hacker-কে শুধু password আন্দাজ করতে হয়।

তাই: **নিজের নামে সাধারণ user, দরকারের সময় `sudo`।** এতে log-এও লেখা থাকে কে কী করেছে।

---

## 05.2 নিজের admin user বানানো

🟠 **Debian/Ubuntu**

```bash
sudo adduser rahim                    # প্রশ্ন করে করে user বানায়
sudo usermod -aG sudo rahim           # sudo group-এ যোগ
```

🔴 **RHEL**

```bash
sudo useradd -m -s /bin/bash rahim
sudo passwd rahim
sudo usermod -aG wheel rahim
```

| অংশ | মানে |
|---|---|
| `usermod` | user-এর সেটিং বদলাও |
| `-a` | append: আগের group রেখে যোগ করো ⚠️ |
| `-G sudo` | কোন group |

⚠️ `-a` ভুলে শুধু `-G` দিলে user বাকি সব group থেকে **বাদ পড়ে**, sudo-ও হারাতে পারে।

পরীক্ষা (নতুন terminal-এ, পুরনোটা খোলা রেখে):

```bash
su - rahim
sudo whoami        # root দেখালে সফল
```

---

## 05.3 শক্ত password: লম্বা > জটিল

`P@ssw0rd1` কম্পিউটার মুহূর্তে ভাঙে। `নৌকা-চশমা-মেঘ-সাইকেল`-এর মতো ৪–৫টা এলোমেলো শব্দের **passphrase** ভাঙা অনেক কঠিন, মনে রাখা সহজ। (Server-এ ইংরেজি অক্ষরে লিখুন, keyboard সমস্যা এড়াতে।) আরও ভালো: password manager।

নিয়ম বাধ্যতামূলক করা:

```bash
sudo apt install libpam-pwquality      # 🟠 (🔴 আগে থেকেই থাকে)
sudo nano /etc/security/pwquality.conf
```

```ini
minlen = 14          # অন্তত ১৪ অক্ষর
minclass = 2         # অন্তত ২ ধরনের অক্ষর (ছোট, বড়, সংখ্যা, চিহ্ন)
maxrepeat = 3        # aaaa চলবে না
usercheck = 1        # password-এ নিজের নাম চলবে না
dictcheck = 1        # অভিধানের সহজ শব্দ নয়
enforce_for_root     # root-এর জন্যও
```

💡 আধুনিক পরামর্শ (NIST SP 800-63B): প্রতি ৯০ দিনে জোর করে password বদলাতে বলবেন না। মানুষ তখন `Dhaka2026!` থেকে `Dhaka2027!` করে। ফাঁস হলে বা সন্দেহ হলে বদলান। (তবে আপনার প্রতিষ্ঠানের compliance নিয়ম আলাদা হলে সেটা মানুন।)

---

## 05.4 বারবার ভুল করলে তালা (faillock)

ATM-এ তিনবার ভুল PIN দিলে card আটকে যায়। একই ব্যাপার।

`/etc/security/faillock.conf`:

```ini
deny = 5              # ৫ বার ভুলে তালা
fail_interval = 900   # ১৫ মিনিটের মধ্যে
unlock_time = 900     # ১৫ মিনিট পর নিজে খোলে
```

চালু করা:

```bash
# 🔴 RHEL
sudo authselect enable-feature with-faillock

# দেখা ও খোলা (দুই পরিবারেই)
sudo faillock --user rahim
sudo faillock --user rahim --reset
```

🟠 Debian/Ubuntu-তে `pam_faillock` আলাদা করে PAM-এ যোগ করতে হয়। ⚠️ PAM file ভুল হলে **কেউই** login করতে পারে না। তাই: root shell একটা খোলা রাখুন, VM-এ আগে পরীক্ষা করুন। শুধু SSH key ব্যবহার করলে আর fail2ban থাকলে (Module 17) অনেক server-এ এটা না করলেও চলে।

⚠️ `unlock_time = 0` (চিরকাল তালা) দেবেন না। Hacker ইচ্ছা করে ভুল password দিয়ে আপনাকেই বের করে রাখবে।

---

## 05.5 sudo: যতটুকু দরকার ততটুকু ⭐

**সবসময়** `visudo` দিয়ে edit করুন। এটা save-এর আগে বানান পরীক্ষা করে। ভুল sudoers = কেউ sudo পারবে না।

```bash
sudo visudo -f /etc/sudoers.d/webteam
```

```
karim   web1 = (root)  /usr/bin/systemctl restart nginx, /usr/bin/systemctl status nginx
│       │      │       └─ শুধু এই command গুলো, পুরো path সহ
│       │      └─ কার পরিচয়ে
│       └─ কোন machine-এ (ALL = সব)
└─ কে (%group হলে পুরো group)
```

```bash
sudo visudo -c              # সব sudoers file ঠিক আছে?
sudo -l                     # আমি কী কী পারি
sudo -l -U karim            # করিম কী কী পারে
```

### ফাঁদ: নিরীহ command, পুরো root ⚠️

```
karim ALL=(root) /usr/bin/vim /etc/nginx/nginx.conf     # বিপদ!
```

vim-এর ভেতরে `:!bash` লিখলেই root shell! `less`, `find`, `awk`, `python`, `tar`, `systemctl` (pager দিয়ে) সবার এমন পথ আছে। [GTFOBins](https://gtfobins.github.io/) site-এ তালিকা দেখুন। File edit করতে দিতে চাইলে:

```
karim ALL=(root) sudoedit /etc/nginx/nginx.conf         # editor করিমের পরিচয়ে চলে ✅
```

`systemctl`-এর pager-এর পথ বন্ধ করতে command-এ `--no-pager` সহ হুবহু লিখে দিন।

### দরকারি Defaults

```
Defaults  use_pty                        # আড়ালে process রেখে যাওয়া কঠিন
Defaults  timestamp_timeout=5            # ৫ মিনিট পর আবার password
Defaults  logfile="/var/log/sudo.log"    # আলাদা log
```

💡 **Ubuntu 26.04:** default `sudo` এখন Rust-এ লেখা **sudo-rs**। পুরনোটা `sudo.ws` নামে আছে। সাধারণ নিয়ম একই, কিন্তু সব `Defaults` সমর্থন করে না; তাই `visudo -c` চালিয়ে দেখুন।

---

## 05.6 root-এর দরজা বন্ধ ও পুরনো user সরানো

```bash
sudo passwd -l root                  # root-এর password login বন্ধ (sudo চলবে)
sudo passwd -S root                  # অবস্থা: L = locked
```

⚠️ আগে নিশ্চিত হোন আপনার নিজের user-এর `sudo` কাজ করছে।

কর্মী চাকরি ছাড়লে সেই দিনই:

```bash
sudo usermod -L -e 1 karim           # -L password তালা, -e 1 account মেয়াদ শেষ (1970!)
sudo pkill -KILL -u karim            # চলমান session শেষ
sudo rm /etc/sudoers.d/karim         # বিশেষ ক্ষমতা থাকলে
sudo crontab -l -u karim             # রেখে যাওয়া cron আছে?
sudo find / -xdev -user karim -ls    # কোন কোন file তার
```

⚠️ শুধু `usermod -L` যথেষ্ট **নয়**: SSH key দিয়ে তখনও ঢোকা যায়! তাই `-e 1` লাগে।

---

## 05.7 Service-এর জন্য আলাদা user

প্রতিটা program-এর নিজের user, login নিষেধ:

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin myapp
```

| অংশ | মানে |
|---|---|
| `--system` | মানুষ নয়, program-এর account |
| `--no-create-home` | /home লাগবে না |
| `--shell .../nologin` | login করা যাবে না |

App hack হলেও hacker শুধু `myapp`-এর জিনিস পাবে, পুরো বাড়ি নয়।

---

## 05.8 দুই তালা: 2FA

Password (যা জানেন) + phone-এর code (যা আছে):

```bash
sudo apt install libpam-google-authenticator
google-authenticator -t -d -f -r 3 -R 30 -w 3
```

| Option | মানে |
|---|---|
| `-t` | সময়ভিত্তিক code (TOTP) |
| `-d` | একই code দুবার নয় |
| `-f` | প্রশ্ন ছাড়া file লেখো |
| `-r 3 -R 30` | ৩০ সেকেন্ডে সর্বোচ্চ ৩ চেষ্টা |
| `-w 3` | ঘড়ির সামান্য গরমিল মেনে নাও |

QR code phone app-এ scan করুন, **emergency code কাগজে লিখে রাখুন**। SSH-এর সাথে জোড়া Module 06-এ। আরও সহজ ও শক্ত বিকল্প: YubiKey-র মতো hardware key (`ed25519-sk`)।

---

## ✅ Checkpoint

- [ ] নিজের admin user আছে, sudo পরীক্ষিত
- [ ] `usermod -aG`-তে `-a` কেন জরুরি
- [ ] sudo-তে vim দেওয়া কেন বিপদ
- [ ] শুধু password lock করলে কেন যথেষ্ট নয়
- [ ] Service-এর জন্য nologin user

## 🧪 Practice

1. `karim` user বানান, যে শুধু `systemctl restart nginx` পারে, আর কিছু নয়। `sudo -l -U karim` দিয়ে যাচাই করুন।
2. VM-এ ইচ্ছা করে sudo-তে `less` দিয়ে, ভেতর থেকে `!bash` লিখে root হয়ে দেখুন। তারপর নিয়মটা মুছুন।
3. `pwquality.conf` বদলে সাধারণ user হয়ে `passwd` চালিয়ে দুর্বল password দেওয়ার চেষ্টা করুন।
4. "কর্মী বিদায়" checklist-টা নিজের প্রতিষ্ঠানের মতো করে লিখুন।

---

[⬅ পূর্ববর্তী: Update ও Package নিরাপত্তা](04-updates-and-packages.md) | [Course home](README.md) | [পরবর্তী: SSH Hardening ➡](06-ssh-hardening.md)
