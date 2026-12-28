# Module 14: Erasure Coding: কম জায়গায় একই নিরাপত্তা

[⬅ পূর্ববর্তী: CRUSH Map](13-crush-map.md) | [Course home](README.md) | [পরবর্তী: CephX ➡](15-cephx-users-and-keys.md)

**Level:** Intermediate → Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 14.1 ধারণা: অঙ্কের জাদু ⭐

তিন কপি মানে ১ TB রাখতে ৩ TB। EC অন্যভাবে ভাবে।

ধরুন দুটো সংখ্যা মনে রাখতে হবে: **৫** আর **৩**। তিনটা কাগজে লিখুন: `৫`, `৩`, আর যোগফল `৮`। যেকোনো একটা কাগজ হারালেও বাকি দুটো থেকে বের করা যায়! (৮ − ৩ = ৫)

EC ঠিক তাই: data-কে **k** টুকরো, সাথে **m**টা "যোগফল" টুকরো।

| Profile | টুকরো (host লাগে) | কয়টা হারালে বাঁচে | ১ TB রাখতে | ৩ কপির তুলনায় |
|---|---|---|---|---|
| 3 কপি | ৩ | ২ | ৩.০ TB | |
| 2+2 | ৪ | ২ | ২.০ TB | ৩৩% কম |
| **4+2** ⭐ | ৬ | ২ | **১.৫ TB** | ৫০% কম |
| 6+2 | ৮ | ২ | ১.৩৩ TB | |
| 8+3 | ১১ | ৩ | ১.৩৮ TB | |
| 2+1 | ৩ | ১ | ১.৫ TB | ⚠️ production-এ নয় |

---

## 14.2 দাম কোথায়?

| | ৩ কপি | EC |
|---|---|---|
| ছোট random write | দ্রুত ✅ | ধীর, পড়ে-হিসাব-করে-লিখতে হয় |
| বড় একটানা write | ভালো | ভালো ✅ |
| Recovery | একটা কপি পড়লেই হয় | k টা টুকরো পড়ে হিসাব |
| কম server | ৩ থেকে | k+m থেকে, ভালো হয় k+m+1 |

| কাজ | পছন্দ |
|---|---|
| VM, database | ৩ কপি |
| S3, backup, video, log | **EC** |
| CephFS-এর বড় file | EC (metadata ৩ কপিতে) |

### FastEC (Tentacle থেকে) ⭐

নতুন EC engine: ছোট read/write-এ পুরো stripe পড়তে হয় না। VM-এর জন্যও এখন ভাবা যায়, তবে নিজে মেপে নিন। Umbrella-য় আরও উন্নত।

---

## 14.3 বানানো (lab-এ চালানো) ⭐

```bash
ceph osd erasure-code-profile set ec22 k=2 m=2 stripe_unit=16K crush-failure-domain=host
ceph osd erasure-code-profile get ec22
ceph osd pool create ecdata 16 16 erasure ec22
ceph osd pool set ecdata allow_ec_overwrites true
ceph osd pool set ecdata allow_ec_optimizations true
ceph osd pool application enable ecdata rbd
```

| অংশ | মানে |
|---|---|
| `k=2 m=2` | ২ data + ২ parity |
| `stripe_unit=16K` | FastEC-এ পরামর্শ; শুধু **বানানোর সময়** দেওয়া যায় |
| `crush-failure-domain=host` | প্রতি টুকরো আলাদা server |
| `allow_ec_overwrites` | RBD/CephFS-এর জন্য **বাধ্যতামূলক** |
| `allow_ec_optimizations` | FastEC চালু |

⚠️ দুটো একমুখী দরজা:

1. Profile (k, m) pool বানানোর পর **বদলানো যায় না**। নতুন pool + data কপি।
2. FastEC একবার চালু হলে বন্ধ হয় না। চেষ্টা করলে: `Error EINVAL: (22) Invalid argument`।

SSD-তে সীমাবদ্ধ করতে profile-এ `crush-device-class=ssd`।

### প্রমাণ

```bash
head -c 40M /dev/urandom > /tmp/r
rados -p ecdata put big /tmp/r
ceph osd map ecdata big
ceph df | grep -E 'POOL|ecdata'
```

```
osdmap e296 pool 'ecdata' (14) object 'big' -> pg 14.a661d10e (14.e) -> up ([7,6,0,5], p7) acting ([7,6,0,5], p7)
POOL    ID  PGS   STORED  OBJECTS     USED  %USED  MAX AVAIL
ecdata  14   16   40 MiB        2   80 MiB   0.11     37 GiB
```

৪টা OSD (২+২), ৪০ MB রাখতে ৮০ MB। ৩ কপিতে লাগত ১২০।

💡 EC-তে `[7,6,0,5]`-এর **ক্রম** জরুরি: osd.7-এ টুকরো ০, osd.6-এ টুকরো ১...। কেউ না থাকলে তার ঘরে `NONE` দেখা যায়।

---

## 14.4 RBD EC pool-এ

EC pool সরাসরি RBD image রাখতে পারে না (header-এর জন্য omap লাগে)। তাই দুই pool মিলে:

```bash
rbd create rbd/bigdisk --size 1G --data-pool ecdata
rbd info rbd/bigdisk | grep data_pool
```

```
	data_pool: ecdata
```

`rbd` (৩ কপি) = খাতার মলাট। `ecdata` (EC) = আসল data।

---

## 14.5 CephFS ও RGW-তে

```bash
# CephFS: একটা folder EC-তে
ceph osd pool create fs_ec 32 32 erasure ec22
ceph osd pool set fs_ec allow_ec_overwrites true
ceph fs add_data_pool labfs fs_ec
setfattr -n ceph.dir.layout.pool -v fs_ec /mnt/fs/archive
```

RGW-তে bucket data pool EC হয়, index সবসময় ৩ কপি SSD-তে। RGW চালুর **আগে** pool বানিয়ে রাখা সবচেয়ে সহজ:

```bash
ceph osd pool create default.rgw.buckets.data 32 32 erasure ec22
ceph osd pool application enable default.rgw.buckets.data rgw
```

---

## 14.6 `min_size` EC-তে

EC-তে `size = k+m`, `min_size = k+1` (m=1 হলে k)। 4+2: size 6, min_size 5।

মানে: ১টা হারালে চলে, ২টা হারালে IO **থামে** (data আছে), ৩টা হারালে data যায়।

⚠️ জরুরি অবস্থায় কেউ বলবে "`min_size`-কে k করে দাও"। তাতে IO ফেরে, কিন্তু ঠিক তখন আরেকটা disk গেলে সদ্য লেখা data শেষ। শুধু recovery শেষ করার জন্য, অল্প সময়, আর সাথে সাথে ফেরত।

---

## 14.7 Plugin

| Plugin | অবস্থা |
|---|---|
| **isa** ⭐ | Tentacle থেকে default, দ্রুত |
| jerasure | পুরনো, আর যত্ন নেওয়া হয় না। আগের pool চলবে |
| clay, lrc, shec | বিশেষ কাজ; FastEC চলে না, 🆕 Umbrella-য় বাতিলের পথের plugin-এ সতর্কতা আসে |

---

## ✅ Checkpoint

1. ৬টা server-এ 4+2 করলেন, একটা মরল। চলবে? নিজে সেরে উঠবে?
2. আপনার 2+1 pool। Maintenance-এর জন্য এক server বন্ধ, তখন আরেকটা disk মরল। কী হবে?

<details><summary>উত্তর</summary>

1. চলবে (৫টা টুকরো = min_size)। কিন্তু ৬টা আলাদা host নেই বলে নিজে সেরে উঠবে না। তাই ৭টা রাখুন।
2. দুটো টুকরো নেই, m=1। ঐ PG-তে IO বন্ধ; server ফিরলে তবেই ফেরে। Disk-এর আগে server-টাই মরে গেলে data শেষ।

</details>

---

[⬅ পূর্ববর্তী: CRUSH Map](13-crush-map.md) | [Course home](README.md) | [পরবর্তী: CephX ➡](15-cephx-users-and-keys.md)
