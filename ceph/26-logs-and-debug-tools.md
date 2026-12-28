# Module 26: Log ও Debug: ভেতরের খবর বের করা

[⬅ পূর্ববর্তী: Monitoring](25-monitoring-and-alerting.md) | [Course home](README.md) | [পরবর্তী: রোজকার কাজ ➡](27-day2-operations.md)

**Level:** Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 26.1 কোথায় কোন log ⭐

| কী জানতে চান | কোথায় |
|---|---|
| Cluster-এ কী ঘটল | `ceph log last 100` ⭐ |
| cephadm কী করছে | `ceph -W cephadm`, `ceph log last 50 info cephadm` |
| একটা daemon (cephadm) | `sudo cephadm logs --name osd.3 -- --since "10 min ago"` |
| Host-এর cephadm | `/var/log/ceph/cephadm.log` |
| Daemon (Proxmox/manual) | `/var/log/ceph/ceph-osd.3.log` |
| Disk/kernel | `dmesg -T`, `journalctl -k` ⭐ |
| কে কী command দিল | `ceph log last 50 info audit` |

⭐ OSD মরলে Ceph log-এর আগে **`dmesg -T | tail -50`**। অর্ধেক ক্ষেত্রে সেখানেই লেখা: `I/O error, dev sdc`।

File-এ log চাইলে:

```bash
ceph config set global log_to_file true
ceph config set global mon_cluster_log_to_file true
```

---

## 26.2 Crash report

```bash
ceph crash ls-new
ceph crash info 2026-12-28T04:11:02.123456Z_abcd
ceph crash archive-all        # দেখেছি, সতর্কতা বন্ধ
```

`RECENT_CRASH` মানে কিছু crash করেছিল, হয়তো এখন ঠিক। `info`-র `backtrace`-এর উপরের ২–৩ লাইন ও `assert_msg` নিয়ে https://tracker.ceph.com-এ খুঁজুন।

| Crash-এ দেখলে | প্রায়ই মানে |
|---|---|
| `aio_submit`, `_aio_thread`, `EIO` | **disk খারাপ** |
| `suicide timeout`, `had timed out` | disk বা CPU এত ধীর যে OSD আত্মহত্যা করেছে |
| `bluestore ... checksum` | disk/RAM ভুল data দিচ্ছে |
| `Killed`/ `oom-kill` (dmesg-এ) | RAM শেষ |

---

## 26.3 Debug level বাড়ানো ⚠️

`১/৫` মানে: file-এ ১, স্মৃতিতে ৫ (crash হলে স্মৃতিরটা ছাপে)। ০ থেকে ২০।

```bash
ceph tell osd.3 config set debug_osd 10/10          # শুধু এই OSD, সাময়িক ⭐
# সমস্যা ঘটান, log দেখুন
ceph tell osd.3 config set debug_osd 1/5            # ফেরত
```

⚠️ সব OSD-তে `debug_osd 20` মানে মিনিটে GB log, root disk ভরে গিয়ে নতুন সমস্যা। একটা daemon, অল্প সময়।

| কী নিয়ে | Option |
|---|---|
| Network/সংযোগ | `debug_ms 1` ⭐ |
| OSD/peering | `debug_osd 10` |
| BlueStore | `debug_bluestore 10` |
| MON | `debug_mon 10`, `debug_paxos 10` |
| MDS | `debug_mds 10` |
| RGW | `debug_rgw 20` |

Client দিক থেকেও:

```bash
ceph -s --debug-ms 1 2>&1 | head -30                # কোন MON-এ আটকাচ্ছে?
rbd ls --debug-rbd 20 2>&1 | tail -20
```

---

## 26.4 Daemon-এর সাথে সরাসরি কথা ⭐⭐

দুটো দরজা:

```bash
ceph tell osd.3 dump_ops_in_flight        # network দিয়ে, যেকোনো জায়গা থেকে
ceph daemon osd.3 dump_ops_in_flight      # ওই host-এ, socket দিয়ে, quorum না থাকলেও চলে ⭐
```

cephadm-এ `ceph daemon` চালাতে: `sudo cephadm enter --name osd.3`, তারপর `ceph daemon osd.3 ...`।

### ধীর request কোথায় আটকাল?

```bash
ceph tell osd.3 dump_historic_ops | jq '.ops[0] | {description, duration, events: [.type_data.events[] | [.time[11:23], .event]]}'
```

| Event | সময় এখানে গেলে |
|---|---|
| `queued_for_pg` → `reached_pg` | OSD ব্যস্ত, CPU কম বা সারি লম্বা |
| `waiting for sub ops` → `sub_op_commit_rec` ⭐ | **অন্য** OSD বা network ধীর |
| `op_commit` দেরিতে | এই OSD-র নিজের disk ধীর |
| `waiting for rw locks` | একই object-এ অনেকে |

তালিকায় একই OSD-র নাম বারবার এলে ("waiting for sub ops from 7") সে-ই অপরাধী।

### আরও কাজের

```bash
ceph tell osd.3 perf dump | jq '.osd | {op_w_latency, op_r_latency}'
ceph tell osd.3 config diff                 # default থেকে কী বদলেছে ⭐
ceph tell osd.3 status
ceph tell mon.node1 mon_status | jq '{state, quorum, monmap: [.monmap.mons[].name]}'
ceph tell osd.3 bench                       # এই OSD-র লেখার গতি
ceph osd perf                               # সব OSD-র commit latency, এক টেবিলে ⭐
```

---

## 26.5 Network পরীক্ষা

```bash
ping -M do -s 8972 -c 3 192.168.50.12       # MTU 9000 পুরো পথে? (8972 + 28 = 9000)
iperf3 -c 192.168.50.12 -P 4
ss -tnp | grep -c ceph-osd
nstat -az | grep -E 'TcpRetransSegs|ListenDrops'
ceph tell osd.3 dump_osd_network 0 | jq '.entries[:5]'      # OSD থেকে OSD ping time ⭐
```

⭐ `ping -s 1472` চলে কিন্তু `-s 8972` চলে না: MTU গণ্ডগোল। ছোট message যায়, বড় data আটকে: heartbeat ঠিক, অথচ IO ঝুলে। Ceph-এর সবচেয়ে ধোঁকাবাজ রোগ।

---

## 26.6 সাহায্য চাইতে কী পাঠাবেন

```bash
mkdir -p /tmp/report && cd /tmp/report
ceph -s > status.txt; ceph health detail > health.txt; ceph versions > versions.txt
ceph osd df tree > osd-df.txt; ceph osd dump > osd-dump.txt; ceph pg dump --format json > pg.json
ceph config dump > config.txt; ceph crash ls > crash.txt; ceph log last 500 > log.txt
tar czf ../ceph-report.tgz .
```

⚠️ বাইরে পাঠানোর আগে `config.txt`-এ password আছে কি না দেখুন, আর keyring **কখনো** না।

প্রশ্ন করার জায়গা: `ceph-users` mailing list, Ceph Slack, https://tracker.ceph.com। ভালো প্রশ্নে থাকে: version, `ceph -s`, কী বদলেছিলেন, কখন শুরু।

---

## 🧪 অনুশীলন

1. Lab-এ `ceph tell osd.0 dump_historic_ops` থেকে সবচেয়ে ধীরটা কোথায় সময় নিল বের করুন।
2. `debug_ms 1` দিয়ে `ceph -s` চালিয়ে কোন MON-এর সাথে কথা বলল দেখুন।

---

[⬅ পূর্ববর্তী: Monitoring](25-monitoring-and-alerting.md) | [Course home](README.md) | [পরবর্তী: রোজকার কাজ ➡](27-day2-operations.md)
