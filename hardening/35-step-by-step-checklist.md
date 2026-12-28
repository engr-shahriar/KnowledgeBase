# Module 35: Master Checklist: নতুন Server, শূন্য থেকে শক্ত

[⬅ পূর্ববর্তী: Incident Response](34-incident-response.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting Playbook ও Cheatsheet ➡](36-troubleshooting-cheatsheet.md)

**Level:** সব level · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ ⭐

---

## 35.1 কীভাবে ব্যবহার করবেন

এটা পুরো course-এর নির্যাস। প্রতিটা নতুন server-এ **উপর থেকে নিচে**: 🔍 আগে দেখুন → 🔧 প্রয়োগ → ✅ প্রমাণ। একটা ধাপের প্রমাণ না পেলে পরেরটায় যাবেন না।

উদাহরণ Ubuntu/Debian; 🔴 RHEL-এর পার্থক্য প্রতিটা module-এ। `rahim` ও `198.51.100.10`-এর জায়গায় নিজেরটা।

---

## 35.2 ধাপ ০: নিরাপত্তা জাল (১০ মিনিট)

- [ ] Snapshot নেওয়া
- [ ] Web console দিয়ে login পরীক্ষিত
- [ ] `sudo bash audit.sh | tee before.txt`
- [ ] এই server-এর কাজ ও দরকারি port লেখা (Module 01)

## 35.3 ধাপ ১: Update (Module 04)

```bash
apt list --upgradable                                            # 🔍
sudo apt update && sudo apt full-upgrade -y                      # 🔧
sudo apt install -y unattended-upgrades && sudo dpkg-reconfigure -plow unattended-upgrades
[ -e /var/run/reboot-required ] && sudo reboot
sudo unattended-upgrade --dry-run --debug | tail -3              # ✅
```

## 35.4 ধাপ ২: নিজের user ও key (Module 05, 06)

```bash
sudo adduser rahim && sudo usermod -aG sudo rahim                # 🔧
sudo groupadd -f sshusers && sudo usermod -aG sshusers rahim
# laptop থেকে:
ssh-copy-id -i ~/.ssh/id_ed25519.pub rahim@SERVER
ssh -t rahim@SERVER 'id && sudo -v && echo OK'                   # ✅ (-t = sudo password লেখার জন্য terminal)
```

## 35.5 ধাপ ৩: SSH (Module 06)

```bash
sudo cp conf/00-hardening-sshd.conf /etc/ssh/sshd_config.d/00-hardening.conf   # 🔧
sudo sshd -t && sudo systemctl reload ssh
sudo sshd -T | grep -E '^(permitrootlogin|passwordauthentication|allowgroups)' # ✅
ssh rahim@SERVER                                                 # ✅ নতুন terminal!
ssh -o PubkeyAuthentication=no rahim@SERVER                      # ✅ Permission denied
```

## 35.6 ধাপ ৪: Firewall (Module 08 বা 16)

```bash
sudo ss -tulpn                                                   # 🔍
sudo ufw default deny incoming && sudo ufw default allow outgoing
sudo ufw allow from 198.51.100.10 to any port 22 proto tcp comment 'office ssh'
sudo ufw allow 80,443/tcp comment 'web'
sudo ufw enable
nmap -Pn -p- SERVER                                              # ✅ বাইরের machine থেকে
```

- [ ] কোন firewall নেব ঠিক করেছি (Module 19), বাকিগুলো বন্ধ
- [ ] Save/enable করা (Module 18): iptables বা ipset হলে `sudo netfilter-persistent save`
- [ ] IPv6 থেকেও scan
- [ ] Cloud security group-ও একই রকম
- [ ] Docker থাকলে publish `127.0.0.1:`-এ

## 35.7 ধাপ ৫: অপ্রয়োজনীয় সব বাদ (Module 22)

```bash
systemctl list-unit-files --type=service --state=enabled         # 🔍
sudo systemctl disable --now NAME.service NAME.socket            # 🔧 একটা একটা করে
sudo ss -tulpn                                                   # ✅ প্রতিটা লাইনের কারণ জানি
```

## 35.8 ধাপ ৬: Kernel (Module 23)

```bash
sudo cp conf/99-hardening-sysctl.conf /etc/sysctl.d/             # 🔧
sudo sysctl --system 2>&1 | grep -iE 'error|cannot'
sysctl net.ipv4.conf.all.rp_filter kernel.kptr_restrict          # ✅
```

## 35.9 ধাপ ৭: Brute-force পাহারা (Module 21)

```bash
sudo apt install -y fail2ban
sudo cp conf/jail.local /etc/fail2ban/jail.local                 # 🔧 ignoreip ও banaction ঠিক করুন
sudo fail2ban-client -t && sudo systemctl restart fail2ban
sudo fail2ban-client status sshd                                 # ✅
```

## 35.10 ধাপ ৮: File ও mount (Module 24)

```bash
sudo find / -xdev -type f -perm /6000 2>/dev/null | sort | sudo tee /root/suid-baseline.txt
sudo find / -xdev -type d -perm -0002 ! -perm -1000 2>/dev/null  # ✅ কিছু আসা উচিত নয়
findmnt -no OPTIONS /tmp                                         # ✅ nosuid,nodev
```

- [ ] `.env` ও secret file 600

## 35.11 ধাপ ৯: App ও ঘরের তালা (Module 22, 25, 26, 28)

- [ ] `aa-status` / `getenforce` চালু
- [ ] App নিজের nologin user-এ, `systemd-analyze security` ৫-এর নিচে
- [ ] DB শুধু 127.0.0.1/private IP, app user-এর ক্ষমতা সীমিত
- [ ] HTTPS, HSTS, login-এ rate limit, `.git`/`.env` বন্ধ
- [ ] Admin panel VPN-এর পেছনে

## 35.12 ধাপ ১০: CCTV (Module 29, 30)

```bash
sudo apt install -y auditd aide chrony
sudo cp conf/hardening.rules /etc/audit/rules.d/ && sudo augenrules --load
sudo auditctl -l | wc -l                                         # ✅ ০ নয়
sudo aideinit && sudo cp /var/lib/aide/aide.db.new /var/lib/aide/aide.db
```

- [ ] Log অন্য machine-এ যাচ্ছে
- [ ] Login alert আসে

## 35.13 ধাপ ১১: Backup (Module 32)

- [ ] Backup চলেছে, একটা কপি মোছা যায় না এমন জায়গায়
- [ ] **Restore করে দেখা হয়েছে** ✅

## 35.14 ধাপ ১২: শেষ প্রমাণ

```bash
sudo reboot
# ফিরে এসে
sudo bash audit.sh | tee after.txt
diff before.txt after.txt
sudo lynis audit system --quick
```

- [ ] Reboot-এর পর firewall, app, fail2ban সব নিজে উঠেছে
- [ ] বাইরে থেকে `nmap` আবার
- [ ] Snapshot: `hardened`
- [ ] পুরো বদলের তালিকা Git/নোটে

---

## 35.15 নিয়মিত রুটিন ⭐

| কখন | কাজ |
|---|---|
| **প্রতিদিন** (৫ মিনিট) | Alert, backup সফল?, disk |
| **সপ্তাহে** | `audit.sh`, নতুন listening port, fail2ban তালিকা, reboot বাকি? |
| **মাসে** | বাইরে থেকে পূর্ণ `nmap` (IPv4+IPv6), AIDE report, অব্যবহৃত firewall নিয়ম |
| **৩ মাসে** | User/sudo/key পর্যালোচনা, restore মহড়া, incident মহড়া |
| **বছরে** | OS মেয়াদ, CIS পুনঃপরীক্ষা, বাইরের কাউকে দিয়ে pentest |

---

## 35.16 সময় মাত্র ৩০ মিনিট?

তাহলে এই পাঁচটা, এই ক্রমে; এগুলোই বেশিরভাগ স্বয়ংক্রিয় হামলা থামায়:

1. Update + স্বয়ংক্রিয় update
2. SSH key, password বন্ধ
3. Firewall default deny
4. Database ও admin panel ভেতরে
5. Backup, server-এর বাইরে

---

## ✅ Checkpoint

- [ ] ধাপ ০–১২ একটা VM-এ সম্পূর্ণ
- [ ] `before.txt` ও `after.txt`-এর পার্থক্য ব্যাখ্যা করতে পারি

## 🧪 Practice

1. নতুন VM-এ ঘড়ি ধরে পুরো checklist। পরের সপ্তাহে আবার, অর্ধেক সময়ে।
2. তারপর একই কাজ Ansible দিয়ে (Module 33)।

---

[⬅ পূর্ববর্তী: Incident Response](34-incident-response.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting Playbook ও Cheatsheet ➡](36-troubleshooting-cheatsheet.md)
