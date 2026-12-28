# Module 24: নজরদারি: metrics, log, Homer

[⬅ পূর্ববর্তী: নিজের API](23-http-api.md) | [Course home](README.md) | [পরবর্তী: KEMI ➡](25-kemi-lua-python.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা

---

## 24.1 তিন ধরনের চোখ

![তিন ধরনের নজরদারি](images/monitoring.svg)

| চোখ | প্রশ্ন | হাতিয়ার |
|---|---|---|
| **Metric** | এখন কেমন? বাড়ছে না কমছে? | Prometheus + Grafana |
| **Log** | ঠিক কী ঘটেছিল? | journald, Loki, ELK |
| **SIP capture** | গতকাল ৩টার ওই call-টা দেখাও | Homer |

---

## 24.2 পুরো config, `cfg/24-monitor.cfg`

```cfg
#!KAMAILIO
# নজরদারি: Prometheus metric, JSON-RPC over HTTP, নিজের counter
#!trydef MY_IP "172.30.0.5"
tcp_accept_no_cl=yes
listen=tcp:MY_IP:8080
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "xhttp.so"
loadmodule "xhttp_prom.so"
loadmodule "dialog.so"
modparam("jsonrpcs", "transport", 7)                         # HTTP + fifo + socket
modparam("dialog", "track_cseq_updates", 0)
modparam("xhttp_prom", "xhttp_prom_stats", "all")
modparam("xhttp_prom", "xhttp_prom_uptime_stat", 1)
modparam("xhttp_prom", "prom_counter", "name=call_result; label=code")
modparam("xhttp_prom", "prom_gauge", "name=registered_users")

request_route {
    route(REQINIT);
    route(WITHINDLG);
    route(AUTH);
    if (is_method("REGISTER")) { save("location"); exit; }
    if (is_method("INVITE")) { record_route(); dlg_manage(); t_on_reply("COUNT"); t_on_failure("COUNT_FAIL"); }
    if (!lookup("location")) { prom_counter_inc("call_result", "1", "404"); sl_send_reply("404", "User not online"); exit; }
    route(RELAY);
}
onreply_route[COUNT] { if ($rs == 200 && $rm == "INVITE") prom_counter_inc("call_result", "1", "200"); }
failure_route[COUNT_FAIL] { prom_counter_inc("call_result", "1", "$T_reply_code"); }

event_route[xhttp:request] {
    if ($Rp != 8080) { xhttp_reply("404", "Not Found", "", ""); exit; }
    if ($si != "172.30.0.100" && $si != "127.0.0.1") { xhttp_reply("403", "Forbidden", "", ""); exit; }   # ⭐ শুধু monitoring server
    if ($hu =~ "^/RPC") { jsonrpc_dispatch(); exit; }
    if ($hu =~ "^/metrics") {
        prom_gauge_set("registered_users", "$stat(registered_users)");
        prom_dispatch();
        exit;
    }
    xhttp_reply("404", "Not Found", "", "");
}

include_file "common/routes.cfg"
```

| Line | কেন |
|---|---|
| `tcp_accept_no_cl` | HTTP GET-এ `Content-Length` থাকে না |
| `prom_counter` | শুধু বাড়ে: "মোট কত 503" |
| `prom_gauge` | ওঠে-নামে: "এখন কত জন online" |
| `$si` পরীক্ষা | ⭐ `/RPC` সবার জন্য খোলা মানে সর্বনাশ |

⚠️ Label-এ user বা নম্বর বসাবেন না। প্রতিটা আলাদা মান মানে আলাদা একটা metric: লক্ষ নম্বরে Prometheus ও Kamailio দুটোরই memory শেষ।

---

## 24.3 চালিয়ে দেখা

```bash
./lab.sh use 24
./lab.sh test 24
docker exec ua curl -s http://172.30.0.5:8080/metrics | grep -E 'call_result|registered|shmem|tm_'
```

Prometheus-এ:

```yaml
scrape_configs:
  - job_name: kamailio
    scrape_interval: 15s
    static_configs:
      - targets: ['172.30.0.5:8080']
```

`/metrics`-এর output যাচাই করা, তবে আসল Prometheus ও Grafana এই lab-এ চালানো হয়নি। তাদের setup: [Asterisk Module 33](../asterisk/33-prometheus-grafana-monitoring.md)।

---

## 24.4 কোন সংখ্যায় চোখ রাখব ⭐

| সংখ্যা | Alarm কখন | মানে |
|---|---|---|
| `shmem:real_used_size` ÷ `total_size` | ৮০%-এর বেশি | Memory শেষ হচ্ছে ([Module 28](28-debug-memory.md)) |
| `registered_users` | ১০ মিনিটে ৩০% কমলে | Network বা certificate |
| `tmx:active_transactions` | স্বাভাবিকের ৩ গুণ | কেউ উত্তর দিচ্ছে না, বা বন্যা |
| 5xx-এর হার | ৫ মিনিটে ৫%-এর বেশি | Trunk বা PBX |
| `dialog:active_dialogs` | হঠাৎ বেড়ে গেলে | Toll fraud |
| UDP receive queue | শূন্য না থাকলে | Worker কম বা আটকে |
| Dispatcher-এ `IP` | একটাও | PBX মরেছে |

হাতে:

```bash
./lab.sh cmd stats.get_statistics all | grep -E 'shmem|tmx|usrloc'
./lab.sh cmd core.shmmem
./lab.sh cmd pike.list
ss -lunp | grep 5060          # Recv-Q কলাম
```

---

## 24.5 ভালো log

`base.cfg`-এর এই line-টা:

```cfg
log_prefix="{$mt $cs $rm $ci} "
```

এখন প্রতি line-এ Call-ID। এক call-এর পুরো গল্প:

```bash
journalctl -u kamailio | grep 'd4f1a2@'
```

| Level | কখন |
|---|---|
| `L_ERR` | মানুষের দেখা দরকার |
| `L_WARN` | Ban, failover |
| `L_INFO` | প্রতি call-এ একটা, বেশি নয় |
| `L_DBG` | শুধু খোঁজার সময় |

চালু অবস্থায় log বাড়ানো, restart ছাড়া:

```bash
./lab.sh cmd corex.debug 3
./lab.sh cmd corex.debug 2       # ⚠️ ফেরত আনতে ভুলবেন না
```

---

## 24.6 Homer: SIP-এর CCTV

`siptrace` module প্রতি message-এর copy HEP দিয়ে Homer-এ পাঠায়। TLS-এর ভেতরেরও।

```cfg
loadmodule "siptrace.so"
modparam("siptrace", "duplicate_uri", "sip:10.0.1.20:9060")
modparam("siptrace", "hep_mode_on", 1)
modparam("siptrace", "hep_version", 3)
modparam("siptrace", "trace_to_database", 0)
modparam("siptrace", "trace_on", 1)
modparam("siptrace", "trace_mode", 1)
```

`trace_mode 1`: config-এ আর কিছু না লিখেই সব message যায়। Homer server বসানো: [Asterisk Module 32](../asterisk/32-homer-and-hep.md)। এই অংশ README দেখে লেখা, Homer-সহ চালানো হয়নি।

⚠️ Homer-এ সব নম্বর ও header জমে। কে দেখতে পারবে, কতদিন থাকবে, ঠিক করুন।

---

## 24.7 বাইরে থেকে পরীক্ষা

ভেতরের সব সবুজ, অথচ customer call পায় না: firewall বা DNS। তাই অন্য server থেকে প্রতি মিনিটে:

```bash
sipsak -s sip:ping@sip.example.com || echo "Kamailio সাড়া দেয় না" | mail -s ALERT you@example.com
```

আরও ভালো: ৫ মিনিট পরপর SIPp দিয়ে পুরো একটা call।

---

## ✅ Checkpoint

- [ ] তিন ধরনের চোখের কাজ আলাদা করে বলতে পারি
- [ ] `/metrics` দেখেছি, নিজের একটা counter যোগ করেছি
- [ ] সাতটা alarm-এর তালিকা জানি
- [ ] Restart ছাড়া debug level বদলাতে পারি

## 🧪 Practice

1. `banned_ips` gauge যোগ করুন। (ইঙ্গিত: `$shtcn(...)` বা ban-এর সময় counter)
2. `docker stop pbx1` দিয়ে `cfg/13`-এ কোন log আসে, আর সেটা থেকে কীভাবে alarm বানাবেন?
3. Grafana-য় ASR-এর panel-এর PromQL লিখুন।

---

[⬅ পূর্ববর্তী: নিজের API](23-http-api.md) | [Course home](README.md) | [পরবর্তী: KEMI ➡](25-kemi-lua-python.md)
