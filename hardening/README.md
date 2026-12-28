# Server Hardening: শূন্য থেকে Expert

> ২০ বছরের অভিজ্ঞ একজন cyber security engineer-এর দৃষ্টিভঙ্গি থেকে লেখা: বাইরের দুনিয়া থেকে Linux server রক্ষা করার ধাপে ধাপে পূর্ণাঙ্গ course।
> Security সম্পর্কে কিছুই জানার দরকার **নেই**। সব ধারণা বাড়ি, দারোয়ান আর চাবির গল্প দিয়ে বোঝানো, আর প্রতিটা command ভেঙে ভেঙে।

---

## এই course কীভাবে ব্যবহার করবেন

1. **একটা VM বানান** (Ubuntu 24.04/26.04 বা Debian 13), আসল server-এ শিখবেন না ([Module 02](02-lab-and-safety.md))।
2. **ক্রমানুসারে এগোন।** Firewall-এ যাওয়ার আগে [Module 07](07-packets-and-netfilter.md) অবশ্যই।
3. **টাইপ করে শিখুন**, অন্তত প্রথমবার।
4. **netlab** চালান: এক machine-এর ভেতরে hacker, office, server ও database। এখানে firewall ভাঙলে কিছুই হয় না।
5. হাতে নতুন server আছে, সময় কম? সোজা **[Module 31](31-step-by-step-checklist.md)**। আটকে গেছেন? **[Module 32](32-troubleshooting-cheatsheet.md)**।
6. Linux একদম নতুন হলে আগে [Linux course](../linux/README.md)-এর Beginner অংশ।

### চিহ্নগুলোর মানে

| চিহ্ন | মানে |
|---|---|
| 🟠 / 🔴 | Debian-Ubuntu পরিবার / Red Hat পরিবার (RHEL, Rocky, Alma) |
| ⭐ | খুব গুরুত্বপূর্ণ |
| 💡 / ⚠️ | অভিজ্ঞতার টিপস / সাবধান, আগে পড়ুন |
| 🔍 → 🔧 → ✅ | আগে দেখুন → প্রয়োগ → প্রমাণ |
| 🧪 | হাতে-কলমে অনুশীলন |

উদাহরণের `198.51.100.x`, `203.0.113.x`, `2001:db8::` ও `example.com` সবই নকল; নিজেরটা বসান।

⚠️ শেখা কৌশল শুধু নিজের বা লিখিত অনুমতি থাকা machine-এ।

---

## Roadmap

### Level 1: Beginner (ভিত, আর সবচেয়ে জরুরি তালাগুলো)

| # | Module | যা শিখবেন |
|---|---|---|
| 01 | [নিরাপত্তার মূল ধারণা: আক্রমণকারীর চোখে আপনার Server](01-security-basics.md) | বাড়ির উপমায় hardening, আক্রমণের ধাপ, threat model |
| 02 | [নিরাপদ Lab ও "নিজেকে আটকে না ফেলার" কৌশল](02-lab-and-safety.md) | VM ও netlab, নিজেকে আটকে না ফেলার ৫ কৌশল |
| 03 | [প্রথম স্বাস্থ্য পরীক্ষা: Server-এ আসলে কী চলছে?](03-first-audit.md) | ss, nmap, user, login ইতিহাস, audit.sh, Lynis |
| 04 | [Update ও Package নিরাপত্তা: সবচেয়ে সস্তা, সবচেয়ে শক্তিশালী ঢাল](04-updates-and-packages.md) | স্বয়ংক্রিয় update, supply chain, জরুরি CVE-র দিন |
| 05 | [User, Password ও sudo: কার হাতে কোন চাবি](05-users-passwords-sudo.md) | Passphrase, faillock, sudo-র ফাঁদ, 2FA, কর্মী বিদায় |
| 06 | [SSH Hardening: সদর দরজার তালা](06-ssh-hardening.md) | Key, প্রতিটি sshd option, নিরাপদ প্রয়োগ, 2FA, post-quantum |
| 07 | [Packet, Port ও Netfilter: Firewall-এর ভেতরের গল্প](07-packets-and-netfilter.md) | Packet, TCP handshake, ৫টা hook, conntrack, ৬ ধাপের কঙ্কাল |

### Level 2: Firewall (ufw → iptables → nftables, গভীরে)

| # | Module | যা শিখবেন |
|---|---|---|
| 08 | [UFW Basics: সহজ ভাষার দারোয়ান](08-ufw-basics.md) | প্রথম firewall ৫ command-এ, ক্রমের ফাঁদ, limit |
| 09 | [UFW in Depth: ভেতরের কলকব্জা](09-ufw-in-depth.md) | before.rules, app profile, log পড়া, egress, NAT, Docker-এর ফুটো |
| 10 | [iptables Basics: প্রতিটি অক্ষর ভেঙে ভেঙে](10-iptables-basics.md) | Table, chain, rule; প্রতিটি অক্ষরের মানে; -F-এর বিপদ |
| 11 | [iptables দিয়ে পূর্ণ Server Firewall](11-iptables-server-firewall.md) | এক এক লাইনে পূর্ণ firewall, iptables-restore, IPv6, persist |
| 12 | [iptables Advanced: Rate limit, ipset, NAT ও Trace](12-iptables-advanced.md) | hashlimit, connlimit, ipset, NAT, egress, TRACE |
| 13 | [nftables Basics: নতুন ভাষা, পরিষ্কার চিন্তা](13-nftables-basics.md) | table/chain/rule, handle, শর্তের অভিধান, iptables অনুবাদ |
| 14 | [nftables দিয়ে পূর্ণ Server Firewall](14-nftables-server-firewall.md) | পূর্ণ config file লাইন ধরে, set, vmap, SSH পাহারা |
| 15 | [nftables Advanced: Map, Trap, NAT, Synproxy ও Trace](15-nftables-advanced.md) | Verdict map, port-scan ফাঁদ, NAT, synproxy, monitor trace |
| 16 | [Firewall বাছাই, Docker, Cloud ও Troubleshooting](16-firewall-choice-docker-cloud.md) | কোনটা নেব, firewalld, DOCKER-USER, cloud, ৫ প্রশ্নের debug |

### Level 3: Advanced (Host, app ও access শক্ত করা)

| # | Module | যা শিখবেন |
|---|---|---|
| 17 | [fail2ban ও CrowdSec: বারবার ভুল চাবি ঘোরালে বিদায়](17-fail2ban-crowdsec.md) | Jail, নিজের filter, recidive, CrowdSec bouncer |
| 18 | [Service কমানো ও systemd Sandbox](18-services-systemd-sandbox.md) | disable/mask, systemd খাঁচা (9.4 → 1.6), capability |
| 19 | [Kernel Hardening: sysctl-এর প্রতিটা বোতাম](19-kernel-sysctl.md) | প্রতিটি sysctl-এর কারণ, module বন্ধ, lockdown |
| 20 | [File, Permission, Mount ও Encryption](20-files-permissions-encryption.md) | SUID খোঁজা, mount option, secret, LUKS |
| 21 | [SELinux ও AppArmor: ঘরের ভেতরের তালা](21-selinux-apparmor.md) | Profile বানানো, SELinux-এর ৪ সমস্যা ও ওষুধ |
| 22 | [Web Server, TLS ও Database: খোলা দরজাগুলো শক্ত করা](22-web-tls-database.md) | nginx, TLS, WAF, rate limit, database লুকানো |
| 23 | [VPN, Bastion ও Zero Trust: SSH-কে অদৃশ্য করা](23-vpn-bastion-zero-trust.md) | WireGuard, ProxyJump, SSH certificate, zero trust |
| 24 | [Container Hardening: Docker ও Podman](24-container-hardening.md) | নিরাপদ docker run, compose, image, rootless |

### Level 4: Expert (ধরা, সামলানো, ফেরা)

| # | Module | যা শিখবেন |
|---|---|---|
| 25 | [Logging ও auditd: CCTV বসানো](25-logging-auditd.md) | journald, auditd নিয়ম, remote log, login alert |
| 26 | [File Integrity, Rootkit ও Wazuh: কে কী বদলাল?](26-integrity-malware-wazuh.md) | AIDE, rootkit, Wazuh 5, canary ফাঁদ |
| 27 | [DDoS ও IDS: ভিড়ের হামলা ও গোয়েন্দা](27-ddos-and-ids.md) | DDoS-এর প্রথম ১০ মিনিট, nft সীমা, Suricata |
| 28 | [Backup ও Ransomware: শেষ ভরসা](28-backup-ransomware.md) | 3-2-1-1-0, restic, immutable কপি, restore মহড়া |
| 29 | [CIS Benchmark, OpenSCAP ও Ansible: ১০০ server এক নিয়মে](29-compliance-ansible.md) | CIS, OpenSCAP, Ansible playbook, drift, CI |
| 30 | [Incident Response: "Hack হয়েছে!" এখন কী?](30-incident-response.md) | প্রমাণ সংগ্রহ, quarantine, নতুন করে বানানো |

### Level 5: Mastery (Checklist, Cheatsheet, Capstone)

| # | Module | যা শিখবেন |
|---|---|---|
| 31 | [Master Checklist: নতুন Server, শূন্য থেকে শক্ত](31-step-by-step-checklist.md) | নতুন server-এর ধাপ ০–১২: দেখুন → প্রয়োগ → প্রমাণ |
| 32 | [Troubleshooting Playbook ও Cheatsheet](32-troubleshooting-cheatsheet.md) | উদ্ধার, লক্ষণ → ওষুধ, ufw/iptables/nft পাশাপাশি |
| 33 | [Capstone, Interview ও Expert Roadmap](33-capstone-interview-roadmap.md) | তিন VM-এর project, ২০ প্রশ্ন, ৯০ দিন |

---

## Lab ও তৈরি file (`labs/`)

| File | কাজ |
|---|---|
| [`netlab.sh`](labs/netlab.sh) | hacker, office, server, db: এক Linux-এর ভেতরে (`up`, `test`, `reset`, `down`) |
| [`audit.sh`](labs/audit.sh) | Server-এর স্বাস্থ্য পরীক্ষা, PASS/WARN/FAIL ও score; কিছু বদলায় না |
| [`safe-apply.sh`](labs/safe-apply.sh) | Firewall বদলে "yes" না পেলে নিজে থেকে আগেরটা ফেরায় |
| [`conf/nftables.conf`](labs/conf/nftables.conf) | পূর্ণ nftables firewall |
| [`conf/nftables-advanced.nft`](labs/conf/nftables-advanced.nft) | Map, port-scan ফাঁদ, NAT (শুধু lab-এ) |
| [`conf/fw-iptables.sh`](labs/conf/fw-iptables.sh) | পূর্ণ iptables + ip6tables firewall |
| [`conf/00-hardening-sshd.conf`](labs/conf/00-hardening-sshd.conf) | SSH |
| [`conf/99-hardening-sysctl.conf`](labs/conf/99-hardening-sysctl.conf) | Kernel |
| [`conf/jail.local`](labs/conf/jail.local) | fail2ban |
| [`conf/hardening.rules`](labs/conf/hardening.rules) | auditd |
| [`conf/service-hardening.conf`](labs/conf/service-hardening.conf) | systemd খাঁচা |
| [`ansible/hardening.yml`](labs/ansible/hardening.yml) | সব একসাথে, অনেক server-এ |

---

## কী পরীক্ষা করা, কী নয়

ডিসেম্বর ২০২৬-এ Ubuntu 24.04-এ (kernel 6.18, nftables 1.0.9, iptables 1.8.10, ufw 0.36.2) চালিয়ে দেখা: netlab, ufw, iptables ও nftables firewall-এর **IPv4** অংশ, NAT, port-scan ফাঁদ, synproxy, trace, `safe-apply.sh`-এর ফেরত আসা ও `audit.sh`। sshd, fail2ban, auditd, nginx config-এর syntax যাচাই করা, আর Ansible playbook-এর syntax ও lint। IPv6 নিয়মগুলো load হয়, কিন্তু আসল IPv6 traffic দিয়ে পরীক্ষা করা হয়নি। RHEL, WireGuard, Wazuh, Suricata, SELinux ও Docker-এর ধাপ official documentation ও প্রচলিত ব্যবহার থেকে লেখা; আগে VM-এ চালিয়ে নিন।

শুরু করুন: **[Module 01: নিরাপত্তার মূল ধারণা: আক্রমণকারীর চোখে আপনার Server](01-security-basics.md)** 🚀
