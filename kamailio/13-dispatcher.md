# Module 13: Dispatcher: call ভাগ করা ও failover

[⬅ পূর্ববর্তী: rtpengine](12-rtpengine.md) | [Course home](README.md) | [পরবর্তী: Trunk ও LCR ➡](14-trunk-lcr.md)

**Level:** Intermediate · **সময়:** ৫ ঘণ্টা

---

## 13.1 ধারণা

![Dispatcher দুই PBX-এ call ভাগ করছে](images/dispatcher.svg)

ব্যাংকের token machine ভাবুন। কোন counter খালি, কোনটা বন্ধ, সে জানে, আর আপনাকে ঠিক জায়গায় পাঠায়। `dispatcher` সেই machine:

- PBX-এর তালিকা রাখে
- প্রতি কয়েক সেকেন্ডে `OPTIONS` পাঠিয়ে দেখে কে বেঁচে আছে
- একটা নিয়মে (algorithm) call ভাগ করে
- কেউ উত্তর না দিলে সাথে সাথে পরেরজনকে দেয়

---

## 13.2 তালিকা কোথায়

**Database** (table `dispatcher`):

| Column | উদাহরণ | মানে |
|---|---|---|
| `setid` | 1 | কোন দল |
| `destination` | `sip:172.30.0.11:5060` | ঠিকানা |
| `flags` | 0 | 0 চালু, 1 বন্ধ, 8 শুধু পরীক্ষা |
| `priority` | 10 | বড় সংখ্যা আগে |
| `attrs` | `duid=pbx1;weight=50` | নাম, ওজন |

**বা একটা file**: `dispatcher.list`

```text
# setid  destination                 flags priority attrs
1 sip:172.30.0.11:5060 0 10 duid=pbx1;weight=50
1 sip:172.30.0.12:5060 0 10 duid=pbx2;weight=50
```

বদলানোর পর restart লাগে না:

```bash
./lab.sh cmd dispatcher.reload
```

---

## 13.3 কোন নিয়মে ভাগ

| # | নিয়ম | কখন |
|---|---|---|
| 0 | Call-ID ধরে hash | সাধারণ ভাগ, সংখ্যা সমান হয় না |
| 4 | Round robin: ১, ২, ৩, ১... | ⭐ সহজ শুরু |
| 8 | Priority: আগে প্রথমজন, মরলে দ্বিতীয় | Active / standby |
| 9 | ওজন ধরে | একটা server বড়, একটা ছোট |
| 10 | যার চলমান call সবচেয়ে কম | ⭐ PBX-এর জন্য সবচেয়ে ন্যায্য |
| 13 | যে তাড়াতাড়ি উত্তর দেয় | দূরের কয়েকটা জায়গা |
| 14 | সমান priority-তে round robin, নইলে ক্রমে | 6.1-এর নতুন |

⚠️ Algorithm 10-এর দুটো শর্ত: `ds_hash_size` আর প্রতিটা PBX-এর `duid`। একটা বাদ গেলে গোনা হয় না।

⚠️ Conference, queue, parking এক PBX-এর memory-তে থাকে। একই room-এর দুইজন দুই PBX-এ গেলে কথা হবে না। তখন `7` (নিজের দেওয়া মানের hash) দিয়ে room নম্বর ধরে ভাগ করুন।

---

## 13.4 পুরো config, `cfg/13-dispatcher.cfg`

```cfg
#!KAMAILIO
# Load balancer: ফোন ও provider-এর call দুই Asterisk-এ ভাগ, একটা মরলে আরেকটায়
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "dispatcher.so"

modparam("dispatcher", "db_url", DBURL)
modparam("dispatcher", "flags", 2)                       # ⭐ failover চালু
modparam("dispatcher", "xavp_dst", "_dsdst_")
modparam("dispatcher", "ds_ping_interval", 3)            # ৩ s পরপর OPTIONS
modparam("dispatcher", "ds_probing_mode", 1)             # সবসময় সবাইকে দেখো
modparam("dispatcher", "ds_probing_threshold", 2)        # ২ বার চুপ = বাদ
modparam("dispatcher", "ds_inactive_threshold", 2)       # ২ বার ভালো = ফেরত
modparam("dispatcher", "ds_ping_reply_codes", "class=2;code=401;code=403;code=404")
modparam("dispatcher", "ds_hash_size", 9)                # algorithm 10-এর জন্য

request_route {
    route(REQINIT);
    route(WITHINDLG);
    if (!ds_is_from_list("1")) route(AUTH);
    if (is_method("REGISTER")) { save("location"); exit; }
    if (is_method("INVITE")) record_route();

    if (ds_is_from_list("1")) {                          # PBX থেকে: ফোন খুঁজে দাও
        if (!lookup("location")) { sl_send_reply("404", "User not online"); exit; }
        route(RELAY);
    }
    if (lookup("location")) route(RELAY);                # ভেতরের ফোন
    route(TO_PBX);                                       # বাকি সব PBX-এ
}

route[TO_PBX] {
    if (!ds_select_dst("1", "10")) {                     # 10 = যার call সবচেয়ে কম
        sl_send_reply("503", "All PBX down");
        exit;
    }
    xlog("L_INFO", "PBX বাছলাম: $du\n");
    t_on_failure("PBX_NEXT");
    route(RELAY);
}

failure_route[PBX_NEXT] {
    if (t_is_canceled()) exit;
    if (t_check_status("500|503") || (t_branch_timeout() && !t_branch_replied())) {
        ds_mark_dst("tp");                               # সন্দেহ: পরীক্ষা চালু রাখো
        if (ds_next_dst()) {
            xlog("L_WARN", "PBX বদল: এবার $du\n");
            t_on_failure("PBX_NEXT");
            route(RELAY);
        }
    }
}

event_route[dispatcher:dst-down] { xlog("L_ERR", "PBX মরেছে: $ru\n"); }
event_route[dispatcher:dst-up]   { xlog("L_NOTICE", "PBX ফিরেছে: $ru\n"); }

include_file "common/routes.cfg"
```

### সবচেয়ে জরুরি তিনটা

| Line | কেন |
|---|---|
| `flags 2` | না দিলে `ds_next_dst()` কাজ করে না |
| `fr_timer 3000` (base.cfg-তে) | মৃত PBX ধরতে ৩ সেকেন্ড। Default ৩০ সেকেন্ড: caller তার আগেই ফোন রেখে দেবে |
| `t_branch_timeout() && !t_branch_replied()` | একদম চুপ = মৃত। বেজেছে কিন্তু ধরেনি ≠ মৃত |

### PBX-এর অবস্থা

| Flag | মানে |
|---|---|
| `AP` | Active, পরীক্ষা চলছে ✅ |
| `TP` | Trying: সন্দেহ, এখনো দেখা হচ্ছে |
| `IP` | Inactive: call যাবে না, পরীক্ষা চলছে |
| `DX` | Disabled: হাতে বন্ধ করা |

```bash
./lab.sh cmd dispatcher.list
./lab.sh cmd dispatcher.set_state dx 1 sip:172.30.0.11:5060    # maintenance: নতুন call বন্ধ
./lab.sh cmd dispatcher.set_state ap 1 sip:172.30.0.11:5060    # ফেরত
```

⭐ PBX update করার আগে `dx` দিন, চলমান call শেষ হতে দিন, তারপর restart। Customer কিছুই টের পাবে না।

⚠️ মাঝখানে `dispatcher.reload` দিলে `dx` মুছে PBX আবার চালু হয়ে যায় (lab-এ দেখা)। লম্বা maintenance-এ table-এর `flags` 1 করুন, তারপর reload।

---

## 13.5 চালিয়ে দেখা

```bash
./lab.sh use 13
./lab.sh test 13
docker stop pbx1 && ./lab.sh test 13b; docker start pbx1
```

```text
✅ ৪টা call সফল
✅ একসাথে ৪ call: ২+২ ভাগ
✅ pbx1 বন্ধ, তবু সব call সফল
```

---

## 13.6 PBX-এর দিকে কী লাগে

Asterisk-কে জানান Kamailio বিশ্বস্ত, আর আসল ফোনের ঠিকানা নয়, Kamailio-র ঠিকানাতেই উত্তর দিতে হবে।

```ini
[kamailio]
type=endpoint
context=from-kamailio
disallow=all
allow=ulaw,alaw
aors=kamailio

[kamailio]
type=aor
contact=sip:172.30.0.5:5060

[kamailio]
type=identify
endpoint=kamailio
match=172.30.0.5
```

Asterisk-এর দিকটা বিস্তারিত: [Asterisk Module 35](../asterisk/35-kamailio-rtpengine-ha.md)।

---

## 13.7 সমস্যা

| লক্ষণ | কারণ |
|---|---|
| সবাই `IP`, অথচ PBX চালু | PBX `OPTIONS`-এ 404 বা 401 দেয়। `ds_ping_reply_codes`-এ যোগ করুন |
| `ds_select_dst` ব্যর্থ, তালিকায় আছে | Set নম্বর ভুল, বা reload হয়নি |
| Failover হয়, কিন্তু অনেক দেরিতে | `fr_timer` কমান |
| একই call দুই PBX-এ | `fr_timer` খুব ছোট: PBX ধীরে উত্তর দিয়েছিল। ২-৩ s-এর নিচে নামাবেন না |
| সব call এক PBX-এ | Algorithm 0 আর একই Call-ID (SIPp), বা `duid` নেই |

---

## ✅ Checkpoint

- [ ] ৫টা algorithm ও তাদের ব্যবহার বলতে পারি
- [ ] AP, TP, IP, DX-এর মানে জানি
- [ ] একটা PBX বন্ধ করে call চালু রেখেছি
- [ ] Call না কেটে PBX maintenance করতে পারি

## 🧪 Practice

1. Algorithm `8` দিন, pbx1-এর priority 20। সব call কোথায় যায়? pbx1 বন্ধ করলে?
2. `weight` 80 আর 20 দিয়ে algorithm 9 চালান, ১০টা call-এর ভাগ গুনুন।
3. `fr_timer` 30000 করে pbx1 বন্ধ অবস্থায় call দিন। কত দেরি হলো?

---

[⬅ পূর্ববর্তী: rtpengine](12-rtpengine.md) | [Course home](README.md) | [পরবর্তী: Trunk ও LCR ➡](14-trunk-lcr.md)
