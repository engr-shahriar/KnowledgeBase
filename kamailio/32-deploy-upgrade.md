# Module 32: আসল server-এ বসানো, git, upgrade

[⬅ পূর্ববর্তী: IMS](31-ims-stir-shaken.md) | [Course home](README.md) | [পরবর্তী: সমস্যা সমাধানের playbook ➡](33-troubleshooting.md)

**Level:** Expert · **সময়:** ৪ ঘণ্টা

---

## 32.1 Config-ও code

![পরীক্ষা থেকে আসল server পর্যন্ত](images/deploy.svg)

রাত ২টায় `nano kamailio.cfg` আর restart: এভাবেই বেশিরভাগ দুর্ঘটনা। বদলে একটা রাস্তা বানান।

| ধাপ | কীভাবে |
|---|---|
| ১. Git | `/etc/kamailio` একটা private repository |
| ২. বানান পরীক্ষা | `kamailio -c` |
| ৩. সত্যি চালানো | Docker-এ চালু হয় কি না (`-c` যথেষ্ট নয়) |
| ৪. Call পরীক্ষা | `tests/test.py`-এর মতো |
| ৫. একটা server-এ | Standby-তে আগে |
| ৬. বাকিতে | |

---

## 32.2 Password git-এ নয়

`/etc/kamailio/secrets.cfg` (git-এ নেই, `chmod 640`, `root:kamailio`):

```cfg
#!define DBURL "mysql://kamailio:আসল_password@10.0.1.8/kamailio"
#!define TOPOH_KEY "লম্বা_random"
```

মূল config-এ:

```cfg
include_file "secrets.cfg"
#!trydef DBURL "mysql://kamailio:kamailiorw@localhost/kamailio"
```

`import_file` দিলে file না থাকলেও চলে, `include_file` দিলে না থাকলে থামে। ⭐ Secret-এ `include_file`: ভুল password নিয়ে চুপচাপ চালু হওয়ার চেয়ে না চলা ভালো।

---

## 32.3 CI: প্রতি push-এ পরীক্ষা

`.github/workflows/kamailio.yml`:

```yaml
name: kamailio
on: [push]
jobs:
  check:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
      - run: sudo apt-get update && sudo apt-get install -y kamailio kamailio-mysql-modules kamailio-tls-modules
      - run: cp ci/secrets.example.cfg secrets.cfg
      - run: kamailio -c -f kamailio.cfg
```

⚠️ Ubuntu 24.04-এর Kamailio 5.7। আসল server-এ 6.1 হলে CI-তেও 6.1 দিন (container image বা kamailio.org-এর repository)। এই workflow চালিয়ে দেখা হয়নি।

---

## 32.4 Restart ছাড়া কী বদলানো যায়

| বদল | Command |
|---|---|
| PBX তালিকা | `dispatcher.reload` |
| Provider ও rule | `drouting.reload` |
| Dialplan | `dialplan.reload` |
| বিশ্বস্ত IP | `permissions.addressReload` |
| Domain | `domain.reload` |
| htable | `htable.reload নাম` |
| Certificate | `tls.reload` |
| Lua / Python | `app_lua.reload`, `app_python3s.reload` |
| **নিজের ভাষার routing** | ❌ Restart |

Restart-এ কী হারায়: চলমান কথা নয়, কিন্তু TCP/TLS/WSS connection আর memory-তে থাকা htable। `db_mode 2` হলে শেষ মিনিটের register-ও হারাতে পারে, যদি জোর করে মারা হয়। `systemctl restart` ভদ্রভাবে বন্ধ করে।

নিরাপদ restart, দুই server হলে:

1. Standby-তে নতুন config, restart, পরীক্ষা call
2. VIP standby-তে সরান (`systemctl stop keepalived` active-এ)
3. ৫ মিনিট দেখুন
4. পুরনোটায় একই কাজ

---

## 32.5 Upgrade

### ছোট: 6.1.5 → 6.1.6

শুধু bug সারাই। Config ও DB একই।

```bash
sudo apt update && sudo apt install --only-upgrade 'kamailio*'
kamailio -c && sudo systemctl restart kamailio
```

### বড়: 6.0 → 6.1

- [ ] Guide পড়ুন: `kamailio.org/wiki/install/upgrade/6.0.x-to-6.1.0`
- [ ] DB backup
- [ ] SQL চালান (নিচে)
- [ ] Repository-র নাম `kamailio60` → `kamailio61`
- [ ] Staging-এ সব test
- [ ] ফেরার পথ: পুরনো package আর DB dump হাতে

| কোথা থেকে | কী বদলায় |
|---|---|
| 6.0 → 6.1 | `acc_cdrs.duration` বড় হয়েছে; `app_java`, `db_berkeley`, `db_perlvdb` বাদ |
| 5.8 → 6.0 | `htable`-এর column বড়; `app_lua_sr`, `app_sqlang`, `auth_identity` বাদ; `dialog`-এর `dlg_flag` বাদ (`dlg_manage()` দিন); `app_python3`-র পুরনো function বাদ |

6.0 → 6.1:

```sql
ALTER TABLE acc_cdrs CHANGE COLUMN `duration` `duration` FLOAT(13,6) DEFAULT 0 NOT NULL;
UPDATE version SET table_version = 3 WHERE table_name = 'acc_cdrs';
```

5.8 → 6.0:

```sql
ALTER TABLE htable MODIFY key_name VARCHAR(256) NOT NULL DEFAULT '';
ALTER TABLE htable MODIFY key_value VARCHAR(512) NOT NULL DEFAULT '';
```

⭐ দুই ধাপ একসাথে লাফ দিলে (5.7 → 6.1) মাঝের **প্রতিটা** guide-এর SQL ক্রমে চালান: 5.7→5.8, 5.8→6.0, 6.0→6.1।

`version` table-এর নম্বর না মিললে Kamailio চালু হয় না। এটা বিরক্তি নয়, রক্ষা।

---

## 32.6 Backup

```bash
#!/bin/sh
set -e
d=/var/backups/kamailio/$(date +%F); mkdir -p "$d"
tar czf "$d/etc.tgz" /etc/kamailio /etc/rtpengine /etc/keepalived 2>/dev/null || true
mysqldump --single-transaction kamailio | gzip > "$d/db.sql.gz"
find /var/backups/kamailio -mindepth 1 -maxdepth 1 -mtime +30 -exec rm -rf {} +
```

⚠️ ফেরত আনার পরীক্ষা ছাড়া backup শুধু একটা আশা। ৩ মাসে একবার নতুন VM-এ ফেরত এনে call করুন।

---

## 32.7 নতুন server চালুর তালিকা ⭐

- [ ] `SHM_MEMORY`, `PKG_MEMORY` ঠিক করা ([Module 27](27-performance.md))
- [ ] `debug=2`-এর বেশি নয়, logrotate আছে
- [ ] Default password (`kamailiorw`) বদলানো
- [ ] `user_agent_header` ও `server_header`-এ version লুকানো
- [ ] Firewall: শুধু দরকারি port
- [ ] Open relay পরীক্ষা: বাইরের IP থেকে 403 বা নীরবতা
- [ ] Certificate নবায়নের hook চালিয়ে দেখা
- [ ] Alert নিজের ফোনে আসে, পরীক্ষা করা
- [ ] Reboot করে সব নিজে ওঠে
- [ ] ফেরার পথ লিখে রাখা

---

## ✅ Checkpoint

- [ ] আমার config git-এ, password বাইরে
- [ ] কোন বদলে restart লাগে, কোনটায় না, জানি
- [ ] বড় upgrade-এর ধাপ বলতে পারি

## 🧪 Practice

1. Lab-এর config একটা private repo-তে তুলে CI বসান।
2. `./lab.sh sql`-এ `UPDATE version SET table_version=1 WHERE table_name='subscriber'` দিয়ে `./lab.sh use 09` চালান। Error পড়ুন, তারপর `7` দিয়ে ঠিক করুন।

---

[⬅ পূর্ববর্তী: IMS](31-ims-stir-shaken.md) | [Course home](README.md) | [পরবর্তী: সমস্যা সমাধানের playbook ➡](33-troubleshooting.md)
