# Module 29: Logging ও auditd: CCTV বসানো

[⬅ পূর্ববর্তী: Container Hardening](28-container-hardening.md) | [Course home](README.md) | [পরবর্তী: File Integrity, Rootkit ও Wazuh ➡](30-integrity-malware-wazuh.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 29.1 Log ছাড়া আপনি অন্ধ

চুরি হয়েছে, CCTV নেই: কে, কখন, কোন দরজা দিয়ে, কী নিয়েছে, কিছুই জানা যাবে না।

| প্রশ্ন | কোথায় উত্তর |
|---|---|
| কে login করল? | `journalctl -u ssh`, `/var/log/auth.log` (🔴 `/var/log/secure`) |
| কে sudo করল? | `journalctl _COMM=sudo` |
| কোন packet আটকাল? | `journalctl -k -g 'DROP\|UFW BLOCK'` |
| কে `/etc/passwd` বদলাল? | **auditd** |
| Website-এ কী হলো? | `/var/log/nginx/access.log` |

---

## 29.2 Journal যেন হারিয়ে না যায়

`/etc/systemd/journald.conf.d/keep.conf`:

```ini
[Journal]
Storage=persistent
SystemMaxUse=2G
MaxRetentionSec=90day
```

| লাইন | মানে |
|---|---|
| `Storage=persistent` | disk-এ রাখো, reboot-এ মুছবে না |
| `SystemMaxUse=2G` | ২ GB-র বেশি নয় |
| `MaxRetentionSec` | ৯০ দিন পর মোছো |

```bash
sudo systemctl restart systemd-journald
journalctl --disk-usage
```

কাজের কয়েকটা খোঁজ:

```bash
sudo journalctl _COMM=sudo --since today | grep COMMAND
sudo journalctl -u ssh -g 'Accepted' --since '7 days ago'
sudo journalctl -p err -b                      # এই boot-এর সব error
```

---

## 29.3 auditd: kernel-এর ডায়েরি ⭐

সাধারণ log program নিজে লেখে (মিথ্যা বলতে পারে)। auditd লেখে **kernel**: কে কোন file ছুঁল, কোন command চালাল।

```bash
sudo apt install auditd audispd-plugins       # 🔴 আগে থেকেই আছে
sudo cp conf/hardening.rules /etc/audit/rules.d/hardening.rules
sudo augenrules --load
sudo auditctl -l
```

একটা নিয়ম ভেঙে:

```
-a always,exit  -F arch=b64  -F path=/etc/passwd  -F perm=wa  -F key=identity
│                │             │                    │           └─ নাম, পরে খুঁজতে
│                │             │                    └─ w = লেখা, a = মালিক/permission বদল
│                │             └─ কোন file
│                └─ 64-bit program
└─ কাজ শেষে সবসময় লেখো
```

| আমাদের file-এর নিয়ম | কী ধরে |
|---|---|
| `identity` | user/password file বদল |
| `sudoers`, `sshd_config` | ক্ষমতা ও SSH config বদল |
| `cron`, `systemd` | hacker যেখানে নিজেকে লুকিয়ে রেখে যায় |
| `root_cmd` | সাধারণ user root হয়ে যা চালায় |
| `modules` | kernel module ঢোকানো |

💡 পুরনো tutorial-এর `-w /etc/passwd -p wa -k identity`-ও একই কাজ করে; নতুন লেখার ধরনটা দ্রুততর। `path=`-এর file না থাকলে নিয়মটা load হয় না, `augenrules --load`-এর output দেখুন।

---

## 29.4 ডায়েরি পড়া

```bash
sudo ausearch -k identity -i --start today
sudo ausearch -k root_cmd -i -ts recent
sudo aureport --summary
sudo aureport -au --failed          # ব্যর্থ login
sudo aureport -x --summary          # কোন program কতবার
```

| Option | মানে |
|---|---|
| `-k identity` | key দিয়ে খোঁজো |
| `-i` | সংখ্যাকে মানুষের ভাষায় (uid 1000 → rahim) |
| `-ts recent` | গত ১০ মিনিট |

⭐ জাদু শব্দ **`auid`** (audit uid): করিম login করে `sudo su -` দিয়ে root হলেও `auid=karim` থেকে যায়। "root করেছে" বলে পার পাওয়া যায় না।

নিয়ম পাকা হলে শেষে `-e 2` যোগ করুন: reboot ছাড়া কেউ (root-ও) audit নিয়ম বদলাতে পারবে না।

---

## 29.5 Log বাইরে পাঠান ⭐⭐

Hacker root পেলে প্রথমেই CCTV-র ফুটেজ মোছে। তাই log সাথে সাথে **অন্য machine**-এ:

**rsyslog + TLS, client:** (`sudo apt install rsyslog rsyslog-gnutls`)

```
# /etc/rsyslog.d/90-remote.conf
global(DefaultNetstreamDriverCAFile="/etc/ssl/certs/log-ca.pem")
action(type="omfwd" target="logs.example.com" port="6514" protocol="tcp"
       StreamDriver="gtls" StreamDriverMode="1" StreamDriverAuthMode="x509/name"
       StreamDriverPermittedPeers="logs.example.com"
       queue.type="LinkedList" queue.filename="fwd" queue.maxDiskSpace="1g"
       queue.saveOnShutdown="on" action.resumeRetryCount="-1")
```

`queue.*`: log server কিছুক্ষণ মরলে disk-এ জমাও, পরে পাঠাও।

```bash
sudo rsyslogd -N1 && sudo systemctl restart rsyslog
logger "remote log test"            # ওপাশে এল?
```

| বিকল্প | কখন |
|---|---|
| Grafana Loki + Alloy | হালকা, Grafana থাকলে |
| Wazuh | Log + হামলা শনাক্ত (Module 30) |
| Cloud (CloudWatch ইত্যাদি) | Cloud server |

---

## 29.6 দেখার অভ্যাস না থাকলে CCTV বৃথা

যে ৭টা ঘটনায় **সাথে সাথে** জানতে চান:

1. নতুন IP/দেশ থেকে সফল SSH login
2. নতুন user বা sudo group-এ বদল
3. `sshd_config`, sudoers, firewall বদল
4. নতুন listening port
5. নতুন cron / systemd service
6. fail2ban `recidive`
7. **Log আসা বন্ধ হওয়া** (নীরবতাও alarm!)

সবচেয়ে সহজ শুরু, login হলেই বার্তা:

```bash
# /usr/local/bin/login-alert.sh   (chmod 755, মালিক root)
#!/bin/sh
[ "$PAM_TYPE" = open_session ] || exit 0
curl -fsS -m 5 --data-urlencode "text=SSH login: $PAM_USER from $PAM_RHOST on $(hostname)" \
  "https://আপনার-webhook" >/dev/null 2>&1 &
exit 0
```

`/etc/pam.d/sshd`-এর শেষে: `session optional pam_exec.so /usr/local/bin/login-alert.sh`। `optional` মানে script ব্যর্থ হলেও login আটকাবে না ⭐।

---

## 29.7 ঘড়ি ঠিক তো?

পাঁচ server-এর ঘড়ি পাঁচ রকম হলে ঘটনার ক্রম মেলানো অসম্ভব।

```bash
timedatectl
chronyc tracking
```

Ubuntu 26.04-এ chrony default এবং NTS (সিলমোহর দেওয়া সময়) ব্যবহার করে। অন্যখানে: `sudo apt install chrony`। সব server UTC-তে রাখুন।

---

## ✅ Checkpoint

- [ ] Journal disk-এ, সীমাসহ
- [ ] auditd নিয়ম ভেঙে বলা
- [ ] `auid` কেন গুরুত্বপূর্ণ
- [ ] Log অন্য machine-এ যাচ্ছে, প্রমাণসহ
- [ ] ৭ alarm-এর তালিকা

## 🧪 Practice

1. `sudo useradd testuser` দিয়ে `ausearch -k identity -i`-তে নিজেকে ধরুন। `auid` কী দেখায়?
2. দুই VM-এ rsyslog পাঠান, তারপর প্রথমটার log মুছে দ্বিতীয়টায় প্রমাণ খুঁজুন।
3. `login-alert.sh` বসান (আগে root shell একটা খোলা রেখে)।

---

[⬅ পূর্ববর্তী: Container Hardening](28-container-hardening.md) | [Course home](README.md) | [পরবর্তী: File Integrity, Rootkit ও Wazuh ➡](30-integrity-malware-wazuh.md)
