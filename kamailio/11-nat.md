# Module 11: NAT: ঘরের router-এর পেছনের ফোন

[⬅ পূর্ববর্তী: সাথে আসা kamailio.cfg](10-default-config.md) | [Course home](README.md) | [পরবর্তী: rtpengine ➡](12-rtpengine.md)

**Level:** Intermediate · **সময়:** ৫ ঘণ্টা

---

VoIP-এর সবচেয়ে বেশি অভিযোগ: "ফোন বাজে না", "৩০ সেকেন্ড পরে কেটে যায়", "একদিকে কথা শোনা যায়"। তিনটারই মূল কারণ বেশিরভাগ সময় NAT।

## 11.1 সমস্যাটা আসলে কী

![NAT কীভাবে SIP ভাঙে](images/nat.svg)

বাসার ভেতরে ফোনের ঠিকানা `192.168.1.7`। Router বাইরে সেটাকে বদলে `203.0.113.9:40512` বানায়। কিন্তু router শুধু **খামের** ঠিকানা (IP header) বদলায়, খামের ভেতরের চিঠি (SIP) পড়ে না। চিঠিতে তিন জায়গায় ভেতরের ঠিকানা রয়ে যায়:

| কোথায় | ভুল থাকলে কী হয় | কে সারায় |
|---|---|---|
| `Via` | উত্তর ফোনে পৌঁছায় না | `force_rport()` |
| `Contact` | পরের call, BYE ও ACK ভুল জায়গায় যায় | `fix_nated_register()`, `set_contact_alias()` |
| SDP-র `c=` ও `m=` | কথা একদিকে, বা একদমই নেই | rtpengine ([Module 12](12-rtpengine.md)) |

আরেকটা ব্যাপার: router-এর খোলা দরজাটা অস্থায়ী। UDP-তে ৩০ থেকে ৬০ সেকেন্ড চুপ থাকলে বহু router দরজা বন্ধ করে দেয়। তখন বাইরে থেকে INVITE আর ঢোকে না।

---

## 11.2 কে NAT-এর পেছনে, কীভাবে বুঝি

`nat_uac_test("সংখ্যা")`: সংখ্যাটা কয়েকটা পরীক্ষার **যোগফল**।

| Flag | কী দেখে |
|---|---|
| 1 | `Contact`-এ private IP |
| 2 | `Via`-র IP আর আসল IP আলাদা |
| 4 | সবচেয়ে ওপরের `Via`-তে private IP |
| 8 | SDP-তে private IP |
| 16 | `Via`-র port আর আসল port আলাদা |
| 32 | যে IP থেকে এলো সেটাই private |
| 64 | WebSocket দিয়ে এসেছে |
| 128 | `Contact`-এর port আর আসল port আলাদা |
| 256 | SDP-র IP আর আসল IP আলাদা |

⭐ `nat_uac_test("19")` মানে 1 + 2 + 16। বেশিরভাগ config এটাই ব্যবহার করে।

⚠️ ফোনগুলো আর Kamailio একই LAN-এ হলে 1 সবসময় মেলে, কারণ ঠিকানা সত্যিই private। তাতে ক্ষতি নেই, শুধু বাড়তি কাজ।

---

## 11.3 পুরো config, `cfg/11-nat.cfg`

```cfg
#!KAMAILIO
# NAT-এর পেছনের ফোন: SIP-এর ঠিকানা সারানো, দরজা খোলা রাখা, কণ্ঠ rtpengine দিয়ে (Module 11 ও 12)
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "nathelper.so"
loadmodule "rtpengine.so"

#!define FLT_NAT 5
#!define FLB_NAT 6
modparam("nathelper|registrar", "received_avp", "$avp(RECEIVED)")
modparam("usrloc", "nat_bflag", FLB_NAT)
modparam("nathelper", "natping_interval", 25)
modparam("nathelper", "ping_nated_only", 1)
modparam("nathelper", "sipping_bflag", FLB_NAT)
modparam("nathelper", "sipping_from", "sip:ping@lab.test")
modparam("rtpengine", "rtpengine_sock", "udp:172.30.0.7:2223")

request_route {
    route(REQINIT);
    route(NATDETECT);
    route(WITHINDLG);
    route(AUTH);
    if (is_method("REGISTER")) {
        if (isflagset(FLT_NAT)) setbflag(FLB_NAT);
        save("location");
        exit;
    }
    if (is_method("INVITE")) record_route();
    if (!lookup("location")) { sl_send_reply("404", "User not online"); exit; }
    route(NATRELAY);
}

# ফোন কি NAT-এর পেছনে? চিহ্ন দাও, ঠিকানা সারাও
route[NATDETECT] {
    force_rport();                              # যে port থেকে এলো সেখানেই উত্তর
    if (!nat_uac_test("19")) return;            # 1 + 2 + 16
    if (is_method("REGISTER")) fix_nated_register();
    else if (is_first_hop()) set_contact_alias();
    setflag(FLT_NAT);
}

route[NATRELAY] {
    if (is_method("INVITE|UPDATE|ACK")) { t_on_branch("MEDIA_OUT"); t_on_reply("MEDIA_IN"); }
    if (is_method("BYE")) rtpengine_delete();
    route(RELAY);
}

branch_route[MEDIA_OUT] { if (has_body("application/sdp")) rtpengine_manage("replace-origin replace-session-connection ICE=remove"); }

onreply_route[MEDIA_IN] {
    if (nat_uac_test("1")) set_contact_alias();
    if (has_body("application/sdp")) rtpengine_manage("replace-origin replace-session-connection ICE=remove");
}

route[WITHINDLG] {
    if (!has_totag()) return;
    if (loose_route()) {
        if (!isdsturiset()) handle_ruri_alias();     # alias থেকে আসল ঠিকানা ফেরত
        route(NATRELAY);
    }
    if (is_method("ACK")) { if (t_check_trans()) route(RELAY); exit; }
    sl_send_reply("404", "Not here");
    exit;
}

route[REQINIT] {
    if (!mf_process_maxfwd_header("10")) { sl_send_reply("483", "Too Many Hops"); exit; }
    if (!sanity_check("17895", "7")) exit;
    if (is_method("CANCEL")) { rtpengine_delete(); if (t_check_trans()) route(RELAY); exit; }
    if (!is_method("ACK")) { if (t_precheck_trans()) { t_check_trans(); exit; } t_check_trans(); }
}
route[RELAY] { if (!t_relay()) sl_reply_error(); exit; }
```

### ধাপে ধাপে কী হচ্ছে

| Line | সহজ ভাষায় |
|---|---|
| `force_rport()` | "Via-তে যা-ই লেখা থাক, যে port থেকে এসেছ সেখানেই উত্তর দেব" |
| `fix_nated_register()` | REGISTER-এ: আসল ঠিকানা `$avp(RECEIVED)`-এ রাখো, খাতায় `Received` ঘরে উঠবে। `Contact` অক্ষত থাকে |
| `set_contact_alias()` | অন্য request-এ: `Contact`-এর শেষে `;alias=203.0.113.9~40512~1` জুড়ে দাও |
| `handle_ruri_alias()` | চলমান call-এ: alias পড়ে আসল ঠিকানায় পাঠাও |
| `setbflag(FLB_NAT)` | খাতায় লিখে রাখো: এই ফোন NAT-এর পেছনে, একে ping করতে হবে |
| `natping_interval 25` | ২৫ সেকেন্ড পরপর OPTIONS, যেন router দরজা বন্ধ না করে |

⚠️ `received_avp` **দুই** module-এই একই হতে হবে: `modparam("nathelper|registrar", ...)`। এটা না থাকলে `kamailio -c` পাস করে, কিন্তু চালু হয় না। আমরা lab-এ ঠিক এই ভুলটাই করেছিলাম।

### `set_contact_alias` কেন, `fix_nated_contact` কেন নয়?

`fix_nated_contact()` পুরো `Contact` বদলে দেয়। কিছু ফোন নিজের পাঠানো Contact-এর সাথে মেলে না দেখে BYE মানে না। `alias` শুধু শেষে একটা লেজ জোড়ে, ফোন সেটা হুবহু ফেরত দেয়, আর Kamailio নিজেই পড়ে খুলে নেয়। নতুন config-এ `set_contact_alias()` নিন।

---

## 11.4 চালিয়ে দেখা

```bash
./lab.sh use 11
./lab.sh test 11
```

```text
✅ নকল private ঠিকানা নিয়েও register
✅ call ও BYE
✅ দুই দিকে কণ্ঠ
✅ কণ্ঠ এলো rtpengine থেকে
```

পরীক্ষায় ফোন দুটো ইচ্ছা করে `Contact` ও SDP-তে মিথ্যা ঠিকানা (`192.168.1.7`, `10.99.0.3`) লেখে, ঠিক NAT-এর পেছনের ফোনের মতো। আসল router-এর port বদলানো এখানে নেই, সেটা বাসার ফোন দিয়ে দেখবেন।

খাতায় দেখুন:

```bash
./lab.sh cmd ul.dump
```

| ঘর | মানে |
|---|---|
| `Address` | ফোন নিজে যা বলেছে (`192.168.1.7`) |
| `Received` | আসলে যেখান থেকে এসেছে ⭐ `lookup()` এটাকেই `$du`-তে বসায় |

---

## 11.5 লক্ষণ থেকে কারণ

| লক্ষণ | কারণ | সমাধান |
|---|---|---|
| Register হয়, কিন্তু incoming call বাজে না | Router দরজা বন্ধ করেছে | `natping_interval`, ফোনে register সময় ৬০-১২০ s |
| **৩২ সেকেন্ডে** call কাটে | ACK পৌঁছায়নি: `Contact` ভুল | উত্তরেও `set_contact_alias()` (`onreply_route`) |
| BYE যায় না, অন্যপাশ ঝুলে থাকে | `handle_ruri_alias()` নেই | `WITHINDLG`-এ যোগ |
| কথা একদিকে | SDP-তে private IP | rtpengine |
| সব ঠিক, শুধু এক বাসায় সমস্যা | Router-এর **SIP ALG** | Router-এ ALG বন্ধ, বা TLS ব্যবহার: ALG ভেতরটা পড়তে পারে না |

⭐ "৩২ সেকেন্ড" সংখ্যাটা মুখস্থ রাখুন: 200 OK পাঠিয়ে ACK না পেলে ফোন ৬৪×T1 = ৩২ সেকেন্ড পরে হাল ছাড়ে।

---

## 11.6 Kamailio নিজেই NAT-এর পেছনে (AWS, GCP, Azure)

Cloud server-এর গায়ে private IP, বাইরে public IP। তখন Kamailio-কে বলে দিন বাইরে কোন ঠিকানা লিখতে হবে:

```cfg
listen=udp:10.0.1.5:5060 advertise 203.0.113.20:5060
```

| না দিলে | ফল |
|---|---|
| `Via` ও `Record-Route`-এ `10.0.1.5` | বাইরের ফোনের BYE ও ACK হারিয়ে যায় |

rtpengine-এও একই: `interface = 10.0.1.5!203.0.113.20`। Security group-এ 5060/UDP ও RTP port খুলুন।

---

## ✅ Checkpoint

- [ ] NAT-এ SIP-এর কোন তিন জায়গা ভাঙে বলতে পারি
- [ ] `19` সংখ্যাটা কেন, ব্যাখ্যা করতে পারি
- [ ] ৩২ সেকেন্ডে call কাটলে প্রথমে কী দেখব জানি
- [ ] Cloud server-এ `advertise` কেন লাগে জানি

## 🧪 Practice

1. `route[NATDETECT]`-এর ভেতরের `set_contact_alias()` line-এ `#` দিয়ে test 11 চালান। কোন পরীক্ষা ফেল করল, কেন?
2. `sngrep` খুলে 200 OK-র `Contact`-এ `alias=` খুঁজুন।
3. নিজের বাসার router-এ SIP ALG আছে কি না দেখুন, থাকলে বন্ধ করুন।

---

[⬅ পূর্ববর্তী: সাথে আসা kamailio.cfg](10-default-config.md) | [Course home](README.md) | [পরবর্তী: rtpengine ➡](12-rtpengine.md)
