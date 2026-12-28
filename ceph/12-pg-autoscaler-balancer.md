# Module 12: PG সংখ্যা, Autoscaler ও Balancer

[⬅ পূর্ববর্তী: Pool ও Replication](11-pools-and-replication.md) | [Course home](README.md) | [পরবর্তী: CRUSH Map ➡](13-crush-map.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 12.1 কয়টা PG? এখন আর হাতে হিসাব নয় ⭐

আগে সবাই calculator নিয়ে বসত। এখন **pg_autoscaler** সামলায়। আপনার কাজ তাকে ঠিক ইঙ্গিত দেওয়া।

```bash
ceph osd pool autoscale-status
```

```
POOL                SIZE  TARGET SIZE  RATE  RAW CAPACITY   RATIO  TARGET RATIO  EFFECTIVE RATIO  BIAS  PG_NUM  NEW PG_NUM  AUTOSCALE  BULK
.mgr              602.6k                3.0        81920M  0.0000                                  1.0       1              on         False
cephfs.labfs.meta 49301                 3.0        81920M  0.0000                                  4.0       1          16  on         False
p1                 4096                 3.0        81920M  0.0000                                  1.0      32              on         False
cephfs.labfs.data      0                3.0        81920M  0.0000                                  1.0       1         256  on         True
```

| Column | মানে |
|---|---|
| `RATE` | ১ GB রাখতে raw কত (৩ কপি = 3.0) |
| `RATIO` | cluster-এর কত অংশ এখন |
| `TARGET RATIO` | আপনার বলা "ভবিষ্যতে এত হবে" |
| `BIAS` | metadata pool-এ ৪ গুণ PG |
| `PG_NUM` → `NEW PG_NUM` | এখন → হতে যাচ্ছে |
| `BULK` | বড় pool বলে চিহ্নিত |

Lab-এ দেখলেন? খালি `data` pool, তবু `BULK=True` বলে ২৫৬-তে যাচ্ছে। এটাই `--bulk`-এর শক্তি।

---

## 12.2 ঠিক ইঙ্গিত দেওয়া

```bash
ceph osd pool set vms bulk true                    # বড় হবে
ceph osd pool set vms target_size_ratio 0.7        # জায়গার ৭০% এটাই নেবে
ceph osd pool set backup target_size_ratio 0.3
ceph osd pool set vms pg_num_min 64                # এর নিচে নামবে না
```

⚠️ `target_size_bytes` আর `target_size_ratio` একই pool-এ দুটো একসাথে নয়।

### OSD-প্রতি লক্ষ্য

| Config | Tentacle | 🆕 Umbrella |
|---|---|---|
| `mon_target_pg_per_osd` | 100 | **200** |
| `mon_max_pg_per_osd` | 250 | **500** |

Official পরামর্শ: খুব ছোট cluster ছাড়া সবার জন্য **২০০**। Tentacle-এ নিজে দিন:

```bash
ceph config set global mon_target_pg_per_osd 200
ceph config set global mon_max_pg_per_osd 500
```

⭐ Umbrella-য় upgrade করলে নতুন default-এর কারণে PG হঠাৎ দ্বিগুণ হয়ে data নড়তে পারে। আগে থেকে জেনে রাখুন (Module 31)।

---

## 12.3 হাতে নিয়ন্ত্রণ

```bash
ceph osd pool set vms pg_autoscale_mode warn       # শুধু সতর্ক করো
ceph osd pool set vms pg_num 128                   # নিজে দাও (২-এর ঘাত: 32, 64, 128, 256...)
ceph osd pool set noautoscale                      # সব pool-এ বন্ধ
ceph osd pool unset noautoscale
```

হাতের হিসাব (শুধু বোঝার জন্য):

```
PG = (OSD সংখ্যা × 200 × এই pool-এর ভাগ) ÷ কপি সংখ্যা  → কাছের ২-এর ঘাত

২০ OSD, ৭০% data, ৩ কপি:  20 × 200 × 0.7 ÷ 3 = 933  → 1024
```

PG বদলালে data নড়ে, তবে Ceph ধীরে ধীরে করে: একসাথে ৫%-এর বেশি misplaced হতে দেয় না (`target_max_misplaced_ratio`)।

---

## 12.4 Balancer: অসমান ভরা ঠিক করা ⭐

CRUSH একটু এলোমেলো, তাই কোনো OSD ৬০%, কোনোটা ৮০%। Balancer (**upmap** mode) কিছু PG-কে আলাদা করে বলে দেয় "তুমি ওখানে না, এখানে"।

```bash
ceph balancer status
```

```
{
    "active": true,
    "mode": "upmap",
    "optimize_result": "...",
    "plans": []
}
```

default-এই চালু। উত্তরগুলো:

| `optimize_result` | মানে |
|---|---|
| `Unable to find further optimization...` | সমান আছে ✅ |
| `Optimization plan created successfully` | কাজ করছে |
| `Too many objects ... misplaced; try again later` | আগের নড়াচড়া শেষ হোক |
| `Some PGs ... are inactive; try again later` | cluster অসুস্থ |

আরও নিখুঁত চাইলে:

```bash
ceph config set mgr mgr/balancer/upmap_max_deviation 1      # default 5 PG
```

মাপা: `ceph osd df | tail -2`-এর `STDDEV`। ছোট মানে ভালো।

Lab থেকে আসল সংখ্যা:

```bash
ceph osd utilization
```

```
avg 173.5
stddev 15.906 (expected baseline 12.3212)
min osd.6 with 146 pgs (0.841499 * mean)
max osd.1 with 194 pgs (1.11816 * mean)
```

### পুরনো উপায়: reweight

```bash
ceph osd test-reweight-by-utilization       # শুধু দেখা, বদলায় না
ceph osd reweight 1 0.95                    # হাতে, জরুরি অবস্থায়
```

⚠️ Balancer চালু থাকলে `reweight` দিয়ে লড়াই করবেন না। দুজন দুদিকে টানে। জরুরি reweight দিলে পরে `1.0`-এ ফেরান।

---

## 12.5 Read balancer

Primary OSD-ই পড়ার চাপ নেয়। কারো কাছে বেশি primary থাকলে সে ধীর। `ceph osd pool ls detail`-এ `read_balance_score` দেখুন: ১.০ নিখুঁত, বড় মানে অসমান। Tentacle-এ `upmap-read` mode আছে:

```bash
ceph osd get-require-min-compat-client        # আগে দেখুন client কত পুরনো
ceph features                                 # কে কোন version-এর ক্ষমতা নিয়ে সংযুক্ত
```

`upmap-read` চালাতে সব client Reef বা নতুন হতে হবে। ছোট cluster-এ দরকার নেই।

---

## 12.6 PG সংক্রান্ত সতর্কতা

| Health code | ওষুধ |
|---|---|
| `POOL_TOO_FEW_PGS` | autoscale `on` করুন বা `pg_num` বাড়ান |
| `TOO_MANY_PGS` | অকেজো pool মুছুন, OSD বাড়ান |
| `POOL_PG_NUM_NOT_POWER_OF_TWO` | কাছের ২-এর ঘাত দিন |
| `MANY_OBJECTS_PER_PG` | ঐ pool-এ PG কম; সাধারণত autoscaler ঠিক করে |

💡 `autoscale-status` **একদম খালি** দেখালে? সম্ভবত কোনো pool দুটো আলাদা CRUSH এলাকা জুড়ে আছে। নতুন class-ভিত্তিক rule বানিয়েছেন, কিন্তু `.mgr` pool পুরনো `replicated_rule`-এ রয়ে গেছে। ওষুধ: `ceph osd pool set .mgr crush_rule fast`।

---

## 🧪 অনুশীলন

1. Lab-এ `--bulk` সহ ও ছাড়া দুটো pool বানিয়ে ২ মিনিট পর `pg_num` মেলান।
2. `ceph osd reweight 0 0.5` দিন, `ceph -s`-এ misplaced দেখুন, `ceph osd reweight 0 1`-এ ফেরান।

---

[⬅ পূর্ববর্তী: Pool ও Replication](11-pools-and-replication.md) | [Course home](README.md) | [পরবর্তী: CRUSH Map ➡](13-crush-map.md)
