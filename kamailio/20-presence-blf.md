# Module 20: Presence ও BLF: সহকর্মী কথায় ব্যস্ত কি না

[⬅ পূর্ববর্তী: CDR](19-acc-cdr.md) | [Course home](README.md) | [পরবর্তী: Message ও Push ➡](21-message-push.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা

---

## 20.1 ফোনের পাশের ওই লাল-সবুজ আলো

**BLF** = Busy Lamp Field। Receptionist-এর ফোনে ২০টা বোতাম, কে ব্যস্ত আলোয় দেখা যায়।

![BLF-এর আলো কীভাবে জ্বলে](images/blf.svg)

SIP-এ এটা পত্রিকার গ্রাহক হওয়ার মতো:

| কাজ | Message | কে কাকে |
|---|---|---|
| "1002-এর খবর চাই" | `SUBSCRIBE` (Event: dialog) | ফোন → Kamailio |
| "1002-এর খবর এই" | `PUBLISH` | যে জানে → Kamailio |
| "নতুন খবর!" | `NOTIFY` | Kamailio → সব গ্রাহক |

| `state` | আলো |
|---|---|
| `terminated` | 🟢 খালি |
| `early` | 🟡 বাজছে (জ্বলে নেভে) |
| `confirmed` | 🔴 কথা চলছে |

---

## 20.2 Kamailio নিজেই জানে কে কথা বলছে

ফোনের PUBLISH পাঠানোর দরকার নেই। `dialog` module সব call দেখে, `pua_dialoginfo` সেটা থেকে PUBLISH বানায়, `presence` গ্রাহকদের জানায়।

```cfg
#!KAMAILIO
# BLF: সহকর্মীর ফোনে কথা চলছে কি না, বোতামের আলোয় দেখা
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "dialog.so"
loadmodule "presence.so"
loadmodule "presence_xml.so"
loadmodule "presence_dialoginfo.so"
loadmodule "pua.so"
loadmodule "pua_dialoginfo.so"

modparam("dialog", "track_cseq_updates", 0)
modparam("presence|presence_xml|pua", "db_url", DBURL)
modparam("presence", "server_address", "sip:172.30.0.5:5060")
modparam("presence", "send_fast_notify", 1)
modparam("presence", "db_update_period", 20)
modparam("presence_xml", "force_active", 1)                  # অনুমতির তালিকা ছাড়াই দেখতে দাও
modparam("presence_dialoginfo", "force_single_dialog", 1)
modparam("pua", "db_mode", 0)
modparam("pua", "outbound_proxy", "sip:172.30.0.5:5060")     # "lab.test" DNS-এ নেই, তাই নিজের ঠিকানা বলে দেওয়া
modparam("pua_dialoginfo", "include_callid", 0)
modparam("pua_dialoginfo", "send_publish_flag", 10)          # যে call-এ flag 10, শুধু তার খবর

request_route {
    route(REQINIT);
    if (is_method("SUBSCRIBE") && has_totag()) { route(PRESENCE); }
    route(WITHINDLG);
    if (is_method("PUBLISH") && $si == "172.30.0.5") route(PRESENCE);     # নিজের পাঠানো
    route(AUTH);
    if (is_method("REGISTER")) { save("location"); exit; }
    if (is_method("PUBLISH|SUBSCRIBE")) route(PRESENCE);
    if (is_method("INVITE")) { record_route(); setflag(10); dlg_manage(); }
    if (!lookup("location")) { sl_send_reply("404", "User not online"); exit; }
    route(RELAY);
}

route[PRESENCE] {
    if (!t_newtran()) { sl_reply_error(); exit; }
    if (is_method("PUBLISH")) handle_publish(); else handle_subscribe();
    t_release();
    exit;
}

include_file "common/routes.cfg"
```

| Line | কেন |
|---|---|
| `force_active 1` | কে কাকে দেখতে পারে তার তালিকা (XCAP) বাদ। একই অফিসে ঠিক, অনেক কোম্পানি থাকলে নয় |
| `outbound_proxy` | ⭐ PUBLISH যায় `sip:1002@lab.test`-এ। Domain DNS-এ না থাকলে Kamailio নিজেকেই খুঁজে পায় না |
| `$si == "172.30.0.5"` | নিজের পাঠানো PUBLISH-এ password চাইবেন না |
| `send_publish_flag 10` | শুধু flag দেওয়া call-এর খবর |

---

## 20.3 চালিয়ে দেখা

```bash
./lab.sh use 20
./lab.sh test 20
```

```text
✅ SUBSCRIBE
✅ আলো: early → confirmed → terminated
```

ফোনে: Yealink-এ **Dsskey → Type: BLF → Value: 1002**। Linphone-এ BLF নেই।

⚠️ আসল desk phone দিয়ে এটা পরীক্ষা করা হয়নি, আমাদের ছোট SIP client দিয়ে করা।

---

## 20.4 PBX থাকলে

ফোন Kamailio-তে register, কিন্তু call চলে Asterisk দিয়ে: তখন Asterisk-ও জানে কে ব্যস্ত (hint)।

| কে BLF দেবে | কখন |
|---|---|
| Kamailio | একাধিক PBX, এক PBX জানে না অন্যটায় কী হচ্ছে |
| Asterisk | একটাই PBX। `SUBSCRIBE` সোজা সেখানে পাঠান |

---

## 20.5 অনেক ফোন হলে

২০০ ফোন, প্রতিটা ৫০ জনকে দেখে: ১০,০০০ subscription। একটা call শুরু হলে ৫০টা NOTIFY।

| সমাধান | কীভাবে |
|---|---|
| Memory-তে রাখা | `subs_db_mode`, `publ_cache` |
| Expires বড় | ৩৬০০ s, নইলে সারাক্ষণ SUBSCRIBE |
| তালিকা (RLS) | এক SUBSCRIBE-এ ৫০ জন: `rls` module |
| আলাদা server | Presence আলাদা Kamailio-তে ⭐ |

---

## 20.6 সমস্যা

| লক্ষণ | কারণ |
|---|---|
| আলো কখনো জ্বলে না | SUBSCRIBE-এ 200 এলো তো? `Event: dialog` কি না দেখুন |
| লাল হয়ে আটকে | `terminated` হারিয়েছে: BYE Kamailio দিয়ে যায়নি |
| সব নম্বর unknown | `presentity` table ফাঁকা: `outbound_proxy` |
| Restart-এর পর আলো নেই | Subscription DB-তে নেই; ফোন আবার SUBSCRIBE না করা পর্যন্ত |

```bash
./lab.sh sql
```

```sql
SELECT watcher_username, presentity_uri, event, status FROM active_watchers;
SELECT username, domain, event, expires FROM presentity;
```

---

## ✅ Checkpoint

- [ ] SUBSCRIBE, PUBLISH, NOTIFY-র ভূমিকা জানি
- [ ] sngrep-এ NOTIFY-র ভেতরের `<state>` দেখেছি

## 🧪 Practice

1. 1003 দিয়ে 1001 ও 1002 দুজনকেই SUBSCRIBE করুন।
2. `outbound_proxy` line বন্ধ করে log দেখুন।
3. শুধু INVITE যেগুলো 1002-র দিকে, তাতেই flag 10 দিন।

---

[⬅ পূর্ববর্তী: CDR](19-acc-cdr.md) | [Course home](README.md) | [পরবর্তী: Message ও Push ➡](21-message-push.md)
