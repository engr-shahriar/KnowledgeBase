# Module 32: Troubleshooting Playbook ও Cheatsheet

[⬅ পূর্ববর্তী: Master Checklist](31-step-by-step-checklist.md) | [Course home](README.md) | [পরবর্তী: Capstone, Interview ও Expert Roadmap ➡](33-capstone-interview-roadmap.md)

**Level:** সব level · **সময়:** দরকারমতো · **Hands-on:** হ্যাঁ

---

## 32.1 🆘 জরুরি: নিজেকে আটকে ফেলেছি

Cloud web console / serial console / VNC / hypervisor দিয়ে ঢুকুন, তারপর:

| কারণ | উদ্ধার |
|---|---|
| ufw | `ufw disable` |
| nftables | `nft delete table inet fw` (বা শেষ উপায় `nft flush ruleset`) |
| iptables | `iptables -P INPUT ACCEPT; iptables -F` (এই ক্রমে!) |
| firewalld | `firewall-cmd --panic-off; systemctl stop firewalld` |
| fail2ban | `fail2ban-client unban আপনার.IP` |
| sshd config | `sshd -t`, তারপর `mv /etc/ssh/sshd_config.d/00-hardening.conf /root/ && systemctl restart ssh` |
| `AllowGroups` | `usermod -aG sshusers rahim` |
| sudoers ভাঙা | `pkexec visudo` বা root console |
| Console-ও নেই | Rescue mode: disk mount করে file ঠিক করুন |

উদ্ধারের পর সাময়িক খোলা অবস্থা **ফেলে রাখবেন না**।

---

## 32.2 লক্ষণ → কারণ → ওষুধ

| লক্ষণ | প্রথমে দেখুন | সাধারণ কারণ |
|---|---|---|
| SSH `Permission denied (publickey)` | `ssh -v`, `journalctl -u ssh` | `~/.ssh` permission, ভুল user, `AllowGroups` |
| SSH `Connection timed out` | cloud firewall, `ufw status` | IP বদলেছে, fail2ban |
| SSH `Connection refused` | `systemctl status ssh ssh.socket` | sshd বন্ধ, port বদল |
| `Too many authentication failures` | client-এ `IdentitiesOnly yes` | অনেক key + `MaxAuthTries` |
| `PasswordAuthentication no` কাজ করছে না | `sshd -T`, `grep -r Password /etc/ssh/sshd_config.d/` | আগের file জিতেছে |
| ufw deny কাজ করে না | `ufw status numbered` | উপরে allow; Docker |
| `apt update` ঝোলে | OUTPUT নিয়ম, DNS | `ESTABLISHED` নেই, egress বন্ধ |
| Container-এর net নেই | `nft list ruleset \| grep -A3 'hook forward'` | নিজের forward `policy drop`; `iptables -F`-এর পর Docker restart করেননি |
| Reboot-এ firewall নেই | `systemctl is-enabled nftables ufw` | save/enable হয়নি |
| IPv6 ঝোলে, IPv4 চলে | ICMPv6 নিয়ম | neighbor discovery বন্ধ |
| `nf_conntrack: table full` | `sysctl net.netfilter.nf_conntrack_max` | হামলা বা ছোট সীমা |
| nginx 403, permission ঠিক | `ausearch -m AVC -ts recent` | SELinux label |
| Service `status=31/SYS` | `journalctl -u X` | `SystemCallFilter` |
| fail2ban চলে, ban হয় না | `fail2ban-regex`, `status sshd` | ভুল backend/logpath, ভুল port |

---

## 32.3 ছয় ধাপের কঙ্কাল, তিন ভাষায় ⭐⭐

| ধাপ | ufw | iptables | nftables |
|---|---|---|---|
| ① loopback | নিজে থেকেই | `-A INPUT -i lo -j ACCEPT` | `iif lo accept` |
| ② চেনা | নিজে থেকেই | `-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT` | `ct state established,related accept` |
| ③ invalid | নিজে থেকেই | `... --ctstate INVALID -j DROP` | `ct state invalid drop` |
| ④ ping | নিজে থেকেই | `-A INPUT -p icmp --icmp-type echo-request -j ACCEPT` | `icmp type echo-request accept` |
| ⑤ office SSH | `ufw allow from X to any port 22 proto tcp` | `-A INPUT -p tcp -s X --dport 22 -j ACCEPT` | `ip saddr X tcp dport 22 accept` |
| ⑤ web | `ufw allow 80,443/tcp` | `-A INPUT -p tcp -m multiport --dports 80,443 -j ACCEPT` | `tcp dport { 80, 443 } accept` |
| ⑥ বাকি বন্ধ | `ufw default deny incoming` | `-P INPUT DROP` | `policy drop;` |

| কাজ | ufw | iptables | nftables |
|---|---|---|---|
| দেখা | `ufw status numbered` | `iptables -L -n -v --line-numbers` | `nft -a list ruleset` |
| IP block | `ufw prepend deny from X` | `iptables -I INPUT -s X -j DROP` | `nft insert rule inet fw input ip saddr X drop` |
| মোছা | `ufw delete N` | `iptables -D INPUT N` | `nft delete rule inet fw input handle N` |
| Backup | `cp -a /etc/ufw ...` | `iptables-save > f` | `nft list ruleset > f` |
| ফেরত | `ufw reload` | `iptables-restore < f` | `nft flush ruleset; nft -f f` |
| স্থায়ী | নিজে থেকেই | `netfilter-persistent save` | `/etc/nftables.conf` + enable |
| Trace | | `-t raw ... -j TRACE` | `meta nftrace set 1` + `nft monitor trace` |

⚠️ `nft flush ruleset` আর `nft -f` আলাদা দুই command-এ চালালে মাঝে firewall খোলা থাকে। File-এর প্রথম লাইনে `flush ruleset` লিখে একবারে চালান (`safe-apply.sh` তা-ই করে)।

---

## 32.4 এক নজরে command

```bash
# দেখা
ss -tulpn                                   # কে শুনছে
nmap -Pn -p- HOST                           # বাইরে থেকে
systemctl --failed
journalctl -p err -b
sshd -T | less
systemd-analyze security

# কে, কখন
last -n 20; lastb -n 20; w
journalctl _COMM=sudo --since today
ausearch -k identity -i

# সন্দেহ
ps auxwwf
ss -tnp state established
find /tmp /var/tmp /dev/shm -type f -ls
find / -xdev -perm /6000 -type f -ls 2>/dev/null
debsums -cs                                 # 🔴 rpm -Va

# এক IP-র সব খবর
journalctl --since today | grep -F 203.0.113.9
whois 203.0.113.9 | grep -iE 'abuse|country|orgname'
```

---

## 32.5 Port মুখস্থ

| Port | Service | Internet-এ? |
|---|---|---|
| 22 | SSH | VPN/office |
| 25, 465, 587 | Mail | mail server হলে |
| 53 | DNS | DNS server হলে |
| 80, 443 | Web | ✅ |
| 111, 2049 | RPC, NFS | ❌ |
| 139, 445 | SMB | ❌ |
| 2375, 2376 | Docker API | ❌❌ |
| 3306, 5432, 1433 | MySQL, PostgreSQL, MSSQL | ❌ |
| 3389 | RDP | ❌ VPN |
| 5060 | SIP | [Asterisk course](../asterisk/README.md) |
| 6379, 11211, 27017, 9200 | Redis, Memcached, MongoDB, Elastic | ❌❌ |
| 6443, 2379, 10250 | Kubernetes API, etcd, kubelet | ❌ |
| 51820/udp | WireGuard | ✅ |

---

## 32.6 কোন file কোথায়

| কী | কোথায় |
|---|---|
| SSH | `/etc/ssh/sshd_config.d/00-hardening.conf` (প্রথমটা জেতে) |
| sysctl | `/etc/sysctl.d/99-hardening.conf` (শেষেরটা জেতে) |
| nftables | 🟠 `/etc/nftables.conf` · 🔴 `/etc/sysconfig/nftables.conf` |
| iptables | 🟠 `/etc/iptables/rules.v4`, `v6` |
| ufw | `/etc/ufw/`, `/etc/default/ufw` |
| fail2ban | `/etc/fail2ban/jail.local` |
| audit | `/etc/audit/rules.d/` |
| sudo | `/etc/sudoers.d/` (`visudo` দিয়ে) |
| Service খাঁচা | `/etc/systemd/system/X.service.d/` |
| Auth log | 🟠 `/var/log/auth.log` · 🔴 `/var/log/secure` |

---

[⬅ পূর্ববর্তী: Master Checklist](31-step-by-step-checklist.md) | [Course home](README.md) | [পরবর্তী: Capstone, Interview ও Expert Roadmap ➡](33-capstone-interview-roadmap.md)
