# Module 09: Database ও password: আসল user

[⬅ পূর্ববর্তী: Transaction ও routing](08-tm-routing.md) | [Course home](README.md) | [পরবর্তী: সাথে আসা kamailio.cfg ➡](10-default-config.md)

**Level:** Intermediate · **সময়:** ৪ ঘণ্টা

---

## 9.1 Digest: password না পাঠিয়ে প্রমাণ

![Digest login](images/digest.svg)

| শব্দ | মানে |
|---|---|
| `realm` | কোন দরজা, সাধারণত domain |
| `nonce` | একবারের প্রশ্ন, server দেয় |
| `HA1` | `MD5(user:realm:password)`। Database-এ এটাই রাখুন, খোলা password নয় ⭐ |
| `response` | HA1, nonce ও method মিশিয়ে বানানো উত্তর |

| Code | কে চায় | Header |
|---|---|---|
| `401` | Registrar নিজে (REGISTER) | `WWW-Authenticate` → `Authorization` |
| `407` | Proxy (INVITE, MESSAGE) | `Proxy-Authenticate` → `Proxy-Authorization` |

`auth_challenge()` নিজেই ঠিকটা বাছে। প্রথমবার 401 বা 407 আসা **সমস্যা নয়**, এটাই নিয়ম।

⚠️ HA1-এর মধ্যে realm মেশানো। Domain বদলালে সব password নতুন করে বানাতে হয়।

---

## 9.2 Database বানানো

```bash
sudo nano /etc/kamailio/kamctlrc       # DBENGINE=MYSQL, password, SIP_DOMAIN
sudo kamdbctl create
```

Lab-এ `./lab.sh db` এটাই করে, তারপর user ঢোকায়।

| Table | কী থাকে |
|---|---|
| `subscriber` | User ও HA1 |
| `location` | Register তালিকা |
| `domain` | নিজের domain |
| `address`, `trusted` | বিশ্বস্ত IP |
| `dispatcher` | PBX তালিকা |
| `dr_gateways`, `dr_rules` | Provider ও rule |
| `acc`, `missed_calls`, `acc_cdrs` | হিসাব |
| `version` | ⚠️ Table-এর গঠন কত নম্বর। না মিললে Kamailio চালু হয় না |

User যোগ (HA1 সহ):

```sql
INSERT INTO subscriber (username, domain, password, ha1, ha1b) VALUES
 ('1005', 'lab.test', '', MD5('1005:lab.test:pass1005'), MD5('1005@lab.test:lab.test:pass1005'));
```

---

## 9.3 Password-এর অংশ, `cfg/common/auth.cfg`

```cfg
# User ও password: auth, auth_db, usrloc, registrar
loadmodule "usrloc.so"
loadmodule "registrar.so"
loadmodule "auth.so"
loadmodule "auth_db.so"

modparam("auth_db", "db_url", DBURL)
modparam("auth_db", "calculate_ha1", 0)          # DB-তে ha1 আছে, খোলা password নয়
modparam("auth_db", "password_column", "ha1")
modparam("auth_db", "load_credentials", "")
modparam("usrloc", "db_url", DBURL)
modparam("usrloc", "db_mode", 2)                 # কাজ memory-তে, কিছুক্ষণ পরপর DB-তে লেখা
modparam("registrar", "max_contacts", 5)
modparam("registrar", "max_expires", 3600)

route[AUTH] {
    if (!is_method("REGISTER") && from_uri != myself && uri != myself) {
        sl_send_reply("403", "Not relaying");    # অচেনা থেকে অচেনায়: আমি রাস্তা নই
        exit;
    }
    if (!is_method("REGISTER") && from_uri != myself) return;
    if (!auth_check("$fd", "subscriber", "1")) {
        auth_challenge("$fd", "1");              # 401 বা 407, সাথে nonce
        exit;
    }
    if (!is_method("REGISTER|PUBLISH")) consume_credentials();   # password-এর header আর সামনে নয়
}
```

| Setting | মানে |
|---|---|
| `calculate_ha1` 0 | DB-তে HA1-ই আছে, হিসাব করতে হবে না |
| `password_column` "ha1" | কোন column পড়বে। ⚠️ `calculate_ha1` 1 হলে "password" |
| `auth_check("$fd", "subscriber", "1")` | `1` = From-এর নাম আর login-এর নাম মিলতে হবে |
| `usrloc db_mode` 2 | Memory-তে কাজ, কিছুক্ষণ পরপর DB-তে (write-back) |

| `db_mode` | কাজ | কখন |
|---|---|---|
| 0 | শুধু memory | পরীক্ষা, DMQ |
| 1 | প্রতি বদলে সাথে সাথে DB | হারালে চলবে না |
| 2 | কিছুক্ষণ পরপর | ⭐ বেশিরভাগ ক্ষেত্রে |
| 3 | শুধু DB | কয়েকটা Kamailio একই DB-তে |

---

## 9.4 মূল config, `cfg/09-auth.cfg`

```cfg
#!KAMAILIO
# Password সহ আসল registrar: user থাকে MariaDB-তে
include_file "common/base.cfg"
include_file "common/auth.cfg"

request_route {
    route(REQINIT);
    route(WITHINDLG);
    route(AUTH);

    if (is_method("REGISTER")) {
        if ($au != $tU) { sl_send_reply("403", "Not your account"); exit; }   # অন্যের নামে register নয়
        save("location");
        exit;
    }
    if (is_method("INVITE|MESSAGE") && $au != $null && $au != $fU) {
        sl_send_reply("403", "Use your own number"); exit;
    }
    if (is_method("INVITE")) record_route();
    if (uri != myself) route(RELAY);
    if (!lookup("location")) { sl_send_reply("404", "User not online"); exit; }
    route(RELAY);
}

include_file "common/routes.cfg"
```

### তিনটা তালা ⭐

| তালা | না থাকলে |
|---|---|
| `from_uri != myself && uri != myself` → 403 | **Open relay**: দুনিয়ার লোক আপনার server দিয়ে call পাঠাবে |
| `$au != $tU` → 403 | 1001 নিজের password দিয়ে 1002-র নামে register করে তার call পেত |
| `$au != $fU` → 403 | অন্যের নম্বর দেখিয়ে call |

`consume_credentials()` password-এর header ফেলে দেয়, যেন পরের server না দেখে।

```bash
./lab.sh use 09
./lab.sh test 09
```

```text
✅ ভুল password: 401
✅ ঠিক password: 200
✅ login করে call
✅ password-এর header সামনে যায়নি
✅ open relay নয়: 403   [SIP/2.0 403 Not relaying]
```

---

## 9.5 সমস্যা

| লক্ষণ | কারণ |
|---|---|
| ঠিক password-এও 401 বারবার | HA1 অন্য realm দিয়ে বানানো; `password_column`/`calculate_ha1` মেলে না |
| `Table 'version' doesn't exist`, চালু হয় না | `kamdbctl create` হয়নি, বা মাঝপথে ভেঙেছে |
| `invalid version N for table` | Upgrade-এর পর table পুরনো ([Module 32](32-deploy-upgrade.md)) |
| Restart-এর পর `bad socket <tls:...>` | খাতায় পুরনো contact এমন দরজার, যেটা এখন আর নেই। ক্ষতি নেই, নতুন register-এ ঠিক |
| DB বন্ধ, সব থেমে | Worker DB-র অপেক্ষায়। HA database, ছোট timeout |

```bash
echo -n '1001:lab.test:pass1001' | md5sum       # DB-র ha1-এর সাথে মিলছে?
```

---

## ✅ Checkpoint

- [ ] 401 ও 407-এর পার্থক্য জানি
- [ ] নিজে HA1 বানিয়ে user যোগ করেছি
- [ ] Open relay কী ও কোন line সেটা ঠেকায় দেখাতে পারি

## 🧪 Practice

1. 1005 যোগ করে 1001-কে call দিন।
2. `$au != $tU` line সরিয়ে 1001-এর password দিয়ে 1002-র নামে register করে দেখুন কী ভয়ানক। তারপর ফেরত দিন।
3. `docker stop db` দিয়ে call করুন। Register থাকা ফোনের কী হয়? `docker start db`।

---

[⬅ পূর্ববর্তী: Transaction ও routing](08-tm-routing.md) | [Course home](README.md) | [পরবর্তী: সাথে আসা kamailio.cfg ➡](10-default-config.md)
