# Module 28: গভীর debug: memory, crash, আটকে যাওয়া

[⬅ পূর্ববর্তী: Performance](27-performance.md) | [Course home](README.md) | [পরবর্তী: প্রকল্প ➡](29-sbc-project.md)

**Level:** Expert · **সময়:** ৪ ঘণ্টা

---

## 28.1 তিন ধরনের গভীর সমস্যা

![গভীর সমস্যার তিন রাস্তা](images/debug.svg)

| সমস্যা | লক্ষণ | হাতিয়ার |
|---|---|---|
| **Leak** | Memory ধীরে বাড়ে, কমে না | `core.shmmem`, `pkg.stats` |
| **Crash** | Process মরে, systemd আবার চালায় | core dump + `gdb` |
| **Deadlock** | চালু, কিন্তু উত্তর নেই, CPU ১০০% বা ০% | `kamctl trap` |

---

## 28.2 Config কোন line দিয়ে গেল

`debugger` module প্রতি line log করে:

```cfg
loadmodule "debugger.so"
modparam("debugger", "cfgtrace", 1)
modparam("debugger", "log_level_name", "exec")
```

Config চালিয়ে দেখায় কোন line-এ থেমেছে। ⚠️ শুধু পরীক্ষাগারে: প্রতি call-এ শত শত line।

শুধু এক module-এর বেশি log:

```cfg
modparam("debugger", "mod_hash_size", 5)
modparam("debugger", "mod_level_mode", 1)
modparam("debugger", "mod_level", "tm=3")
```

সন্দেহের জায়গায় সরল পথ:

```cfg
xlog("L_INFO", "এখানে: rU=$rU du=$du rc=$rc br=$branch(count)\n");
```

---

## 28.3 Memory

```bash
./lab.sh cmd core.shmmem m          # shared, MB
./lab.sh cmd pkg.stats              # প্রতি process
./lab.sh cmd shm.stats
```

| দেখলেন | মানে |
|---|---|
| `max_used` ≈ `total` | কোনো এক সময় শেষ হয়েছিল |
| Call কমলেও `real_used` কমে না, দিনে দিনে বাড়ে | Leak, বা `htable`-এ `autoexpire` নেই ⭐ |
| `fragments` অনেক | টুকরো টুকরো, বড় জায়গা নেই |

Log-এ যা আসে:

```text
ERROR: could not allocate shared memory from shm pool
ERROR: could not allocate private memory from pkg pool
```

| কারণ | সমাধান |
|---|---|
| সত্যিই কম | `-m` বাড়ান |
| `htable`-এ মেয়াদ নেই | `autoexpire` |
| `sql_query`-র পর `sql_result_free` নেই | যোগ করুন (pkg leak) |
| Module-এর bug | নতুন version, না হলে bug report |

⭐ দুই সময়ের তুলনা করুন: রাত ৩টায় (call নেই) পরপর ৩ দিন। তখনও বাড়লে leak।

---

## 28.4 Crash

Core dump চালু:

```bash
sudo apt install systemd-coredump gdb
sudo systemctl edit kamailio        # [Service]: LimitCORE=infinity
```

`/etc/default/kamailio`: `DUMP_CORE=yes`

পড়া:

```bash
coredumpctl list kamailio
coredumpctl gdb kamailio            # তারপর gdb-তে:  bt full
```

⚠️ `bt full`-এ নাম না এসে `??` এলে debug symbol লাগবে: `kamailio-dbg` package।

| `bt`-এ দেখলেন | সন্দেহ |
|---|---|
| `tls`, `libssl` | OpenSSL ও process: `tls_threads_mode` |
| `mysql` | Library-র version |
| `app_python` | Python library |
| `tm`, core | নতুন minor version দিয়ে দেখুন |

---

## 28.5 আটকে গেলে (deadlock)

Restart করার **আগে** প্রমাণ নিন। একবার restart করলে প্রমাণ শেষ:

```bash
sudo kamctl trap                    # সব process-এর backtrace এক file-এ
ss -lunp | grep 5060                # লাইন জমছে?
top -H -p "$(pgrep -d, kamailio)"
kamcmd core.psx                     # কোন process কী কাজের
```

`kamctl trap`-এর জন্য `gdb` লাগে। অনেক process একই function-এ (`mysql_real_query`, `getaddrinfo`, `futex`) দাঁড়িয়ে থাকলে সেটাই কারণ।

| কোথায় দাঁড়িয়ে | সমাধান |
|---|---|
| `mysql_...` | DB ধীর: index, timeout |
| `getaddrinfo`, `res_search` | DNS: `dns_try_naptr=no`, কাছের resolver, IP |
| `futex`, lock | Deadlock: bug report |
| `connect`, `curl` | Blocking HTTP → async |

---

## 28.6 ভালো bug report

github.com/kamailio/kamailio/issues-এ:

- [ ] `kamailio -v`-এর পুরো output
- [ ] `bt full` বা `trap` file
- [ ] ছোট config যেটা দিয়ে আবার ঘটে
- [ ] OS, কোথা থেকে install
- [ ] ⚠️ Password, IP, নম্বর মুছে

প্রশ্ন (bug নয়) হলে: `sr-users` mailing list।

---

## ✅ Checkpoint

- [ ] shm আর pkg-এর পার্থক্য জানি
- [ ] Restart-এর আগে `trap` নেওয়ার অভ্যাস
- [ ] Leak আর "কম memory" আলাদা করতে পারি

## 🧪 Practice

1. `autoexpire` ছাড়া একটা htable-এ প্রতি call-এ Call-ID রাখুন, load test দিয়ে `core.shmmem` দেখুন।
2. `kamctl trap` চালিয়ে file খুলুন, একটা SIP worker কোথায় দাঁড়িয়ে আছে খুঁজুন। (খালি server-এ `recvfrom`)
3. Config-এ `cfgtrace` চালু করে এক call-এর পুরো পথ পড়ুন।

---

[⬅ পূর্ববর্তী: Performance](27-performance.md) | [Course home](README.md) | [পরবর্তী: প্রকল্প ➡](29-sbc-project.md)
