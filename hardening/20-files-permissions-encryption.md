# Module 20: File, Permission, Mount ও Encryption

[⬅ পূর্ববর্তী: Kernel Hardening](19-kernel-sysctl.md) | [Course home](README.md) | [পরবর্তী: SELinux ও AppArmor ➡](21-selinux-apparmor.md)

**Level:** Intermediate → Advanced · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 20.1 Permission এক মিনিটে

```
-rw-r-----  1 root  shadow  1024  /etc/shadow
│└┬┘└┬┘└┬┘    │      │
│ │  │  └ অন্য সবাই   : কিছু না
│ │  └ group shadow  : পড়া
│ └ মালিক root       : পড়া + লেখা
└ ধরন (- file, d folder, l link)
```

r=4, w=2, x=1। `640` = rw-, r--, ---। বিস্তারিত: [Linux course Module 09](../linux/09-permissions-acl.md)।

---

## 20.2 কার file কত হবে?

| File | Permission | কেন |
|---|---|---|
| `/etc/passwd` | 644 | সবাই পড়ে, root লেখে |
| `/etc/shadow` | 640 বা 000 | password-এর hash |
| `/etc/ssh/sshd_config` | 600 | |
| `/etc/ssh/ssh_host_*_key` | 600 | server-এর পরিচয় |
| `~/.ssh` | 700 | |
| `~/.ssh/authorized_keys` | 600 | |
| `.env`, password থাকা config | 600 বা 640 | ⭐ সবচেয়ে বেশি ভুল এখানে |

⚠️ সমস্যা সমাধানে `chmod -R 777` **কখনো নয়**। মানে "বাড়ির সব দরজা খুলে দিলাম, এখন আর তালা আটকাচ্ছে না!"

---

## 20.3 বিপজ্জনক file খোঁজা ⭐

```bash
# যে কেউ লিখতে পারে এমন file
sudo find / -xdev -type f -perm -0002 -ls 2>/dev/null
# যে কেউ লিখতে পারে, অথচ sticky bit নেই এমন folder
sudo find / -xdev -type d -perm -0002 ! -perm -1000 -ls 2>/dev/null
# SUID/SGID: যে চালায়, মালিকের ক্ষমতা পায়
sudo find / -xdev -type f -perm /6000 -ls 2>/dev/null
# মালিকহীন file
sudo find / -xdev \( -nouser -o -nogroup \) -ls 2>/dev/null
```

| অংশ | মানে |
|---|---|
| `-xdev` | অন্য disk/`/proc`-এ ঢুকো না |
| `-perm -0002` | "অন্য সবাই"-এর লেখার bit জ্বলছে |
| `! -perm -1000` | sticky bit **নেই** |
| `-perm /6000` | SUID (4000) **বা** SGID (2000) |

**SUID** = জাদুর জামা: পরলে কিছুক্ষণের জন্য মালিক (root) হয়ে যান। `passwd`, `sudo`-র লাগে। `/tmp` বা `/home`-এ SUID root file পেলে সেটা প্রায় নিশ্চিত backdoor।

একবার তালিকা বানিয়ে রাখুন, পরে মেলান:

```bash
sudo find / -xdev -type f -perm /6000 2>/dev/null | sort > /root/suid-baseline.txt
# এক মাস পর
sudo find / -xdev -type f -perm /6000 2>/dev/null | sort | diff /root/suid-baseline.txt -
```

---

## 20.4 `/tmp`-তে লাগাম: mount option

| Option | মানে |
|---|---|
| `nosuid` | এই disk-এ SUID জামা কাজ করবে না |
| `nodev` | এখানে device file চলবে না |
| `noexec` | এখান থেকে সরাসরি program চালানো যাবে না |

🟠 অনেক Debian 13 / Ubuntu ও 🔴 RHEL-এ `/tmp` tmpfs হিসেবে চালানো যায়:

```bash
sudo systemctl enable --now tmp.mount         # unit না থাকলে: /usr/share/systemd/tmp.mount কপি করুন
findmnt /tmp
```

`/etc/fstab`-এ চাইলে:

```
tmpfs  /tmp      tmpfs  rw,nosuid,nodev,noexec,size=2G,mode=1777  0 0
tmpfs  /dev/shm  tmpfs  rw,nosuid,nodev,noexec                    0 0
```

```bash
sudo findmnt --verify        # fstab-এর বানান পরীক্ষা ⭐ reboot-এর আগে
sudo mount -o remount /dev/shm
```

⚠️ `noexec /tmp`-এ কিছু installer ও `apt`-র কিছু script আটকায়। আর `bash /tmp/x.sh` তবু চলে। তাই এটা বাধা, দেয়াল নয়।

---

## 20.5 বদলানো যাবে না: chattr

```bash
sudo chattr +i /etc/resolv.conf      # immutable: root-ও বদলাতে পারবে না (আগে -i দিতে হবে)
sudo chattr +a /var/log/myapp.log    # append only: শুধু শেষে যোগ
lsattr /etc/resolv.conf
```

ভুলে গেলে নিজেই পাগল হবেন ("root হয়েও লেখা যাচ্ছে না!")। খাতায় লিখে রাখুন। Log-এ `+a` দিলে logrotate ভাঙে।

---

## 20.6 Default permission: umask

`umask 027` মানে নতুন file `640`, নতুন folder `750`: অন্য কেউ কিছু দেখবে না। `/etc/login.defs`-এ `UMASK 027`।

---

## 20.7 Secret কোথায় রাখব?

| ❌ | ✅ |
|---|---|
| Git-এ password | `.gitignore` + secret manager |
| Command line-এ `mysql -pSecret` (`ps`-এ সবাই দেখে) | `~/.my.cnf` (600) |
| Script-এর ভেতরে | systemd credential |

**systemd credential** (সুন্দর ও সহজ):

```bash
sudo mkdir -p /etc/credstore.encrypted
sudo systemd-ask-password -n | sudo systemd-creds encrypt --name=dbpass - /etc/credstore.encrypted/dbpass
```

```ini
[Service]
LoadCredentialEncrypted=dbpass:/etc/credstore.encrypted/dbpass
# app পড়বে: $CREDENTIALS_DIRECTORY/dbpass
```

Git-এ ভুলে password গেলে: **password বদলান**। শুধু commit মুছলে হবে না, bot মিনিটে তুলে নেয়।

---

## 20.8 Disk encryption (LUKS)

কেউ disk খুলে নিয়ে গেলে, বা বাতিল disk বিক্রি হলে:

```bash
sudo cryptsetup luksFormat /dev/sdb        # ⚠️ sdb-র সব মুছে যাবে! lsblk দিয়ে তিনবার দেখুন
sudo cryptsetup open /dev/sdb secure
sudo mkfs.ext4 /dev/mapper/secure
sudo mount /dev/mapper/secure /data
sudo cryptsetup luksHeaderBackup /dev/sdb --header-backup-file luks-header.img   # অন্য জায়গায় রাখুন
```

⭐ মনে রাখুন: LUKS বাঁচায় **বন্ধ** machine-এর চুরি থেকে। চলন্ত server hack হলে disk তো খোলাই। দূরের server boot-এ passphrase চায়, তার জন্য TPM2 (`systemd-cryptenroll --tpm2-device=auto`) বা Clevis/Tang।

---

## ✅ Checkpoint

- [ ] 777 কেন কখনো নয়
- [ ] SUID খোঁজা ও baseline
- [ ] nosuid, nodev, noexec
- [ ] Secret রাখার সঠিক জায়গা
- [ ] LUKS কী থেকে বাঁচায়, কী থেকে নয়

## 🧪 Practice

1. 20.3-এর চার খোঁজ চালান; প্রতিটা অস্বাভাবিক ফলের ব্যাখ্যা লিখুন।
2. VM-এ একটা ছোট extra disk যোগ করে LUKS বানান, reboot-এর পর হাতে খুলুন।
3. `chattr +i` দিয়ে একটা file-এ root হয়েও লেখার চেষ্টা করুন।

---

[⬅ পূর্ববর্তী: Kernel Hardening](19-kernel-sysctl.md) | [Course home](README.md) | [পরবর্তী: SELinux ও AppArmor ➡](21-selinux-apparmor.md)
