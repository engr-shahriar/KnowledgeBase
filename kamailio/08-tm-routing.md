# Module 08: Transaction ও routing: একসাথে বাজানো, একে একে, না ধরলে voicemail

[⬅ পূর্ববর্তী: Registrar](07-registrar-first-call.md) | [Course home](README.md) | [পরবর্তী: Database ও password ➡](09-database-auth.md)

**Level:** Intermediate · **সময়:** ৫ ঘণ্টা

---

## 8.1 এক call-এ কোন block কখন

![Route block-গুলোর ক্রম](images/route-blocks.svg)

| Block | কোথায় জুড়ে দেন | ভেতরে সাধারণত |
|---|---|---|
| `branch_route` | `t_on_branch("X")` | প্রতিটা ফোনের জন্য আলাদা বদল |
| `onreply_route` | `t_on_reply("X")` | উত্তরের SDP বদল |
| `failure_route` | `t_on_failure("X")` | পরের জায়গায় চেষ্টা |

⭐ তিনটাই `t_relay()`-এর **আগে** ঠিক করতে হয়। আর failure_route একবারই চলে: তার ভেতরে আবার পাঠালে আবার `t_on_failure()` দিন।

---

## 8.2 তিন ধরনের ভাগ (forking)

![Parallel ও serial forking](images/forking.svg)

| ধরন | মানে | Kamailio-তে |
|---|---|---|
| Parallel | সব ফোন একসাথে | `lookup()` কয়েকটা contact পেলে নিজেই |
| Serial | একজনের পর আরেকজন | `failure_route`-এ পরের জন |
| মিশ্র | আগে desk, ১০ s পরে mobile | contact-এর `q` মান, `t_load_contacts()` ও `t_next_contacts()` |

---

## 8.3 সাধারণ অংশ আলাদা file-এ

এখন থেকে প্রতিটা config-এর একই অংশ দুটো file-এ। একবার বুঝুন, বাকি course-এ শুধু নতুনটুকু পড়বেন।

### `cfg/common/base.cfg`

```cfg
# সব config-এর সাধারণ শুরু: global setting আর রোজকার module
#!trydef MY_IP "172.30.0.5"
#!trydef DBURL "mysql://kamailio:kamailiorw@172.30.0.8/kamailio"

debug=2
log_stderror=yes
log_prefix="{$mt $cs $rm $ci} "
#!trydef CHILDREN 4
children=CHILDREN
auto_aliases=no
alias="lab.test"
listen=udp:MY_IP:5060

loadmodule "db_mysql.so"
loadmodule "jsonrpcs.so"
loadmodule "kex.so"
loadmodule "corex.so"
loadmodule "tm.so"
loadmodule "tmx.so"
loadmodule "sl.so"
loadmodule "rr.so"
loadmodule "pv.so"
loadmodule "maxfwd.so"
loadmodule "textops.so"
loadmodule "textopsx.so"
loadmodule "siputils.so"
loadmodule "xlog.so"
loadmodule "sanity.so"
loadmodule "ctl.so"

modparam("tm", "fr_timer", 3000)            # ৩ s-এ কোনো উত্তরই নেই = মৃত
modparam("tm", "fr_inv_timer", 60000)       # ৬০ s বাজল, কেউ ধরল না
modparam("tm", "failure_reply_mode", 3)     # পরের চেষ্টায় আগেরটার উত্তর ভুলে যাও
modparam("rr", "enable_full_lr", 1)
```

| Setting | কেন |
|---|---|
| `fr_timer 3000` | ৩ s-এ **একটাও** উত্তর নেই, মানে মৃত। এক শহরের ভেতরে ঠিক, বিদেশি provider-এ ৫০০০ |
| `fr_inv_timer 60000` | ১০০ বা ১৮০ এসেছে, কিন্তু ৬০ s কেউ ধরেনি |
| `failure_reply_mode 3` | Failover-এ আগের server-এর ব্যর্থ উত্তর ভুলে যাও |

### `cfg/common/routes.cfg` ⭐

```cfg
# সব config-এর সাধারণ তিনটা route

# প্রতিটা request-এর প্রথম তল্লাশি
route[REQINIT] {
    if (!mf_process_maxfwd_header("10")) { sl_send_reply("483", "Too Many Hops"); exit; }
    if (!sanity_check("17895", "7")) { xlog("L_WARN", "ভাঙা SIP: $si:$sp\n"); exit; }
    if (is_method("OPTIONS") && uri == myself && $rU == $null) { sl_send_reply("200", "OK"); exit; }
    if (is_method("CANCEL")) { if (t_check_trans()) route(RELAY); exit; }
    if (!is_method("ACK")) { if (t_precheck_trans()) { t_check_trans(); exit; } t_check_trans(); }
}

# চলমান call-এর ভেতরের request: BYE, ACK, re-INVITE
route[WITHINDLG] {
    if (!has_totag()) return;
    if (loose_route()) {
        if (is_method("NOTIFY|REFER")) record_route();
        route(RELAY);
    }
    if (is_method("ACK")) { if (t_check_trans()) route(RELAY); exit; }
    sl_send_reply("404", "Not here");
    exit;
}

# পাঠিয়ে দাও, না পারলে কারণ জানাও
route[RELAY] {
    if (!t_relay()) sl_reply_error();
    exit;
}
```

| অংশ | কেন |
|---|---|
| `mf_process_maxfwd_header` | একই call চক্কর খেলে থামাও |
| `sanity_check` | ভাঙা message বাদ |
| `t_precheck_trans` | আগে দেখা retransmission: আবার সব কাজ করো না |
| `has_totag` + `loose_route` | চলমান call: Route ধরে |
| `sl_reply_error` | `t_relay` না পারলে caller-কে কারণ জানাও, চুপ থেকো না |

---

## 8.4 এই module-এর config, `cfg/08-routing.cfg`

```cfg
#!KAMAILIO
# Stateful routing: একসাথে বা একে একে কয়েক ফোনে বাজানো, না ধরলে voicemail
include_file "common/base.cfg"
loadmodule "usrloc.so"
loadmodule "registrar.so"

request_route {
    route(REQINIT);
    route(WITHINDLG);
    if (is_method("REGISTER")) { save("location"); exit; }
    if (is_method("INVITE")) record_route();

    if ($rU == "300") route(HUNT);              # 300 = sales দল
    if (!lookup("location")) { sl_send_reply("404", "User not online"); exit; }
    t_on_failure("TO_VOICEMAIL");
    t_on_branch("SHOW");
    route(RELAY);
}

# 300: আগে 1001, না ধরলে 1002
route[HUNT] {
    $avp(next) = "1002";
    $rU = "1001";
    t_set_fr(4000, 3000);                       # ৪ সেকেন্ড বাজুক
    t_on_failure("HUNT_NEXT");
    if (!lookup("location")) {
        $ru = "sip:1002@lab.test";
        if (!lookup("location")) { sl_send_reply("480", "Sales offline"); exit; }
    }
    route(RELAY);
}

failure_route[HUNT_NEXT] {
    if (t_is_canceled()) exit;                  # যে call করেছে সে নিজেই কেটেছে
    xlog("L_INFO", "HUNT: প্রথম জন $T_reply_code, এবার $avp(next)\n");
    $ru = "sip:" + $avp(next) + "@lab.test";
    if (lookup("location")) { t_on_failure("TO_VOICEMAIL"); route(RELAY); }
    route(VOICEMAIL);
}

failure_route[TO_VOICEMAIL] {
    if (t_is_canceled()) exit;
    if (t_check_status("486|408|480|603")) route(VOICEMAIL);
}

route[VOICEMAIL] {
    $ru = "sip:" + $oU + "@172.30.0.11:5060";
    route(RELAY);
}

# প্রতিটা শাখা (branch) বের হওয়ার আগে
branch_route[SHOW] {
    xlog("L_INFO", "branch $T_branch_idx যাচ্ছে $ru\n");
}

include_file "common/routes.cfg"
```

### 300 নম্বরে call দিলে

1. `$rU` = 1001, `t_set_fr(4000, 3000)`: ৪ সেকেন্ড বাজুক
2. 1001 ধরল না: Kamailio তাকে CANCEL পাঠায়, `failure_route[HUNT_NEXT]` চলে
3. `$avp(next)` থেকে 1002 (`$var` হলে এখানে হারাত)
4. 1002-ও না ধরলে voicemail

```bash
./lab.sh use 08
./lab.sh test 08
```

```text
✅ একই নম্বরে দুই ফোন, একটা ধরল
✅ অন্যটা CANCEL পেল
✅ ব্যস্ত → voicemail (pbx1)
✅ 300: 1001 চুপ, 1002 ধরল   [5.2s]
```

---

## 8.5 failure_route-এর নিয়ম

| লিখুন | কেন |
|---|---|
| `if (t_is_canceled()) exit;` | ⭐ **সবসময় প্রথম line।** Caller নিজে কেটেছে, এখন voicemail-এ পাঠালে ভূতুড়ে call |
| `t_check_status("486\|408")` | কোন ব্যর্থতা |
| `t_branch_timeout() && !t_branch_replied()` | একেবারে চুপ ছিল: মৃত server |
| `$ru = ...; t_relay();` | নতুন জায়গায় |
| `t_reply("480", "...")` | হাল ছেড়ে নিজের উত্তর |

| `fr_timer` শেষ, code | মানে |
|---|---|
| 408, কোনো উত্তর আসেনি | Server মৃত বা firewall |
| 408, আগে 180 এসেছিল | বেজেছে, ধরেনি |

---

## 8.6 উত্তরের খেলা

| চাই | লিখুন |
|---|---|
| 180-র আগেই নিজে উত্তর | `t_reply("183", "...")` |
| Transaction ছাড়া উত্তর | `sl_send_reply()` |
| যেটা মানায় | `send_reply()`: transaction থাকলে `t_reply`, নইলে `sl` |
| শুধু একটা শাখা বাদ | `branch_route`-এ `drop;` |

---

## ✅ Checkpoint

- [ ] তিন ধরনের `t_on_...` কখন চলে বলতে পারি
- [ ] `failure_route`-এর প্রথম line মুখস্থ
- [ ] Parallel ও serial forking দুটোই চালিয়ে দেখেছি

## 🧪 Practice

1. 300-এর দলে 1003 যোগ করুন। (ইঙ্গিত: `$avp(next)`-এর মান দেখে পরেরজন ঠিক করুন)
2. `t_is_canceled()` line মুছে caller দিয়ে রিং-এর মাঝে কাটুন। Voicemail-এ কী যায়?
3. `603 Decline` পেলে voicemail নয়, সোজা caller-কে `603` ফেরত দিন।

---

[⬅ পূর্ববর্তী: Registrar](07-registrar-first-call.md) | [Course home](README.md) | [পরবর্তী: Database ও password ➡](09-database-auth.md)
