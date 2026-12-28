# Module 34: Cheatsheet: এক পাতায় সব

[⬅ পূর্ববর্তী: সমস্যা সমাধানের playbook](33-troubleshooting.md) | [Course home](README.md) | [পরবর্তী: Expert হওয়ার পথ ➡](35-expert-path.md)

**Level:** সবার জন্য · **সময়:** হাতের কাছে রাখুন

---

## 34.1 Command

| কাজ | Command |
|---|---|
| Config পরীক্ষা | `kamailio -c -f file.cfg` |
| Version | `kamcmd core.version` |
| কে register | `kamcmd ul.dump`, `kamcmd ul.lookup location s:1002` |
| জোর করে বের করা | `kamcmd ul.rm location s:1002` |
| PBX অবস্থা | `kamcmd dispatcher.list` |
| PBX বন্ধ | `kamcmd dispatcher.set_state dx 1 sip:IP:5060` |
| চলমান call | `kamcmd dlg.stats_active`, `dlg.list` |
| Call কাটা | `kamcmd dlg.end_dlg h_entry h_id` |
| Memory | `kamcmd core.shmmem m`, `kamcmd pkg.stats` |
| Ban তালিকা | `kamcmd htable.dump ipban` |
| Ban খোলা | `kamcmd htable.delete ipban IP` |
| Trunk login | `kamcmd uac.reg_dump` |
| rtpengine | `kamcmd rtpengine.show all` |
| Log বাড়ানো | `kamcmd corex.debug 3` |
| সব command | `kamcmd system.listMethods` |

Reload: `dispatcher.reload` `drouting.reload` `dialplan.reload` `permissions.addressReload` `domain.reload` `tls.reload` `htable.reload X` `uac.reg_reload`

---

## 34.2 Variable

| কী | Variable |
|---|---|
| Method | `$rm` |
| Request-URI, user, domain | `$ru` `$rU` `$rd` |
| পরের গন্তব্য | `$du` |
| From | `$fu` `$fU` `$fd` `$fn` `$ft` |
| To | `$tu` `$tU` `$td` `$tt` |
| উৎস IP, port, protocol | `$si` `$sp` `$proto` |
| যে IP ও port-এ এলো | `$Ri` `$Rp` |
| Call-ID, CSeq | `$ci` `$cs` |
| Login নাম | `$au` |
| User-Agent | `$ua` |
| Header | `$hdr(X)` |
| Body | `$rb` |
| উত্তরের code | `$rs`, failure_route-এ `$T_reply_code` |
| শেষ function-এর ফল | `$rc` |
| সময় | `$Ts`, `$timef(%H)` |

| রাখার জায়গা | কতক্ষণ থাকে |
|---|---|
| `$var(x)` | এই worker-এ, এই message। শুরুতে মান দিন |
| `$avp(x)`, `$xavp(x=>y)` | পুরো transaction, failure_route-এও |
| `$dlg_var(x)` | পুরো call |
| `$sht(t=>k)` | সব worker, মেয়াদ পর্যন্ত |
| `$shv(x)` | সব worker, restart পর্যন্ত |

---

## 34.3 Transformation

| লেখা | ফল |
|---|---|
| `$(rU{s.len})` | কয় অক্ষর |
| `$(rU{s.substr,0,3})` | প্রথম ৩ |
| `$(rU{s.strip,2})` | শুরুর ২ বাদ |
| `$(x{s.select,1,:})` | `:` দিয়ে ভাগের দ্বিতীয়টা |
| `$(x{s.int})` | সংখ্যা |
| `$(x{s.lower})` | ছোট হাতের |
| `$(x{s.md5})` | MD5 |
| `$(x{s.escape.param})` | URL-এর জন্য |
| `$(x{s.escape.common})` | SQL-এর জন্য |
| `$(x{re.subst,/a/b/g})` | বদল |
| `$(ru{uri.host})` | URI থেকে host |
| `$(ct{nameaddr.uri})` | `<...>` থেকে URI |

---

## 34.4 কোন route কখন

| Route | কখন |
|---|---|
| `request_route` | প্রতিটা request |
| `reply_route` | প্রতিটা reply, সবার আগে |
| `branch_route[X]` | প্রতি শাখা পাঠানোর আগে |
| `onreply_route[X]` | এই transaction-এর reply |
| `failure_route[X]` | সব শাখা ব্যর্থ |
| `onsend_route` | একদম বেরোনোর মুহূর্তে |
| `event_route[...]` | module-এর ঘটনা |

---

## 34.5 কঙ্কাল config ⭐

```cfg
request_route {
    # ১. সস্তা পাহারা
    route(SHIELD);
    # ২. ভাঙা, চক্কর, CANCEL, retransmission
    route(REQINIT);
    # ৩. NAT
    route(NATDETECT);
    # ৪. চলমান call
    route(WITHINDLG);
    # ৫. কে তুমি
    route(AUTH);
    # ৬. নাম লেখাও
    if (is_method("REGISTER")) { save("location"); exit; }
    # ৭. সামনে থাকো
    if (is_method("INVITE|SUBSCRIBE")) record_route();
    # ৮. কোথায় যাবে
    route(LOCATION);
    route(PSTN);
}
```

---

## 34.6 Module মানচিত্র

| চাই | Module |
|---|---|
| পাঠানো | `tm` `sl` `rr` |
| Register | `usrloc` `registrar` |
| Password | `auth` `auth_db` `auth_ephemeral` |
| বিশ্বস্ত IP | `permissions` |
| ভাগ করা | `dispatcher` |
| Provider | `drouting` `lcr` `carrierroute` |
| নম্বর বদল | `dialplan` `alias_db` `speeddial` |
| Trunk login | `uac` |
| NAT, media | `nathelper` `rtpengine` |
| গোনা, সীমা | `dialog` |
| হিসাব | `acc` `cnxcc` |
| মনে রাখা | `htable` `ndb_redis` |
| পাহারা | `pike` `ratelimit` `pipelimit` `secfilter` `sanity` |
| লুকানো | `topoh` `topos` |
| TLS, browser | `tls` `websocket` `xhttp` |
| BLF | `presence` `pua_dialoginfo` |
| Message | `msilo` |
| API | `http_async_client` `jansson` `evapi` |
| HA | `dmq` `dmq_usrloc` |
| দেখা | `xhttp_prom` `siptrace` `debugger` |
| Script | `app_lua` `app_python3s` |

---

## 34.7 সংখ্যা মনে রাখুন

| সংখ্যা | কী |
|---|---|
| 5060 / 5061 | SIP / SIP TLS |
| 2223 | rtpengine-এর আদেশ |
| 9060 | HEP (Homer) |
| ৩২ s | ACK না পেলে call শেষ |
| `fr_timer` 30 s | Default, failover-এ অনেক বেশি |
| 19 | `nat_uac_test`-এর চেনা মান (1+2+16) |
| ৮৭ kbps | এক G.711 stream, এক দিকে |
| 64 MB / 8 MB | Default shm / pkg, আসল server-এ কম |

---

## ✅ Checkpoint

- [ ] এই পাতা print করে দেয়ালে

## 🧪 Practice

1. Table ঢেকে রেখে ১০টা variable ও ৫টা transformation লিখুন।
2. কঙ্কাল config-এর ৮ ধাপ না দেখে লিখুন, প্রতিটা **কেন** ওই ক্রমে বলুন।

---

[⬅ পূর্ববর্তী: সমস্যা সমাধানের playbook](33-troubleshooting.md) | [Course home](README.md) | [পরবর্তী: Expert হওয়ার পথ ➡](35-expert-path.md)
