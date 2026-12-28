# Module 14: Trunk ও LCR: দুনিয়ার সাথে জোড়া

[⬅ পূর্ববর্তী: Dispatcher](13-dispatcher.md) | [Course home](README.md) | [পরবর্তী: নিরাপত্তা ➡](15-security.md)

**Level:** Intermediate · **সময়:** ৬ ঘণ্টা

---

## 14.1 একটা outgoing call-এর পথ

![নম্বর ঠিক করা থেকে provider বাছা](images/trunk.svg)

| ধাপ | কী | কোন module |
|---|---|---|
| ১ | User-এর লেখা নম্বর এক ধরনে আনা | `dialplan` |
| ২ | Prefix দেখে provider বাছা (LCR) | `drouting` |
| ৩ | Provider না পারলে পরেরজন | `failure_route` |
| ৪ | Provider password চাইলে দেওয়া | `uac` |

**LCR** = Least Cost Routing: একই জায়গায় যাওয়ার কয়েকটা পথ থাকলে আগে সস্তাটা।

---

## 14.2 ধাপ ১: নম্বর এক ধরনে আনা

মানুষ `01712345678`, `+8801712345678`, `008801712345678` সবই লেখে। Provider চায় `8801712345678` (E.164, `+` ছাড়া)।

`dialplan` table:

| `match_exp` | `subst_exp` | `repl_exp` | উদাহরণ |
|---|---|---|---|
| `^01[3-9][0-9]{8}$` | `^0(1[3-9][0-9]{8})$` | `880\1` | 01712345678 → 8801712345678 |
| `^00[1-9][0-9]{6,14}$` | `^00(.*)$` | `\1` | 00880... → 880... |
| `^\+[1-9][0-9]{6,14}$` | `^\+(.*)$` | `\1` | +880... → 880... |

```cfg
if (!dp_translate("1", "$rU/$rU")) { sl_send_reply("484", "Wrong number"); exit; }
```

প্রথম `$rU` ইনপুট, দ্বিতীয়টা ফল রাখার জায়গা। কোনো নিয়ম না মিললে false: ভুল নম্বর provider-এর কাছে যাওয়ার আগেই থামল।

---

## 14.3 ধাপ ২: Provider বাছা

`dr_gateways`: কে কে আছে।

| gwid | address | attrs |
|---|---|---|
| 1 | 172.30.0.60:5060 | cheap (ইচ্ছা করে মৃত) |
| 2 | 172.30.0.50:5060 | good |
| 3 | 172.30.0.50:5060 | login |

`dr_rules`: কোন prefix কার।

| groupid | prefix | gwlist | মানে |
|---|---|---|---|
| 1 | 880 | `1,2` | Bangladesh: আগে 1, না পারলে 2 |
| 1 | 1 | `3` | USA: 3 |

⭐ সবচেয়ে **লম্বা** মিলটা জেতে। `880` আর `88017` দুটোই থাকলে 01712... যাবে `88017`-তে।

| `gwlist` লেখা | মানে |
|---|---|
| `1,2` | ক্রমে |
| `1,2;3` | `;` দিয়ে দল। `sort_order` 1 হলে প্রতি দলের ভেতরে এলোমেলো, দলগুলো ক্রমে |

বদলালে: `./lab.sh cmd drouting.reload`

---

## 14.4 পুরো config, `cfg/14-trunk.cfg`

```cfg
#!KAMAILIO
# Provider: নম্বর ঠিক করা (dialplan), প্রতি prefix-এ provider বাছা (drouting), নিজে login (uac)
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "dialplan.so"
loadmodule "drouting.so"
loadmodule "permissions.so"
loadmodule "uac.so"

modparam("dialplan", "db_url", DBURL)
modparam("drouting", "db_url", DBURL)
modparam("drouting", "ruri_avp", '$avp(dr_ruri)')
modparam("drouting", "attrs_avp", '$avp(dr_attrs)')
modparam("permissions", "db_url", DBURL)
modparam("permissions", "load_backends", 1)
modparam("uac", "auth_realm_avp", "$avp(arealm)")
modparam("uac", "auth_username_avp", "$avp(auser)")
modparam("uac", "auth_password_avp", "$avp(apass)")
modparam("uac", "reg_db_url", DBURL)
modparam("uac", "reg_contact_addr", "172.30.0.5:5060")
modparam("uac", "reg_timer_interval", 10)
modparam("uac", "reg_retry_interval", 30)

request_route {
    route(REQINIT);
    route(WITHINDLG);

    if (is_method("INVITE") && allow_source_address("1")) route(INBOUND);   # provider থেকে
    route(AUTH);
    if (is_method("REGISTER")) { save("location"); exit; }
    if (is_method("INVITE")) record_route();
    if (lookup("location")) route(RELAY);
    route(OUTBOUND);
}

# Provider → আমাদের নম্বর → ভেতরের ফোন
route[INBOUND] {
    record_route();
    if (uac_reg_lookup("$rU", "$ru")) xlog("L_INFO", "trunk account থেকে: $ru\n");
    if ($rU == "8809600000001" || $rU == "trunk1") $rU = "1001";            # DID → extension
    $rd = "lab.test"; $rp = $null;
    if (!lookup("location")) { sl_send_reply("480", "Try later"); exit; }
    route(RELAY);
}

route[OUTBOUND] {
    if (from_uri != myself) { sl_send_reply("403", "Forbidden"); exit; }
    if (!dp_translate("1", "$rU/$rU")) { sl_send_reply("484", "Wrong number"); exit; }
    xlog("L_INFO", "ঠিক করা নম্বর: $rU\n");
    if (!do_routing("1")) { sl_send_reply("503", "No route to $rU"); exit; }
    xlog("L_INFO", "provider: $rd ($avp(dr_attrs))\n");
    if ($avp(dr_attrs) == "login") uac_replace_from("", "sip:trunk1@172.30.0.50");   # এই provider From-এ account নাম চায়
    t_on_failure("CARRIER_NEXT");
    route(RELAY);
}

failure_route[CARRIER_NEXT] {
    if (t_is_canceled()) exit;
    if (t_check_status("401|407")) {                     # provider password চাইছে
        $avp(auser) = "trunk1"; $avp(apass) = "trunkpass"; $avp(arealm) = "asterisk";
        if (uac_auth()) { t_on_failure("CARRIER_NEXT"); route(RELAY); }
    }
    if (t_check_status("5[0-9][0-9]") || (t_branch_timeout() && !t_branch_replied())) {
        if (next_routing()) {
            xlog("L_WARN", "পরের provider: $rd\n");
            t_on_failure("CARRIER_NEXT");
            route(RELAY);
        }
    }
}

include_file "common/routes.cfg"
```

### Provider তিনভাবে চেনে

| ধরন | কী করতে হয় |
|---|---|
| **IP** | তাদের panel-এ আপনার IP দিন। এদিকে তাদের IP `address` table-এ |
| **প্রতি call-এ password** | 401/407 এলে `failure_route`-এ `uac_auth()` |
| **Register** | `uacreg` table-এ একটা row, Kamailio নিজেই login করে রাখে |

`uac_auth()` থেকে সাবধান:

- এটা চলার পর CSeq বদলায়। Provider কড়া হলে `dialog` module-এর `track_cseq_updates` লাগে।
- Password config-এ না লিখে database থেকে আনুন।

### Register দেখা

```bash
./lab.sh cmd uac.reg_dump
./lab.sh cmd uac.reg_reload      # table বদলালে
```

| `flags` | মানে |
|---|---|
| 20 (4 + 16) | ✅ Online |
| 2 সহ | চেষ্টা চলছে |
| 1 সহ | বন্ধ করা |

---

## 14.5 চালিয়ে দেখা

```bash
./lab.sh use 14
./lab.sh test 14
./lab.sh trunk-test          # provider থেকে ভেতরে call
```

```text
✅ 01712345678: মৃত provider পেরিয়ে ভালোটায়
✅ 008801712345678: মৃত provider পেরিয়ে ভালোটায়
✅ +8801712345678: মৃত provider পেরিয়ে ভালোটায়
✅ password চাওয়া provider: uac_auth
✅ রাস্তা নেই এমন নম্বর: 503
✅ আবোলতাবোল: 484
```

⚠️ এখানে "provider" হলো lab-এর একটা Asterisk। আসল কোনো provider দিয়ে পরীক্ষা করা হয়নি। তাদের চাওয়া header আলাদা হতে পারে, documentation দেখুন।

---

## 14.6 কোন code-এ পরের provider, কোনটায় নয় ⭐

| উত্তর | পরেরজনকে দেব? | কেন |
|---|---|---|
| 408 (চুপ), 500, 502, 503 | ✅ | Provider-এর সমস্যা |
| 403, 401 (password-এর পরেও) | ✅ সাথে alarm | টাকা শেষ বা IP বদলেছে |
| 404, 484 | হয়তো একবার | নম্বর ভুল |
| **486 Busy** | ❌ | মানুষটা ব্যস্ত, সব পথেই ব্যস্ত |
| **603 Decline** | ❌ | সে কেটে দিয়েছে |
| 487 | ❌ | Caller নিজে কেটেছে |

486-এ পরের provider-এ পাঠালে একই মানুষের ফোন বারবার বাজে।

---

## 14.7 Incoming (DID)

`route[INBOUND]` DID নম্বর থেকে extension বানায়। কয়েকশো DID হলে `if` নয়, table নিন: `alias_db` module (`dbaliases` table), বা একটা `htable` যেটা DB থেকে ভরে।

```cfg
modparam("htable", "db_url", DBURL)
modparam("htable", "htable", "did=>size=10;dbtable=did_map;")
```

```cfg
if ($sht(did=>$rU) == $null) { sl_send_reply("404", "Unknown DID"); exit; }
$rU = $sht(did=>$rU);
```

⚠️ `allow_source_address("1")` ছাড়া INBOUND খুলে দিলে যে কেউ আপনার ফোনে call পাঠাবে।

---

## ✅ Checkpoint

- [ ] নম্বর E.164-এ আনতে পারি
- [ ] Prefix ধরে provider ও backup ঠিক করতে পারি
- [ ] তিন ধরনের trunk-এর পার্থক্য জানি
- [ ] 486-এ failover কেন নয় বলতে পারি

## 🧪 Practice

1. `88018` prefix-এর জন্য আলাদা rule দিন, শুধু gateway 2। `01812345678` দিয়ে log দেখুন।
2. DID `8809600000002` → 1002 যোগ করুন।
3. `dr_rules`-এ `44` যোগ করে UK-র call চালু করুন, restart ছাড়া।

---

[⬅ পূর্ববর্তী: Dispatcher](13-dispatcher.md) | [Course home](README.md) | [পরবর্তী: নিরাপত্তা ➡](15-security.md)
