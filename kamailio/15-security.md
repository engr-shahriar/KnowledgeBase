# Module 15: নিরাপত্তা: আক্রমণ ঠেকানো

[⬅ পূর্ববর্তী: Trunk ও LCR](14-trunk-lcr.md) | [Course home](README.md) | [পরবর্তী: TLS ➡](16-tls.md)

**Level:** Advanced · **সময়:** ৬ ঘণ্টা

---

## 15.1 Internet-এ port খুললেই কী আসে

Server চালুর কয়েক মিনিটের মধ্যে scanner আসে। চায় একটাই: আপনার টাকায় দামি নম্বরে call।

![স্তরে স্তরে পাহারা](images/security.svg)

| আক্রমণ | লক্ষ্য |
|---|---|
| Scan (`friendly-scanner`) | কোন extension আছে |
| Password অনুমান | একটা দুর্বল password |
| Toll fraud | ধরা account দিয়ে satellite ও premium নম্বরে call, রাতে ও ছুটির দিনে |
| বন্যা (flood) | Server অচল |
| Spoof | অন্যের নম্বর দেখিয়ে call |

⭐ নিয়ম: **সস্তা পরীক্ষা আগে, দামি পরে।** Database ছোঁয়ার আগেই বেশিরভাগ খারাপ packet ফেলে দিন।

---

## 15.2 পুরো config, `cfg/15-security.cfg`

```cfg
#!KAMAILIO
# আক্রমণ ঠেকানো: scanner, বন্যা, password অনুমান, দামি নম্বর, ভেতরের ঠিকানা লুকানো
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "htable.so"
loadmodule "pike.so"
loadmodule "topoh.so"
loadmodule "permissions.so"

modparam("htable", "htable", "ipban=>size=8;autoexpire=300;")
modparam("htable", "htable", "badauth=>size=8;autoexpire=600;initval=0;")
modparam("htable", "htable", "cps=>size=8;autoexpire=1;initval=0;")
modparam("pike", "sampling_time_unit", 2)
modparam("pike", "reqs_density_per_unit", 30)            # ২ s-এ ৩০-এর বেশি = বন্যা
modparam("topoh", "mask_key", "CHANGE_ME_LONG_RANDOM")
modparam("topoh", "mask_ip", "192.0.2.1")
modparam("permissions", "db_url", DBURL)
modparam("permissions", "load_backends", 1)

request_route {
    route(SHIELD);
    route(REQINIT);
    route(WITHINDLG);
    route(LOGIN);
    if (is_method("REGISTER")) { save("location"); exit; }
    if (is_method("INVITE")) { route(FRAUD); record_route(); }
    if (!lookup("location")) { sl_send_reply("404", "Not found"); exit; }
    route(RELAY);
}

# সবার আগে, সবচেয়ে সস্তা পরীক্ষা
route[SHIELD] {
    if (allow_source_address("1") || allow_source_address("2")) return;     # provider ও PBX বাদ
    if ($sht(ipban=>$si) != $null) exit;                                    # নিষিদ্ধ: উত্তরও নয়
    if ($ua =~ "friendly-scanner|sipvicious|sipcli|sipsak|VaxSIPUserAgent|pplsip") {
        $sht(ipban=>$si) = 1; xlog("L_WARN", "BAN $si scanner $ua\n"); exit;
    }
    if (!pike_check_req()) { $sht(ipban=>$si) = 1; xlog("L_WARN", "BAN $si flood\n"); exit; }
}

# ৫ বার ভুল password = ৫ মিনিট বন্ধ
route[LOGIN] {
    if (!is_method("REGISTER") && from_uri != myself) { sl_send_reply("403", "Forbidden"); exit; }
    if (auth_check("$fd", "subscriber", "1")) { $sht(badauth=>$si) = 0; if (!is_method("REGISTER")) consume_credentials(); return; }
    if ($hdr(Authorization) != $null || $hdr(Proxy-Authorization) != $null) {
        if ($shtinc(badauth=>$si) >= 5) { $sht(ipban=>$si) = 1; xlog("L_WARN", "BAN $si password\n"); exit; }
    }
    auth_challenge("$fd", "1");
    exit;
}

# দামি নম্বর ও অস্বাভাবিক গতি
route[FRAUD] {
    if ($rU =~ "^(00|\+)?(882|883|979|870|881)") { sl_send_reply("403", "Destination blocked"); exit; }
    if ($shtinc(cps=>$au) > 3) { sl_send_reply("503", "Slow down"); exit; }          # ১ s-এ ৩টার বেশি নয়
}

include_file "common/routes.cfg"
```

### প্রতিটা স্তর

| স্তর | কীভাবে | খরচ |
|---|---|---|
| ১. ban তালিকা | `htable`, memory-তে | প্রায় শূন্য |
| ২. Scanner-এর নাম | `$ua` মেলানো | প্রায় শূন্য |
| ৩. গতি | `pike`: ২ সেকেন্ডে ৩০-এর বেশি | কম |
| ৪. ভাঙা message | `sanity` | কম |
| ৫. Password | `auth_db` | DB |
| ৬. ভুল password গোনা | `htable` | কম |
| ৭. দামি নম্বর ও CPS | `FRAUD` route | কম |
| ৮. ভেতরের IP লুকানো | `topoh` | কম |

### কেন `exit`, কেন `403` নয়?

নিষিদ্ধ IP-কে উত্তর দিলে সে জানে এখানে কেউ আছে। চুপ থাকলে ভাবে ফাঁকা। তাছাড়া নকল source IP দিয়ে পাঠানো packet-এর উত্তর গিয়ে পড়ে নিরীহ কারও ঘাড়ে।

⚠️ `$ua` পরীক্ষা শুধু অলস আক্রমণকারী ঠেকায়; নাম বদলানো এক সেকেন্ডের কাজ। এটা প্রথম ছাঁকনি, একমাত্র নয়।

⚠️ NAT-এর পেছনে ৫০ ফোনের অফিস = এক IP। তাদের জন্য `pike`-এর সীমা বাড়ান, বা IP-টা `address` table-এ দিন।

---

## 15.3 চালিয়ে দেখা

```bash
./lab.sh use 15
./lab.sh test 15
docker exec attacker python3 /lab/tests/test.py 15x
```

```text
✅ ভালো user-এর call চলে
✅ ভেতরের IP লুকানো
✅ satellite নম্বর: 403
✅ ৫ বার ভুলের পর নীরবতা
```

Ban তালিকা হাতে:

```bash
./lab.sh cmd htable.dump ipban
./lab.sh cmd htable.delete ipban 172.30.0.200                 # ভুলে ban হলে মুক্তি
./lab.sh cmd htable.seti ipban 198.51.100.7 1                 # হাতে ban
```

---

## 15.4 Firewall-এও ban

Kamailio-র ভেতরে ban মানে packet তবু Kamailio পর্যন্ত আসে। বড় বন্যায় kernel-এই থামান। fail2ban আমাদের `BAN` log পড়ে করতে পারে।

`/etc/fail2ban/filter.d/kamailio.conf`:

```ini
[Definition]
failregex = BAN <HOST> (scanner|flood|password)
```

`/etc/fail2ban/jail.d/kamailio.conf`:

```ini
[kamailio]
enabled = true
backend = systemd
journalmatch = _SYSTEMD_UNIT=kamailio.service
filter = kamailio
maxretry = 1
bantime = 1h
action = nftables-allports[name=kamailio, protocol=all]
ignoreip = 127.0.0.1/8 203.0.113.0/24
```

⚠️ `ignoreip`-এ নিজের অফিস, PBX ও provider দিন, নইলে একদিন নিজেই বাইরে আটকে যাবেন। fail2ban-এর এই অংশ lab-এ চালানো হয়নি, শুধু log-এর লেখার সাথে মিলিয়ে লেখা। আগে `fail2ban-regex` দিয়ে দেখে নিন।

| Port | কার জন্য খোলা |
|---|---|
| 5060/UDP, TCP | ফোন থাকলে সবাই, শুধু trunk হলে provider-এর IP |
| 5061/TCP | সবাই |
| RTP (30000-40000/UDP) | সবাই |
| 2223 (rtpengine), 3306, 6379, 5090 (DMQ), 8080 | ⚠️ শুধু ভেতর থেকে |

---

## 15.5 Toll fraud: টাকা বাঁচানোর তালিকা ⭐

একটা চুরি যাওয়া password এক রাতে হাজার ডলার খরচ করাতে পারে।

- [ ] Password লম্বা ও random, `1001/1001` কখনো নয়
- [ ] যে দেশে call করেন না সেই prefix বন্ধ (সাদা তালিকা কালো তালিকার চেয়ে ভালো)
- [ ] প্রতি user-এ একসাথে call-এর সীমা ([Module 18](18-dialog.md))
- [ ] প্রতি user-এ দৈনিক সীমা
- [ ] রাতের অস্বাভাবিক call-এ alarm ([Module 24](24-monitoring.md))
- [ ] Provider-এর panel-এ খরচের সীমা: শেষ দেয়াল

দৈনিক সীমার নমুনা:

```cfg
modparam("htable", "htable", "daily=>size=10;autoexpire=86400;updateexpire=0;initval=0;")
```

```cfg
if ($shtinc(daily=>$au) > 200) { sl_send_reply("403", "Daily limit"); exit; }
```

⭐ `updateexpire=0` জরুরি। না দিলে প্রতি call-এ ২৪ ঘণ্টা আবার নতুন করে শুরু হয়, গোনা কখনো শূন্যে ফেরে না। আর এই ২৪ ঘণ্টা প্রথম call থেকে শুরু, রাত ১২টা থেকে নয়।

---

## 15.6 ভেতরের গঠন লুকানো

| Module | কীভাবে | কখন |
|---|---|---|
| `topoh` | ঠিকানা mask করে, উল্টো করা যায় শুধু `mask_key` দিয়ে | সহজ, storage লাগে না |
| `topos` | ভেতরের header সরিয়ে রেখে দেয় (Redis/DB/htable), বাইরে যায় না | ⭐ SBC ([Module 29](29-sbc-project.md)) |

⚠️ `mask_key` default রাখবেন না। কয়েকটা Kamailio হলে সবার একই key।

⚠️ `topoh` বা `topos` SDP ছোঁয় না। সেখানকার IP লুকায় rtpengine।

---

## ✅ Checkpoint

- [ ] সস্তা পরীক্ষা কেন আগে, বলতে পারি
- [ ] নিজের attacker container-কে ban হতে দেখেছি
- [ ] ভুল ban খুলতে পারি
- [ ] কোন port কার জন্য খোলা, তালিকা আছে
- [ ] Toll fraud তালিকার ছয়টাই করেছি

## 🧪 Practice

1. শুধু `880` আর `1` prefix চলবে, বাকি সব 403। সাদা তালিকা লিখুন।
2. `attacker` থেকে দ্রুত ৫০টা OPTIONS পাঠিয়ে `pike` চালু করান।
3. রাত ১১টা থেকে সকাল ৭টা বিদেশি call বন্ধ করুন। (ইঙ্গিত: `$timef(%H)`)

---

[⬅ পূর্ববর্তী: Trunk ও LCR](14-trunk-lcr.md) | [Course home](README.md) | [পরবর্তী: TLS ➡](16-tls.md)
