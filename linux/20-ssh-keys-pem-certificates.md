# Module 20: SSH Key, PEM ও Certificate in Depth

[⬅ পূর্ববর্তী: SSH ও Backup](19-ssh-remote-backup.md) | [Course home](README.md) | [পরবর্তী: Security Hardening ➡](21-security-hardening.md)

**Level:** Intermediate → Expert · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ

[Module 19](19-ssh-remote-backup.md)-এ SSH-এর মূল কথা শিখেছেন। এখানে key-এর প্রতিটা খুঁটিনাটি: কী, কীভাবে বানাবেন, `.pem` কীভাবে ব্যবহার করবেন, আর **একই key দিয়ে অনেক server-এ** কীভাবে ঢুকবেন।

---

## 20.1 Key pair কীভাবে কাজ করে?

একটা key pair-এ দুটো অংশ:

| অংশ | কোথায় থাকে | গোপন? | উপমা |
|---|---|---|---|
| **Private key** | শুধু আপনার কম্পিউটারে | 🔒 অবশ্যই | চাবি |
| **Public key** | প্রতিটা server-এর `~/.ssh/authorized_keys`-এ | না | তালা |

Login-এর সময় যা ঘটে:

```
Client                                        Server
  │ ── "আমি rahim, এই public key দিয়ে ঢুকতে চাই" ──►  authorized_keys-এ key আছে?
  │ ◄───────────── "ঠিক আছে, প্রমাণ দাও" ─────────────
  │ ── private key দিয়ে session-এর তথ্যে signature ──►  public key দিয়ে signature যাচাই
  │ ◄───────────────── login সফল ─────────────────────
```

⭐ **Private key কখনো network দিয়ে যায় না।** যায় শুধু signature। তাই একটা server হ্যাক হলেও আপনার private key চুরি হয় না। এজন্যই একই public key অনেক server-এ রাখা যায়।

### দুই ধরনের key, গুলিয়ে ফেলবেন না

| | **User key** | **Host key** |
|---|---|---|
| কার পরিচয় | আপনার | server-এর |
| কোথায় | `~/.ssh/id_ed25519` | `/etc/ssh/ssh_host_ed25519_key` |
| অন্য পক্ষ কোথায় মনে রাখে | server-এর `authorized_keys` | client-এর `~/.ssh/known_hosts` |

---

## 20.2 Key-এর type: কোনটা নেবেন?

| Type | মন্তব্য | কখন |
|---|---|---|
| **ed25519** ⭐ | ছোট, দ্রুত, আধুনিক | default পছন্দ |
| **rsa** (3072/4096 bit) | সবখানে চলে, key বড় | পুরনো system, কিছু cloud/appliance, `.pem` দরকার হলে |
| **ecdsa** | মাঝামাঝি | বিশেষ কোনো নীতি চাইলে |
| **ed25519-sk / ecdsa-sk** | hardware security key (YubiKey) লাগে | সর্বোচ্চ নিরাপত্তা |
| dsa | ❌ বাতিল | কখনো নয় |

💡 কিছু পুরনো FIPS mode-এর server `ed25519` নেয় না, তখন `rsa 4096` ব্যবহার করুন।

---

## 20.3 `ssh-keygen`: key বানানো, প্রতিটা অংশ

```
ssh-keygen  -t ed25519  -a 100  -C "rahim@laptop-2026"  -f ~/.ssh/id_work
    │          │           │              │                  └─ কোন file-এ save (.pub আপনাআপনি)
    │          │           │              └─ comment: কার/কোন device-এর key চেনার জন্য
    │          │           └─ passphrase থেকে encryption key বানাতে কত round (বেশি = brute-force কঠিন)
    │          └─ type
    └─ key বানানোর tool
```

| Option | কাজ |
|---|---|
| `-t` | type: `ed25519`, `rsa`, `ecdsa` |
| `-b 4096` | bit size (RSA/ECDSA-তে) |
| `-C "..."` | comment |
| `-f path` | file-এর নাম |
| `-N "..."` | passphrase command-এই দাও (script-এ; history-তে থেকে যায়, সাবধান) |
| `-a N` | KDF round |
| `-m PEM` | পুরনো PEM format-এ লেখো |
| `-l` | fingerprint দেখাও |
| `-y` | private key থেকে public key বের করো ⭐ |
| `-p` | passphrase বদলাও |
| `-c` | comment বদলাও |
| `-R host` | `known_hosts` থেকে host মুছো |

### চালালে যা জিজ্ঞেস করে

```
$ ssh-keygen -t ed25519 -C "rahim@laptop-2026"
Generating public/private ed25519 key pair.
Enter file in which to save the key (/home/rahim/.ssh/id_ed25519):   ← Enter = default
Enter passphrase (empty for no passphrase):                          ← ⭐ passphrase দিন
Enter same passphrase again:
Your identification has been saved in /home/rahim/.ssh/id_ed25519        ← private
Your public key has been saved in /home/rahim/.ssh/id_ed25519.pub        ← public
The key fingerprint is:
SHA256:Xc3...9kQ rahim@laptop-2026
```

⚠️ আগের key থাকলে `Overwrite (y/n)?` আসবে। `y` দিলে পুরনো key চিরতরে যাবে, আর যেসব server-এ সেটা ছিল সেখানে ঢুকতে পারবেন না।

### Public key-এর ভেতরে কী?

```
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ...  rahim@laptop-2026
     │                  │                          │
     └─ type            └─ আসল key (base64)         └─ comment
```

পুরোটা **এক লাইনে**। Copy করতে গিয়ে ভেঙে দুই লাইন হলে কাজ করবে না।

### দরকারি কাজ

```bash
ssh-keygen -lf ~/.ssh/id_ed25519.pub          # fingerprint (-l list, -f কোন file)
ssh-keygen -y  -f ~/.ssh/id_ed25519           # public key আবার বের করো (.pub হারিয়ে গেলে)
ssh-keygen -p  -f ~/.ssh/id_ed25519           # passphrase যোগ/বদল
ssh-keygen -c  -f ~/.ssh/id_ed25519 -C "new comment"
```

---

## 20.4 File format: `.pem`, `.key`, `.pub`, `.ppk`, `.crt`

⭐ **Extension দেখে নয়, প্রথম লাইন দেখে format চিনুন:** `head -1 file`

| প্রথম লাইন | কী |
|---|---|
| `-----BEGIN OPENSSH PRIVATE KEY-----` | OpenSSH private key (আধুনিক default) |
| `-----BEGIN RSA PRIVATE KEY-----` | PEM (PKCS#1) RSA private key |
| `-----BEGIN PRIVATE KEY-----` | PEM (PKCS#8) private key |
| `-----BEGIN ENCRYPTED PRIVATE KEY-----` | passphrase-সহ PKCS#8 |
| `-----BEGIN CERTIFICATE-----` | X.509 certificate (TLS/HTTPS) |
| `-----BEGIN PUBLIC KEY-----` | PEM public key |
| `ssh-ed25519 AAAA...` / `ssh-rsa AAAA...` | OpenSSH public key |
| `PuTTY-User-Key-File-` | PuTTY `.ppk` |

**PEM কী?** কোনো আলাদা "key" নয়, একটা **format**: binary ডেটা base64 করে `-----BEGIN ...-----` আর `-----END ...-----` দিয়ে মোড়া। তাই `.pem` file-এ private key, public key বা certificate যেকোনোটা থাকতে পারে। AWS থেকে নামানো `mykey.pem` হলো **private key**।

---

## 20.5 `.pem` key বানানো

### উপায় ১: `ssh-keygen` (SSH-এর জন্য সহজ)

```bash
ssh-keygen -t rsa -b 4096 -m PEM -f ~/.ssh/mykey.pem -C "rahim-pem"
#           │       │       └─ -m PEM: "BEGIN RSA PRIVATE KEY" format
#           │       └─ 4096 bit
#           └─ RSA (ed25519 key ssh-keygen PEM format-এ লেখে না)

ls ~/.ssh/mykey.pem*
# mykey.pem        ← private
# mykey.pem.pub    ← public (server-এ যাবে)
```

### উপায় ২: `openssl`

```bash
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:4096 -aes-256-cbc -out server.pem
#        │        │               │                             │             └─ output file
#        │        │               │                             └─ passphrase দিয়ে encrypt
#        │        │               └─ key size
#        │        └─ algorithm
#        └─ private key বানাও
chmod 600 server.pem
openssl pkey -in server.pem -pubout -out server.pub.pem   # PEM public key
ssh-keygen -y -f server.pem                               # SSH format public key ⭐
```

---

## 20.6 `.pem` দিয়ে login (AWS, Azure, cloud)

AWS EC2 বানানোর সময় একবারই `.pem` download হয়। হারালে আর পাওয়া যায় না।

```bash
chmod 400 ~/Downloads/mykey.pem            # ⭐ শুধু owner পড়বে, নইলে SSH প্রত্যাখ্যান করবে
mv ~/Downloads/mykey.pem ~/.ssh/
ssh -i ~/.ssh/mykey.pem ubuntu@13.229.10.20
#    └─ -i = identity file (কোন private key)
```

### Cloud image-এর default user

| Image | User |
|---|---|
| Ubuntu | `ubuntu` |
| Amazon Linux, RHEL | `ec2-user` |
| Debian | `admin` |
| Rocky | `rocky` |
| CentOS Stream | `ec2-user` (পুরনো CentOS: `centos`) |
| Azure | VM বানানোর সময় আপনি যা দেন (প্রায়ই `azureuser`) |

User ভুল হলে ঠিক key দিয়েও `Permission denied (publickey)` পাবেন।

### ⚠️ "UNPROTECTED PRIVATE KEY FILE!"

```bash
chmod 400 ~/.ssh/mykey.pem                 # Linux/macOS
```

**Windows (PowerShell):**

```powershell
icacls .\mykey.pem /inheritance:r                         # উত্তরাধিকার-সূত্রে পাওয়া permission সরাও
icacls .\mykey.pem /grant:r "$($env:USERNAME):(R)"        # শুধু আমি পড়ব
ssh -i .\mykey.pem ubuntu@13.229.10.20
```

💡 WSL ব্যবহার করলে key `/mnt/c/...`-এ রাখলে `chmod` কাজ নাও করতে পারে। `~/.ssh/`-এ copy করুন।

### অন্য command-এ `.pem`

```bash
scp  -i ~/.ssh/mykey.pem app.tar.gz ubuntu@13.229.10.20:/tmp/
rsync -av -e "ssh -i ~/.ssh/mykey.pem" ./site/ ubuntu@13.229.10.20:/var/www/site/
#          └─ -e = কোন remote shell command ব্যবহার করবে
sftp -i ~/.ssh/mykey.pem ubuntu@13.229.10.20
```

---

## 20.7 Format রূপান্তর

⚠️ `ssh-keygen -p` file-টাই বদলে দেয়, আগে copy রাখুন।

```bash
cp id_rsa id_rsa.bak

ssh-keygen -p -m PEM     -f id_rsa          # OpenSSH → PEM (পুরনো tool, Jenkins plugin ইত্যাদির জন্য)
ssh-keygen -p -m PKCS8   -f id_rsa          # → PKCS#8 PEM
ssh-keygen -p            -f id_rsa          # → আবার OpenSSH format

ssh-keygen -e -m PKCS8 -f id_rsa.pub > pub.pem     # SSH public → PEM public (-e export)
ssh-keygen -i -m PKCS8 -f pub.pem    > id_rsa.pub  # PEM public → SSH public (-i import)
```

### PuTTY / WinSCP (`.ppk`)

```bash
sudo apt install putty-tools                   # 🟠
sudo dnf install putty                         # 🔴 (EPEL)

puttygen mykey.ppk -O private-openssh -o mykey.pem      # ppk → pem
puttygen mykey.pem -O private         -o mykey.ppk      # pem → ppk
#                  └─ -O = output type, -o = output file
```

Windows-এ GUI: PuTTYgen → Load → **Conversions → Export OpenSSH key**।

---

## 20.8 ⭐⭐ একই key দিয়ে অনেক server

**মূল কথা:** private key একটাই, আপনার কাছে থাকে। **public key** প্রতিটা server-এর `authorized_keys`-এ যোগ করেন। Private key কোনো server-এ copy করবেন **না**।

```
                  ┌──► web01: authorized_keys ← আপনার .pub
আপনার laptop ─────┼──► web02: authorized_keys ← আপনার .pub
(private key)     └──► db01 : authorized_keys ← আপনার .pub
```

### উদাহরণ: ৩টা server

**ধাপ ১: key একবার বানান**

```bash
ssh-keygen -t ed25519 -C "rahim@laptop" -f ~/.ssh/id_work
```

**ধাপ ২: server তালিকা** (`~/servers.txt`)

```
rahim@192.168.56.11
rahim@192.168.56.12
rahim@192.168.56.13
```

**ধাপ ৩: সবখানে পাঠান**

```bash
while read -r host <&3; do
    ssh-copy-id -i ~/.ssh/id_work.pub "$host"
done 3< ~/servers.txt
```

| অংশ | মানে |
|---|---|
| `while read -r host <&3` | তালিকা থেকে এক লাইন করে `host`-এ নাও (channel 3 থেকে, যাতে `ssh` তালিকাটা গিলে না ফেলে) |
| `ssh-copy-id` | public key server-এর `authorized_keys`-এ যোগ করে, permission-ও ঠিক করে |
| `-i ~/.ssh/id_work.pub` | কোন key পাঠাবে |
| `done 3< ~/servers.txt` | file-টা channel 3-এ দাও |

প্রতি server-এ একবার password চাইবে। পোর্ট আলাদা হলে: `ssh-copy-id -p 2222 -i ... user@host`।

**ধাপ ৪: যাচাই**

```bash
while read -r host <&3; do
    ssh -i ~/.ssh/id_work -o BatchMode=yes -o ConnectTimeout=5 "$host" hostname \
        || echo "❌ FAILED: $host"
done 3< ~/servers.txt
#   BatchMode=yes = password চাইবে না; key কাজ না করলে সাথে সাথে fail
```

### যে server-এ password login বন্ধ (শুধু cloud `.pem` আছে)

আগের `.pem` দিয়ে ঢুকে নিজের নতুন public key যোগ করুন:

```bash
ssh-copy-id -i ~/.ssh/id_work.pub -o IdentityFile=~/.ssh/aws.pem ubuntu@13.229.10.20
#            └─ যেটা যোগ হবে        └─ যেটা দিয়ে এখন ঢুকবে
```

বিকল্প (pipe দিয়ে, নিজ হাতে):

```bash
cat ~/.ssh/id_work.pub | ssh -i ~/.ssh/aws.pem ubuntu@13.229.10.20 \
  'umask 077; mkdir -p ~/.ssh; cat >> ~/.ssh/authorized_keys'
#   umask 077 = নতুন folder/file শুধু owner-এর;  >> = শেষে যোগ ( > দিলে পুরনো key মুছে যাবে!)
```

### Windows থেকে (`ssh-copy-id` নেই)

```powershell
Get-Content $env:USERPROFILE\.ssh\id_work.pub |
  ssh rahim@192.168.56.11 "umask 077; mkdir -p ~/.ssh; tr -d '\r' >> ~/.ssh/authorized_keys"
# tr -d '\r' = Windows line ending সরায়
```

### `~/.ssh/config`: নাম দিয়ে ঢুকুন

```
Host web01
    HostName 192.168.56.11
Host web02
    HostName 192.168.56.12
Host db01
    HostName 192.168.56.13

Host web* db*
    User rahim
    IdentityFile ~/.ssh/id_work
    IdentitiesOnly yes

Host aws-app
    HostName 13.229.10.20
    User ubuntu
    IdentityFile ~/.ssh/aws.pem
    IdentitiesOnly yes
```

```bash
chmod 600 ~/.ssh/config
ssh web01
ssh aws-app
ssh -G web01 | grep -E "^(hostname|user|identityfile)"   # কোন setting আসলে লাগছে দেখো
```

`IdentitiesOnly yes` = শুধু উল্লেখ করা key পাঠাও। অনেক key থাকলে এটা না দিলে `Too many authentication failures` আসতে পারে।

### শত server: automation

**Ansible:**

<!-- {% raw %} -->
```yaml
- hosts: all
  become: true
  tasks:
    - name: Add admin public key
      ansible.posix.authorized_key:
        user: rahim
        key: "{{ lookup('file', '~/.ssh/id_work.pub') }}"
        state: present            # absent দিলে সব server থেকে key সরবে
```
<!-- {% endraw %} -->

প্রথমবার পুরনো `.pem` দিয়ে চালান: `ansible-playbook -i hosts.ini key.yml --private-key ~/.ssh/aws.pem -u ubuntu`

**নতুন server বানানোর সময়ই key:**

```yaml
#cloud-config
users:
  - name: rahim
    groups: [sudo]          # RHEL পরিবারে wheel
    shell: /bin/bash
    sudo: ALL=(ALL) NOPASSWD:ALL
    ssh_authorized_keys:
      - ssh-ed25519 AAAA... rahim@laptop
```

```bash
# AWS-এ নিজের public key import করলে সব নতুন instance-এ একই key দেওয়া যায় (প্রতি region-এ একবার)
aws ec2 import-key-pair --key-name rahim-key --public-key-material fileb://~/.ssh/id_work.pub
```

### Best practice

| করুন ✅ | করবেন না ❌ |
|---|---|
| প্রতি মানুষ, প্রতি device আলাদা key | পুরো team একটা `.pem` ভাগাভাগি |
| Passphrase দিন | Passphrase ছাড়া key laptop-এ |
| Production ও test-এর জন্য আলাদা key | Email/chat/Git-এ private key পাঠানো |
| কেউ চলে গেলে তার public key সরান | Server-এ private key copy করা |

দুটো laptop? প্রতিটাতে আলাদা key বানিয়ে **দুটো public key-ই** `authorized_keys`-এ রাখুন (প্রতি লাইনে একটা)। একটা laptop হারালে শুধু সেই লাইন মুছবেন।

---

## 20.9 ssh-agent ও Agent Forwarding

```bash
eval "$(ssh-agent -s)"             # agent চালু, এই shell-কে তার ঠিকানা জানাও
ssh-add ~/.ssh/id_work             # passphrase একবার দিন
ssh-add -t 3600 ~/.ssh/aws.pem     # -t = ১ ঘণ্টা পরে ভুলে যাবে
ssh-add -l                         # agent-এ কোন key আছে
ssh-add -D                         # সব সরাও
```

**সমস্যা:** web01-এ ঢুকে সেখান থেকে db01-এ যেতে চান, কিন্তু web01-এ private key রাখতে চান না।

```bash
# ভালো উপায় ⭐: ProxyJump (key আপনার laptop-এই থাকে)
ssh -J rahim@web01 rahim@db01

# বিকল্প: agent forwarding
ssh -A rahim@web01
```

⚠️ `-A` দিলে web01-এর root আপনার session চলাকালীন আপনার agent ব্যবহার করতে পারে। শুধু বিশ্বস্ত server-এ, আর সম্ভব হলে `-J` ব্যবহার করুন।

---

## 20.10 `authorized_keys`-এ সীমাবদ্ধতা

প্রতিটা key-এর আগে option লিখে ক্ষমতা কমানো যায়:

```
from="203.0.113.0/24" ssh-ed25519 AAAA... rahim-office
restrict,command="/usr/local/bin/backup.sh" ssh-ed25519 AAAA... backup-robot
expiry-time="20270131" ssh-ed25519 AAAA... vendor-temp
```

| Option | কাজ |
|---|---|
| `from="..."` | শুধু এই IP/network থেকে |
| `command="..."` | login করলে শুধু এই command চলবে |
| `restrict` | tunnel, forwarding, terminal সব বন্ধ |
| `expiry-time="YYYYMMDD"` | এই তারিখের পরে অচল |

---

## 20.11 SSH Certificate: বড় পরিবেশের সমাধান ⭐ Expert

**সমস্যা:** ২০০ server, ২০ জন মানুষ। কেউ যোগ দিলে বা চলে গেলে ২০০টা `authorized_keys` বদলাতে হয়।

**সমাধান:** একটা **CA (Certificate Authority)** key। Server শুধু CA-কে বিশ্বাস করে। CA যার public key-তে "সই" করে দেয়, সে মেয়াদ পর্যন্ত ঢুকতে পারে।

**উপমা:** প্রতিটা দরজায় প্রত্যেকের ছবি না রেখে, অফিসের সিল দেওয়া মেয়াদ-সহ ID card চেনা।

### ধাপ ১: CA key (খুব নিরাপদ, আলাদা machine-এ)

```bash
ssh-keygen -t ed25519 -f ~/ca/user_ca -C "company-user-ca"
```

### ধাপ ২: সব server-কে CA চেনান (একবারই)

```bash
sudo cp user_ca.pub /etc/ssh/user_ca.pub        # শুধু .pub যায়
echo "TrustedUserCAKeys /etc/ssh/user_ca.pub" | sudo tee /etc/ssh/sshd_config.d/60-ca.conf
sudo sshd -t && sudo systemctl reload sshd      # 🟠 ssh
```

### ধাপ ৩: কারও public key সই করুন

```
ssh-keygen -s ~/ca/user_ca -I "rahim-laptop" -n rahim,ubuntu -V +12w -z 1 id_work.pub
             │                │                 │              │       │     └─ যার key সই হবে
             │                │                 │              │       └─ serial নম্বর
             │                │                 │              └─ মেয়াদ: ১২ সপ্তাহ
             │                │                 └─ principal: কোন কোন username হিসেবে ঢুকতে পারবে
             │                └─ পরিচয় (server-এর log-এ দেখাবে)
             └─ -s = এই CA key দিয়ে sign করো
```

ফল: `id_work-cert.pub`। এটা private key-এর পাশে রাখলে `ssh` আপনাআপনি ব্যবহার করে।

```bash
ssh-keygen -L -f id_work-cert.pub     # certificate-এর ভেতরে কী: principal, মেয়াদ
ssh -i ~/.ssh/id_work rahim@web01     # authorized_keys-এ কিছু যোগ না করেই login
```

### Host certificate: "yes/no" fingerprint প্রশ্ন বন্ধ

```bash
ssh-keygen -t ed25519 -f ~/ca/host_ca
ssh-keygen -s ~/ca/host_ca -I web01 -h -n web01,web01.example.com -V +52w ssh_host_ed25519_key.pub
#                                    └─ -h = host certificate
```

Server-এর `/etc/ssh/`-এ `ssh_host_ed25519_key-cert.pub` রেখে sshd config-এ:

```
HostCertificate /etc/ssh/ssh_host_ed25519_key-cert.pub
```

Client-এর `~/.ssh/known_hosts`-এ এক লাইন:

```
@cert-authority *.example.com ssh-ed25519 AAAA...(host_ca.pub)
```

### মেয়াদের আগে বাতিল করা

```bash
ssh-keygen -k -f revoked.krl id_work.pub     # -k = revocation list বানাও (-u = বিদ্যমানে যোগ)
# server-এ: RevokedKeys /etc/ssh/revoked.krl
```

বড় প্রতিষ্ঠানে এই কাজ স্বয়ংক্রিয় করতে HashiCorp Vault, Smallstep, Teleport ব্যবহার হয়।

### SSH certificate বনাম TLS certificate

দুটো আলাদা জিনিস। TLS/HTTPS-এর `.crt` (X.509) দিয়ে সাধারণ SSH login হয় না।

```bash
openssl x509 -in site.crt -noout -subject -enddate        # কার, মেয়াদ কবে
openssl x509 -in site.crt -pubkey -noout | sha256sum      # certificate-এর public key
openssl pkey -in site.key -pubout        | sha256sum      # private key-এর public key
# দুটো hash মিললে cert ও key একই জোড়া
```

---

## 20.12 Key বদলানো, সরানো, হারানো

### Rotation (নিরাপদ ক্রম)

1. নতুন key বানান
2. পুরনো key দিয়ে ঢুকে **নতুন public key যোগ** করুন (20.8-এর loop)
3. নতুন key দিয়ে **যাচাই** করুন
4. তারপর পুরনো key সরান

```bash
while read -r host <&3; do
    ssh -i ~/.ssh/id_new -o IdentitiesOnly=yes "$host" \
        "sed -i.bak '/rahim@old-laptop/d' ~/.ssh/authorized_keys"
done 3< ~/servers.txt
# '/.../d' = যে লাইনে এই comment আছে মুছো;  -i.bak = backup রাখো
```

### `.pem` হারিয়ে গেলে

Private key আর বানানো যায় না। অন্য পথে ঢুকে নতুন public key বসান: অন্য admin user, cloud console-এর serial console, AWS Session Manager বা EC2 Instance Connect (আগে থেকে সেটআপ থাকলে), অথবা disk অন্য VM-এ mount করে `authorized_keys` edit।

### Key চুরি হলে

সাথে সাথে **সব server থেকে সেই public key সরান**, তারপর log দেখুন:

```bash
sudo journalctl -u sshd -g "Accepted publickey"     # 🟠 -u ssh ; কোন fingerprint দিয়ে কে ঢুকেছে
```

---

## 20.13 Troubleshooting

```bash
ssh -vvv -i ~/.ssh/id_work rahim@web01     # -v যত বেশি, তত বিস্তারিত
# দেখুন: "Offering public key:" (কোন key পাঠাচ্ছে), "Server accepts key:"
```

| Error | কারণ | সমাধান |
|---|---|---|
| `Permission denied (publickey)` | ভুল user/key, public key server-এ নেই | user ও `-i` মেলান, `authorized_keys` দেখুন |
| `UNPROTECTED PRIVATE KEY FILE` | permission খোলা | `chmod 400 key.pem` |
| `Too many authentication failures` | agent অনেক key পাঠাচ্ছে | `-o IdentitiesOnly=yes` |
| `Load key: invalid format` | নষ্ট file, `.pub` দিয়েছেন, বা Windows CRLF | সঠিক private key দিন; `sed -i 's/\r$//' key.pem` |
| key ঠিক, তবু password চায় | server-এ permission/owner/SELinux | নিচের command |
| পুরনো server `ssh-rsa` নিয়ে আপত্তি | SHA-1 signature বন্ধ | server update করুন; সাময়িক `-o PubkeyAcceptedAlgorithms=+ssh-rsa` |

**Server-এ যাচাই:**

```bash
ls -ld ~ ~/.ssh ~/.ssh/authorized_keys     # home group/others লিখতে পারবে না; .ssh 700; file 600
sudo chown -R rahim:rahim /home/rahim/.ssh
sudo restorecon -Rv /home/rahim/.ssh       # 🔴
sudo sshd -T | grep -Ei "pubkeyauth|authorizedkeysfile"
sudo journalctl -u sshd -n 30              # 🟠 -u ssh ; আসল কারণ এখানে লেখা থাকে
```

---

## ✅ Checkpoint

- [ ] Public ও private key, user key ও host key-এর পার্থক্য বলতে পারি
- [ ] `ssh-keygen`-এর প্রতিটা option বুঝে key বানাতে পারি
- [ ] প্রথম লাইন দেখে key format চিনি, PEM ↔ OpenSSH ↔ PPK রূপান্তর পারি
- [ ] `.pem` দিয়ে Linux ও Windows থেকে cloud server-এ ঢুকতে পারি
- [ ] একটা key অনেক server-এ পাঠাতে, যাচাই করতে ও সরাতে পারি
- [ ] `~/.ssh/config`, agent, ProxyJump ব্যবহার করি
- [ ] CA দিয়ে certificate sign করতে পারি

## 🧪 Practice

1. `id_lab` নামে ed25519 আর `lab.pem` নামে PEM RSA key বানান। `head -1` দিয়ে পার্থক্য দেখুন।
2. `lab.pem`-এর `.pub` মুছে `ssh-keygen -y` দিয়ে ফিরিয়ে আনুন।
3. দুই বা তিনটা VM-এ loop দিয়ে `id_lab.pub` পাঠান, `BatchMode` দিয়ে যাচাই করুন।
4. `lab.pem`-এর permission `644` করে error দেখুন, তারপর ঠিক করুন।
5. একটা VM-এ password login বন্ধ করে (Module 19.4), `.pem` দিয়ে ঢুকে নতুন আরেকটা key যোগ করুন।
6. একটা key-তে `command="uptime",restrict` দিয়ে আচরণ দেখুন।
7. নিজের CA বানিয়ে ১ ঘণ্টা মেয়াদের (`-V +1h`) certificate দিয়ে `authorized_keys` ছাড়া login করুন।

---

[⬅ পূর্ববর্তী: SSH ও Backup](19-ssh-remote-backup.md) | [Course home](README.md) | [পরবর্তী: Security Hardening ➡](21-security-hardening.md)
