# Module 28: নিরাপত্তা: toll fraud থেকে পুরনো ছিদ্র

[⬅ পূর্ববর্তী: Agent API](27-agent-api-and-crm.md) | [Course home](README.md) | [পরবর্তী: Backup ➡](29-backup-and-update.md)

**Level:** Expert · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![আক্রমণের চার রাস্তা, চার দেয়াল](images/security.svg)

Hack হওয়া VICIdial মানে শুধু data চুরি নয়। এক রাতে আপনার trunk দিয়ে দামি দেশে হাজার call, সকালে $৫,০০০ বিল। এটাকে বলে **toll fraud**।

## 28.1 চারটা রাস্তা

| রাস্তা | কীভাবে ঢোকে | দেয়াল |
|---|---|---|
| **SIP (5060)** | দুর্বল ফোন password অনুমান | Firewall whitelist, লম্বা password |
| **Web (443)** | Default বা দুর্বল user, পুরনো ছিদ্র | Update, whitelist, 2FA |
| **SSH (22)** | Password অনুমান | Key, IP সীমা |
| **ভেতরের মানুষ** | পুরনো কর্মীর login, lead চুরি | অনুমতি কমানো, log |

## 28.2 প্রথম দিনেই বদলানো

- [ ] ViciBox-এর `root` / `vicidial`
- [ ] VICIdial-এর `6666` / `1234`
- [ ] **Default phone password** ও সব নমুনা ফোন
- [ ] API user আলাদা, `API Only User` = `1`
- [ ] Database-এর `cron` / `1234` (internet-এ 3306 বন্ধ থাকলে তাড়া নেই, কিন্তু 3306 **কখনো** খোলা নয়)

```bash
ss -lntup | grep -E ':(3306|5038|4577)\b'    # বাইরের IP-তে শোনা উচিত নয় (একক server-এ)
nmap -Pn -p 22,80,443,3306,5038,5060,5061,8088,8089 YOUR_PUBLIC_IP   # অন্য জায়গা থেকে, নিজের server-এই
```

## 28.3 Firewall: চেনা IP ছাড়া সব বন্ধ

ViciBox 13-এর firewall-এ তৈরি আছে ([Module 04](04-install-vicibox.md)):

| জিনিস | কী |
|---|---|
| **ViciWhite** | Admin → IP Lists-এ লেখা IP-গুলোই ঢোকে ⭐ |
| **Dynamic portal** (port 446) | বাড়ির agent login করলে তাঁর IP নিজে খুলে যায় |
| **ViciBlack** | পরিচিত খারাপ IP |
| **Geo block** | দেশ ধরে বন্ধ |

ক্রম: আগে নিজের অফিসের IP ViciWhite-এ, **তারপর** whitelist চালু। উল্টো করলে নিজেই আটকে যাবেন। Provider-এর console হাতে রাখুন।

SIP port internet-এ সবার জন্য খুললে কয়েক মিনিটের মধ্যে scanner আসে, এটা স্বাভাবিক। Provider আর agent-এর IP ছাড়া খুলবেন না।

## 28.4 পুরনো ছিদ্র: update কেন বাঁচায়

২০২৪-এর **CVE-2024-8503** আর **CVE-2024-8504** একসাথে ভয়ংকর ছিল: login ছাড়াই database থেকে তথ্য পড়া, তারপর admin হয়ে server-এ command চালানো। SVN **r3848**-এ ঠিক হয়েছে।

```bash
grep -E "revision|svn" /etc/astguiclient.conf ; mysql asterisk -e "SELECT svn_version, db_schema_version FROM system_settings"
```

Admin পাতার একদম নিচে VERSION আর BUILD-ও থাকে। r3848-এর আগের হলে **আজই** update ([Module 29](29-backup-and-update.md)), আর পুরনো password সব বদলান, কারণ কেউ আগেই নিয়ে থাকতে পারে।

## 28.5 Password ও 2FA

- **Password encryption**: Default-এ user-এর password database-এ খোলা লেখা থাকে। `ADMIN_bcrypt_convert.pl` bcrypt-এ নেয়:

```bash
/usr/share/astguiclient/ADMIN_bcrypt_convert.pl --debugX --test     # আগে test
/usr/share/astguiclient/ADMIN_bcrypt_convert.pl --debugX
```

  Backup ছাড়া নয়। `--clear-plaintext-pass` দিলে খোলা password মোছে, তার আগে সবাই login করতে পারছেন দেখুন। সব web server-এ `Crypt::Eksblowfish::Bcrypt` perl module লাগে।

- **2FA**: System Settings → **Two-Factor Admin Auth Hours**, **Two-Factor Agent Auth Hours**, আর একটা `2FA_SETTINGS` container। Code আসে email, phone call বা SMS-এ। Admin-দের জন্য চালু রাখা উচিত।

- এই course-এর lab-এ encryption আর 2FA চালানো হয়নি।

## 28.6 কম অনুমতি

| মানুষ | Level | কী পাবেন না |
|---|---|---|
| Agent | ১ | Lead search, export |
| Team lead | ৭ | Lead export, user বদল |
| Manager | ৮ | System settings, servers |
| Admin | ৯ | সব, ১ থেকে ২ জন |

**Export Leads** আর **Download lists** মানে পুরো ব্যবসা pendrive-এ। কার আছে গুনুন:

```sql
SELECT user, full_name, user_level, export_reports, download_lists, modify_users
FROM vicidial_users WHERE active='Y' AND (export_reports='1' OR download_lists='1');
```

চাকরি ছাড়লে **সেই দিনই** user আর তাঁর ফোন দুটোই `Active = N`।

## 28.7 Toll fraud: যদি ঢুকেই পড়ে

তিনটা দেয়াল আগে থেকেই তুলে রাখুন:

1. **Provider-এ**: prepaid, auto-recharge সীমিত, দরকারি দেশ ছাড়া সব বন্ধ ⭐ সবচেয়ে কাজের।
2. **Dialplan-এ**: Carrier-এ শুধু `_91NXXNXXXXXX`-এর মতো নির্দিষ্ট pattern। `_X.` কখনো নয়।
3. **সতর্কতা**: রাতে call হলে জানা।

```sql
-- অফিস বন্ধের সময়ে বাইরে call?
SELECT number_dialed, start_time, length_in_sec, channel FROM call_log
WHERE start_time>=CURDATE() AND (HOUR(start_time)<8 OR HOUR(start_time)>=21) ORDER BY start_time DESC LIMIT 20;
```

ঘটে গেলে, এই ক্রমে:

1. Provider-এর panel-এ trunk **বন্ধ**। এক মিনিটও দেরি নয়।
2. `asterisk -rx "pjsip show contacts"`: অচেনা IP?
3. Log আর database copy করে রাখা (প্রমাণ), **তারপর** সব password বদল।
4. কোন রাস্তায় ঢুকেছে জানা না গেলে server নতুন করে বসানো, পুরনোটা মেরামত করে চালানো নয়।
5. Provider-কে লিখিত জানানো।

## 28.8 মাসিক দশ মিনিট

- [ ] `vicibox` → System updates, ViciDial update
- [ ] `vicidial_admin_log`-এ অচেনা বদল
- [ ] Active user = আসল কর্মী?
- [ ] ViciWhite-এ পুরনো IP
- [ ] Backup থেকে এক table ফেরানো পরীক্ষা ([Module 29](29-backup-and-update.md))

আরও গভীরে: [Server Hardening course](../hardening/README.md)।

## ✅ Checkpoint

- [ ] চার রাস্তা চার দেয়াল বলতে পারি
- [ ] নিজের server-এর revision দেখতে পারি
- [ ] Toll fraud হলে প্রথম কাজ কী জানি
- [ ] SELinux বা firewall "বন্ধ করে দেওয়া" কেন সমাধান নয় জানি

## 🧪 Practice

Lab-এ উপরের "কার export অনুমতি আছে" query চালান। `apiuser`-এর কোনটা আসলে লাগে না? **API Allowed Functions**-এ শুধু `add_lead` আর `lead_search` রেখে বাকিগুলো চেষ্টা করুন।

---

[⬅ পূর্ববর্তী: Agent API](27-agent-api-and-crm.md) | [Course home](README.md) | [পরবর্তী: Backup ➡](29-backup-and-update.md)
