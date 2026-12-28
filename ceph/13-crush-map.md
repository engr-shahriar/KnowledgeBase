# Module 13: CRUSH Map: Rack, Device Class ও নিজের নিয়ম

[⬅ পূর্ববর্তী: PG সংখ্যা, Autoscaler ও Balancer](12-pg-autoscaler-balancer.md) | [Course home](README.md) | [পরবর্তী: Erasure Coding ➡](14-erasure-coding.md)

**Level:** Intermediate → Advanced · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph) ⭐

---

## 13.1 গাছটা ⭐

CRUSH map একটা উল্টো গাছ:

```
root default
 ├─ rack rack1
 │   ├─ host node1 ── osd.0  osd.4
 │   └─ host node2 ── osd.1  osd.5
 └─ rack rack2
     ├─ host node3 ── osd.2  osd.6
     └─ host node4 ── osd.3  osd.7
```

প্রতিটা ডাল একটা **bucket**। ধরন (ছোট থেকে বড়): `osd → host → chassis → rack → row → pdu → pod → room → datacenter → zone → region → root`।

---

## 13.2 Rack যোগ করা (lab-এ চালানো) ⭐

```bash
ceph osd set norebalance                    # কাজ শেষ না হওয়া পর্যন্ত নড়ো না
ceph osd crush add-bucket rack1 rack
ceph osd crush add-bucket rack2 rack
ceph osd crush move rack1 root=default
ceph osd crush move rack2 root=default
ceph osd crush move node1 rack=rack1
ceph osd crush move node2 rack=rack1
ceph osd crush move node3 rack=rack2
ceph osd crush move node4 rack=rack2
ceph osd unset norebalance
ceph osd tree
```

```
ID   CLASS  WEIGHT   TYPE NAME           STATUS  REWEIGHT  PRI-AFF
 -1         0.07837  root default
-11         0.03918      rack rack1
 -3         0.01959          host node1
  0    hdd  0.00980              osd.0       up   1.00000  1.00000
  4    hdd  0.00980              osd.4       up   1.00000  1.00000
```

⚠️ গাছ বদলালে data নড়ে, এমনকি নিয়ম না বদলালেও। তাই **data ভরার আগেই** rack ঠিক করুন। host spec-এর `location:` দিয়ে শুরুতেই দেওয়া সবচেয়ে ভালো (Module 09)।

ID ঋণাত্মক কেন? OSD-র নম্বর ০ ও ধনাত্মক, bucket-এর ঋণাত্মক, যাতে না গুলায়।

---

## 13.3 Device class: NVMe আর HDD আলাদা করা ⭐⭐

Ceph নিজে চেনে: `hdd`, `ssd`, `nvme`। ভুল হলে (বা lab-এ নকল করতে):

```bash
ceph osd crush rm-device-class osd.0 osd.1 osd.2 osd.3
ceph osd crush set-device-class ssd osd.0 osd.1 osd.2 osd.3
ceph osd crush class ls
```

এবার শুধু SSD-তে রাখার নিয়ম, আর pool-কে সেই নিয়মে:

```bash
ceph osd crush rule create-replicated fast default host ssd
ceph osd pool set p1 crush_rule fast
```

```
create-replicated   fast    default   host    ssd
│                   │       │         │       └─ শুধু এই class
│                   │       │         └─ failure domain: আলাদা host
│                   │       └─ কোন গাছ (root)
│                   └─ নিয়মের নাম
└─ replicated pool-এর জন্য
```

প্রমাণ:

```bash
ceph osd map p1 obj7
```

```
... -> up ([3,1,2], p3) acting ([3,1,2], p3)
```

আগে ছিল `[1,6,3]`; এখন সব SSD (০–৩)। Data নিজে সরে গেছে, client টেরও পায়নি। **চলন্ত VM-এর pool HDD থেকে NVMe-তে নেওয়া এক command!**

---

## 13.4 নিয়মের ভেতরটা পড়া

```bash
ceph osd getcrushmap -o /tmp/cm
crushtool -d /tmp/cm -o /tmp/cm.txt
sed -n '/^# rules/,$p' /tmp/cm.txt
```

```
rule fast {
	id 2
	type replicated
	step take default class ssd
	step chooseleaf firstn 0 type host
	step emit
}
```

| লাইন | বাংলায় |
|---|---|
| `take default class ssd` | `default` গাছের শুধু SSD অংশ নাও |
| `chooseleaf firstn 0 type host` | আলাদা আলাদা host থেকে একটা করে OSD; `0` = যত কপি লাগে |
| `emit` | ফল দাও |
| `indep` (EC-তে) | `firstn`-এর বদলে; EC-তে টুকরোর **ক্রম** জরুরি বলে |

---

## 13.5 নিজের নিয়ম: "২ rack, প্রতিটায় ২ host" 

৪ কপি, দুই rack-এ সমান ভাগ:

```
rule two_racks {
	id 5
	type replicated
	step take default
	step choose firstn 2 type rack
	step chooseleaf firstn 2 type host
	step emit
}
```

বসানোর নিরাপদ পথ ⭐:

```bash
cp /tmp/cm.txt /tmp/new.txt                      # ১. কপিতে কাজ
# ২. /tmp/new.txt-এ নিয়মটা যোগ করুন (vim)
crushtool -c /tmp/new.txt -o /tmp/new.bin        # ৩. compile
crushtool -i /tmp/new.bin --test --rule 5 --num-rep 4 --min-x 1 --max-x 1000 --show-bad-mappings
crushtool -i /tmp/new.bin --test --rule 5 --num-rep 4 --min-x 1 --max-x 1000 --show-utilization
cp /tmp/cm /root/crush-backup-$(date +%F).bin    # ৪. backup
ceph osd setcrushmap -i /tmp/new.bin             # ৫. বসানো
```

⭐ `--show-bad-mappings` **কিছু না দেখালে** ভালো। Lab-এ ৪ host-এ ৫ কপি চাইলে:

```
bad mapping rule 1 x 1 num_rep 5 result [5,4,7,2,2147483647]
```

`2147483647` মানে "কাউকে পাইনি"। Pool-টা চিরকাল `undersized` থাকত। **বসানোর আগে পরীক্ষা এই জন্যই।** চলন্ত cluster-এ `ceph pg dump`-এ এই সংখ্যা দেখলে মানেও এটাই।

ভুল হলে ফেরত:

```bash
ceph osd setcrushmap -i /root/crush-backup-2026-12-28.bin
```

---

## 13.6 তিন অবস্থার ওজন

| জিনিস | command | কখন |
|---|---|---|
| CRUSH weight | `ceph osd crush reweight osd.3 3.64` | আসল মাপ (TiB)। নিজে বসে |
| Reweight (০–১) | `ceph osd reweight 3 0.9` | সাময়িক |
| Primary affinity | `ceph osd primary-affinity 3 0.5` | ধীর disk-কে কম পড়তে দেওয়া |

ধীরে ধীরে OSD খালি করতে CRUSH weight কমান; একবারে করতে `ceph osd out`।

নতুন OSD ধীরে নিতে চাইলে বসানোর **আগে**:

```bash
ceph config set osd osd_crush_initial_weight 0
```

তারপর ধাপে ধাপে ওজন বাড়ান। তবে এখন balancer ও mClock ভালো, সাধারণত দরকার হয় না।

---

## 13.7 সাধারণ ভুল

| ভুল | ফল |
|---|---|
| `failure domain = rack`, অথচ rack ২টা, size 3 | PG চিরকাল `undersized` |
| একটা host অন্যদের দ্বিগুণ বড় | সে ভরে যায়, বাকিরা খালি |
| `failure domain = osd` রেখে production | একটা server মরলেই data নাগালের বাইরে ❌ |
| CRUSH backup না রেখে `setcrushmap` | আফসোস |

---

## 🧪 অনুশীলন (mini-ceph)

1. উপরের rack ও device class হুবহু করুন।
2. `slow` নামে hdd নিয়ম বানিয়ে `test` pool ওখানে নিন, `ceph osd map` দিয়ে প্রমাণ করুন।
3. `failure domain = rack` দিয়ে size 3-এর একটা নিয়ম বানিয়ে `crushtool --test`-এ দেখুন কেন ব্যর্থ।

---

[⬅ পূর্ববর্তী: PG সংখ্যা, Autoscaler ও Balancer](12-pg-autoscaler-balancer.md) | [Course home](README.md) | [পরবর্তী: Erasure Coding ➡](14-erasure-coding.md)
