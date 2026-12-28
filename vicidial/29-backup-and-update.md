# Module 29: Backup, restore ও update

[⬅ পূর্ববর্তী: নিরাপত্তা](28-security.md) | [Course home](README.md) | [পরবর্তী: Cluster ➡](30-cluster.md)

**Level:** Advanced · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Backup-এর তিন ভাগ আর পরীক্ষার চক্র](images/backup.svg)

> যে backup থেকে কখনো ফেরানো হয়নি, সেটা backup নয়, আশা।

## 29.1 কী কী হারাতে পারেন

| ভাগ | কোথায় | হারালে |
|---|---|---|
| **Database** ⭐ | MariaDB `asterisk` | Lead, setting, ইতিহাস, সব |
| **Web ও config** | `/etc`, `/srv/www` | নিজের বদল, audio store |
| **Dialer** | `/usr/share/astguiclient`, voicemail, sounds | কিছু আওয়াজ |
| **Recording** | `monitorDONE` | ⚠️ নিচের কোনো backup-এ **নেই**, আলাদা রাখতে হয় |

## 29.2 ViciBox 13: `vicibox` → Backups

1. **Backup server**: SFTP ⭐, ঠিকানা, login। **অন্য জায়গার** server, একই rack নয়।
2. **GPG key IDs** বা **passphrase**: backup-এ সব গ্রাহকের নাম নম্বর, তাই এনক্রিপ্ট। Passphrase হারালে backup-ও গেল, দুই জায়গায় লিখে রাখুন।
3. **Mail failures to**: ব্যর্থ হলে জানা।
4. **Back up every night** টিক, কী কী: Databases, Configuration and web files, Dialer files।
5. **Test login** → **Test backup** → **Save** → **Back up now**।
6. **List backups**: সত্যি পৌঁছেছে?

হাতে:

```bash
vicibox-backup --type=all --test --verbose
```

```
0 3 * * * /usr/bin/vicibox-backup --type=all
```

Setting থাকে `/etc/vicibox-backup.conf`-এ (শুধু root পড়তে পারে, না হলে script চলে না)। পুরনো backup মোছা backup server-এর কাজ, এখানে থেকে হয় না।

## 29.3 VICIdial-এর নিজের script

ViciBox না হলে, বা চট করে একটা copy:

```bash
mkdir -p /root/vicibackup
/usr/share/astguiclient/ADMIN_backup.pl --archive_path=/root/vicibackup --debug
```

Lab-এ ১০ সেকেন্ডে ৭৯ MB-র একটা file:

```
172.30.7.10_ALL_1.tar.gz
├── 172.30.7.10asterisk1.gz        ← database
├── 172.30.7.10_CONF_1.tar         ← /etc/asterisk
├── 172.30.7.10_WEB_1.tar
├── 172.30.7.10_BIN_1.tar
├── 172.30.7.10_SOUNDS_1.tar
├── 172.30.7.10_VOICEMAIL_1.tar
└── 172.30.7.10_LINUX_1.tar
```

নামের `1` হলো সপ্তাহের বার (সোমবার)। তাই ৭ দিন পর **নিজেই পুরনোটার উপর লেখে**: জায়গা বাঁচে, কিন্তু ৮ দিন আগের ভুল ফেরানো যায় না। মাসে একটা আলাদা সরিয়ে রাখুন।

| Option | কখন |
|---|---|
| `--db-without-logs` | শুধু lead আর setting, ছোট file |
| `--db-settings-only` | নতুন server-এ একই setup |
| `--without-sounds` | |
| `--ftp-transfer` | FTP server-এ পাঠানো |

⚠️ MyISAM table dump-এর সময় আটকে থাকে। তাই রাতে, আর বড় system-এ replica থেকে ([Module 30](30-cluster.md))।

## 29.4 ফেরানোর মহড়া ⭐

Production-এ নয়, পাশে আরেকটা database বানিয়ে। Lab-এ যেভাবে করেছি:

```bash
cd /root/vicibackup && mkdir -p r && tar xzf 172*_ALL_1.tar.gz -C r
DB=$(find r -name '*asterisk1.gz')
mysql -e "CREATE DATABASE resttest"
zcat "$DB" | mysql resttest
mysql -e "SELECT table_schema, COUNT(*) tables FROM information_schema.tables
          WHERE table_schema IN ('asterisk','resttest') GROUP BY 1;
          SELECT COUNT(*) leads FROM resttest.vicidial_list"
```

```
table_schema  tables
asterisk      346
resttest      346
leads
57
```

দুদিকে ৩৪৬ table, lead-ও সমান। শেষে `mysql -e "DROP DATABASE resttest"`। কত মিনিট লাগল লিখে রাখুন, দুর্যোগে client প্রথমে এটাই জিজ্ঞেস করবে।

**ভুলে একটা list মুছে ফেলেছেন?** পুরো restore নয়, `resttest` থেকে শুধু ওটা:

```sql
INSERT INTO asterisk.vicidial_list SELECT * FROM resttest.vicidial_list WHERE list_id=1001;
INSERT INTO asterisk.vicidial_lists SELECT * FROM resttest.vicidial_lists WHERE list_id=1001;
```

## 29.5 Server পুরো গেলে

1. নতুন hardware-এ একই ViciBox version।
2. `/etc/vicibox-backup.conf` ফিরিয়ে আনা (তাই এটার আলাদা copy রাখুন)।
3. `vicibox` → **Restore Server** → backup server থেকে database নামায়, খোলে, বসায়।
4. Web বা dialer-এর file লাগলে archive থেকে `tar` দিয়ে শুধু দরকারিগুলো।
5. নতুন IP হলে: `ADMIN_update_server_ip.pl` (পুরনো ও নতুন IP), DNS, provider-এর whitelist।
6. একটা test call সব দিকে: outbound, inbound, recording।

## 29.6 Update

| কী | `vicibox` menu | নিয়ম |
|---|---|---|
| OS, Asterisk, MariaDB | **System updates (zypper)** → System update (zypper up) | Agent নেই এমন সময়ে, শেষে reboot |
| VICIdial | **ViciDial update (SVN)** | ⭐ আগে master DB, তারপর বাকিরা |

VICIdial update-এর আগে:

- [ ] কী বদলাচ্ছে তালিকা পড়েছি
- [ ] **Back up the database first** টিক (`/root/vicibox-asterisk-DATE-rREV.sql`)
- [ ] নিজের বদলানো file-এর copy (`extensions.conf`, `options.php`, `vdc_...`), update এগুলো বদলে দিতে পারে
- [ ] শুক্রবার বিকেলে নয়
- [ ] পরে test call আর report

⛔ **পেছনে ফেরা যায় না**: database-এর গঠন বদলায়, পুরনো revision-এ নামানো supported নয়। একমাত্র ফেরা হলো backup।

ViciBox না হলে হাতে:

```bash
cd /usr/src/astguiclient/trunk && svn info | grep Revision && svn up
mysql asterisk -e "SELECT db_schema_version FROM system_settings"
# extras/upgrade_2.14.sql চালানো, তারপর: perl install.pl
```

## 29.7 ViciBox 13.0.0-র একটা ফাঁদ

Binary log কখনো মোছে না, `/` ভরে গিয়ে MariaDB থামে:

```bash
mariadb -N -e "SELECT @@slave_connections_needed_for_purge"   # 1 হলে সমস্যা
ls -lh /var/lib/mysql/mysql-bin.*
```

ঠিক করা:

```bash
grep -q slave_connections_needed_for_purge /etc/my.cnf.d/replication.cnf || \
  sed -i '/^expire_logs_days/a loose-slave_connections_needed_for_purge = 0' /etc/my.cnf.d/replication.cnf
mariadb -e "SET GLOBAL slave_connections_needed_for_purge = 0; FLUSH BINARY LOGS;"
```

## ✅ Checkpoint

- [ ] Recording backup-এ থাকে না, মনে আছে
- [ ] আলাদা database-এ restore করে মিলিয়েছি
- [ ] Update-এর ক্রম (master DB আগে) জানি
- [ ] Downgrade কেন হয় না জানি

## 🧪 Practice

Lab-এ backup নিন, list `1002`-এর সব lead মুছুন (`DELETE`-এর আগে `SELECT COUNT(*)`), তারপর `resttest` থেকে শুধু সেই list ফেরান।

---

[⬅ পূর্ববর্তী: নিরাপত্তা](28-security.md) | [Course home](README.md) | [পরবর্তী: Cluster ➡](30-cluster.md)
