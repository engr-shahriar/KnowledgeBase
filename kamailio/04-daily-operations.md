# Module 04: রোজকার চালানো: command, log, চোখে SIP দেখা

[⬅ পূর্ববর্তী: Lab বানানো ও Kamailio install](03-lab-and-install.md) | [Course home](README.md) | [পরবর্তী: প্রথম config ➡](05-first-config.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা

---

Config লেখার আগে শিখি **দেখতে**। Kamailio-র ৮০% কাজ আসলে কী হচ্ছে তা দেখা।

## 4.1 চারটা হাতিয়ার

| হাতিয়ার | কাজ | উপমা |
|---|---|---|
| `kamailio -c` | Config-এর ভাষা ঠিক কি না | বানান পরীক্ষা |
| `kamcmd` | চলমান server-কে প্রশ্ন ও আদেশ | ইন্টারকম |
| `sngrep` | SIP message চোখে দেখা | CCTV |
| log | Kamailio-র নিজের কথা | ডায়েরি |

---

## 4.2 Config যাচাই, আর তার সীমা ⭐

```bash
kamailio -c -f /etc/kamailio/kamailio.cfg
```

`config file ok, exiting...` চাই। কিন্তু সাবধান:

⚠️ **`-c` পাস মানেই চালু হবে, তা নয়।** Lab-এ একটা TLS config `-c`-তে পাস করেছিল, তারপর চালু হতে গিয়ে মরল:

```text
ERROR: nathelper [nathelper.c:357]: fixup_fix_nated_register(): you must set 'received_avp' parameter
error -1 while trying to fix configuration
```

`-c` শুধু ভাষা দেখে। Module-এর মধ্যে মিল, database, certificate দেখে না। তাই আসল server-এ আগে আলাদা port-এ বা staging-এ সত্যি চালিয়ে দেখুন ([Module 32](32-deploy-upgrade.md))।

---

## 4.3 `kamcmd`: চলমান server-এর সাথে কথা

```bash
kamcmd core.version
kamcmd core.uptime
kamcmd core.psx                       # কোন process কী কাজ করছে
kamcmd core.sockets_list              # কোন কোন ঠিকানায় শুনছে
kamcmd system.listMethods | less      # যত command আছে
kamcmd system.methodHelp ul.dump      # একটার সাহায্য
```

Lab-এ একই জিনিস: `./lab.sh cmd core.psx`।

| সবচেয়ে বেশি লাগে | কী দেখায় |
|---|---|
| `ul.dump` | কে কে register |
| `ul.lookup location s:1002` | একজন কোথায়। Multi-domain চালু থাকলে `s:1002@lab.test` |
| `tm.stats` | চলমান transaction |
| `dispatcher.list` | পেছনের PBX-রা জীবিত কি না |
| `dlg.stats_active` | চলমান call |
| `htable.dump ipban` | কাদের নিষেধ করা |
| `core.shmmem` | ভাগের memory কত বাকি |
| `corex.debug 3` | Restart ছাড়াই বেশি log |

⚠️ `kamcmd` কাজ করে `ctl` module থাকলে। "connect: No such file" মানে হয় Kamailio চলছে না, নয় `ctl.so` load করেননি।

### সংখ্যা না লেখা? `s:` ও `i:`

```bash
kamcmd dialplan.translate 1 s:01712345678
```

`kamcmd` `01712345678` দেখলে সংখ্যা ভাবে, শুরুর শূন্য হারায়। `s:` বলে দেয় "এটা লেখা"। ⭐

### `kamctl` ও `kamdbctl`

| Command | কাজ |
|---|---|
| `kamctl add 2001 secret` | User যোগ |
| `kamctl passwd 2001 new` | Password বদল |
| `kamctl rm 2001` | User মোছা |
| `kamctl ul show` | Register তালিকা |
| `kamdbctl create` | সব table বানানো |

আগে `kamctlrc`-এ `SIP_DOMAIN`, `DBENGINE=MYSQL` ও password লিখতে হয়।

---

## 4.4 Log পড়া

```text
 2(8) INFO: {1 2 INVITE 7e7787b4} <script>: PUSH: 1002-কে জাগাও
```

| অংশ | মানে |
|---|---|
| `2(8)` | Kamailio-র ২ নম্বর process, Linux-এর PID 8 |
| `INFO` | গুরুত্ব |
| `{1 2 INVITE 7e77...}` | `log_prefix`: request (1) না reply (2), CSeq, method, Call-ID। এক call-এর সব line `grep` করা যায় ⭐ |
| `<script>` | আপনার `xlog()` থেকে। না হলে module-এর নাম |

| `debug=` | দেখায় |
|---|---|
| `-1` | শুধু ERROR ও CRITICAL |
| `0` | + WARNING |
| `1` | + NOTICE |
| `2` | + INFO (শেখার সময় ভালো) |
| `3` | + DEBUG (ভয়ানক বেশি, কয়েক মিনিটের জন্য) |

```bash
journalctl -u kamailio -f             # package install-এ
journalctl -u kamailio | grep 7e7787b4
```

আলাদা file-এ চাইলে `/etc/rsyslog.d/30-kamailio.conf` (config-এর `log_facility=LOG_LOCAL0`-এর সাথে মিলিয়ে):

```text
local0.*    -/var/log/kamailio.log
```

⚠️ সাথে logrotate দিন। Debug 3-এ রেখে ভুলে গেলে disk ভরে server মরে।

---

## 4.5 sngrep: call চোখে দেখা

```bash
sudo sngrep port 5060
sudo sngrep -d any port 5060 -O /tmp/call.pcap     # দেখো আর জমাও
```

| Key | কাজ |
|---|---|
| তীর, `Enter` | Call বাছা, পুরো ছবি |
| `Space` | কয়েকটা call একসাথে |
| `F7` | ছাঁকা |
| `Esc`, `q` | ফেরা, বের হওয়া |

হাতে করি। দুই terminal:

```bash
./lab.sh use 07
./lab.sh sip                                                   # terminal ১
./lab.sh phone --user 1002 --answer                            # terminal ২
./lab.sh phone --user 1001 --call 1002 --secs 3                # terminal ৩
```

প্রতিটা message দুবার দেখবেন: ফোন থেকে Kamailio, তারপর Kamailio থেকে ফোন। **দ্বিতীয়টা না থাকলে Kamailio পাঠায়নি, থাকলে সমস্যা সামনে।** এই এক নজরে অর্ধেক সমস্যার জায়গা ধরা পড়ে।

TLS message sngrep-এ পড়া যায় না। তখন `siptrace` বা `sipdump` module ([Module 24](24-monitoring.md))।

---

## 4.6 চালু, বন্ধ, আর কী কী reload হয়

| বদল | Restart লাগে? | Command |
|---|---|---|
| `kamailio.cfg` | ✅ হ্যাঁ | `systemctl restart kamailio` |
| Dispatcher-এর তালিকা | ❌ | `kamcmd dispatcher.reload` |
| বিশ্বস্ত IP (`address`) | ❌ | `kamcmd permissions.addressReload` |
| Domain | ❌ | `kamcmd domain.reload` |
| Provider-এর rule | ❌ | `kamcmd drouting.reload` |
| TLS certificate | ❌ | `kamcmd tls.reload` |
| Lua script | ❌ | `kamcmd app_lua.reload` |

💡 তাই যা রোজ বদলায় তা **database**-এ রাখুন, config-এ নয়। ভালো নকশার প্রথম নিয়ম এটাই।

Restart-এ কী হারায়? Database-এ না রাখলে register তালিকা। চলমান কথা কাটে না, কারণ কণ্ঠ Kamailio দিয়ে যায় না।

---

## ✅ Checkpoint

- [ ] `-c` কী ধরে, কী ধরে না, বলতে পারি
- [ ] একটা call-এর সব log তার Call-ID দিয়ে বের করেছি
- [ ] sngrep-এ একটা call-এর সব message চিনেছি

## 🧪 Practice

1. `./lab.sh cmd corex.debug 3` দিয়ে একটা call করুন, log দেখুন, তারপর `corex.debug 2`।
2. `cfg/05-hello.cfg`-এ একটা `;` মুছে `./lab.sh use 05`: error-এ line নম্বর ঠিক জায়গা দেখায়? (প্রায়ই পরের line দেখায়)

---

[⬅ পূর্ববর্তী: Lab বানানো ও Kamailio install](03-lab-and-install.md) | [Course home](README.md) | [পরবর্তী: প্রথম config ➡](05-first-config.md)
