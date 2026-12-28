# Module 05: প্রথম config: Kamailio-কে কথা বলানো

[⬅ পূর্ববর্তী: রোজকার চালানো](04-daily-operations.md) | [Course home](README.md) | [পরবর্তী: Config-এর ভাষা ➡](06-config-language.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা

---

## 5.1 Config-এর চার ভাগ

![kamailio.cfg-এর গঠন](images/cfg-anatomy.svg)

| ভাগ | কী থাকে | উপমা |
|---|---|---|
| ১. Global | port, কয়টা process, log | দোকানের ঠিকানা ও সময় |
| ২. `loadmodule` | কোন যন্ত্রাংশ লাগবে | যন্ত্র কেনা |
| ৩. `modparam` | যন্ত্রের setting | যন্ত্রের নব ঘোরানো |
| ৪. Route block | message এলে কী করব | কর্মচারীর নির্দেশনা |

⭐ ক্রম মানতে হয়: `loadmodule`-এর আগে সেই module-এর `modparam` চলে না।

---

## 5.2 পুরো config, `cfg/05-hello.cfg`

```cfg
#!KAMAILIO
# প্রথম Kamailio: যে যা-ই পাঠাক, নিজে উত্তর দেয়। ফোন জোড়ে না, call-ও করায় না।
#!trydef MY_IP "172.30.0.5"

# --- ১. Global: পুরো program-এর setting ---
debug=2                         # 3 = সব লেখো, 2 = দরকারি, 1 = notice, -1 = শুধু error
log_stderror=yes                # log terminal-এ (আসল server-এ no)
children=2                      # কয়টা process SIP শুনবে
listen=udp:MY_IP:5060           # কোন ঠিকানা ও port

# --- ২. Module: দরকারি যন্ত্রাংশ ---
loadmodule "sl.so"              # sl = stateless: উত্তর দিয়ে ভুলে যাও
loadmodule "pv.so"              # $ru, $si-র মতো variable
loadmodule "xlog.so"            # নিজের log লেখা
loadmodule "textops.so"         # is_method(), header-এর কাজ
loadmodule "siputils.so"        # SIP-এর ছোট ছোট কাজ
loadmodule "kex.so"             # core-এর বাড়তি RPC
loadmodule "ctl.so"             # kamcmd এখান দিয়ে ঢোকে

# --- ৩. Routing: প্রতিটা request এখান দিয়ে যায় ---
request_route {
    xlog("L_INFO", "এলো: $rm $ru, কোথা থেকে: $si:$sp\n");

    if (is_method("ACK")) exit;                 # ACK-এর উত্তর হয় না

    if (is_method("OPTIONS")) {                 # "বেঁচে আছ?"
        sl_send_reply("200", "Hello from Kamailio");
        exit;
    }

    sl_send_reply("404", "Nobody here yet");    # বাকি সবাইকে
}
```

### Line ধরে

| Line | মানে |
|---|---|
| `#!KAMAILIO` | "এটা Kamailio-র config", প্রথম line-এ |
| `#!trydef MY_IP "..."` | নাম দেওয়া, যদি আগে থেকে দেওয়া না থাকে। Lab বাইরে থেকে `-A MY_IP=...` দিয়ে বদলায় |
| `children=2` | ২টা process SIP শুনবে, মানে একসাথে ২টা message |
| `listen=udp:MY_IP:5060` | কোন ভাষায়, কোন ঠিকানায়। ⚠️ না লিখলে **সব** network-এ শোনে, ভেতরেরটাতেও |
| `loadmodule "sl.so"` | উত্তর দেওয়ার যন্ত্র |
| `request_route { }` | ⭐ প্রতিটা **request** এখানে ঢোকে, উপর থেকে নিচে চলে |
| `is_method("OPTIONS")` | `textops`-এর function |
| `sl_send_reply("200", "...")` | উত্তর পাঠাও |
| `exit;` | এই message-এর কাজ শেষ |

⚠️ `exit` না দিলে নিচের line-ও চলবে। OPTIONS তখন ২০০ আর ৪০৪ দুটোই পেত। **উত্তর দিয়েছেন? `exit` দিন।**

---

## 5.3 চালানো ও দেখা

```bash
./lab.sh use 05
./lab.sh test 05
./lab.sh log
```

```text
 1(7) INFO: <script>: এলো: OPTIONS sip:172.30.0.5, কোথা থেকে: 172.30.0.100:51402
```

নিজে হাতে:

```bash
docker exec ua sipp -sn uac 172.30.0.5 -m 1        # একটা INVITE, উত্তর 404
```

---

## 5.4 কত রকম route block

| Block | কখন চলে |
|---|---|
| `request_route` | প্রতিটা request-এ |
| `route[NAME]` | `route(NAME);` ডাকলে, function-এর মতো |
| `branch_route[NAME]` | প্রতিটা শাখা বের হওয়ার ঠিক আগে |
| `onreply_route[NAME]` | উত্তর এলে |
| `failure_route[NAME]` | কেউ সফল হলো না |
| `event_route[...]` | বিশেষ ঘটনায়: PBX মরল, call শেষ |
| `reply_route` | প্রতিটা উত্তরে, transaction খোঁজার আগে |

এগুলো [Module 08](08-tm-routing.md)-এ একসাথে কাজ করবে।

---

## 5.5 ফেরত মান (return code) ⭐

| Function দেয় | `if`-এ মানে |
|---|---|
| ধনাত্মক (১, ২, ...) | সত্য |
| ঋণাত্মক (-১, ...) | মিথ্যা |
| **০** | ⚠️ পুরো script এখানেই থামে, `exit`-এর মতো |

```text
if (lookup("location")) { ... }        # পেলে
$var(rc) = $rc;                        # শেষ function-এর ফেরত মান
```

নিজের route-এ `return 0;` লিখলে script থেমে যাবে। "না" বোঝাতে `return -1;`।

---

## ✅ Checkpoint

- [ ] চার ভাগের নাম ও ক্রম জানি
- [ ] `exit` কেন লাগে বলতে পারি
- [ ] `request_route` ও `route[X]`-এর পার্থক্য জানি

## 🧪 Practice

1. `MESSAGE` এলে `202 Accepted` দিন, বাকি আগের মতো।
2. `if ($ua =~ "sipp")` দিয়ে SIPp-কে `403` দিন। তারপর উত্তর না দিয়ে শুধু `exit` করুন: SIPp কী করে? (বারবার পাঠায়: এটাই UDP retransmission)

---

[⬅ পূর্ববর্তী: রোজকার চালানো](04-daily-operations.md) | [Course home](README.md) | [পরবর্তী: Config-এর ভাষা ➡](06-config-language.md)
