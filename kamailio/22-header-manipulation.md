# Module 22: SIP message বদলানো: header, caller ID, body

[⬅ পূর্ববর্তী: Message ও Push](21-message-push.md) | [Course home](README.md) | [পরবর্তী: নিজের API ➡](23-http-api.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা

---

## 22.1 ডাকঘরের ছুরি-কাঁচি

Provider বলে: "`P-Asserted-Identity`-তে আমাদের নম্বর চাই, `X-` header চাই না, From-এ `+` চাই।" এসব Kamailio-তেই করা হয়।

![INVITE-এর কোন অংশ বদলানো যায়](images/headers.svg)

| কাজ | Function |
|---|---|
| Header যোগ | `append_hf("X-Id: 5\r\n")` |
| Header মোছা | `remove_hf("X-Id")`, `remove_hf_re("^X-")` |
| আছে কি না | `is_present_hf("X-Id")` |
| পড়া | `$hdr(X-Id)` |
| উত্তরে header যোগ | `append_to_reply("X-Id: 5\r\n")` |
| From / To বদল | `uac_replace_from()`, `uac_replace_to()` |
| Body-তে লেখা বদল | `replace_body("regex", "নতুন")`, `subst_body()` |
| Codec | `sdp_keep_codecs_by_name("PCMA,PCMU")` (`sdpops`) |

---

## 22.2 পুরো config, `cfg/22-headers.cfg`

```cfg
#!KAMAILIO
# SIP message বদলানো: header যোগ, বদল, মোছা; caller ID; body
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "uac.so"

modparam("uac", "restore_mode", "auto")                      # From বদলালে উত্তরে আগেরটা ফেরত
modparam("uac", "restore_dlg", 0)

request_route {
    route(REQINIT);
    route(WITHINDLG);
    route(AUTH);
    if (is_method("REGISTER")) { save("location"); exit; }
    if (is_method("INVITE")) { route(HEADERS); record_route(); }   # ⭐ এই ক্রমে: record_route-এর পরে msg_apply_changes চলে না
    if (!lookup("location")) { sl_send_reply("404", "User not online"); exit; }
    route(RELAY);
}

route[HEADERS] {
    # ১. বাইরের কেউ যেন ভেতরের header নকল না করে: আগে মুছো, তারপর নিজেরটা বসাও
    remove_hf_re("^X-Lab-");
    remove_hf("P-Asserted-Identity");
    append_hf("P-Asserted-Identity: <sip:8809600000001@lab.test>\r\n");
    append_hf("X-Lab-Customer: $au\r\n");

    # ২. ফোনে যে নম্বর দেখাবে (From)
    uac_replace_from("Shop Dhaka", "sip:8809600000001@lab.test");

    # ৩. SDP থেকে একটা line বাদ
    if (has_body("application/sdp")) replace_body("a=sendrecv\r\n", "");

    # ৪. বদলগুলো এখনই লাগাও, যেন নিচের line নতুনটা দেখে
    msg_apply_changes();
    xlog("L_INFO", "From এখন $fu, PAI: $hdr(P-Asserted-Identity)\n");
}

include_file "common/routes.cfg"
```

### সবচেয়ে গুরুত্বপূর্ণ কথা: বদল সাথে সাথে হয় না ⭐

Kamailio মূল message-এ হাত দেয় না। বদলের একটা **তালিকা** রাখে, পাঠানোর সময় একসাথে লাগায়।

| ফল | উদাহরণ |
|---|---|
| যোগ করার পরেও `$hdr(X)` খালি | তালিকায় আছে, message-এ নেই |
| একই header দুইবার | মুছে আবার যোগ করতে গিয়ে ভুল ক্রম |
| দুইবার `$fU` বদলালে লেখা জোড়া লেগে যায় | প্রথম বদল এখনো লাগেনি |

`msg_apply_changes()` তালিকাটা **এখনই** লাগায়। শর্ত: `record_route()`-এর আগে। পরে দিলে log-এ `cannot apply msg changes after adding record-route header`।

### নিরাপত্তার নিয়ম

`P-Asserted-Identity` মানে "এই পরিচয় আমি যাচাই করেছি"। ফোন থেকে আসা PAI মেনে নিলে যে কেউ যে কারও নম্বর দেখাতে পারবে। তাই সবসময় **আগে মুছুন, তারপর নিজেরটা বসান**। যে নম্বর আপনার বা customer-এর নয়, তা দেখানো বহু দেশে বেআইনি।

---

## 22.3 চালিয়ে দেখা

```bash
./lab.sh use 22
./lab.sh test 22
```

```text
✅ call ও BYE
✅ From বদলেছে
✅ নকল header বাদ, আসলটা বসল
✅ SDP-র line মুছল
✅ caller-এর কাছে From আগের মতোই
```

---

## 22.4 From বদলানো কেন আলাদা module?

`$fU = "880..."` লিখলেও From বদলায়। কিন্তু উত্তরে caller নিজের পাঠানো From না পেয়ে বিভ্রান্ত হয়, পুরনো ফোন BYE মানে না।

`uac_replace_from` + `restore_mode "auto"`: বাইরে নতুন From, ভেতরে আগেরটা। আসলটা Record-Route-এর ভেতরে লুকিয়ে রাখে। তাই `record_route()` লাগবেই।

---

## 22.5 Codec ছাঁটা

```cfg
loadmodule "sdpops.so"
```

```cfg
if (has_body("application/sdp")) {
    sdp_keep_codecs_by_name("PCMA,PCMU,telephone-event");
    if (!sdp_with_codecs_by_name("PCMA") && !sdp_with_codecs_by_name("PCMU")) {
        sl_send_reply("488", "Need G.711");
        exit;
    }
}
```

⚠️ `telephone-event` রাখুন। ভুলে ফেলে দিলে IVR-এ বোতাম চাপা কাজ করে না।

---

## 22.6 Body লেখা: JSON, নিজের উত্তর

```cfg
set_reply_body("hello", "text/plain");
sl_send_reply("200", "OK");
```

`pv_headers` module header-গুলো শুরুতে `$x_hdr(...)`-এ তুলে রাখে, যতবার খুশি বদলানো যায়, সাথে সাথে পড়া যায়, শেষে একবারে লেখে। Header নিয়ে অনেক কাজ থাকলে সেটা দেখুন।

---

## ✅ Checkpoint

- [ ] বদলের তালিকা আর `msg_apply_changes()` বুঝি
- [ ] PAI আগে মুছে তারপর বসাই, কেন জানি
- [ ] From কেন `uac` দিয়ে বদলাই জানি

## 🧪 Practice

1. `msg_apply_changes()` মুছে log-এর `From এখন` line দেখুন।
2. নাম থেকে emoji ও বিশেষ চিহ্ন বাদ দিন: `$(fn{re.subst,/[^A-Za-z0-9 ]//g})`।
3. উত্তরে `X-Server: kam1` যোগ করুন।

---

[⬅ পূর্ববর্তী: Message ও Push](21-message-push.md) | [Course home](README.md) | [পরবর্তী: নিজের API ➡](23-http-api.md)
