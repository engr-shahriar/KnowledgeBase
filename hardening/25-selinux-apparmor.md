# Module 25: SELinux ও AppArmor: ঘরের ভেতরের তালা

[⬅ পূর্ববর্তী: File, Permission, Mount ও Encryption](24-files-permissions-encryption.md) | [Course home](README.md) | [পরবর্তী: Web Server, TLS ও Database ➡](26-web-tls-database.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 25.1 কেন আরেক তালা?

সাধারণ permission বলে: "মালিক ঠিক করবে কে ঢুকবে।" কিন্তু program hack হলে সে মালিকের পরিচয়েই চলে!

**MAC (Mandatory Access Control)** বলে: "মালিক যা-ই বলুক, স্কুলের নিয়ম সবার উপরে।" বাবুর্চি রান্নাঘরে, লাইব্রেরিয়ান লাইব্রেরিতে। বাবুর্চির হাতে লাইব্রেরির চাবি এলেও দারোয়ান ঢুকতে দেবে না।

| | AppArmor 🟠 | SELinux 🔴 |
|---|---|---|
| Distro | Ubuntu, Debian, SUSE | RHEL, Rocky, Alma, Fedora |
| চেনে কীভাবে | file-এর **পথ** (`/var/www/**`) | গায়ের **label** (`httpd_sys_content_t`) |
| শেখা | সহজ | কঠিন, বেশি শক্তিশালী |

⭐ দুটোই distro-তে আগে থেকে চালু। **আপনার প্রথম কাজ: বন্ধ না করা।** "কাজ করছে না → SELinux বন্ধ" ব্লগের এই পরামর্শ মানে জ্বর হলে থার্মোমিটার ভেঙে ফেলা।

---

## 25.2 AppArmor

```bash
sudo aa-status
```

| Mode | মানে |
|---|---|
| enforce | নিয়ম ভাঙলে আটকাও + লেখো |
| complain | আটকিয়ো না, শুধু লেখো (শেখার সময়) |
| unconfined | কোনো নিয়ম নেই |

### নিজের program-এর জন্য profile

```bash
sudo apt install apparmor-utils apparmor-profiles
sudo aa-genprof /usr/local/bin/myapp      # ১. শেখা শুরু
# ২. অন্য terminal-এ app-এর সব কাজ চালান
# ৩. ফিরে S (scan) চাপুন; প্রতিটা প্রশ্নে Allow / Deny
# ৪. F (finish) → profile enforce
```

Profile দেখতে এমন (`/etc/apparmor.d/usr.local.bin.myapp`):

```
/usr/local/bin/myapp {
  #include <abstractions/base>

  /etc/myapp/config.yml  r,       # পড়তে পারবে
  /var/lib/myapp/**      rw,      # পড়া-লেখা
  network inet stream,            # TCP
  deny /home/**          rwx,     # কখনো না
}
```

| অক্ষর | মানে |
|---|---|
| `r` `w` `k` `m` | পড়া, লেখা, lock, memory-তে চালানোর জন্য আনা |
| `ix` / `Px` | একই profile-এ চালাও / নিজের profile-এ চালাও |
| `*` / `**` | এই folder / ভেতরের সব folder |

```bash
sudo apparmor_parser -r /etc/apparmor.d/usr.local.bin.myapp    # বদলের পর reload
sudo journalctl -k -g 'apparmor="DENIED"' -n 20                # কে আটকাল
sudo aa-logprof                                                # log দেখে নিয়ম যোগের প্রস্তাব
sudo aa-complain /usr/local/bin/myapp                          # সাময়িক ঢিলা
```

DENIED পড়া:

```
apparmor="DENIED" operation="open" profile="/usr/sbin/mysqld" name="/data/mysql/ibdata1" requested_mask="r"
                  └ কী করতে চাইল    └ কে                        └ কোন file             └ কীভাবে
```

সমাধান: `/etc/apparmor.d/local/usr.sbin.mysqld`-এ `/data/mysql/** rwk,` ও `/data/mysql/ r,` যোগ, তারপর reload।

---

## 25.3 SELinux

```bash
getenforce                     # Enforcing চাই
sestatus
ls -Z /var/www/html            # file-এর label
ps -eZ | grep nginx            # process-এর label
```

`system_u:object_r:httpd_sys_content_t:s0`: চার ভাগের মধ্যে **তৃতীয়টা (type)**-ই ৯৯% সময় লাগে। নিয়মটা হলো: "`httpd_t` জামা পরা process শুধু `httpd_sys_content_t` স্টিকার লাগানো file পড়বে।"

### ৪টা সমস্যা, ৪টা ওষুধ ⭐⭐

| লক্ষণ | কারণ | ওষুধ |
|---|---|---|
| File `mv` করার পর 403 | পুরনো স্টিকার সাথে এসেছে | `sudo restorecon -Rv /var/www/html` |
| নতুন folder `/srv/site` | নিয়মে নেই | `sudo semanage fcontext -a -t httpd_sys_content_t "/srv/site(/.*)?"` তারপর `restorecon -Rv /srv/site` |
| নতুন port 8888 | নিয়মে নেই | `sudo semanage port -a -t http_port_t -p tcp 8888` |
| Reverse proxy 502 | web server-এর বাইরে যাওয়া নিষেধ | `sudo setsebool -P httpd_can_network_connect on` |

### কে আটকাল, কেন?

```bash
sudo ausearch -m AVC -ts recent
sudo ausearch -m AVC -ts recent | audit2why       # কারণ, মানুষের ভাষায়
sudo sealert -a /var/log/audit/audit.log          # setroubleshoot-server package
```

⚠️ `audit2allow -M x && semodule -i x.pp` শেষ উপায়। চোখ বুজে চালালে hacker-এর আচরণকেও "অনুমতি" দিয়ে দেবেন।

### সাময়িক পরীক্ষা

```bash
sudo setenforce 0        # permissive: শুধু লেখে, আটকায় না। reboot-এ ফিরবে
sudo setenforce 1        # পরীক্ষা শেষে সাথে সাথে
sudo semanage permissive -a httpd_t      # ভালো উপায়: শুধু একটা জামাকে ঢিলা
sudo semanage permissive -d httpd_t
```

আগে `disabled` ছিল? সরাসরি enforcing দিলে boot আটকাতে পারে। আগে `permissive` + `sudo touch /.autorelabel` + reboot, log পরিষ্কার হলে `enforcing`।

---

## 25.4 Container-এও কাজ করে

Docker/Podman নিজে থেকেই container-কে AppArmor (`docker-default`) বা SELinux (`container_t`) জামা পরায়। Podman/RHEL-এ volume পড়তে না পারলে `-v /data:/data:Z`: `Z` মানে "এই container-এর স্টিকার লাগাও"। ⚠️ `/home` বা `/etc`-তে `:Z` দেবেন না, পুরো host-এর স্টিকার বদলে যাবে।

---

## ✅ Checkpoint

- [ ] MAC কেন, বাবুর্চির উদাহরণে
- [ ] enforce বনাম complain/permissive
- [ ] SELinux-এর ৪ ওষুধ মুখস্থ
- [ ] DENIED / AVC লাইন পড়া
- [ ] `setenforce 0` স্থায়ী সমাধান নয় কেন

## 🧪 Practice

1. 🟠 একটা ছোট script (`cat /etc/hostname; echo x > /var/tmp/t`) বানিয়ে `aa-genprof` দিয়ে শুধু প্রথম কাজটার অনুমতি দিন।
2. 🔴 home থেকে `mv` করে index.html নিয়ে 403 ঘটান, `ausearch` দিয়ে প্রমাণ করে `restorecon` দিন।
3. 🔴 nginx 8888-এ চালান, SELinux enforcing রেখে।

---

[⬅ পূর্ববর্তী: File, Permission, Mount ও Encryption](24-files-permissions-encryption.md) | [Course home](README.md) | [পরবর্তী: Web Server, TLS ও Database ➡](26-web-tls-database.md)
