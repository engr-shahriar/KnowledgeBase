# Module 18: Dialog: চলমান call গোনা, সীমা, কাটা

[⬅ পূর্ববর্তী: WebRTC](17-webrtc.md) | [Course home](README.md) | [পরবর্তী: CDR ➡](19-acc-cdr.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা

---

## 18.1 Kamailio সাধারণত call "মনে রাখে না"

`tm` মনে রাখে একটা request ও তার উত্তর। 200 OK হয়ে গেলে ভুলে যায়। "এখন কয়টা call চলছে?" জানতে হলে `dialog` module লাগে।

![Dialog-এর অবস্থা](images/dialog-states.svg)

| `state` | মানে |
|---|---|
| 1 | INVITE গেছে, উত্তর নেই |
| 2 | বাজছে (180/183) |
| 3 | 200 OK এসেছে, ACK বাকি |
| 4 | কথা চলছে |
| 5 | শেষ |

---

## 18.2 পুরো config, `cfg/18-dialog.cfg`

```cfg
#!KAMAILIO
# চলমান call গোনা, সীমা দেওয়া, কাটা; আর call-এর হিসাব (CDR) (Module 18 ও 19)
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "dialog.so"
loadmodule "acc.so"

#!define FLT_ACC 1
#!define FLT_MISSED 2
#!define FLT_FAILED 3
modparam("dialog", "db_url", DBURL)
modparam("dialog", "db_mode", 1)                             # restart হলেও চলমান call মনে থাকে
modparam("dialog", "track_cseq_updates", 0)
modparam("dialog", "profiles_with_value", "user")
modparam("dialog", "profiles_no_value", "all")
modparam("dialog", "default_timeout", 7200)                  # ২ ঘণ্টার বেশি call নয়
modparam("dialog", "send_bye", 1)                            # ⭐ সময় শেষে দুই ফোনকে BYE পাঠাও, নইলে শুধু হিসাব বন্ধ হয়
modparam("acc", "db_url", DBURL)
modparam("acc", "db_flag", FLT_ACC)
modparam("acc", "db_missed_flag", FLT_MISSED)
modparam("acc", "failed_transaction_flag", FLT_FAILED)
modparam("acc", "db_extra", "src_user=$fU;src_ip=$si;dst_user=$tU")
modparam("acc", "cdr_enable", 1)
modparam("acc", "cdr_expired_dlg_enable", 1)
modparam("acc", "cdr_start_on_confirmed", 1)
modparam("acc", "cdrs_table", "acc_cdrs")
modparam("acc", "cdr_extra", "src_user=$dlg_var(src);dst_user=$dlg_var(dst);callid=$dlg(callid)")

request_route {
    route(REQINIT);
    if (has_totag() && is_method("BYE")) { setflag(FLT_ACC); setflag(FLT_FAILED); }
    route(WITHINDLG);
    route(AUTH);
    if (is_method("REGISTER")) { save("location"); exit; }
    if (is_method("INVITE")) { route(LIMIT); record_route(); setflag(FLT_ACC); setflag(FLT_MISSED); }
    if (lookup("location")) route(RELAY);
    if ($rU =~ "^[0-9]{3}$") { $du = "sip:172.30.0.11:5060"; route(RELAY); }
    sl_send_reply("404", "Not found");
}

route[LIMIT] {
    dlg_manage();                                            # এই call-কে নজরে রাখো
    $dlg_var(src) = $fU;
    $dlg_var(dst) = $rU;
    if (!get_profile_size("user", "$fU", "$var(n)")) $var(n) = 0;
    if ($var(n) >= 2) { sl_send_reply("486", "Your 2 lines are busy"); exit; }
    set_dlg_profile("user", "$fU");
    set_dlg_profile("all");
    if ($rU == "777") dlg_set_timeout("2");                  # পরীক্ষা: এই নম্বরে ২ সেকেন্ডেই কেটে যায়
}

event_route[dialog:start]  { xlog("L_INFO", "শুরু: $dlg_var(src) → $dlg_var(dst)\n"); }
event_route[dialog:end]    { xlog("L_INFO", "শেষ: $dlg_var(src) → $dlg_var(dst), $DLG_lifetime সেকেন্ড\n"); }
event_route[dialog:failed] { xlog("L_INFO", "হয়নি: $dlg_var(src) → $dlg_var(dst)\n"); }

include_file "common/routes.cfg"
```

### Profile: নাম দেওয়া গোনার বাক্স

| লেখা | মানে |
|---|---|
| `set_dlg_profile("user", "$fU")` | এই call-টা 1001-এর বাক্সে ফেলো |
| `get_profile_size("user", "$fU", "$var(n)")` | ওই বাক্সে এখন কয়টা |
| `dlg_isflagset`, `$dlg_var(x)` | Call-এর সাথে নিজের তথ্য, পুরো call জুড়ে থাকে |

Call শেষ হলে বাক্স থেকে নিজেই সরে যায়।

⚠️ আগে গুনে, পরে ঢোকান। উল্টো করলে নিজেকেও গোনা হয়, সীমা একটা কমে যায়।

### সময়ের সীমা ⭐

| লেখা | ফল |
|---|---|
| `default_timeout 7200` | ২ ঘণ্টা পর Kamailio-র খাতায় call শেষ |
| `send_bye 1` | **সাথে** দুই ফোনকে BYE |

`send_bye` ছাড়া কী হয়, আমরা পরীক্ষায় দেখেছি: হিসাব (CDR) বন্ধ হয়, কিন্তু মানুষ দুজন কথা বলেই যায়। বিল কম, provider-এর বিল বেশি!

---

## 18.3 চালিয়ে দেখা

```bash
./lab.sh use 18
./lab.sh test 18
```

```text
✅ call
✅ CDR লেখা হলো
✅ ব্যস্ত
✅ missed_calls-এ উঠল
✅ ২ line-এর সীমা
✅ ২ s-এ Kamailio নিজে কাটল
```

Call চলার সময় আরেক terminal-এ:

```bash
./lab.sh cmd dlg.stats_active
./lab.sh cmd dlg.list
./lab.sh cmd dlg.profile_list user
```

একটা call জোর করে কাটা: `dlg.list`-এ `h_entry` ও `h_id` দেখে:

```bash
./lab.sh cmd dlg.end_dlg 2981 7318
```

---

## 18.4 প্রিপেইড: টাকা ফুরালে কাটা

| পথ | কীভাবে |
|---|---|
| সহজ | Call-এর আগে হিসাব: টাকা ÷ রেট = সেকেন্ড। `dlg_set_timeout("$var(secs)")` |
| `cnxcc` module | টাকা, সময় বা channel ধরে চলমান অবস্থায় হিসাব |
| CGRateS | আলাদা billing server, `evapi` দিয়ে জোড়া |

সহজটার নমুনা:

```cfg
sql_query("ca", "SELECT FLOOR(balance / rate_per_sec) FROM wallet WHERE username='$(au{s.escape.common})'", "ra");
$var(secs) = $(dbr(ra=>[0,0]){s.int});
sql_result_free("ra");
if ($var(secs) < 10) { sl_send_reply("402", "Recharge please"); exit; }
dlg_set_timeout("$var(secs)");
```

⚠️ একই user একসাথে দুটো call করলে দুটোই পুরো টাকা দেখে। প্রিপেইডে একবারে একটা call-এর সীমা দিন, বা `cnxcc` নিন। এই অংশ `sqlops` ও একটা `wallet` table চায়, lab-এ নেই।

---

## 18.5 Restart হলে call-এর কী হয়

| | Kamailio restart হলে |
|---|---|
| কথা | চলতে থাকে (rtpengine বা সরাসরি) |
| BYE | পৌঁছায়, কারণ Route header-এই সব লেখা |
| গোনা | `db_mode 1` থাকলে database থেকে ফেরত আসে, নইলে শূন্য |

⭐ **ভূত call:** একটা call শেষ হওয়ার পরের কয়েক সেকেন্ডে Kamailio বন্ধ হলে তার row database-এ "চলমান" (`state` 4) থেকে যায়। আবার চালু হলে Kamailio ভাবে call চলছে: user-এর ২ line-এর একটা আটকে থাকে, আর শেষে একটা মিথ্যা লম্বা CDR লেখা হয়। আমাদের lab-এ ঠিক এটাই ঘটেছে। তাই ব্যস্ত server-এ:

- restart-এর আগে নতুন call অন্য server-এ সরান, তারপর এক মিনিট অপেক্ষা
- `modparam("dialog", "ka_interval", 60)` দিয়ে OPTIONS পাঠান, মরা call ধরা পড়বে। কোন call-এ পাঠাবে সেটা `dlg_set_property("ka-src")` ও `"ka-dst"` দিয়ে বলতে হয়

`dialog` ছাড়াও Kamailio call চালাতে পারে। এটা শুধু লাগলে নিন: প্রতি call-এ বাড়তি memory ও database-এর কাজ।

---

## 18.6 সমস্যা

| লক্ষণ | কারণ |
|---|---|
| গোনা শুধু বাড়ে, কমে না | BYE Kamailio দিয়ে যায়নি: `record_route()` নেই |
| পুরনো call তালিকায় ঝুলে | ফোন মরে গেছে, BYE আসেনি। `default_timeout` কমান, বা `ka_interval` দিয়ে OPTIONS |
| `dlg_manage()` কাজ করে না | প্রথম INVITE-এর আগে `t_relay` হয়ে গেছে |
| Provider BYE-তে 481 দেয় | CSeq বদল: `track_cseq_updates` ও `uac_auth` একসাথে দেখুন |

---

## ✅ Checkpoint

- [ ] পাঁচটা state বলতে পারি
- [ ] প্রতি user-এ call-এর সীমা দিতে পারি
- [ ] `send_bye` কেন জরুরি জানি
- [ ] একটা চলমান call command দিয়ে কেটেছি

## 🧪 Practice

1. 1003-এর সীমা ৫, বাকিদের ২ করুন।
2. "Trunk-এ একসাথে ৩০" সীমা দিন `trunk` নামের profile দিয়ে।
3. Call চলা অবস্থায় `docker restart kam1` দিন। BYE কাজ করল? `dlg.list` কী দেখায়?

---

[⬅ পূর্ববর্তী: WebRTC](17-webrtc.md) | [Course home](README.md) | [পরবর্তী: CDR ➡](19-acc-cdr.md)
