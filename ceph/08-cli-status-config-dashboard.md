# Module 08: CLI, `ceph -s` পড়া, Config ও Dashboard

[⬅ পূর্ববর্তী: Installation](07-installation-cephadm.md) | [Course home](README.md) | [পরবর্তী: cephadm Orchestrator ➡](09-orchestrator-hosts-specs.md)

**Level:** Beginner · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 08.1 Command চালানোর চার জায়গা

| উপায় | উদাহরণ |
|---|---|
| `_admin` host-এ সরাসরি | `sudo ceph -s` |
| Container shell | `sudo cephadm shell` তারপর `ceph -s` |
| এক লাইনে | `sudo cephadm shell -- ceph -s` |
| Lab-এ | `./mini-ceph.sh sh node1` |

`ceph` command কী খোঁজে: `/etc/ceph/ceph.conf` (MON কোথায়) আর `/etc/ceph/ceph.client.admin.keyring` (আমি কে)। একটাও না থাকলে:

```
[errno 2] RADOS object not found (error connecting to the cluster)
```

মানে "cluster মরেছে" নয়, মানে **keyring বা conf পাইনি**। এই ভুল ব্যাখ্যায় অনেকে ঘণ্টা নষ্ট করে।

---

## 08.2 `ceph -s` লাইন ধরে ⭐⭐

একটা OSD মারার ৪ সেকেন্ড পরের **আসল** ছবি:

```
  cluster:
    id:     dfa52501-9cd0-460f-8af9-36dbf2e8feb5
    health: HEALTH_WARN
            1 osds down
            Reduced data availability: 3 pgs peering
            Degraded data redundancy: 18/2709 objects degraded (0.664%), 6 pgs degraded

  services:
    mon: 3 daemons, quorum node1,node2,node3 (age 119s) [leader: node1]
    mgr: node1(active, since 2m), standbys: node2
    mds: 2/2 daemons up, 1 standby
    osd: 8 osds: 7 up (since 4s), 8 in (since 109s); 6 remapped pgs
    rgw: 1 daemon active (1 hosts, 1 zones)

  data:
    volumes: 1/1 healthy
    pools:   12 pools, 468 pgs
    objects: 903 objects, 2.1 GiB
    usage:   2.3 GiB used, 78 GiB / 80 GiB avail
    pgs:     15.598% pgs not active
             18/2709 objects degraded (0.664%)
             326 active+clean
             71  peering
             35  stale+active+clean
             24  active+undersized
             6   active+undersized+degraded
```

| লাইন | কীভাবে পড়বেন |
|---|---|
| `health` | OK 🟢 / WARN 🟡 কাজ চলছে, দেখুন / ERR 🔴 এখনই |
| `mon ... quorum` | তিনজনের নামই আছে? `out of quorum: node3` থাকলে সমস্যা |
| `age` | কতক্ষণ ধরে। বারবার ছোট হলে কেউ আসা-যাওয়া করছে |
| `8 osds: 7 up, 8 in` | মোট ৮, জীবিত ৭, দায়িত্বে ৮ |
| `903 objects` | আসল object; `2709` = 903 × 3 কপি |
| `usage` | **raw** জায়গা, কপি সহ |
| `% pgs not active` | এই অংশে IO **আটকে** ⭐ |
| `active+...` | এগুলোতে IO চলছে |

কয়েক সেকেন্ড পরে `peering` শেষ হয়ে সব `active+undersized+degraded` হয়: নিরাপদে চলছে, শুধু কপি কম।

⭐ অভ্যাস: **আগে `pgs`-এর লাইন, তারপর `health`।** `not active` শূন্য হলে গভীর শ্বাস নিন।

---

## 08.3 আরও যা প্রতিদিন লাগে

```bash
ceph health detail                 # কোন PG, কোন OSD
ceph -w                            # চলন্ত খবর (Ctrl+C দিয়ে বের)
ceph log last 20                   # শেষ ২০ ঘটনা
ceph osd tree down                 # শুধু মৃতরা ⭐
ceph osd df tree                   # কে কতটা ভরা
ceph osd perf                      # কোন disk ধীর ⭐
ceph osd find 3                    # osd.3 কোন server-এ
ceph osd pool ls detail            # pool-এর নিয়ম
ceph df                            # pool ধরে জায়গা
ceph progress                      # চলমান কাজের অগ্রগতি
```

Script-এর জন্য JSON:

```bash
ceph -s -f json | jq -r .health.status
ceph osd df -f json | jq -r '.nodes[] | select(.utilization > 80) | .name'
```

`ceph osd tree down`-এর আসল output:

```
ID  CLASS  WEIGHT   TYPE NAME       STATUS  REWEIGHT  PRI-AFF
-1         0.07837  root default
-9         0.01959      host node4
 3    hdd  0.00980          osd.3     down   1.00000  1.00000
```

---

## 08.4 Config: এখন আর file নয় ⭐

আগে সব `ceph.conf`-এ লেখা হতো, প্রতিটা server-এ। এখন MON-এর ভেতরের **central config database**-এ। `ceph.conf`-এ শুধু MON-এর ঠিকানা।

```bash
ceph config dump                                   # যা যা default থেকে বদলানো ⭐
ceph config get osd osd_memory_target              # পড়া
ceph config set osd osd_memory_target 6G           # সব OSD-র জন্য
ceph config set osd.3 debug_osd 10                 # শুধু osd.3
ceph config rm osd.3 debug_osd                     # default-এ ফেরা
ceph config help osd_mclock_profile                # মানে কী, কী কী দেওয়া যায় ⭐
ceph config log 5                                  # শেষ ৫টা বদল, কে কখন
ceph config reset 42                               # ৪২ নম্বর অবস্থায় ফেরত
```

`help`-এর আসল উত্তর:

```
osd_mclock_profile - Which mclock profile to use
  (str, advanced)
  Default: balanced
  Possible values:  balanced high_recovery_ops high_client_ops custom
  Can update at runtime: true
```

`Can update at runtime: false` হলে daemon restart লাগবে।

**কে জেতে?** বেশি নির্দিষ্ট যে:

```
global  <  osd  <  osd/class:ssd  <  osd/host:ceph1  <  osd.3
```

```bash
ceph config set osd/class:ssd osd_memory_target 8G     # শুধু SSD OSD
```

⚠️ `config get` বলে **database-এ কী লেখা**, `config show` বলে **daemon আসলে কী মানছে**:

```bash
ceph config show osd.0 osd_max_backfills
```

দুটো আলাদা হতে পারে! Module 28-এ একটা মজার উদাহরণ আছে যেখানে লিখলেও daemon মানে না।

---

## 08.5 Module (MGR-এর বাড়তি ক্ষমতা)

```bash
ceph mgr module ls
ceph mgr module enable prometheus
ceph mgr module disable telegraf
ceph mgr services                     # কোন URL-এ কী
ceph mgr fail                         # active MGR-কে বিশ্রাম, standby উঠুক ⭐
```

💡 `ceph mgr fail` নিরাপদ, আর "dashboard অদ্ভুত আচরণ করছে", "orch আটকে আছে" এর প্রথম ওষুধ।

---

## 08.6 Dashboard

ঠিকানা: `https://ceph1:8443`। Certificate নিজের বানানো বলে browser সতর্ক করবে।

Password ভুলে গেলে:

```bash
echo 'Notun-Shokto-Password-2026' > /tmp/pw
ceph dashboard ac-user-set-password admin -i /tmp/pw
rm /tmp/pw
```

Password সরাসরি command-এ দেওয়া যায় না, ইচ্ছা করেই: shell history-তে থেকে যেত।

শুধু-দেখার user (boss বা NOC-এর জন্য):

```bash
echo 'Shudhu-Dekha-2026' > /tmp/pw
ceph dashboard ac-user-create noc -i /tmp/pw read-only
rm /tmp/pw
```

Lab-এ dashboard:

```bash
ceph config set mgr mgr/dashboard/ssl false
ceph mgr module enable dashboard
echo 'Lab-Pass-2026' > /tmp/pw && ceph dashboard ac-user-create admin -i /tmp/pw administrator
```

তারপর নিজের browser-এ `http://localhost:8080`। (Active MGR node1-এ থাকলে; না হলে `ceph mgr fail`।)

💡 Dashboard দেখার জন্য চমৎকার। কিন্তু বিপদের দিনে CLI-ই ভরসা, তাই হাত CLI-তে পাকান।

---

## 08.7 Flag: সাময়িক নির্দেশ

| Flag | মানে | কখন |
|---|---|---|
| `noout` ⭐ | কাউকে `out` কোরো না | server reboot |
| `norebalance` | misplaced data নড়াচড়া নয় | CRUSH বদলানোর সময় |
| `nobackfill`, `norecover` | কপি বানানো বন্ধ | জরুরি অবস্থায়, অল্প সময় |
| `noscrub`, `nodeep-scrub` | পরীক্ষা বন্ধ | চাপের সময়, অল্প দিন |
| `pause` | সব IO বন্ধ 🔴 | প্রায় কখনো না |

```bash
ceph osd set noout
ceph osd unset noout
ceph osd set-group noout node4        # শুধু node4-এর OSD ⭐ ভালো অভ্যাস
ceph osd unset-group noout node4
```

⚠️ **Flag খুলতে ভুলে যাওয়া** একটা বিখ্যাত দুর্ঘটনা। `ceph -s`-এ `flags noout` দেখলে সাথে সাথে জিজ্ঞেস করুন: কে, কেন?

---

## 🧪 অনুশীলন

1. Lab-এ `ceph -w` চালু রেখে অন্য terminal-এ `svc kill osd.1` (node2-তে)। ঘটনাগুলো পড়ুন।
2. `ceph config set osd.0 debug_osd 5` দিন, `config dump`-এ দেখুন, মুছুন, `config log`-এ খুঁজুন।
3. JSON দিয়ে এক লাইনে বের করুন মোট কয়টা OSD `down`।

---

[⬅ পূর্ববর্তী: Installation](07-installation-cephadm.md) | [Course home](README.md) | [পরবর্তী: cephadm Orchestrator ➡](09-orchestrator-hosts-specs.md)
