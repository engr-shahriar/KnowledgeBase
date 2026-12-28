# Module 06: SSH Hardening: সদর দরজার তালা

[⬅ পূর্ববর্তী: User, Password ও sudo](05-users-passwords-sudo.md) | [Course home](README.md) | [পরবর্তী: Packet, Port ও Netfilter ➡](07-packets-and-netfilter.md)

**Level:** Beginner → Intermediate · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ (⚠️ দ্বিতীয় terminal খোলা রাখুন)

---

## 06.1 SSH key: জাদুর তালা-চাবি

Password মানে গোপন কথা, দরজায় দাঁড়িয়ে জোরে বলতে হয়। **SSH key** আলাদা: 

- **Public key** = তালা। Server-এ লাগান। সবাই দেখলেও ক্ষতি নেই।
- **Private key** = চাবি। শুধু আপনার laptop-এ। কখনো কাউকে দেবেন না, server-এও কপি করবেন না।

Server তালাটা দেখিয়ে বলে "খোলো তো"। আপনার laptop চাবি না দেখিয়েই প্রমাণ করে যে চাবি আছে। Bot কোটি password আন্দাজ করতে পারে, কিন্তু এই চাবি আন্দাজ করা বাস্তবে অসম্ভব।

---

## 06.2 Key বানানো ও বসানো

**আপনার laptop-এ** (Windows PowerShell, macOS, Linux সবখানে একই):

```bash
ssh-keygen -t ed25519 -a 100 -C "rahim@laptop"
```

| অংশ | মানে |
|---|---|
| `-t ed25519` | চাবির ধরন: আধুনিক, ছোট, শক্ত |
| `-a 100` | চাবির passphrase ভাঙা ১০০ ধাপে কঠিন করো |
| `-C "..."` | মন্তব্য, কোন চাবি কার চিনতে |

Passphrase চাইলে **দিন**। Laptop চুরি হলেও চাবি কাজে লাগবে না।

Server-এ তালা বসানো:

```bash
# Linux / macOS / Git Bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub rahim@198.51.100.20
```

```powershell
# Windows PowerShell
type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh rahim@198.51.100.20 "umask 077; mkdir -p ~/.ssh; cat >> ~/.ssh/authorized_keys"
```

Permission ঠিক না হলে sshd key মানে না:

```bash
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys
```

পরীক্ষা: `ssh rahim@198.51.100.20`। Server-এর password না চাইলে সফল।

---

## 06.3 sshd_config: কোথায় লিখব? ⭐

মূল file `/etc/ssh/sshd_config`, আর টুকরো file `/etc/ssh/sshd_config.d/*.conf`।

⚠️ **বড় ফাঁদ:** sshd-তে একই option দুবার থাকলে **প্রথমটা জেতে** (বেশিরভাগ program-এর উল্টো)। Cloud image-এ `50-cloud-init.conf`-এ অনেক সময় `PasswordAuthentication yes` থাকে। আপনি `99-my.conf`-এ `no` লিখলে কোনো কাজ হবে না! তাই আমাদের file-এর নাম **`00-hardening.conf`**।

আসল সত্য জানার একটাই উপায়:

```bash
sudo sshd -T | grep -i passwordauthentication     # -T = সব মিলিয়ে শেষ মান দেখাও
```

---

## 06.4 পুরো config, লাইন ধরে ধরে

File: `labs/conf/00-hardening-sshd.conf`।

### কে ঢুকবে, কীভাবে

```
PermitRootLogin no
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitEmptyPasswords no
AuthenticationMethods publickey
AllowGroups sshusers
```

| লাইন | সহজ মানে |
|---|---|
| `PermitRootLogin no` | root সরাসরি ঢুকতে পারবে না |
| `PubkeyAuthentication yes` | চাবি চলবে |
| `PasswordAuthentication no` | password চলবে না ⭐ bot-দের খেলা শেষ |
| `KbdInteractiveAuthentication no` | password-এর পেছনের দরজাও বন্ধ (2FA লাগলে `yes`) |
| `PermitEmptyPasswords no` | খালি password কখনো নয় |
| `AuthenticationMethods publickey` | একমাত্র উপায় চাবি |
| `AllowGroups sshusers` | শুধু এই group-এর লোক ⚠️ |

⚠️ `AllowGroups` দেওয়ার **আগে** নিজেকে group-এ যোগ করুন:

```bash
sudo groupadd -f sshusers
sudo usermod -aG sshusers rahim
id rahim                         # sshusers দেখা যাচ্ছে তো?
```

### সময় ও সংখ্যার সীমা

```
LoginGraceTime 30
MaxAuthTries 3
MaxSessions 4
MaxStartups 10:30:60
ClientAliveInterval 300
ClientAliveCountMax 2
```

| লাইন | সহজ মানে |
|---|---|
| `LoginGraceTime 30` | ৩০ সেকেন্ডে login না হলে বিদায় |
| `MaxAuthTries 3` | এক connection-এ ৩ বার চেষ্টা |
| `MaxSessions 4` | এক connection-এ ৪টা shell |
| `MaxStartups 10:30:60` | login না হওয়া connection ১০টা হলে ৩০% হারে ফেরাও, ৬০টায় সব ফেরাও |
| `ClientAliveInterval 300` | ৫ মিনিট চুপ থাকলে "আছেন?" জিজ্ঞেস করো |
| `ClientAliveCountMax 2` | ২ বার উত্তর না এলে কাটো |

💡 অনেকগুলো key থাকলে client একে একে সব দেখায়, `MaxAuthTries 3`-এ "Too many authentication failures" আসতে পারে। Client-এ `IdentitiesOnly yes` দিন (06.7)।

### বাড়তি সুবিধা বন্ধ

```
X11Forwarding no
AllowAgentForwarding no
AllowTcpForwarding no
PermitTunnel no
GatewayPorts no
PermitUserEnvironment no
LogLevel VERBOSE
```

| লাইন | কেন |
|---|---|
| `X11Forwarding no` | Server-এ GUI লাগে না |
| `AllowAgentForwarding no` | Server-এর root আপনার চাবি ধার করে অন্যখানে ঢুকতে পারত |
| `AllowTcpForwarding no` | Server-কে গোপন সুড়ঙ্গ বানানো বন্ধ ⚠️ |
| `PermitTunnel`, `GatewayPorts` | একই কারণে |
| `LogLevel VERBOSE` | কোন key দিয়ে ঢুকল, তার fingerprint log-এ |

⚠️ `AllowTcpForwarding no` দিলে **VS Code Remote-SSH**, database tunnel আর `ProxyJump` bastion কাজ করবে না। যাদের দরকার শুধু তাদের দিন, file-এর একদম শেষে:

```
Match Group developers
    AllowTcpForwarding local
```

---

## 06.5 প্রয়োগের নিরাপদ ধাপ ⭐⭐

```bash
# ১. বসাও
sudo cp conf/00-hardening-sshd.conf /etc/ssh/sshd_config.d/00-hardening.conf
# ২. বানান পরীক্ষা (কিছু না দেখালে ঠিক)
sudo sshd -t
# ৩. সত্যিই কার্যকর?
sudo sshd -T | grep -Ei 'permitroot|passwordauth|allowgroups'
# ৪. চালু করো (চলমান session কাটে না)
sudo systemctl reload ssh          # 🔴 RHEL: sshd
# ৫. এই terminal বন্ধ না করে, নতুন terminal থেকে login
ssh rahim@198.51.100.20
# ৬. password সত্যিই বন্ধ?
ssh -o PubkeyAuthentication=no rahim@198.51.100.20     # Permission denied (publickey) ✅
```

---

## 06.6 Port বদলানো: লাভ কতটুকু?

Port 22 থেকে 2222-এ নিলে bot-এর গোলমাল ও log অনেক কমে। কিন্তু `nmap` মিনিটে নতুন port খুঁজে পায়। তাই এটা **নিরাপত্তা নয়, শব্দ কমানো**। আসল নিরাপত্তা: key + firewall-এ office/VPN IP (Module 23)।

বদলাতে চাইলে:

```bash
echo 'Port 2222' | sudo tee /etc/ssh/sshd_config.d/01-port.conf
sudo ufw allow 2222/tcp                                  # আগে firewall!
sudo semanage port -a -t ssh_port_t -p tcp 2222          # 🔴 SELinux
sudo systemctl daemon-reload
sudo systemctl restart ssh.socket                        # 🟠 Ubuntu 22.10+ (socket activation)
sudo systemctl restart ssh
sudo ss -tlnp | grep 2222
```

💡 Ubuntu-তে `ssh.socket` দরজায় বসে, কেউ এলে sshd-কে ডাকে। তাই port বদলালে `daemon-reload` আর socket restart লাগে। `systemctl is-active ssh.socket` দিয়ে দেখুন আপনারটা কোন ধরনের।

---

## 06.7 Laptop-এর দিকের config

`~/.ssh/config`:

```
Host web1
    HostName 198.51.100.20
    User rahim
    Port 22
    IdentityFile ~/.ssh/id_ed25519
    IdentitiesOnly yes          # শুধু এই চাবিটাই দেখাও
```

এখন শুধু `ssh web1`।

**Host key সতর্কবার্তা:** `REMOTE HOST IDENTIFICATION HAS CHANGED!` দেখলে চোখ বুজে `known_hosts` মুছবেন না। হয় server নতুন করে install হয়েছে, নয়তো মাঝখানে কেউ বসে আছে। Console থেকে মেলান: `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`।

---

## 06.8 এক চাবি, এক কাজ (authorized_keys-এর নিয়ম)

Backup server-এর চাবি শুধু backup-ই করুক:

```
from="10.0.0.5",restrict,command="/usr/local/bin/backup.sh" ssh-ed25519 AAAA... backup@nas
│                │        └─ যা-ই চাক, শুধু এটাই চলবে
│                └─ সব forwarding, pty বন্ধ
└─ শুধু এই IP থেকে
```

---

## 06.9 2FA ও hardware key

**Hardware key (সবচেয়ে ভালো):** `ssh-keygen -t ed25519-sk` (YubiKey-তে আঙুল না ছোঁয়ালে login হয় না)।

**Phone-এর code:** Module 05-এর `google-authenticator` চালানোর পর:

```bash
# /etc/pam.d/sshd-এ: "@include common-auth" লাইনের শুরুতে # দিন, আর নিচে যোগ করুন
auth required pam_google_authenticator.so
```

```
# sshd config-এ
KbdInteractiveAuthentication yes
UsePAM yes
AuthenticationMethods publickey,keyboard-interactive     # কমা = দুটোই লাগবে
```

---

## 06.10 Crypto ও নতুন version

আধুনিক OpenSSH-এর default algorithm ভালো। ব্লগ থেকে লম্বা `Ciphers` তালিকা কপি করবেন না: কয়েক বছর পর সেটাই পুরনো আর দুর্বল হয়ে থাকে।

ডিসেম্বর ২০২৬-এর অবস্থা:

| Version | জানার কথা |
|---|---|
| 9.8+ | `PerSourcePenalties`: sshd নিজেই বারবার ব্যর্থ IP-কে কিছুক্ষণ ফিরিয়ে দেয় (default চালু) |
| 10.0+ | DSA বাদ; post-quantum `mlkem768x25519-sha256` default |
| 10.2 (Ubuntu 26.04) | Post-quantum নয় এমন key exchange হলে client সতর্ক করে |
| 10.6 (অক্টোবর ২০২৬) | সর্বশেষ ধারা; `WarnWeakCrypto`, `AgentSocketPath` |

**Post-quantum কেন?** কেউ আজকের encrypted traffic জমিয়ে রেখে ভবিষ্যতের quantum computer দিয়ে খুলতে পারে। নতুন key exchange সেটা ঠেকায়।

```bash
ssh -V                                        # আমার version
ssh -v web1 2>&1 | grep 'kex: algorithm'      # কোন key exchange হচ্ছে
```

বাইরে থেকে পরীক্ষা করতে `ssh-audit` tool ভালো: `pipx run ssh-audit 198.51.100.20`।

---

## ✅ Checkpoint

- [ ] Public ও private key-এর পার্থক্য
- [ ] sshd-তে **প্রথম** মান জেতে, `sshd -T` দিয়ে যাচাই
- [ ] Password login বন্ধ, প্রমাণসহ
- [ ] `AllowGroups`-এর আগে group-এ যোগ
- [ ] `reload`-এর পর নতুন terminal দিয়ে পরীক্ষা
- [ ] Port বদলানো কেন আসল নিরাপত্তা নয়

## 🧪 Practice

1. VM-এ পুরো 06.5 করুন, `audit.sh`-এর SSH অংশ সব PASS করুন।
2. `99-test.conf`-এ `PasswordAuthentication yes` লিখে `sshd -T` দেখুন কার কথা চলে। File-টা `000-test.conf` নাম দিয়ে আবার দেখুন। শেষে মুছুন।
3. একটা চাবিকে শুধু `uptime` চালাতে দিন (`restrict,command="uptime"`)।
4. `journalctl -u ssh`-এ নিজের login-এর key fingerprint খুঁজে `ssh-keygen -lf`-এর সাথে মেলান।

---

[⬅ পূর্ববর্তী: User, Password ও sudo](05-users-passwords-sudo.md) | [Course home](README.md) | [পরবর্তী: Packet, Port ও Netfilter ➡](07-packets-and-netfilter.md)
