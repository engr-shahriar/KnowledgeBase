# Module 22: Service কমানো ও systemd Sandbox

[⬅ পূর্ববর্তী: fail2ban ও CrowdSec](21-fail2ban-crowdsec.md) | [Course home](README.md) | [পরবর্তী: Kernel Hardening ➡](23-kernel-sysctl.md)

**Level:** Intermediate → Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 22.1 যা নেই, তা ভাঙা যায় না

প্রতিটা চলমান service একটা করে জানালা। প্রশ্ন একটাই: **"এটা না থাকলে কী ভাঙবে?"** উত্তর "কিছু না" হলে বন্ধ।

```bash
systemctl list-unit-files --type=service --state=enabled
sudo ss -tulpn
```

Server-এ সাধারণত লাগে না: `cups` (printer), `avahi-daemon` (পাড়ায় নিজের নাম ঘোষণা), `bluetooth`, `ModemManager`, `rpcbind` (NFS না থাকলে), desktop GUI, `telnet`, `ftp`।

---

## 22.2 বন্ধ করার তিন মাত্রা

```bash
sudo systemctl disable --now cups.service cups.socket
sudo systemctl mask cups.service
sudo apt purge cups                    # 🔴 dnf remove
```

| Command | মানে | উপমা |
|---|---|---|
| `stop` | এখন বন্ধ, reboot-এ ফিরবে | আলো নেভানো |
| `disable --now` | এখন বন্ধ + boot-এ চালু হবে না | সুইচ বন্ধ |
| `mask` | কেউ চাইলেও চালু হবে না | সুইচে টেপ |
| `purge` / `remove` | program-ই নেই ⭐ | বাতিটাই খুলে ফেলা |

⚠️ `.socket` ভুলবেন না: socket চালু থাকলে কেউ টোকা দিলেই service জেগে ওঠে।

`systemctl list-dependencies --reverse cups` দেখায় কে এর উপর নির্ভর করে। একটা করে বন্ধ করুন, পরীক্ষা করুন।

---

## 22.3 যা থাকবে, তা খাঁচায় ⭐⭐

nginx hack হলেও hacker যেন শুধু nginx-এর ঘরেই আটকে থাকে। systemd-তে এই খাঁচা বানানো কয়েক লাইনের কাজ।

আগে মাপুন:

```bash
systemd-analyze security                    # সব service-এর বিপদের নম্বর
systemd-analyze security nginx.service      # কোথায় কত নম্বর
```

০ = খুব সুরক্ষিত, ১০ = পুরো খোলা।

খাঁচা বানানো, মূল file না ছুঁয়ে:

```bash
sudo systemctl edit myapp.service
```

[`labs/conf/service-hardening.conf`](labs/conf/service-hardening.conf) থেকে লাইন যোগ করুন:

```ini
[Service]
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
RestrictSUIDSGID=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
CapabilityBoundingSet=
SystemCallFilter=@system-service
```

| লাইন | বাচ্চাদের ভাষায় |
|---|---|
| `NoNewPrivileges=yes` | "তুমি বড় হতে পারবে না": sudo/SUID দিয়ে ক্ষমতা বাড়ানো বন্ধ ⭐ |
| `ProtectSystem=strict` | পুরো বাড়ি কাচের আলমারিতে: দেখা যায়, লেখা যায় না |
| `ReadWritePaths=/var/lib/myapp` | শুধু এই খাতায় লেখা যাবে |
| `ProtectHome=yes` | `/home` যেন নেই-ই |
| `PrivateTmp=yes` | নিজের আলাদা `/tmp` |
| `PrivateDevices=yes` | disk, camera ইত্যাদি device দেখবে না |
| `ProtectKernelTunables` / `Modules` | kernel-এর বোতামে হাত নয় |
| `RestrictSUIDSGID=yes` | SUID file বানাতে পারবে না |
| `RestrictAddressFamilies` | শুধু সাধারণ network |
| `CapabilityBoundingSet=` | root-এর সব বিশেষ ক্ষমতা কেড়ে নাও (খালি = কিছুই না) |
| `SystemCallFilter=@system-service` | kernel-কে শুধু সাধারণ অনুরোধ করতে পারবে |

এই পুরো তালিকা দিয়ে একটা সাধারণ Python web service-এ আমাদের মাপা ফল:

```
আগে: Overall exposure level: 9.4 UNSAFE
পরে: Overall exposure level: 1.6 OK
```

---

## 22.4 ভাঙলে কী করব?

সব app সব নিয়ম সহ্য করে না। তাই **একবারে ২–৩টা লাইন**:

```bash
sudo systemctl daemon-reload
sudo systemctl restart myapp
systemctl status myapp
journalctl -u myapp -n 50
```

| সমস্যা | সম্ভাব্য দোষী |
|---|---|
| `Read-only file system` | `ProtectSystem=strict` → `ReadWritePaths=` যোগ করুন |
| `status=31/SYS` | `SystemCallFilter` কিছু আটকেছে |
| 80/443-এ বসতে পারছে না | `CapabilityBoundingSet=CAP_NET_BIND_SERVICE` ও `AmbientCapabilities=CAP_NET_BIND_SERVICE` |
| Java/Node/.NET চলে না | `MemoryDenyWriteExecute=yes` বাদ দিন (JIT) |
| DNS চলে না | `AF_UNIX` / `AF_NETLINK` যোগ |

⚠️ nginx, apache, mariadb নিজে root হয়ে শুরু করে পরে ক্ষমতা ছাড়ে; `CapabilityBoundingSet=` খালি দিলে এরা চালুই হবে না। এদের জন্য শুধু `ProtectHome`, `PrivateTmp`, `ProtectKernel*`, `NoNewPrivileges` দিয়ে শুরু করুন।

---

## 22.5 Network-ও খাঁচার ভেতর

```ini
[Service]
IPAddressDeny=any
IPAddressAllow=localhost 10.0.0.50
```

এই app শুধু নিজের machine আর database-এর সাথে কথা বলবে। Hack হলেও data বাইরে পাঠাতে পারবে না। এ যেন প্রতিটা service-এর নিজের firewall!

---

## 22.6 সম্পদের সীমা

```ini
MemoryMax=1G
CPUQuota=150%
TasksMax=200
```

একটা পাগল (বা hacked) service পুরো server-কে ডোবাতে পারবে না।

---

## 22.7 SUID বনাম capability

root মানে সব চাবির গোছা। **Capability** মানে একটা একটা চাবি:

| চাবি | ক্ষমতা |
|---|---|
| `CAP_NET_BIND_SERVICE` | ১০২৪-এর নিচের port |
| `CAP_NET_ADMIN` | network/firewall বদলানো |
| `CAP_DAC_OVERRIDE` | সব file-এর permission উপেক্ষা |
| `CAP_SYS_ADMIN` | প্রায় root-ই ⚠️ |

```bash
getcap -r / 2>/dev/null                                          # কার কী চাবি আছে
sudo setcap cap_net_bind_service=+ep /usr/local/bin/myapp        # root ছাড়াই 443-এ বসো
```

---

## ✅ Checkpoint

- [ ] stop, disable, mask, purge
- [ ] `.socket`-এর ফাঁদ
- [ ] `systemd-analyze security`
- [ ] `ProtectSystem=strict` + `ReadWritePaths`
- [ ] Capability কী

## 🧪 Practice

1. একটা ছোট service বানান (`python3 -m http.server 8080`, `User=` আলাদা), নম্বর মাপুন, খাঁচা দিন, আবার মাপুন।
2. `ProtectSystem=strict` দিয়ে app-কে file লেখাতে গিয়ে ব্যর্থ করুন, `ReadWritePaths` দিয়ে ঠিক করুন।
3. `IPAddressDeny=any` দিয়ে service-এর ভেতর থেকে `curl` চেষ্টা করুন।
4. নিজের server-এ ৩টা অপ্রয়োজনীয় service খুঁজে বন্ধ করুন, কারণ লিখুন।

---

[⬅ পূর্ববর্তী: fail2ban ও CrowdSec](21-fail2ban-crowdsec.md) | [Course home](README.md) | [পরবর্তী: Kernel Hardening ➡](23-kernel-sysctl.md)
