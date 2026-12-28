# Module 21: Message ও Push: ঘুমন্ত mobile app-এ call

[⬅ পূর্ববর্তী: Presence ও BLF](20-presence-blf.md) | [Course home](README.md) | [পরবর্তী: SIP message বদলানো ➡](22-header-manipulation.md)

**Level:** Advanced · **সময়:** ৫ ঘণ্টা

---

## 21.1 দুটো আলাদা সমস্যা

| সমস্যা | সমাধান |
|---|---|
| Message পাঠালাম, সে offline | জমা রাখো, এলে দাও: `msilo` |
| Mobile app ঘুমিয়ে, call এলো | Push দিয়ে জাগাও, call ঝুলিয়ে রাখো |

iPhone আর নতুন Android ব্যাটারি বাঁচাতে app বন্ধ করে দেয়। App-এর connection কাটা, তাই INVITE পৌঁছায় না। Apple (APNs) আর Google (FCM) শুধু push দিয়ে জাগাতে দেয়।

![Push দিয়ে ঘুমন্ত ফোন জাগানো](images/push.svg)

---

## 21.2 পুরো config, `cfg/21-message-push.cfg`

```cfg
#!KAMAILIO
# (ক) offline message জমা রাখা  (খ) ঘুমন্ত mobile app-কে জাগিয়ে call দেওয়া
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "msilo.so"
loadmodule "htable.so"
loadmodule "http_async_client.so"

modparam("msilo", "db_url", DBURL)
modparam("msilo", "from_address", "sip:registrar@lab.test")
modparam("msilo", "contact_hdr", "Contact: <sip:registrar@172.30.0.5:5060>\r\n")
modparam("msilo", "outbound_proxy", "sip:172.30.0.5:5060")
modparam("http_async_client", "workers", 1)
modparam("http_async_client", "connection_timeout", 2000)
modparam("htable", "htable", "asleep=>size=8;autoexpire=60;")    # কে জাগার অপেক্ষায়

request_route {
    route(REQINIT);
    route(WITHINDLG);
    if (src_ip != myself) route(AUTH);                       # msilo নিজের পাঠানো message-ও এই পথে আসে

    if (is_method("REGISTER")) {
        save("location");
        $var(saved) = $rc;                                   # 1 = নতুন, 2 = নবায়ন, 3 = নাম কাটা
        if ($var(saved) != 1 && $var(saved) != 2) exit;
        m_dump();                                            # জমা message থাকলে পাঠাও
        if ($sht(asleep=>$tU) != $null) {                    # এর জন্য কোনো call ঝুলে আছে?
            $var(idx) = $(sht(asleep=>$tU){s.select,0,:}{s.int});        # ⭐ {s.int}: সংখ্যা চাই, লেখা নয়
            $var(lbl) = $(sht(asleep=>$tU){s.select,1,:}{s.int});
            $sht(asleep=>$tU) = $null;
            t_continue("$var(idx)", "$var(lbl)", "RESUME");
        }
        exit;
    }

    if (is_method("MESSAGE")) {
        t_newtran();                                         # t_reply() আর m_store() transaction চায়
        if (lookup("location")) { t_on_failure("STORE"); route(RELAY); }
        route(SAVE_MSG);
    }

    if (is_method("INVITE")) {
        record_route();
        t_newtran();
        if (lookup("location")) { t_on_failure("ASLEEP"); route(RELAY); }
        route(WAKE);
    }
}

route[SAVE_MSG] {
    if (m_store("$ru")) t_reply("202", "Stored"); else t_reply("503", "Cannot store");
    exit;
}
failure_route[STORE] { if (t_check_status("408|480")) { $ru = $ou; route(SAVE_MSG); } }
failure_route[ASLEEP] { if (!t_is_canceled() && t_check_status("408|480")) { $ru = $ou; route(WAKE); } }

# Push server-কে বলো, আর call ঝুলিয়ে রাখো। App জেগে REGISTER করলেই RESUME বাকিটা করে
route[WAKE] {
    t_reply("180", "Ringing");
    xlog("L_INFO", "PUSH: $rU-কে জাগাও\n");
    $http_req(suspend) = 0;                                  # উত্তরের জন্য call আটকে রেখো না
    $http_req(body) = '{"user":"' + $rU + '","from":"' + $fU + '"}';
    $http_req(hdr) = "Content-Type: application/json";
    http_async_query("http://172.30.0.100:8090/push", "PUSHED");
    t_set_fr(8000, 8000);                                    # ৮ সেকেন্ডে না জাগলে হাল ছাড়ো
    t_on_failure("NOT_WOKEN");
    $sht(asleep=>$rU) = "" + $T(id_index) + ":" + $T(id_label);   # এই call-এর পরিচয়
    t_suspend();                                             # ⭐ transaction ঝুলিয়ে রাখো
    exit;
}
route[RESUME] {                                              # app জেগেছে, REGISTER এসেছে
    if (!lookup("location")) { t_reply("480", "Not online"); exit; }
    xlog("L_INFO", "$rU জেগেছে, call যাচ্ছে\n");
    route(RELAY);
}
failure_route[NOT_WOKEN] { if (!t_is_canceled()) t_reply("480", "Phone is asleep"); }
route[PUSHED] { xlog("L_INFO", "push server বলল: $http_rs\n"); }

include_file "common/routes.cfg"
```

---

## 21.3 Offline message ধাপে ধাপে

| ধাপ | কী |
|---|---|
| ১ | 1001 → MESSAGE → 1004। `lookup` ব্যর্থ |
| ২ | `m_store("$ru")`: `silo` table-এ রাখো, প্রেরককে `202 Accepted` |
| ৩ | 1004 register করল: `m_dump()` জমা সব পাঠায় |

তিনটা ফাঁদ, তিনটাই আমরা lab-এ খেয়েছি:

| ফাঁদ | সমাধান |
|---|---|
| `m_dump()` কিছুই পাঠায় না | ফোনের REGISTER-এ `Allow: ... MESSAGE` থাকতে হবে |
| Message পাঠাতে গিয়ে DNS error | Domain DNS-এ নেই: `outbound_proxy` দিন |
| msilo-র নিজের message-এ 407 | সে নিজের Kamailio দিয়েই যায়: `src_ip == myself` হলে password নয় |

---

## 21.4 Push: transaction ঝুলিয়ে রাখা ⭐

এটাই এই module-এর আসল শেখা। সাধারণ config-এ worker এক কাজ শেষ করে আরেকটা ধরে। কিন্তু app জাগতে ৩ থেকে ৮ সেকেন্ড। ততক্ষণ worker আটকে রাখলে ৮ জন ঘুমন্ত user-এ পুরো server থেমে যাবে।

| ধাপ | Code | কী হয় |
|---|---|---|
| ১ | `t_newtran()` | Transaction বানাও |
| ২ | `t_reply("180", ...)` | Caller রিং শোনে, অধৈর্য হয় না |
| ৩ | `http_async_query(...)` | Push server-কে বলো |
| ৪ | `$sht(asleep=>$rU) = id_index:id_label` | টুকে রাখো: এই call 1002-এর অপেক্ষায় |
| ৫ | `t_suspend()` | Call ফ্রিজে, worker মুক্ত |
| ৬ | App জেগে REGISTER করল | টোকা দেখে `t_continue(...)` |
| ৭ | `route[RESUME]` | `lookup` + `t_relay`, app বাজে |
| ৮ | ৮ সেকেন্ডে না এলে | `failure_route[NOT_WOKEN]`: 480 |

⚠️ `$sht`-এ রাখা মান লেখা (string)। `t_continue` চায় সংখ্যা। `{s.int}` ছাড়া চুপচাপ ব্যর্থ হয়, কোনো error ছাড়াই মনে হয় "app জাগেনি"।

⚠️ একজনের জন্য একসাথে দুই call এলে `$sht(asleep=>$rU)` আগেরটা মুছে দেয়। তখন প্রথম caller 480 পাবে। দরকার হলে key-তে সংখ্যা যোগ করে তালিকা রাখুন।

Kamailio-র `tsilo` module-ও এই কাজের জন্য (`ts_store`, `ts_append`)। তবে ওটা আগে অন্তত একটা branch পাঠানো হয়েছে এমন call-এ বেশি মানায়। যার **কোনো** ফোনই online নেই, তার জন্য `t_suspend` বেশি সরল ছিল।

---

## 21.5 চালিয়ে দেখা

```bash
./lab.sh use 21
./lab.sh test 21
```

```text
✅ offline message: 202
✅ ফিরে এসে পেল
PUSH → {'user': '1002', 'from': '1001'}
✅ ঘুমন্ত ফোন জেগে call ধরল
✅ কেউ না জাগলে সময় শেষে শেষ
```

---

## 21.6 আসল Apple ও Google push

App register-এর সময় নিজের push ঠিকানা Contact-এ দেয় (RFC 8599):

```text
Contact: <sip:1002@10.0.0.5;pn-provider=fcm;pn-prid=dK3x...;pn-param=myproject>
```

Kamailio সেটা খাতায় রাখে। আপনার push server (ছোট একটা Python বা Node program) সেটা নিয়ে FCM বা APNs-এ পাঠায়।

| | Android (FCM) | iPhone (APNs) |
|---|---|---|
| ধরন | data message, priority high | **VoIP push** (PushKit) |
| জরুরি নিয়ম | App জেগে REGISTER করবে | VoIP push পেলে **অবশ্যই** CallKit দিয়ে রিং দেখাতে হবে, নইলে iOS push বন্ধ করে দেয় |

⚠️ Lab-এ push server নকল। আসল FCM বা APNs দিয়ে পরীক্ষা করা হয়নি।

---

## 21.7 সমস্যা

| লক্ষণ | কারণ |
|---|---|
| App জাগে, call আসে না | REGISTER-এর মেয়াদ পুরনো contact-এর, `$var(saved)` 2। দুটোই ধরুন |
| কখনো চলে, কখনো চলে না | খাতায় মরা contact আছে: `lookup` সফল, push যায় না। `ASLEEP` failure_route সেটা ধরে, তবে `fr_timer` দেরি করায় |
| Push দেরিতে | Android priority "normal" |
| App জাগার আগেই 480 | `t_set_fr` বাড়ান, ১০-১২ s |

---

## ✅ Checkpoint

- [ ] `t_suspend` ও `t_continue` কেন লাগে বলতে পারি
- [ ] Offline message জমা ও ফেরত দেখেছি
- [ ] iPhone-এর VoIP push-এর নিয়ম জানি

## 🧪 Practice

1. `{s.int}` মুছে test চালান। কী হলো? Log-এ কিছু আছে?
2. Push পাওয়ার সাথে সাথে ৩ জন আলাদা user জাগান।
3. `silo` table-এর message ৭ দিন পরে মুছে যাক। (ইঙ্গিত: `expire_time`, `check_time`)

---

[⬅ পূর্ববর্তী: Presence ও BLF](20-presence-blf.md) | [Course home](README.md) | [পরবর্তী: SIP message বদলানো ➡](22-header-manipulation.md)
