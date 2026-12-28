# Module 23: নিজের API: "এই call কোথায় যাবে?"

[⬅ পূর্ববর্তী: SIP message বদলানো](22-header-manipulation.md) | [Course home](README.md) | [পরবর্তী: নজরদারি ➡](24-monitoring.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা

---

## 23.1 কেন API

Routing-এর যুক্তি প্রতি সপ্তাহে বদলায়: নতুন customer, টাকা শেষ, blacklist। প্রতিবার config বদলানো ঝুঁকি। তার চেয়ে Kamailio জিজ্ঞেস করুক, আপনার web program (PHP, Python, Node যা খুশি) বলুক।

![Kamailio ও API-র কথাবার্তা](images/http-api.svg)

⭐ কিন্তু বিপদ: API ধীর হলে call-ও ধীর।

| | `http_client` (আটকে থাকা) | `http_async_client` (না আটকে) |
|---|---|---|
| Worker | API-র অপেক্ষায় বসে | সাথে সাথে অন্য কাজে |
| ৮ worker, API ১ s নেয় | সর্বোচ্চ ৮ call/s, তারপর সব জ্যাম | API যত পারে |
| Code | সোজা | route দুই ভাগে |
| কখন | Startup, কম call | ⭐ আসল server |

---

## 23.2 পুরো config, `cfg/23-http-api.cfg`

```cfg
#!KAMAILIO
# "কোথায় পাঠাব?" আপনার নিজের API-কে জিজ্ঞেস করা, call আটকে না রেখে
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "jansson.so"
loadmodule "http_async_client.so"
loadmodule "htable.so"

modparam("http_async_client", "workers", 2)
modparam("http_async_client", "connection_timeout", 1500)    # ১.৫ s-এর বেশি অপেক্ষা নয়
modparam("htable", "htable", "routes=>size=10;autoexpire=30;")

request_route {
    route(REQINIT);
    route(WITHINDLG);
    route(AUTH);
    if (is_method("REGISTER")) { save("location"); exit; }
    if (!is_method("INVITE")) { sl_send_reply("405", "Method Not Allowed"); exit; }
    record_route();

    if ($sht(routes=>$rU) != $null) {                        # ৩০ সেকেন্ডের স্মৃতি
        $du = $sht(routes=>$rU);
        append_to_reply("X-Route-From: cache\r\n");
        route(RELAY);
    }
    t_newtran();                                             # transaction বানাও, নইলে থামানো যায় না
    http_async_query("http://172.30.0.100:8090/route?from=$(fU{s.escape.param})&to=$(rU{s.escape.param})", "API_REPLY");
}

# API-র উত্তর এলে (বা না এলে) call এখান থেকে আবার চলে
route[API_REPLY] {
    if ($http_ok != 1 || $http_rs != 200) {
        xlog("L_ERR", "API সাড়া দেয়নি ($http_err $http_rs), default পথে\n");
        $du = "sip:172.30.0.12:5060";
        route(RELAY);
    }
    jansson_get("action", $http_rb, "$var(action)");
    jansson_get("dest", $http_rb, "$var(dest)");
    if ($var(action) != "allow") { t_reply("403", "Blocked by API"); exit; }
    $sht(routes=>$rU) = $var(dest);
    $du = $var(dest);
    route(RELAY);
}

include_file "common/routes.cfg"
```

| অংশ | কেন |
|---|---|
| `{s.escape.param}` | নম্বরের ভেতর `&` বা `#` থাকলে URL ভাঙে, বা কেউ নিজের parameter ঢোকায় |
| `connection_timeout 1500` | ১.৫ s-এ উত্তর না এলে হাল ছাড়ো |
| Default পথ | ⭐ **API মরলেও call চলবে।** এটা না থাকলে ওয়েব server-এর সমস্যা মানে ফোন বন্ধ |
| `routes` htable | ৩০ s মনে রাখা। একই নম্বরে বারবার জিজ্ঞেস নয় |

API-র উত্তর:

```json
{"action": "allow", "dest": "sip:172.30.0.11:5060"}
```

### Default কী হবে: খোলা না বন্ধ?

| কাজ | API মরলে |
|---|---|
| ভেতরের call, incoming | চলুক |
| বিদেশে outgoing | **বন্ধ**। নইলে API মেরে দিলেই বিনা পয়সায় call |

---

## 23.3 API-র দিক, `tools/api.py`

মূল অংশ:

```python
def do_GET(s):
    q = {k: v[0] for k, v in parse_qs(urlparse(s.path).query).items()}
    if q.get('to') in BLOCKED:
        return s.out({'action': 'deny'})
    s.out({'action': 'allow', 'dest': 'sip:172.30.0.11:5060'})
```

আসল API-তে:

| নিয়ম | কেন |
|---|---|
| Kamailio-র IP ছাড়া কেউ ঢুকবে না | এটা আপনার call-এর steering |
| ১০০ ms-এর নিচে উত্তর | Caller যেন টের না পায় |
| Password বা balance log-এ নয় | |

---

## 23.4 চালিয়ে দেখা

```bash
./lab.sh use 23
./lab.sh test 23
```

```text
✅ API বলল pbx1
✅ দ্বিতীয়বার API লাগেনি
✅ API না বললে 403
✅ API ধীর: default pbx2
```

---

## 23.5 উল্টো দিক: Kamailio-কে বাইরে থেকে আদেশ

```bash
curl -s http://172.30.0.5:8080/RPC -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","method":"dispatcher.list","id":1}'
```

`cfg/24-monitor.cfg`-এ খোলা আছে, শুধু `172.30.0.100` থেকে ([Module 24](24-monitoring.md))। যা `kamcmd` দিয়ে হয়, সবই এখানে হয়।

| কাজ | method |
|---|---|
| কে online | `ul.lookup` |
| ban দাও | `htable.seti` |
| PBX বন্ধ | `dispatcher.set_state` |
| call কাটো | `dlg.end_dlg` |

⚠️ এই দরজা internet-এ মানে পুরো server অন্যের হাতে।

---

## 23.6 ঘটনা বাইরে পাঠানো

| চাই | Module |
|---|---|
| Call শেষ হলে webhook | `event_route[dialog:end]` + `http_async_query` |
| সারাক্ষণ দুই দিকে কথা | `evapi` (TCP, JSON) |
| Queue-তে | `rabbitmq`, `kafka`, `nats`, `mqtt` |
| Log-এ JSON | `acc_json` |

⚠️ `$http_req(suspend) = 0` দিন যখন উত্তরের অপেক্ষা নেই। `dialog:end`-এ ঝুলিয়ে রাখার মতো transaction-ই থাকে না।

---

## ✅ Checkpoint

- [ ] Async কেন, worker-এর হিসাবে বোঝাতে পারি
- [ ] API বন্ধ রেখেও call চালিয়েছি
- [ ] কোন কাজে default "বন্ধ" হবে জানি

## 🧪 Practice

1. `tools/api.py`-তে `BLOCKED`-এ একটা নম্বর যোগ করে call দিন।
2. API থেকে `from_display` নিয়ে `uac_replace_from`-এ বসান।
3. Call শেষ হলে `/ended`-এ POST করুন: caller, callee, সেকেন্ড।

---

[⬅ পূর্ববর্তী: SIP message বদলানো](22-header-manipulation.md) | [Course home](README.md) | [পরবর্তী: নজরদারি ➡](24-monitoring.md)
