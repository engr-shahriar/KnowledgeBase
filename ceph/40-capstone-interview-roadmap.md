# Module 40: Capstone, Interview ও Roadmap

[⬅ পূর্ববর্তী: Cheatsheet](39-cheatsheet.md) | [Course home](README.md)

**Level:** Expert · **সময়:** ৮–১২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 40.1 Capstone: "ঢাকা হাসপাতাল" 🏥 ⭐⭐

একটা হাসপাতালের storage বানাতে হবে:

- ৬০টা VM (রোগীর database সহ), মোট ৬ TB, বছরে ৩০% বাড়ে
- X-ray/MRI ছবি: ৮০ TB, S3 দিয়ে, ৭ বছর মোছা যাবে না
- ডাক্তারদের ভাগের folder: ৫ TB, Windows ও Linux দুই থেকেই
- একটা server মরলে কাজ থামবে না; ভবনে আগুন লাগলে ২৪ ঘণ্টায় ফিরতে হবে

### যা জমা দেবেন

**১. নকশা (১–২ পাতা)**
- কয়টা server, কোন disk, network-এর ছবি, `capacity.py`-র ফল
- প্রতিটা কাজের জন্য: RBD / CephFS / S3, কপি না EC, কোন device class, আর **কেন**

**২. বানানো** (VM বা mini-ceph)
- [ ] spec file গুলো Git-এ
- [ ] দুই device class, দুই CRUSH rule
- [ ] ৩-কপি VM pool, EC ছবি pool (`labs`-এ 2+2)
- [ ] Object Lock-ওয়ালা bucket, quota-ওয়ালা CephFS folder, snapshot schedule
- [ ] প্রতি application-এর আলাদা, ছোট অনুমতির user
- [ ] Monitoring ও ৫টা alert

**৩. ভাঙা ও সারানো** (সময় মাপুন)
- [ ] একটা OSD মারুন, বদলান, পুরো সময় IO চালু
- [ ] একটা host বন্ধ
- [ ] একটা object নষ্ট করে repair
- [ ] Quorum হারিয়ে monmap দিয়ে উদ্ধার
- [ ] মোছা VM image backup থেকে ফেরানো

**৪. Runbook**: অন্য কেউ যেন রাত ৩টায় পড়ে করতে পারে।

<details><summary>একটা সম্ভাব্য নকশা</summary>

- ৭ server। প্রতিটায় ২টা ৩.৮৪ TB NVMe (VM) + ৪টা ১৬ TB HDD, HDD-র DB আলাদা NVMe-তে; ১২৮ GB RAM, ২×২৫ GbE।
- VM: NVMe, ৩ কপি। ৭ × ২ × ৩.৮৪ ÷ ৩ × ০.৭ ≈ ১২.৫ TB ব্যবহারযোগ্য; ৬ TB থেকে বছরে ৩০% বেড়ে ~২.৫ বছর।
- ছবি: HDD, EC 4+2, ৭ host মানে একটা মরলেও সেরে ওঠার জায়গা থাকে। ৭ × ৪ × ১৬ × (৪/৬) × ০.৭ ≈ ২০৯ TB। Object Lock COMPLIANCE ৭ বছর, index pool NVMe-তে।
- Folder: CephFS, metadata NVMe-তে, SMB module দিয়ে Windows।
- দূরে: অন্য ভবনে ছোট cluster। RBD snapshot mirroring + রাতে export, S3 → `rclone`, CephFS → `restic`। আলাদা admin key।

</details>

---

## 40.2 Interview প্রশ্ন ⭐⭐

**মৌলিক**

1. Client কীভাবে জানে data কোন OSD-তে, কোনো কেন্দ্রীয় তালিকা ছাড়া?
2. PG কেন লাগে? সরাসরি object → OSD নয় কেন?
3. `size=3, min_size=2`: একটা, তারপর দুটো host মরলে কী হয়?
4. MON জোড় সংখ্যায় কেন নয়?

**মাঝারি**

5. Degraded আর misplaced-এর তফাত?
6. EC 4+2 আর ৩ কপি: কোনটা কোথায়, কেন?
7. `noout` কখন দেন? ভুলে গেলে কী হয়?
8. Pool ৬০% ভরা, তবু `OSD_FULL`। কেন?
9. Consumer SSD-তে Ceph এত ধীর কেন?

**কঠিন**

10. `down` PG-তে "blocked by osd.5"। `osd lost 5` দেবেন?
11. সব MON হারিয়েছে, OSD ভালো। কী ফেরত পাবেন, কী পাবেন না?
12. Health OK, কিন্তু সব VM ধীর। প্রথম তিনটা command?
13. `osd_max_backfills` বাড়ালেন, কিছু হলো না। কেন?
14. Heartbeat ঠিক, IO ঝুলে, নতুন switch বসানোর পর। কী সন্দেহ?

<details><summary>ছোট উত্তর</summary>

1. MON থেকে মানচিত্র নেয়, তারপর CRUSH দিয়ে নিজেই হিসাব করে।
2. কোটি object আলাদা করে নজরে রাখা অসম্ভব; PG দিয়ে দলে দলে সামলানো।
3. একটা: চলে, degraded। দুটো: যে PG-র দুই কপি গেছে তার IO থামে, data আছে।
4. ৪টায়ও একটাই হারানো যায়, ৩টার মতোই; বাড়তি লাভ নেই, খরচ বেশি।
5. Degraded: কপি কম, ঝুঁকি। Misplaced: কপি পূর্ণ, জায়গা ভুল।
6. VM/DB: ৩ কপি (latency)। বড়, কম বদলানো data: EC (জায়গা)।
7. অল্পক্ষণের maintenance-এ। ভুললে সত্যিকারের মরা disk-ও সারাবে না।
8. একটা OSD ৯৫% ছুঁয়েছে; সবচেয়ে ভরা OSD-ই সীমা ঠিক করে।
9. PLP নেই, প্রতিটা sync write-এ আসল flash-এ যেতে হয়।
10. না। আগে osd.5 ফেরানোর সব চেষ্টা, export/import; ওর কাছে একমাত্র নতুন লেখা থাকতে পারে।
11. Pool, OSD map, CRUSH, data ফেরে। Client/MGR/MDS key, config, CephFS map, LUKS key ফেরে না (backup লাগে)।
12. `ceph osd perf`, `rbd perf image iotop`, ধীর host-এ `iostat -x`।
13. mClock scheduler উপেক্ষা করে; `osd_mclock_override_recovery_settings true` বা profile।
14. MTU।

</details>

---

## 40.3 নিজেকে মাপুন

| Level | পারি |
|---|---|
| Beginner | Lab তুলি, `ceph -s` পড়ি, pool/RBD বানাই |
| Intermediate | cephadm-এ cluster, CRUSH, EC, user, CephFS, S3 |
| Advanced | Upgrade, disk বদল, monitoring, mirroring, capacity |
| Expert | PG `down` হলে হাত কাঁপে না; MON উদ্ধার করতে পারি; কখন **কিছু না করতে হয়** জানি |

---

## 40.4 এরপর কোথায়

- Documentation: https://docs.ceph.com (নিজের version বেছে নিন)
- খবর: https://ceph.io/en/news/blog/, `ceph-announce` ও `ceph-users` mailing list
- Cephalocon ও Ceph Tech Talks-এর video (YouTube)
- Certification: Red Hat-এর Ceph course/exam (CL260/EX260), এখন IBM Storage Ceph-এর training-ও আছে; ভর্তির আগে চালু আছে কি না দেখে নিন
- Source পড়তে চাইলে: `src/osd/`, `src/crush/`
- এই knowledge base-এর সঙ্গী: [Linux](../linux/README.md), [DevOps](../devops/README.md), [Server Hardening](../hardening/README.md)

> ২০ বছরের অভিজ্ঞ admin আর নতুনের তফাত command জানায় নয়। তফাত হলো, লাল লেখা দেখে তিনি আগে চা বানান, তারপর `ceph health detail` পড়েন। Ceph আপনার data ভালোবাসে; তাকে একটু সময় দিন। ☕

---

[⬅ পূর্ববর্তী: Cheatsheet](39-cheatsheet.md) | [Course home](README.md)
