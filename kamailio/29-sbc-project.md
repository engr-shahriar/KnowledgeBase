# Module 29: প্রকল্প: পূর্ণ SBC

[⬅ পূর্ববর্তী: গভীর debug](28-debug-memory.md) | [Course home](README.md) | [পরবর্তী: Multi-tenant ➡](30-multitenant.md)

**Level:** Expert · **সময়:** ৮ ঘণ্টা

---

## 29.1 কাজের বর্ণনা, ঠিক client যেভাবে বলে

> "আমাদের দুইটা Asterisk আর একটা provider। Asterisk-এর IP internet-এ দেখা যাবে না। একটা মরলে অন্যটা নেবে। একসাথে ৩০ channel। সব call-এর হিসাব চাই। Scanner ঢুকতে পারবে না।"

**SBC** = Session Border Controller: অফিসের গেটে দারোয়ান।

![পূর্ণ SBC-র গঠন](images/sbc.svg)

| চাওয়া | আগে শেখা | Module |
|---|---|---|
| IP লুকানো (SIP) | `topos` + Redis | [15](15-security.md) |
| IP লুকানো (কণ্ঠ) | rtpengine | [12](12-rtpengine.md) |
| Failover | dispatcher | [13](13-dispatcher.md) |
| ৩০ channel | dialog profile | [18](18-dialog.md) |
| হিসাব | acc | 19 |
| Scanner | permissions + htable | [15](15-security.md) |

---

## 29.2 নকশার সিদ্ধান্ত

| প্রশ্ন | সিদ্ধান্ত | কেন |
|---|---|---|
| `topoh` না `topos`? | `topos` | PBX-এর কোনো চিহ্নই বাইরে যায় না, header ছোট |
| Storage | Redis | দ্রুত, দুই SBC ভাগ করতে পারে। 6.0 থেকে `topos_htable`-ও আছে, এক server-এ সরল |
| অচেনা IP | নীরবতা + ban | এখানে কোনো ফোন register করে না, শুধু দুই দিক |
| Media | সবসময় relay | লুকানোর জন্য দরকার |

---

## 29.3 পুরো config, `cfg/29-sbc.cfg`

```cfg
#!KAMAILIO
# পূর্ণ SBC: provider ↔ দুই PBX। topos দিয়ে ভেতর লুকানো, কণ্ঠ rtpengine, channel সীমা, failover, CDR
include_file "common/base.cfg"
loadmodule "permissions.so"
loadmodule "dispatcher.so"
loadmodule "dialog.so"
loadmodule "acc.so"
loadmodule "htable.so"
loadmodule "pike.so"
loadmodule "rtpengine.so"
loadmodule "ndb_redis.so"
loadmodule "topos.so"
loadmodule "topos_redis.so"

#!define FLT_ACC 1
#!define FLT_FAILED 3
modparam("permissions", "db_url", DBURL)
modparam("permissions", "load_backends", 1)
modparam("dispatcher", "db_url", DBURL)
modparam("dispatcher", "flags", 2)
modparam("dispatcher", "xavp_dst", "_dsdst_")
modparam("dispatcher", "ds_ping_interval", 5)
modparam("dispatcher", "ds_probing_mode", 1)
modparam("dispatcher", "ds_ping_reply_codes", "class=2;code=401;code=404")
modparam("dispatcher", "ds_hash_size", 9)
modparam("dialog", "track_cseq_updates", 0)
modparam("dialog", "profiles_with_value", "trunk")
modparam("acc", "db_url", DBURL)
modparam("acc", "db_flag", FLT_ACC)
modparam("acc", "failed_transaction_flag", FLT_FAILED)
modparam("acc", "db_extra", "src_user=$fU;src_ip=$si;dst_user=$tU")
modparam("htable", "htable", "ipban=>size=8;autoexpire=600;")
modparam("pike", "reqs_density_per_unit", 50)
modparam("rtpengine", "rtpengine_sock", "udp:172.30.0.7:2223")
modparam("ndb_redis", "server", "name=topos;addr=172.30.0.9;port=6379;db=1")
modparam("topos", "storage", "redis")
modparam("topos_redis", "serverid", "topos")

request_route {
    # ১. শুধু চেনা দুই দিক। বাকিরা উত্তরও পায় না
    $avp(side) = "none";
    if (allow_source_address("1")) $avp(side) = "provider";
    else if (allow_source_address("2")) $avp(side) = "pbx";
    if ($avp(side) == "none") {
        if ($sht(ipban=>$si) == $null) { $sht(ipban=>$si) = 1; xlog("L_WARN", "অচেনা $si $rm $ua\n"); }
        exit;
    }
    route(REQINIT);
    if (is_method("BYE")) { setflag(FLT_ACC); setflag(FLT_FAILED); rtpengine_delete(); }
    if (has_totag() && is_method("INVITE|UPDATE|ACK|PRACK")) route(MEDIA);
    route(WITHINDLG);
    if (!is_method("INVITE")) { sl_send_reply("405", "Method Not Allowed"); exit; }

    # ২. একসাথে ৩০ channel
    dlg_manage();
    if (!get_profile_size("trunk", "main", "$var(n)")) $var(n) = 0;
    if ($var(n) >= 30) { sl_send_reply("503", "Channels full"); exit; }
    set_dlg_profile("trunk", "main");

    record_route();
    setflag(FLT_ACC); setflag(FLT_FAILED);
    route(MEDIA);

    # ৩. কোন দিকে
    if ($avp(side) == "provider") {
        if (!ds_select_dst("1", "10")) { sl_send_reply("503", "PBX down"); exit; }
        t_on_failure("PBX_NEXT");
    } else {
        $rd = "172.30.0.50"; $rp = 5060;
    }
    route(RELAY);
}

route[MEDIA] {
    if (has_body("application/sdp")) rtpengine_manage("replace-origin replace-session-connection ICE=remove");
    t_on_reply("MEDIA_BACK");
}
onreply_route[MEDIA_BACK] {
    if (has_body("application/sdp")) rtpengine_manage("replace-origin replace-session-connection ICE=remove");
}
failure_route[PBX_NEXT] {
    if (t_is_canceled()) exit;
    if (t_check_status("500|503") || (t_branch_timeout() && !t_branch_replied())) {
        ds_mark_dst("tp");
        if (ds_next_dst()) { t_on_failure("PBX_NEXT"); route(RELAY); }
    }
    rtpengine_delete();
}

include_file "common/routes.cfg"
```

### পড়ার ক্রম

1. **কে এলো?** `address` table: group 1 = provider, 2 = PBX, বাকি সব নিষিদ্ধ
2. **চলমান call?** `WITHINDLG`, তবে SDP থাকলে আগে `MEDIA`
3. **জায়গা আছে?** ৩০-এর বেশি হলে 503
4. **কোন দিকে?** Provider থেকে এলে dispatcher, PBX থেকে এলে provider

⚠️ `topos`-এ `record_route()` লাগবেই, আর Contact-এ `$fU` নিয়ে খেলবেন না: topos নিজের Contact বসায়।

---

## 29.4 চালিয়ে দেখা

```bash
./lab.sh use 29
./lab.sh test 29
docker exec provider python3 /lab/tests/test.py 29b
docker exec pbx1 python3 /lab/tests/test.py 29c
```

```text
✅ অচেনা IP: নীরবতা
✅ provider → PBX, কণ্ঠ সহ
✅ PBX-এর IP কোথাও নেই
✅ কণ্ঠ rtpengine হয়ে
✅ PBX → provider, কণ্ঠ সহ
```

---

## 29.5 Asterisk-এর দিক

```ini
[sbc]
type=endpoint
context=from-sbc
disallow=all
allow=alaw,ulaw
aors=sbc
direct_media=no

[sbc]
type=aor
contact=sip:172.30.0.5:5060
qualify_frequency=30

[sbc]
type=identify
endpoint=sbc
match=172.30.0.5
```

```bash
sudo ufw allow from 172.30.0.5 to any port 5060 proto udp
sudo ufw allow from 172.30.0.7 to any port 10000:20000 proto udp
```

⭐ Asterisk এখন শুধু SBC আর rtpengine-কে চেনে। Internet থেকে তার কোনো port খোলা নেই।

---

## 29.6 আসল server-এ দুই network card

```cfg
listen=udp:203.0.113.20:5060 name "outside"
listen=udp:10.0.1.5:5060 name "inside"
mhomed=1
```

rtpengine:

```ini
interface = outside/203.0.113.20;inside/10.0.1.7
```

```cfg
# provider → PBX
rtpengine_manage("replace-origin replace-session-connection ICE=remove direction=outside direction=inside");
```

উল্টো দিকে direction উল্টে দিন। ভেতর থেকে বেরোনোর socket হাতে বাছতে `$fsn = "outside";`।

এই অংশ আমাদের lab-এ নেই (এক network), README অনুযায়ী লেখা।

---

## 29.7 জমা দেওয়ার আগে ⭐

- [ ] দুই দিকে call, কণ্ঠ দুই দিকে
- [ ] Hold, transfer, DTMF
- [ ] ৩১তম call: 503
- [ ] PBX 1 বন্ধ: নতুন call PBX 2-তে
- [ ] দুটোই বন্ধ: caller দ্রুত 503 পায়
- [ ] `sngrep`-এ বাইরের দিকে ভেতরের কোনো IP নেই
- [ ] বাইরের IP থেকে `sipsak`: নীরবতা
- [ ] Restart করে চলমান call-এর BYE কাজ করে (Redis)
- [ ] CDR provider-এর সাথে মেলে
- [ ] Config git-এ, password ছাড়া

---

## ✅ Checkpoint

- [ ] প্রতিটা চাওয়া কোন line পূরণ করছে দেখাতে পারি
- [ ] `topos` ছাড়া কী কী ফাঁস হয় জানি

## 🧪 Practice

1. দ্বিতীয় provider যোগ করুন, প্রথমটা 503 দিলে সে নেবে।
2. প্রতি provider-এর আলাদা channel সীমা দিন।
3. `topos` line তিনটা বন্ধ করে test 29b চালান। কী ফাঁস হলো?
4. Module 26-এর VIP যোগ করে দুটো SBC বানান।

---

[⬅ পূর্ববর্তী: গভীর debug](28-debug-memory.md) | [Course home](README.md) | [পরবর্তী: Multi-tenant ➡](30-multitenant.md)
