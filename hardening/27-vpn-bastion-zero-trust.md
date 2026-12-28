# Module 27: VPN, Bastion ও Zero Trust: SSH-কে অদৃশ্য করা

[⬅ পূর্ববর্তী: Web Server, TLS ও Database](26-web-tls-database.md) | [Course home](README.md) | [পরবর্তী: Container Hardening ➡](28-container-hardening.md)

**Level:** Advanced · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 27.1 সবচেয়ে ভালো তালা: দরজাটাই না থাকা

SSH-এর port internet-এ একদম না থাকলে password bot, SSH-এর নতুন bug, কিছুই পৌঁছায় না। কিন্তু আপনি ঢুকবেন কীভাবে? **গোপন সুড়ঙ্গ দিয়ে।**

| উপায় | কী | কার জন্য |
|---|---|---|
| **WireGuard** ⭐ | নিজের VPN | প্রায় সবার জন্য |
| **Bastion** (jump host) | একটাই পাহারা দেওয়া গেট, বাকি সব ভেতরে | অনেক server |
| **Tailscale / NetBird** | WireGuard, কিন্তু সেটিং ছাড়া | ছোট team |
| **Cloudflare Tunnel, AWS SSM** | ভেতর থেকে বাইরে connection, কোনো খোলা port নেই | Cloud |

---

## 27.2 WireGuard, ধাপে ধাপে ⭐

WireGuard-এ দুই পক্ষের কাছে একটা করে চাবি-জোড়া, SSH-এর মতোই। ভুল চাবি নিয়ে এলে server **কোনো উত্তরই দেয় না**: port scan-এ বোঝাই যায় না এটা আছে।

**Server-এ:**

```bash
sudo apt install wireguard
sudo sh -c 'umask 077; wg genkey > /etc/wireguard/server.key; wg pubkey < /etc/wireguard/server.key > /etc/wireguard/server.pub'
```

| অংশ | মানে |
|---|---|
| `umask 077` | file শুধু root পড়বে |
| `wg genkey` | গোপন চাবি বানাও |
| `wg pubkey < ...` | গোপন চাবি থেকে তালা (public) বের করো |

`/etc/wireguard/wg0.conf`:

```ini
[Interface]
Address = 10.8.0.1/24
ListenPort = 51820
PrivateKey = <server.key-এর ভেতরের লেখা>

[Peer]
# rahim-এর laptop
PublicKey = <laptop-এর public key>
AllowedIPs = 10.8.0.2/32
```

**Laptop-এ** (Windows, macOS, phone সবার app আছে):

```ini
[Interface]
Address = 10.8.0.2/32
PrivateKey = <laptop-এর private key>

[Peer]
PublicKey = <server.pub>
Endpoint = 198.51.100.20:51820
AllowedIPs = 10.8.0.0/24
PersistentKeepalive = 25
```

| লাইন | মানে |
|---|---|
| `AllowedIPs` (server-এ) | এই চাবির মালিকের ভেতরের ঠিকানা |
| `AllowedIPs` (laptop-এ) | কোন ঠিকানাগুলো সুড়ঙ্গ দিয়ে যাবে। `0.0.0.0/0` দিলে সব internet |
| `PersistentKeepalive` | ২৫ সেকেন্ড পরপর "আছি" (NAT-এর পেছনে থাকলে) |

```bash
sudo systemctl enable --now wg-quick@wg0
sudo wg show                  # "latest handshake" দেখালে সফল
ping 10.8.0.1                 # laptop থেকে
```

---

## 27.3 এবার SSH-কে লুকান

⚠️ ক্রম: আগে VPN দিয়ে SSH চালিয়ে দেখুন, তারপর বাইরের দরজা বন্ধ।

```bash
ssh rahim@10.8.0.1                           # ১. VPN দিয়ে ঢোকা যাচ্ছে? ⭐
```

**ufw:**

```bash
sudo ufw allow 51820/udp comment 'WireGuard'
sudo ufw allow in on wg0 to any port 22 proto tcp comment 'SSH via VPN'
sudo ufw delete allow from 198.51.100.10 to any port 22 proto tcp     # সবার শেষে
```

**nftables:** input chain-এ

```nft
udp dport 51820 accept
iifname "wg0" tcp dport 22 accept
```

বাইরে থেকে `nmap -Pn -p 22` এখন `filtered`। Cloud console-এর দ্বিতীয় দরজাটা খোলা আছে তো?

---

## 27.4 Bastion: এক গেট, অনেক বাড়ি

```
আপনি ─► bastion (একমাত্র public) ─► web1, db1, app1 (শুধু private IP)
```

Laptop-এর `~/.ssh/config`:

```
Host bastion
    HostName 203.0.113.5
    User rahim

Host web1 db1 app1
    User rahim
    ProxyJump bastion
```

`ssh db1` লিখলেই bastion হয়ে যাবে। আপনার চাবি bastion-এ কখনো থামে না, শুধু পার হয়। **Agent forwarding (`-A`) ব্যবহার করবেন না**, `ProxyJump` ভালো।

Bastion-এ: আর কোনো কাজ নয়, 2FA, সব log বাইরে পাঠানো, `AllowTcpForwarding yes` (jump-এর জন্য লাগে) কিন্তু `PermitOpen 10.0.0.11:22 10.0.0.12:22` দিয়ে শুধু চেনা গন্তব্য।

---

## 27.5 SSH Certificate: ৫০ জন, ৫০০ server

প্রতিটা server-এর `authorized_keys`-এ ৫০টা চাবি সামলানো দুঃস্বপ্ন। **CA** (বিশ্বাসী মোহর) বানান: মোহর মারা চাবি হলেই ঢুকতে দাও, আর মোহরের **মেয়াদ** আছে।

```bash
ssh-keygen -t ed25519 -f ssh_ca -C "company CA"                    # একবার; ssh_ca অতি গোপন!
ssh-keygen -s ssh_ca -I rahim -n rahim -V +8h id_ed25519.pub       # ৮ ঘণ্টার পাস
```

| অংশ | মানে |
|---|---|
| `-s ssh_ca` | এই মোহর দিয়ে sign |
| `-I rahim` | log-এ যে নাম দেখাবে |
| `-n rahim` | কোন user হয়ে ঢুকতে পারবে |
| `-V +8h` | ৮ ঘণ্টা পর অচল |

সব server-এ শুধু এক লাইন: `TrustedUserCAKeys /etc/ssh/ssh_ca.pub`। কর্মী চলে গেলে কিছুই মুছতে হয় না, পাস নিজেই মরে।

---

## 27.6 Zero Trust: "ভেতরে আছে মানেই ভালো" নয়

পুরনো চিন্তা: দুর্গের দেয়াল পার হলে সবাই বন্ধু। নতুন চিন্তা: **প্রতিবার, প্রত্যেককে যাচাই করো।**

1. VPN-এর ভেতরেও প্রতিটা server-এর নিজের firewall
2. প্রতিটা app-এ আলাদা login + 2FA (SSO)
3. অল্প সময়ের অনুমতি (certificate, ৮ ঘণ্টা)
4. Server থেকে server-ও শুধু দরকারি port
5. সব কিছুর log

---

## 27.7 Port knocking?

গোপন ক্রমে টোকা দিলে দরজা খোলে। মজার, কিন্তু তারে কান পাতলে ক্রমটা শোনা যায়। এর বদলে WireGuard নিন: একই "অদৃশ্য" সুবিধা, সত্যিকারের crypto সহ।

---

## ✅ Checkpoint

- [ ] WireGuard-এর দুই দিকের `AllowedIPs`
- [ ] VPN পরীক্ষা **আগে**, port 22 বন্ধ **পরে**
- [ ] ProxyJump বনাম agent forwarding
- [ ] SSH certificate-এর লাভ
- [ ] Zero trust এক বাক্যে

## 🧪 Practice

1. দুই VM-এ WireGuard বানিয়ে SSH শুধু `wg0`-তে রাখুন, বাইরে থেকে `nmap` দিয়ে প্রমাণ দিন।
2. ভুল public key দিয়ে দেখুন server কী উত্তর দেয় (tcpdump-এ)।
3. ৫ মিনিটের SSH certificate বানান, ৬ মিনিট পর ঢোকার চেষ্টা করুন।

---

[⬅ পূর্ববর্তী: Web Server, TLS ও Database](26-web-tls-database.md) | [Course home](README.md) | [পরবর্তী: Container Hardening ➡](28-container-hardening.md)
