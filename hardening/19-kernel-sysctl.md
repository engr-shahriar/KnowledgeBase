# Module 19: Kernel Hardening: sysctl-এর প্রতিটা বোতাম

[⬅ পূর্ববর্তী: Service কমানো ও systemd Sandbox](18-services-systemd-sandbox.md) | [Course home](README.md) | [পরবর্তী: File, Permission, Mount ও Encryption ➡](20-files-permissions-encryption.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 19.1 sysctl কী?

Linux kernel একটা বিশাল machine, গায়ে হাজারখানেক বোতাম। **sysctl** দিয়ে চলন্ত অবস্থায় বোতাম ঘোরানো যায়।

```bash
sysctl net.ipv4.tcp_syncookies              # এখন কত?
cat /proc/sys/net/ipv4/tcp_syncookies       # একই কথা, file হিসেবে
sudo sysctl -w net.ipv4.tcp_syncookies=1    # এখনই বদলাও (reboot-এ হারাবে)
```

স্থায়ী করতে file:

```bash
sudo cp conf/99-hardening-sysctl.conf /etc/sysctl.d/99-hardening.conf
sudo sysctl --system                        # সব file আবার পড়ো
```

File নাম-অনুসারে পড়া হয়, **শেষেরটা জেতে** (sshd-র উল্টো!), তাই `99-`।

---

## 19.2 Network-এর বোতাম

| বোতাম | মান | কেন |
|---|---|---|
| `net.ipv4.tcp_syncookies` | 1 | SYN flood-এ খাতা ভরে গেলেও আসল মানুষ ঢুকতে পারে |
| `net.ipv4.conf.all.rp_filter` | 1 | "এই ঠিকানা থেকে কি এই রাস্তায় আসার কথা?" না হলে ফেলে দাও (জাল IP) |
| `net.ipv4.conf.all.accept_redirects` | 0 | কেউ এসে "রাস্তা বদলাও" বললে শুনবে না |
| `net.ipv4.conf.all.secure_redirects` | 0 | "আমি gateway" বললেও না |
| `net.ipv4.conf.all.send_redirects` | 0 | নিজেও রাস্তা বলবে না (router নই) |
| `net.ipv4.conf.all.accept_source_route` | 0 | Packet নিজে রাস্তা ঠিক করতে পারবে না |
| `net.ipv4.conf.all.log_martians` | 1 | "মঙ্গল গ্রহের" ঠিকানা এলে লিখে রাখো |
| `net.ipv4.icmp_echo_ignore_broadcasts` | 1 | এক ping-এ পুরো পাড়া উত্তর দেবে না |
| `net.ipv6.conf.all.accept_redirects` | 0 | IPv6-এও একই |

`all` আর `default`: `all` = সব interface, `default` = পরে জন্মানো interface। দুটোই দিন।

⚠️ **যেখানে সাবধান:**
- একাধিক ISP, VPN বা Kubernetes থাকলে `rp_filter=1` ভালো packet-ও ফেলতে পারে; তখন `2` (ঢিলা)।
- Docker, VPN, router-এ `net.ipv4.ip_forward=1` লাগে; ব্লগ দেখে ০ করবেন না।
- IPv6 ব্যবহার করলে `accept_ra=0` অন্ধভাবে দেবেন না; অনেক cloud-এ ঠিকানাই RA দিয়ে আসে।

---

## 19.3 Kernel-এর নিজের সুরক্ষা

| বোতাম | মান | কেন |
|---|---|---|
| `kernel.randomize_va_space` | 2 | প্রতিবার memory-র আসবাব এলোমেলো: exploit আন্দাজ করতে পারে না (ASLR) |
| `kernel.kptr_restrict` | 2 | kernel-এর ভেতরের ঠিকানা লুকাও |
| `kernel.dmesg_restrict` | 1 | সাধারণ user kernel log পড়বে না |
| `kernel.unprivileged_bpf_disabled` | 1 | সাধারণ user kernel-এ ছোট program ঢোকাবে না (1 একবার দিলে reboot ছাড়া বদলায় না; 2 = root বদলাতে পারে) |
| `net.core.bpf_jit_harden` | 2 | BPF-এর কৌশলী আক্রমণ কঠিন করো |
| `kernel.yama.ptrace_scope` | 1 | এক program আরেকটার মাথার ভেতর উঁকি দেবে না |
| `kernel.sysrq` | 0 | keyboard-এর জাদু-চাবি বন্ধ |
| `fs.protected_symlinks`, `hardlinks` | 1 | `/tmp`-তে ফাঁদ পাতা link অনুসরণ নয় |
| `fs.protected_fifos`, `regular` | 2 | একই ফাঁদ, অন্য ধরনের file |
| `fs.suid_dumpable` | 0 | SUID program ভেঙে পড়লে memory-র কপি (password থাকতে পারে) রাখবে না |

💡 `kernel.yama.*` না পেলে আপনার kernel-এ Yama নেই, সমস্যা নয়।

`dmesg_restrict=1`-এর পর সাধারণ user `dmesg` পাবে না, `sudo dmesg` লাগবে।

---

## 19.4 অপ্রয়োজনীয় kernel module বন্ধ

বিরল protocol-এর module-এ বারবার bug বেরোয়, অথচ আপনার লাগেই না:

```bash
# /etc/modprobe.d/hardening.conf
install dccp /bin/false
install sctp /bin/false
install rds /bin/false
install tipc /bin/false
install cramfs /bin/false
install usb-storage /bin/false     # ⚠️ USB disk লাগলে দেবেন না
```

`install X /bin/false` মানে: "X চাইলে, আসলটা না এনে /bin/false চালাও", মানে ব্যর্থ হও। শুধু `blacklist X` লিখলে নাম ধরে ডাকলে তবু ঢোকে।

```bash
sudo modprobe -n -v dccp        # -n = শুধু দেখাও: install /bin/false
lsmod | head                    # এখন কী কী ঢোকানো আছে
```

⚠️ `sctp` টেলিকমে লাগে। না জেনে বন্ধ নয়।

---

## 19.5 Lockdown ও Secure Boot

**Secure Boot** = boot-এর প্রতিটা ধাপে সিলমোহর পরীক্ষা। চালু থাকলে kernel **lockdown**-ও সাধারণত চালু হয়: root-ও চলন্ত kernel-এর গায়ে হাত দিতে পারে না।

```bash
mokutil --sb-state                       # SecureBoot enabled?
cat /sys/kernel/security/lockdown        # none [integrity] confidentiality
```

নিজের বানানো module (যেমন NVIDIA, কিছু VPN) signature ছাড়া ঢুকবে না, মনে রাখুন।

---

## 19.6 প্রয়োগের পর

```bash
sudo sysctl --system 2>&1 | grep -iE 'error|cannot|invalid'
sudo bash audit.sh | sed -n '/== 5/,/== 6/p'
```

Website, VPN, Docker চলছে তো? তারপর একদিন সুবিধামতো reboot দিয়ে আবার দেখুন।

---

## ✅ Checkpoint

- [ ] `-w` বনাম `/etc/sysctl.d/`
- [ ] sysctl-এ শেষেরটা জেতে, sshd-তে প্রথমটা
- [ ] `rp_filter` কখন সমস্যা করে
- [ ] ASLR এক বাক্যে
- [ ] `install X /bin/false`

## 🧪 Practice

1. বদলানোর আগে `sysctl -a > before.txt`, পরে `after.txt`, তারপর `diff before.txt after.txt`।
2. `cat /proc/self/maps | grep stack` তিনবার চালান। ঠিকানা বদলাচ্ছে? কেন?
3. `rp_filter`-এর তিন মান (0, 1, 2)-এর মানে kernel documentation থেকে নিজের ভাষায় লিখুন।

---

[⬅ পূর্ববর্তী: Service কমানো ও systemd Sandbox](18-services-systemd-sandbox.md) | [Course home](README.md) | [পরবর্তী: File, Permission, Mount ও Encryption ➡](20-files-permissions-encryption.md)
