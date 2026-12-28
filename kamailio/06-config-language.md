# Module 06: Config-এর ভাষা: variable, শর্ত, লেখা কাটাছেঁড়া

[⬅ পূর্ববর্তী: প্রথম config](05-first-config.md) | [Course home](README.md) | [পরবর্তী: Registrar ➡](07-registrar-first-call.md)

**Level:** Beginner · **সময়:** ৪ ঘণ্টা

---

## 6.1 Variable কোথায় কতক্ষণ থাকে ⭐

![Variable-এর আয়ু](images/variables.svg)

| লেখা | থাকে কতক্ষণ | কে দেখে | কখন ব্যবহার |
|---|---|---|---|
| `$var(x)` | এই মুহূর্তের হিসাব | এই process | ছোট হিসাব |
| `$avp(x)` | পুরো transaction | request, তার উত্তর, failure | "প্রথম চেষ্টা কোথায় গেল" মনে রাখা |
| `$xavp(a=>b)` | পুরো transaction | একই, কয়েকটা মান দলে | dispatcher-এর তালিকা |
| `$dlg_var(x)` | পুরো call | INVITE থেকে BYE | কার call, কোন customer |
| `$sht(table=>key)` | যতক্ষণ মেয়াদ | সব process, সব call | ban তালিকা, গোনা |
| `$shv(x)` | Server বন্ধ হওয়া পর্যন্ত | সব process | একটা switch বা counter |

⚠️ **নতুনদের সবচেয়ে বড় ফাঁদ:** `$var` পরের message-এ **মুছে যায় না**। ওই process-এর আগের call-এর মান থেকে যেতে পারে। তাই ব্যবহারের আগে সবসময় মান দিন। আর উত্তর আসে অন্য process-এ, তাই `failure_route`-এ `$var` নয়, `$avp`।

⚠️ `$shv(total)` আগে ঘোষণা না করলে Kamailio চালুই হয় না:

```text
ERROR: pv [pv_shv.c:152]: add_shvar(): shm not initialized - cannot define shm now
```

সমাধান: `modparam("pv", "shvset", "total=i:0")`, `i:` = সংখ্যা, `s:` = লেখা।

---

## 6.2 সবচেয়ে দরকারি তৈরি variable

| Variable | মানে |
|---|---|
| `$rm` | Method |
| `$ru` / `$rU` / `$rd` | Request-URI / user / domain. **লিখলে গন্তব্য বদলায়** ⭐ |
| `$ou` / `$oU` | আসল (শুরুর) Request-URI |
| `$du` | "যা-ই লেখা থাক, এই ঠিকানায় পাঠাও" ⭐ |
| `$fU`, `$tU` | From ও To-র user |
| `$au` | Password দিয়ে প্রমাণিত user |
| `$si`, `$sp` | কোন IP, কোন port থেকে এলো |
| `$Ri`, `$Rp` | আমার কোন IP, port-এ এলো |
| `$proto` | udp, tcp, tls, ws, wss |
| `$ua` | কোন ফোন |
| `$ci` | Call-ID |
| `$rs`, `$T_reply_code` | উত্তরের code |
| `$hdr(X-Name)` | যেকোনো header |
| `$rc` | শেষ function-এর ফেরত |
| `$null` | কিছুই নেই |

⭐ **`$ru` আর `$du`:** `$ru` খামের ঠিকানা, `$du` কোন ডাকঘর হয়ে যাবে। Asterisk-এর সামনে থাকলে `$du` বদলান, `$ru` নয়, যেন Asterisk আসল নম্বরটা দেখে।

---

## 6.3 পুরো খেলার মাঠ, `cfg/06-language.cfg`

```cfg
#!KAMAILIO
# Config-এর ভাষা শেখার খেলার মাঠ: phone.py দিয়ে 700, 701, 0171... নম্বরে MESSAGE পাঠান
#!trydef MY_IP "172.30.0.5"
#!define OFFICE_OPEN 9
#!define WITH_GREETING

debug=2
log_stderror=yes
children=2
listen=udp:MY_IP:5060
alias="lab.test"

loadmodule "sl.so"
loadmodule "pv.so"
loadmodule "xlog.so"
loadmodule "textops.so"
loadmodule "siputils.so"
loadmodule "kex.so"
loadmodule "ctl.so"

modparam("pv", "shvset", "total=i:0")      # $shv আগে ঘোষণা না করলে Kamailio চালুই হয় না

request_route {
    if (is_method("REGISTER|ACK")) { if (is_method("REGISTER")) sl_send_reply("200", "OK"); exit; }

    # variable: $var = এই process-এর খাতা, $avp = এই call-এর খাতা, $shv = সবার খাতা
    $var(len) = $(rU{s.len});
    $var(last3) = $(rU{s.substr,-3,0});
    $shv(total) = $shv(total) + 1;

    xlog("L_INFO", "কে=$fU, কাকে=$rU ($var(len) অঙ্ক, শেষ ৩: $var(last3)), ফোন=$ua, মোট=$shv(total)\n");

    switch ($rU) {
        case "700":
            sl_send_reply("200", "Total $shv(total)");
            break;
        case "701":
            route(COUNTDOWN);
            break;
        case /"^01[3-9][0-9]{8}$":            # বাংলাদেশের মোবাইল
            $rU = "88" + $rU;
            sl_send_reply("200", "Now $rU");
            break;
        default:
            route(UNKNOWN);
    }
}

route[COUNTDOWN] {
    $var(i) = 3;
    $var(s) = "";
    while ($var(i) > 0) {
        $var(s) = $var(s) + $var(i) + " ";
        $var(i) = $var(i) - 1;
    }
    sl_send_reply("200", "Count $var(s)");
}

route[UNKNOWN] {
#!ifdef WITH_GREETING
    if ($rU =~ "^[0-9]+$" && $var(len) <= 4) { sl_send_reply("404", "No extension $rU"); return; }
#!endif
    sl_send_reply("484", "Address Incomplete");
}
```

```bash
./lab.sh use 06
./lab.sh test 06
```

```text
✅ 700 → Total   [SIP/2.0 200 Total 1]
✅ 701 → Count 3 2 1   [SIP/2.0 200 Count 3 2 1 ]
✅ 01712345678 → Now 8801712345678   [SIP/2.0 200 Now 8801712345678]
✅ 55 → No extension 55   [SIP/2.0 404 No extension 55]
```

---

## 6.4 শর্ত ও তুলনা

| লেখা | মানে |
|---|---|
| `==`, `!=` | সমান, অসমান |
| `=~`, `!~` | Regex মেলে, মেলে না |
| `&&`, `\|\|`, `!` | এবং, অথবা, নয় |
| `$var(x) == $null` | নেই |
| `uri == myself` | Request কি আমার domain বা IP-র জন্য? ⭐ |
| `from_uri == myself` | যে করছে সে কি আমার user? |
| `src_ip == 10.0.0.0/8` | ওই network থেকে? |

⚠️ `alias="sip.example.com"` (বা `domain` module) না দিলে `uri == myself` নামের ক্ষেত্রে মিথ্যা হয়, আর Kamailio নিজের call নিজেকেই পাঠাতে থাকে: `483 Too Many Hops`।

### Regex, যেটুকু লাগে

| লেখা | মেলে |
|---|---|
| `^880` | 880 দিয়ে শুরু |
| `[0-9]{4}$` | শেষে ৪ অঙ্ক |
| `^(100\|101)$` | ঠিক 100 বা 101 |
| `^\+?[1-9][0-9]{6,14}$` | আন্তর্জাতিক নম্বর |

⚠️ `^` ভুলবেন না। `$rU =~ "100"` মানে 2**100**5-ও মেলে।

---

## 6.5 Transformation: `$(variable{কাজ})`

| লেখা | ফল (`$rU` = `8801712345678`) |
|---|---|
| `$(rU{s.len})` | `13` |
| `$(rU{s.substr,0,3})` | `880` |
| `$(rU{s.substr,-3,0})` | `678` (শেষ ৩) |
| `$(rU{s.strip,2})` | `01712345678` (সামনে থেকে ২টা বাদ) |
| `$(hdr(From){nameaddr.uri})` | From-এর শুধু URI |
| `$(ct{uri.param,alias})` | URI-র একটা parameter |
| `$(var(list){s.select,1,:})` | `:` দিয়ে ভাগ করে দ্বিতীয়টা (গোনা ০ থেকে) |
| `$(var(x){s.int})` | লেখাকে সংখ্যা |
| `$(rU{re.subst,/^0/880/})` | শুরুর 0 বদলে 880 |

কয়েকটা জোড়া যায়: `$(hdr(X-Info){s.select,0,;}{s.trim})`।

---

## 6.6 Preprocessor: চালুর আগের switch

| লেখা | কাজ |
|---|---|
| `#!define NAME value` | নাম দাও |
| `#!trydef NAME value` | আগে না থাকলে দাও |
| `#!ifdef NAME ... #!else ... #!endif` | থাকলে এই অংশ রাখো |
| `#!substdef "!PAT!value!g"` | লেখার **ভেতরেও** বদলাও (উদ্ধৃতির মধ্যে `define` কাজ করে না) ⭐ |
| `include_file "x.cfg"` | আরেক file ঢোকাও, না পেলে error |
| `import_file "x.cfg"` | ঢোকাও, না পেলে চুপ |

Environment থেকে: `#!substdefs "!DB_PASS!$env(DB_PASS)!g"`। Password config-এ লেখার চেয়ে ভালো।

---

## 6.7 xlog: নিজের চোখ

```text
xlog("L_WARN", "BAN $si কারণ $ua\n");
```

- শেষে `\n` দিন
- যা দেখতে চান সব `$...` লেখা যায়
- ⭐ সন্দেহ হলে `xlog` বসান, অনুমান করবেন না

---

## ✅ Checkpoint

- [ ] `$var` আর `$avp`-র আয়ুর পার্থক্য জানি
- [ ] `$ru` কখন, `$du` কখন, বলতে পারি
- [ ] নম্বরের শেষ ৪ অঙ্ক বের করতে পারি

## 🧪 Practice

1. `702` নম্বরে MESSAGE এলে কোন ফোন (`$ua`) ও IP থেকে এলো, উত্তরে লিখে দিন।
2. `0088` দিয়ে শুরু নম্বরের `00` ফেলে দিন, `re.subst` দিয়ে।
3. একই ব্যক্তি (`$fU`) কতবার পাঠাল গুনুন। `$var` দিয়ে করে দেখুন কেন ভুল হয়, তারপর [Module 15](15-security.md)-এর `$sht` দিয়ে।

---

[⬅ পূর্ববর্তী: প্রথম config](05-first-config.md) | [Course home](README.md) | [পরবর্তী: Registrar ➡](07-registrar-first-call.md)
