# Module 30: Multi-tenant: এক server-এ অনেক কোম্পানি

[⬅ পূর্ববর্তী: প্রকল্প](29-sbc-project.md) | [Course home](README.md) | [পরবর্তী: IMS ➡](31-ims-stir-shaken.md)

**Level:** Expert · **সময়:** ৪ ঘণ্টা

---

## 30.1 এক দালান, অনেক অফিস

![এক Kamailio, দুই কোম্পানি](images/multitenant.svg)

Red কোম্পানির extension 100, Blue কোম্পানিরও 100। দুজন আলাদা মানুষ। আলাদা করে **domain**: `100@red.test` আর `100@blue.test`।

| আলাদা হতে হবে | কীভাবে |
|---|---|
| User ও password | `auth_db use_domain` |
| Register তালিকা | `usrloc use_domain` |
| Call-এর সীমা | dialog profile, key = domain |
| Domain তালিকা | `domain` table, reload করা যায় |
| Trunk, নম্বর | `drouting`-এ আলাদা groupid |
| বিল | CDR-এ domain |

---

## 30.2 পুরো config, `cfg/30-multitenant.cfg`

```cfg
#!KAMAILIO
# এক server-এ অনেক কোম্পানি: red.test-এর 100 আর blue.test-এর 100 আলাদা মানুষ
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "domain.so"
loadmodule "dialog.so"

modparam("domain", "db_url", DBURL)
modparam("domain", "register_myself", 1)                     # DB-র domain-গুলোও "myself"
modparam("auth_db|usrloc", "use_domain", 1)        # ⭐ এটা ভুললে দুই 100 মিশে যায়
modparam("dialog", "track_cseq_updates", 0)
modparam("dialog", "profiles_with_value", "tenant")

request_route {
    route(REQINIT);
    route(WITHINDLG);
    if (!is_domain_local("$fd")) { sl_send_reply("403", "Unknown company"); exit; }
    route(AUTH);
    if (is_method("REGISTER")) {
        if ($au != $tU || $fd != $td) { sl_send_reply("403", "Not your account"); exit; }
        save("location");
        exit;
    }
    if ($fd != $rd) { sl_send_reply("403", "Other company"); exit; }   # কোম্পানির বাইরে নয়
    if (is_method("INVITE")) {
        dlg_manage();
        if (!get_profile_size("tenant", "$fd", "$var(n)")) $var(n) = 0;
        if ($var(n) >= 10) { sl_send_reply("486", "Company limit"); exit; }
        set_dlg_profile("tenant", "$fd");
        record_route();
    }
    if (!lookup("location")) { sl_send_reply("404", "User not online"); exit; }
    route(RELAY);
}

include_file "common/routes.cfg"
```

⚠️ **সবচেয়ে বিপজ্জনক line:** `use_domain`। ভুললে সব চলবে, পরীক্ষাও পাস করবে (একটা কোম্পানি থাকলে)। দ্বিতীয় কোম্পানি এলেই Blue-এর call Red-এর ফোনে বাজবে। Parameter-টা `auth_db` আর `usrloc`-এ, `registrar`-এ নয়।

---

## 30.3 চালিয়ে দেখা

```bash
./lab.sh use 30
./lab.sh test 30
```

```text
✅ ৪ জন register
✅ red 100 → red 101
✅ blue 100 → blue 101
✅ red → blue: 403
```

---

## 30.4 নতুন কোম্পানি যোগ, restart ছাড়া

```sql
INSERT INTO domain (domain, did) VALUES ('green.test', 'green');
INSERT INTO subscriber (username, domain, password, ha1, ha1b)
VALUES ('100', 'green.test', '', MD5('100:green.test:greenpass'), '');
```

```bash
./lab.sh cmd domain.reload
./lab.sh cmd domain.dump
```

---

## 30.5 প্রতি কোম্পানির আলাদা setting

`domain_attrs` table, বা একটা htable:

```sql
CREATE TABLE tenant (
  id INT AUTO_INCREMENT PRIMARY KEY,
  key_name VARCHAR(64) NOT NULL, key_type INT NOT NULL DEFAULT 0,
  value_type INT NOT NULL DEFAULT 0, key_value VARCHAR(128) NOT NULL, expires INT NOT NULL DEFAULT 0);
INSERT INTO tenant (key_name, value_type, key_value) VALUES
  ('red.test::limit', 1, '10'), ('red.test::cid', 0, '8809600000001'),
  ('blue.test::limit', 1, '3'), ('blue.test::cid', 0, '8809600000002');
```

```cfg
modparam("htable", "db_url", DBURL)
modparam("htable", "htable", "tenant=>size=8;dbtable=tenant;")
```

```cfg
if ($var(n) >= $sht(tenant=>$fd::limit)) { sl_send_reply("486", "Company limit"); exit; }
uac_replace_from("$sht(tenant=>$fd::cid)", "sip:$sht(tenant=>$fd::cid)@$fd");
```

`./lab.sh cmd htable.reload tenant` দিলে সাথে সাথে চালু।

---

## 30.6 প্রতি কোম্পানির নিজের PBX

`dispatcher`-এ প্রতি কোম্পানির আলাদা set। Set নম্বর `domain_attrs` বা `tenant` htable থেকে:

```cfg
$var(set) = $sht(tenant=>$fd::set);
if (!ds_select_dst("$var(set)", "4")) { sl_send_reply("503", "PBX down"); exit; }
```

FusionPBX বা FreeSWITCH-এর মতো নিজেই multi-tenant PBX হলে সবাই এক set-এ, domain দেখে PBX আলাদা করে।

---

## 30.7 নিরাপত্তা: এক ভাড়াটে যেন আরেকজনের ঘরে না ঢোকে

- [ ] `$fd != $rd` হলে 403
- [ ] `$au`/`$ad` আর `$fU`/`$fd` মেলে
- [ ] Admin panel-এর প্রতিটা query-তে domain আছে
- [ ] এক কোম্পানির বন্যা অন্যদের থামায় না: CPS সীমা domain ধরে
- [ ] CDR download-এ শুধু নিজের domain

---

## ✅ Checkpoint

- [ ] `use_domain` ভুললে কী হয় জানি
- [ ] Restart ছাড়া নতুন কোম্পানি যোগ করেছি

## 🧪 Practice

1. `use_domain` 0 করে test 30 চালান, ফল দেখে ভয় পান, ফেরত দিন।
2. Green কোম্পানি যোগ করে Red থেকে call-এর চেষ্টা করুন।
3. প্রতি কোম্পানির আজকের মিনিট বের করার SQL লিখুন (CDR-এ domain যোগ করে)।

---

[⬅ পূর্ববর্তী: প্রকল্প](29-sbc-project.md) | [Course home](README.md) | [পরবর্তী: IMS ➡](31-ims-stir-shaken.md)
