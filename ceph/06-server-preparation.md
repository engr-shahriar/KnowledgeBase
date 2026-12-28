# Module 06: Server প্রস্তুতি: Install-এর আগের তালিকা

[⬅ পূর্ববর্তী: Hardware, Network ও Capacity](05-hardware-and-capacity.md) | [Course home](README.md) | [পরবর্তী: Installation ➡](07-installation-cephadm.md)

**Level:** Beginner · **সময়:** ১–২ ঘণ্টা · **Hands-on:** হ্যাঁ (VM বা আসল server)

---

## 06.1 কেন এত গুরুত্ব?

cephadm-এর ১০টা installation সমস্যার ৯টাই Ceph-এর নয়: hostname ভুল, ঘড়ি ভুল, disk-এ পুরনো partition, firewall। আধা ঘণ্টা এখানে দিলে পরে আধা দিন বাঁচে।

এই course-এর নমুনা:

| Host | IP | ভূমিকা | OSD disk |
|---|---|---|---|
| ceph1 | 192.168.50.11 | bootstrap, mon, mgr, osd | /dev/sdb, /dev/sdc |
| ceph2 | 192.168.50.12 | mon, mgr, mds, rgw, osd | /dev/sdb, /dev/sdc |
| ceph3 | 192.168.50.13 | mon, mds, rgw, osd | /dev/sdb, /dev/sdc |
| ceph4 | 192.168.50.14 | osd | /dev/sdb, /dev/sdc |

---

## 06.2 কোন OS?

| OS | Tentacle 20.2 | Umbrella 21 |
|---|---|---|
| Ubuntu 24.04 🟠 ⭐ | ✅ (20.2.5 থেকে পরীক্ষিত) | ✅ |
| Ubuntu 22.04 🟠 | ✅ | ✅ |
| Rocky / Alma 10 🔴 | ✅ (20.2.2 থেকে) | ✅ ⭐ |
| CentOS Stream 9 🔴 | ✅ | ✅ (মে ২০২৭ পর্যন্ত) |
| Debian 12 🟠 | package আছে, পূর্ণ পরীক্ষা নেই | একই |

cephadm সব কিছু **container**-এ চালায়, তাই host OS কম গুরুত্বপূর্ণ। দরকার শুধু: Python 3 (Umbrella-য় 3.9+), systemd, Podman বা Docker, LVM2, ঘড়ি মেলানো, SSH।

---

## 06.3 প্রতিটা server-এ এই ধাপগুলো ⭐

### ১. Hostname: ছোট নাম, dot ছাড়া

```bash
sudo hostnamectl set-hostname ceph1      # প্রতিটায় নিজের নাম
hostname                                 # উত্তর হবে: ceph1
```

⚠️ `ceph1.example.com` নয়। `hostname` যা বলে, cephadm-কে **হুবহু** সেই নাম দিতে হবে। না মিললে `does not match expected hostname`।

### ২. একে অন্যকে চেনানো

```bash
sudo tee -a /etc/hosts <<'EOF'
192.168.50.11 ceph1
192.168.50.12 ceph2
192.168.50.13 ceph3
192.168.50.14 ceph4
EOF
```

### ৩. Package

🟠 Ubuntu/Debian:

```bash
sudo apt update
sudo apt install -y podman lvm2 chrony python3 curl jq
```

🔴 Rocky/Alma:

```bash
sudo dnf install -y podman lvm2 chrony python3 curl jq
```

### ৪. ঘড়ি ⭐

MON-দের ঘড়িতে **০.০৫ সেকেন্ডের** বেশি ফারাক হলেই `MON_CLOCK_SKEW`।

```bash
sudo systemctl enable --now chrony       # 🔴 হলে নাম chronyd
chronyc tracking | grep -E 'System time|Leap'
```

```
System time     : 0.000012345 seconds fast of NTP time
Leap status     : Normal
```

💡 সব server একই NTP উৎস থেকে নিক। Internet না থাকলে একটা server-কে NTP server বানান।

### ৫. Disk খালি আছে তো?

```bash
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT,MODEL
```

```
NAME   SIZE TYPE FSTYPE MOUNTPOINT MODEL
sda     40G disk                   OS disk
├─sda1   1G part vfat   /boot/efi
└─sda2  39G part ext4   /
sdb    100G disk                   ← একদম খালি ✅
sdc    100G disk                   ← একদম খালি ✅
```

Ceph শুধু এমন disk নেয়: partition নেই, LVM নেই, filesystem নেই, mount নেই, অন্তত ৫ GiB।

পুরনো চিহ্ন মুছতে (⚠️ **সব data যাবে, নাম দুইবার দেখুন**):

```bash
sudo wipefs --all /dev/sdb
sudo sgdisk --zap-all /dev/sdb
```

### ৬. Firewall

| Port | কার জন্য | কোথা থেকে |
|---|---|---|
| 22 | cephadm (SSH) | Ceph host-রা |
| 3300, 6789 | MON | সব Ceph host **ও client** |
| 6800–7568 | OSD, MGR, MDS | সব Ceph host **ও client** |
| 8443 | Dashboard | admin |
| 9283, 9926, 9100, 9095, 9093, 3000 | Prometheus-পরিবার, Grafana | admin, Ceph host |
| 8765, 7150 | cephadm-এর ভেতরের কাজ | Ceph host |

🟠 ufw:

```bash
sudo ufw allow from 192.168.50.0/24 to any port 22,3300,6789,8443,8765,7150,9283,9926,9100,9095,9093,3000 proto tcp
sudo ufw allow from 192.168.50.0/24 to any port 6800:7568 proto tcp
```

🔴 firewalld চালু থাকলে cephadm নিজেই অনেক port খোলে।

Firewall গভীরে: [Server Hardening course](../hardening/README.md)।

### ৭. Root SSH

cephadm ডিফল্টে `root` দিয়ে অন্য server-এ ঢোকে, **key দিয়ে**। `/etc/ssh/sshd_config`-এ `PermitRootLogin prohibit-password` থাকলেই হয় (password লাগবে না)। root একদম না চাইলে passwordless sudo-ওয়ালা user বানিয়ে bootstrap-এ `--ssh-user cephadmin` দিন।

### ৮. Network মিলিয়ে নিন

```bash
ip -br addr
ping -c3 ceph2
ping -M do -s 8972 -c3 ceph2     # শুধু MTU 9000 হলে; 8972 + 28 = 9000
```

`Message too long` বা উত্তর না এলে MTU কোথাও মেলেনি। আগে ঠিক করুন।

---

## 06.4 Kernel-এর ছোট যত্ন

```bash
sudo tee /etc/sysctl.d/90-ceph.conf <<'EOF'
fs.aio-max-nr = 1048576
kernel.pid_max = 4194304
vm.swappiness = 10
EOF
sudo sysctl --system
```

এক server-এ অনেক OSD থাকলে প্রথম দুটো কাজে লাগে। বাকি "Ceph tuning" তালিকা blog থেকে তুলে আনবেন না, বেশিরভাগ পুরনো।

---

## 06.5 Lab B: VM বানানো (Vagrant)

VirtualBox ও Vagrant থাকলে `labs/Vagrantfile` চারটা VM বানায়, প্রতিটায় ২টা বাড়তি disk:

```bash
cd KnowledgeBase/ceph/labs
vagrant up
vagrant ssh ceph1
```

💡 Proxmox বা virt-manager থাকলে হাতে ৪টা Ubuntu 24.04 VM বানান: ৪ GB RAM, ২ vCPU, OS disk ৩০ GB + ২টা ২০ GB খালি disk।

---

## ✅ সব ঠিক তো? শেষ পরীক্ষা

প্রতিটা server-এ:

```bash
hostname; chronyc tracking | grep Leap; podman --version; python3 --version
lsblk -dno NAME,SIZE,TYPE; free -g | sed -n 2p; for h in ceph1 ceph2 ceph3 ceph4; do ping -c1 -W1 $h >/dev/null && echo "$h ok"; done
```

সব ঠিক? Module 07-এ চলুন।

---

[⬅ পূর্ববর্তী: Hardware, Network ও Capacity](05-hardware-and-capacity.md) | [Course home](README.md) | [পরবর্তী: Installation ➡](07-installation-cephadm.md)
