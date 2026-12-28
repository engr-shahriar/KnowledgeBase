# Module 07: Registrar: দুই ফোনের প্রথম call

[⬅ পূর্ববর্তী: Config-এর ভাষা](06-config-language.md) | [Course home](README.md) | [পরবর্তী: Transaction ও routing ➡](08-tm-routing.md)

**Level:** Intermediate · **সময়:** ৩ ঘণ্টা

---

## 7.1 Register মানে কী

ফোনের IP বদলায়। তাই ফোন কিছুক্ষণ পরপর বলে: "আমি 1002, এখন এই ঠিকানায়"। Kamailio খাতায় লেখে। কেউ 1002 চাইলে খাতা দেখে পাঠায়।

![Register ও lookup](images/registrar.svg)

| নাম | মানে | উদাহরণ |
|---|---|---|
| **AoR** (Address of Record) | স্থায়ী নাম | `1002@lab.test` |
| **Contact** | এখনকার ঠিকানা | `sip:1002@172.30.0.100:33977` |
| **Binding** | দুটোর জোড়া, মেয়াদ সহ | ৩৬০০ সেকেন্ড |

একজনের কয়েকটা ফোন থাকলে এক AoR-এ কয়েকটা contact। Call এলে সব একসাথে বাজে।

---

## 7.2 পুরো config, `cfg/07-registrar.cfg`

```cfg
#!KAMAILIO
# প্রথম কাজের server: ফোন register হয়, একে অন্যকে call করে। এখনো password নেই!
#!trydef MY_IP "172.30.0.5"

debug=2
log_stderror=yes
children=4
listen=udp:MY_IP:5060
alias="lab.test"                 # এই নামে এলেও "আমার"

loadmodule "tm.so"               # transaction মনে রাখা
loadmodule "sl.so"
loadmodule "rr.so"
loadmodule "pv.so"
loadmodule "xlog.so"
loadmodule "textops.so"
loadmodule "siputils.so"
loadmodule "maxfwd.so"
loadmodule "usrloc.so"           # কে কোথায় আছে, সেই খাতা
loadmodule "registrar.so"        # save() ও lookup()
loadmodule "kex.so"
loadmodule "ctl.so"

modparam("registrar", "max_expires", 3600)
modparam("registrar", "min_expires", 60)
modparam("registrar", "max_contacts", 5)    # একজনের সর্বোচ্চ ৫টা ফোন

request_route {
    if (!mf_process_maxfwd_header("10")) { sl_send_reply("483", "Too Many Hops"); exit; }

    # চলমান call-এর ভেতরের request (ACK, BYE)
    if (has_totag()) {
        if (loose_route()) { t_relay(); exit; }
        if (is_method("ACK") && t_check_trans()) { t_relay(); exit; }
        if (!is_method("ACK")) sl_send_reply("404", "Not here");
        exit;
    }
    if (is_method("CANCEL")) { if (t_check_trans()) t_relay(); exit; }

    # ফোন বলছে "আমি এখানে"
    if (is_method("REGISTER")) {
        if (!save("location")) sl_reply_error();
        exit;
    }

    if (is_method("INVITE")) record_route();    # পরের request-ও আমার হাত দিয়ে যাবে

    # কাকে চাই, সে কোথায়?
    if (!lookup("location")) {
        sl_send_reply("404", "User not online");
        exit;
    }
    xlog("L_INFO", "$fU থেকে $tU, পাঠাচ্ছি: $ru\n");
    t_relay();
}
```

### নতুন যা এলো

| অংশ | মানে |
|---|---|
| `tm` | Transaction মনে রাখে: হারানো packet আবার পাঠায়, উত্তর ঠিক জনকে ফেরায় |
| `usrloc` | খাতাটা (memory-তে) |
| `registrar` | খাতায় লেখা-পড়ার function |
| `save("location")` | REGISTER পড়ে লেখো **আর** 200 OK পাঠাও, দুটোই |
| `lookup("location")` | খুঁজে `$ru` বদলে দাও ফোনের ঠিকানায় ⭐ |
| `t_relay()` | `$du` (না থাকলে `$ru`)-তে পাঠাও, মনে রেখে |
| `record_route()` | পরের message-ও আমার দিয়ে |

ভেতরের ক্রম:

1. ভাঙা বা ঘুরতে থাকা message বাদ
2. চলমান call? Route ধরে পাঠাও
3. CANCEL? মূল INVITE যেখানে গেছে সেখানে
4. REGISTER? খাতায় লেখো
5. বাকি: খুঁজে পাঠাও

এই ক্রম **সব** Kamailio config-এর কঙ্কাল।

---

## 7.3 চালানো

```bash
./lab.sh use 07
./lab.sh test 07
```

```text
✅ দুই ফোন register
✅ 1001 → 1002, BYE সহ   [(200, 200, 50, '')]
✅ কণ্ঠ দুই দিকে   [(50, 50)]
✅ যে নেই: 404
```

### Softphone দিয়ে

Linphone, Zoiper বা MicroSIP: username `1001`, domain `172.30.0.5`, password যা খুশি (এখনো দেখে না)। Lab যে machine-এ চলছে সেখান থেকেই যোগ দিন।

### খাতা দেখা

```bash
./lab.sh cmd ul.dump
./lab.sh cmd ul.lookup location s:1002
```

| Field | মানে |
|---|---|
| `Address` | Contact |
| `Expires` | আর কত সেকেন্ড |
| `Received` | NAT-এর বাইরের আসল ঠিকানা ([Module 11](11-nat.md)) |
| `Path` | মাঝের proxy |
| `Socket` | Kamailio-র কোন ঠিকানায় এসেছিল |
| `Methods` | ফোন কী কী পারে, bit হিসেবে |
| `Ruid` | এই binding-এর নিজস্ব নম্বর |

```bash
./lab.sh cmd ul.rm location s:1002           # নাম কাটা
```

---

## 7.4 `save()` ও `lookup()`-এর ফেরত মান

| Function | মান | মানে |
|---|---|---|
| `save` | 1, 2, 3 | নতুন, নবায়ন, নাম কাটা |
| `save` | -1, -2 | Error, বেশি contact |
| `lookup` | 1 | পাওয়া গেল |
| `lookup` | -1 | নেই |
| `lookup` | -2 | আছে, কিন্তু এই method বোঝে না |

---

## 7.5 মেয়াদ (expires) কত দেবেন

| মেয়াদ | ভালো | খারাপ |
|---|---|---|
| ৬০ s | NAT খোলা থাকে, মরা ফোন তাড়াতাড়ি বাদ | ১০,০০০ ফোনে সেকেন্ডে ১৬৬টা REGISTER, password থাকলে দ্বিগুণ |
| ৩৬০০ s | চাপ কম | মরা ফোন এক ঘণ্টা তালিকায় |

সাধারণ পছন্দ: NAT-এর ফোনে ১২০ থেকে ৩০০ s, অফিসের LAN-এ ৩৬০০।

⭐ **মরা ঠিকানার ফাঁদ (lab-এ সত্যি হয়েছে):** কয়েকটা ফোন নাম না কাটিয়ে বন্ধ হলো। তাদের contact খাতায় থেকে গেল, নতুন call কয়েক জায়গায় গেল, আর ব্যস্ত ফোনের `486`-এর বদলে caller পেল `408`, কারণ মরা শাখাগুলোর অপেক্ষা চলছিল। তাই `max_contacts` ছোট রাখুন আর মেয়াদ অকারণে লম্বা নয়।

---

## 7.6 সমস্যা

| লক্ষণ | কারণ |
|---|---|
| `404` অথচ ফোন register | Domain আলাদা, বা `alias` নেই |
| `483 Too Many Hops` | নিজেকেই পাঠাচ্ছে: `alias` বা `lookup` বাদ |
| Register হয়, একটু পরে নেই | Expires শেষ, ফোন নবায়ন করছে না |
| কথা শুরু হয়, BYE পৌঁছায় না | `record_route` বা `loose_route` বাদ |
| `478 Unresolvable destination` | `$ru`-র নাম DNS-এ নেই |

---

## ✅ Checkpoint

- [ ] AoR ও Contact আলাদা করতে পারি
- [ ] `ul.dump`-এ নিজের ফোন দেখেছি
- [ ] জানি `lookup` কোন variable বদলায়

## 🧪 Practice

1. 1002 দুই জায়গায় register করে call দিন। দুটোই বাজে? একটা ধরলে অন্যটা কী পায়?
2. `record_route()` line বাদ দিয়ে `./lab.sh sip`-এ দেখুন BYE কোন পথে যায়।
3. `max_contacts` ১ করুন, দুই ফোন register করুন। দ্বিতীয়টা কী উত্তর পায়?

---

[⬅ পূর্ববর্তী: Config-এর ভাষা](06-config-language.md) | [Course home](README.md) | [পরবর্তী: Transaction ও routing ➡](08-tm-routing.md)
