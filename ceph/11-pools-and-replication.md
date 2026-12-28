# Module 11: Pool ও Replication: নিয়মের বাক্স

[⬅ পূর্ববর্তী: OSD ও BlueStore](10-osd-and-bluestore.md) | [Course home](README.md) | [পরবর্তী: PG সংখ্যা, Autoscaler ও Balancer ➡](12-pg-autoscaler-balancer.md)

**Level:** Intermediate · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 11.1 Pool বানানো ⭐

```bash
ceph osd pool create vms
ceph osd pool application enable vms rbd
ceph osd pool ls detail
```

PG সংখ্যা না দিলে autoscaler সামলায়। বড় data হবে জানা থাকলে:

```bash
ceph osd pool create vms --bulk
```

`--bulk` = "এটা বড় হবে, শুরুতেই অনেক PG দাও"। পরে PG ভাঙার (split) ঝামেলা কমে।

| `application` | কার জন্য |
|---|---|
| `rbd` | VM disk |
| `cephfs` | CephFS (নিজেই বসে) |
| `rgw` | S3 (নিজেই বসে) |

---

## 11.2 `size` ও `min_size` ⭐⭐

```bash
ceph osd pool get vms size
ceph osd pool set vms size 3
ceph osd pool set vms min_size 2
```

| size / min_size | ১ OSD মরলে | ২ OSD মরলে (আলাদা host) | রায় |
|---|---|---|---|
| **3 / 2** | চলে | IO থামে, data আছে | ✅ সোনার মান |
| 3 / 1 | চলে | চলে, কিন্তু একমাত্র কপিতে লেখা | ⚠️ বিপজ্জনক |
| 2 / 2 | থামে | data যেতে পারে | বিরক্তিকর |
| 2 / 1 | চলে | **data যাবে** | ❌ |
| 4 / 2 | চলে | চলে | দুই datacenter-এ (Module 32) |

⚠️ "২ কপি তো যথেষ্ট, জায়গা বাঁচে।" যুক্তিটা ভুল, কারণ disk একা মরে না: একই দিনে কেনা, একই batch, আর recovery-র চাপ বাকিদের উপর পড়ে ঠিক তখনই যখন একটা কম।

---

## 11.3 সব option এক নজরে

```bash
ceph osd pool get vms all
```

| Option | মানে |
|---|---|
| `pg_num`, `pgp_num` | কয়টা ঝুড়ি |
| `crush_rule` | কোন disk-এ, কীভাবে ছড়াবে |
| `pg_autoscale_mode` | on / off / warn |
| `nodelete: true` | এই pool মোছা যাবে না ⭐ |
| `nosizechange`, `nopgchange` | size/PG বদলানো বন্ধ |
| `noscrub`, `nodeep-scrub` | পরীক্ষা বন্ধ |
| `bulk` | বড় pool |

গুরুত্বপূর্ণ pool-এ তালা:

```bash
ceph osd pool set vms nodelete true
```

---

## 11.4 Quota: একজন যেন সব না খায়

```bash
ceph osd pool set-quota vms max_bytes 1099511627776      # 1 TiB
ceph osd pool get-quota vms
```

```
quotas for pool 'vms':
  max objects: N/A
  max bytes  : 1 TiB  (current num bytes: 41943046 bytes)
```

`0` দিলে quota উঠে যায়। ভরে গেলে `POOL_FULL`, আর write আটকে যায়।

⚠️ ভাগ্য ভালো ভেবে thin-provisioned RBD বানাতে থাকলে সবার **প্রতিশ্রুত** মাপ আসল জায়গা ছাড়িয়ে যায়। Quota + alert দুটোই রাখুন।

---

## 11.5 `ceph df` পড়া ⭐

```
--- POOLS ---
POOL     ID  PGS   STORED  OBJECTS     USED  %USED  MAX AVAIL
p1        8   32   40 MiB       41  120 MiB   0.32     12 GiB
ecdata   14   16   40 MiB        2   80 MiB   0.11     37 GiB
```

| Column | মানে |
|---|---|
| `STORED` | আপনার data |
| `USED` | কপি সহ raw (p1-এ ৩ গুণ, ecdata-তে ২ গুণ) |
| `MAX AVAIL` | এই pool-এ আর কত **আপনার data** রাখা যাবে ⭐ |

⭐ `MAX AVAIL` হিসাব হয় **সবচেয়ে ভরা OSD** ধরে। একটা OSD ৮০%-এ থাকলে পুরো cluster-এর `MAX AVAIL` কমে যায়। হঠাৎ কমলে আগে `ceph osd df tree`-তে অসমতা খুঁজুন।

---

## 11.6 Compression

```bash
ceph osd pool set backup compression_algorithm zstd
ceph osd pool set backup compression_mode aggressive
ceph df detail                     # USED COMPR, UNDER COMPR
```

| Mode | মানে |
|---|---|
| `none` | বন্ধ (default) |
| `passive` | client বললে তবেই |
| `aggressive` | client মানা না করলে সবসময় ⭐ |
| `force` | জোর করে |

Text, log, database dump-এ ভালো। ছবি, video, zip-এ লাভ নেই, শুধু CPU যায়। শুধু **নতুন** লেখায় কাজ করে।

---

## 11.7 নাম বদল, কপি, মোছা

```bash
ceph osd pool rename p1 p1new
```

⚠️ নাম বদলালে client-এর CephX অনুমতি (`pool=p1`) পুরনো নামেই থাকে। আগে সেগুলো ঠিক করুন, না হলে সব client `Permission denied`।

### মোছা: তিন স্তরের তালা ⭐

```bash
ceph osd pool delete test
```

প্রথম তালা: নাম দুইবার ও লম্বা শপথ চায়।

```bash
ceph osd pool delete test test --yes-i-really-really-mean-it
```

```
Error EPERM: pool deletion is disabled; you must first set the mon_allow_pool_delete config option to true before you can destroy a pool
```

দ্বিতীয় তালা। খুলে, মুছে, **সাথে সাথে বন্ধ**:

```bash
ceph config set mon mon_allow_pool_delete true
ceph osd pool delete test test --yes-i-really-really-mean-it
ceph config set mon mon_allow_pool_delete false
```

তৃতীয় তালা `nodelete`, যদি দিয়ে থাকেন। **মোছা pool ফেরে না।** কোনো recycle bin নেই।

---

## 11.8 কখন আলাদা pool?

Pool বেশি মানে PG বেশি। আলাদা করুন শুধু যখন **নিয়ম আলাদা**:

- আলাদা disk (NVMe বনাম HDD)
- আলাদা কপি-নিয়ম (3 কপি বনাম EC)
- আলাদা নিরাপত্তা (তবে **namespace** দিয়েও হয়, হালকা)

"প্রতি customer-এর একটা pool" ❌। "প্রতি customer-এর একটা namespace" ✅:

```bash
rbd namespace create vms/customer-a
rbd create vms/customer-a/disk1 --size 10G
rados -p vms -N customer-a ls | head -3
```

---

## 🧪 অনুশীলন (mini-ceph)

1. দুটো pool বানান, একটা `size 3`, একটা `size 2`। একই ৪০ MB file দুটোতে রেখে `ceph df` মেলান।
2. quota ১০ MB দিয়ে ২০ MB রাখার চেষ্টা করুন। কী হয়? `ceph health detail` কী বলে?
3. একটা pool `nodelete` করে মোছার চেষ্টা করুন।

---

[⬅ পূর্ববর্তী: OSD ও BlueStore](10-osd-and-bluestore.md) | [Course home](README.md) | [পরবর্তী: PG সংখ্যা, Autoscaler ও Balancer ➡](12-pg-autoscaler-balancer.md)
