# Module 28: Recovery, Backfill, Scrub ও mClock

[⬅ পূর্ববর্তী: রোজকার কাজ](27-day2-operations.md) | [Course home](README.md) | [পরবর্তী: Performance ➡](29-performance.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 28.1 দুই রকম সারানো ⭐

| | **Recovery** | **Backfill** |
|---|---|---|
| কখন | OSD অল্পক্ষণ ছিল না | নতুন/অনেকক্ষণ না-থাকা OSD |
| কীভাবে | খাতা (PG log) দেখে শুধু **বাদ পড়া** টুকু | পুরো PG একে একে মিলিয়ে |
| উপমা | ২ দিন school কামাই, নোট তুলে নেওয়া | নতুন ছাত্র, পুরো বই |

```bash
ceph -s
ceph pg stat
ceph pg dump pgs_brief 2>/dev/null | awk 'NR>1{print $2}' | sort | uniq -c | sort -rn     # কোন অবস্থায় কয়টা PG ⭐
```

`degraded` = কপি কম (ঝুঁকি)। `misplaced` = কপি পূর্ণ, শুধু জায়গা ভুল (ঝুঁকি নেই, ধীরে চলুক)।

---

## 28.2 mClock: client আর সারানোর মধ্যে ভাগ ⭐⭐

একটা ব্যাংকের তিন কাউন্টার: খদ্দের (client), জরুরি মেরামত (recovery), ঝাড়ু (scrub ইত্যাদি)। **mClock** ঠিক করে কে কতটা সময় পাবে।

```bash
ceph config get osd osd_mclock_profile
```

| Profile | Client-এর নিশ্চিত ভাগ | Recovery-র নিশ্চিত ভাগ | কবে |
|---|---|---|---|
| `balanced` (default) | ৫০% | ৫০% | স্বাভাবিক |
| `high_client_ops` | ৬০% | ৪০% | দিনের বেলা, VM ব্যস্ত |
| `high_recovery_ops` | ৩০% | ৭০% | রাতে, বা দ্বিতীয় disk মরার ভয় |

```bash
ceph config set osd osd_mclock_profile high_recovery_ops
# সেরে গেলে
ceph config rm osd osd_mclock_profile
```

### ফাঁদ: `osd_max_backfills` বদলায় না! ⭐

পুরনো blog বলে `osd_max_backfills 10` দিন। mClock থাকলে OSD চুপচাপ উপেক্ষা করে। Lab-এ:

```bash
ceph config set osd osd_max_backfills 3
ceph tell osd.0 config get osd_max_backfills
```

```
{
    "osd_max_backfills": "1"
}
```

সত্যিই বদলাতে:

```bash
ceph config set osd osd_mclock_override_recovery_settings true
ceph config set osd osd_max_backfills 3
ceph config set osd osd_recovery_max_active_hdd 5
```

কাজ শেষে দুটোই `ceph config rm osd ...`।

### mClock ভুল মেপেছে?

প্রতি OSD শুরুতে নিজের IOPS মেপে রাখে:

```bash
ceph config dump | grep osd_mclock_max_capacity_iops
```

একই model-এর disk-এ একজন ৮০,০০০ আর একজন ৩০০ হলে মাপ ভুল (তখন disk ব্যস্ত ছিল)। ঠিক করুন:

```bash
ceph config rm osd.7 osd_mclock_max_capacity_iops_ssd
ceph config set osd.7 osd_mclock_force_run_benchmark_on_init true
ceph orch daemon restart osd.7
ceph config rm osd.7 osd_mclock_force_run_benchmark_on_init
```

---

## 28.3 Recovery ধীর কেন? (ক্রম ধরে) ⭐

1. শুধু `misplaced`? তাড়া নেই। `ceph config set mgr target_max_misplaced_ratio 0.05` একসাথে কতটা নড়বে।
2. mClock profile দেখুন।
3. `ceph osd perf`-এ একটা OSD ৫০০ ms, বাকি ৫? সে-ই সবাইকে আটকাচ্ছে।
4. কোনো flag? `ceph osd dump | grep ^flags` → `norecover`, `nobackfill`।
5. `backfill_toofull`? গন্তব্য OSD ৯০%+ ভরা (Module 35)।
6. Network পূর্ণ? `iperf3`, `sar -n DEV 1`।

একটা PG-কে লাইনের আগে আনা:

```bash
ceph pg force-recovery 2.1a
ceph osd pool force-recovery vms
```

---

## 28.4 Scrub: data-র স্বাস্থ্য পরীক্ষা ⭐

| | কী মেলায় | কত ঘন (default) |
|---|---|---|
| **scrub** | নাম, মাপ, metadata | দিনে একবার |
| **deep-scrub** | প্রতিটা byte, checksum | সপ্তাহে একবার |

উপমা: দোকানের মাল গোনা, আর প্রতিটা প্যাকেট খুলে দেখা।

শুধু রাতে:

```bash
ceph config set osd osd_scrub_begin_hour 22
ceph config set osd osd_scrub_end_hour 6
```

⚠️ সময় কমালে শেষ হয় না: `PG_NOT_DEEP_SCRUBBED`। বড় HDD cluster-এ সীমা ঢিলা করুন:

```bash
ceph config set global osd_deep_scrub_interval 1209600       # ১৪ দিন
```

(এই সীমা MON/MGR-ও পড়ে, তাই `osd` নয়, `global`।)

হাতে:

```bash
ceph pg deep-scrub 2.1a
ceph pg dump pgs 2>/dev/null | grep -c scrubbing
```

⚠️ `noscrub` চিরকাল দিয়ে "গতি বাড়ানো" মানে ধোঁয়া-সংকেত খুলে ফেলা। পচা কপি ধরা পড়বে সেই দিন, যেদিন ভালো কপিটা মরবে।

---

## 28.5 Flag-এর তালিকা

```bash
ceph osd set noout
ceph osd dump | grep ^flags
```

| Flag | মানে |
|---|---|
| `noout` | down OSD-কে out কোরো না |
| `norebalance` | misplaced নাড়িও না, degraded সারাও ⭐ |
| `nobackfill` | backfill বন্ধ |
| `norecover` | recovery বন্ধ 🔴 ঝুঁকি থাকা অবস্থায় |
| `nodown` | OSD-কে down বোলো না (flapping-এর সাময়িক ব্যথানাশক) |
| `noup`, `noin` | উঠতে/ঢুকতে দিও না |
| `noscrub`, `nodeep-scrub` | পরীক্ষা বন্ধ |
| `pause` | **সব IO বন্ধ** 🔥 |

সব `ceph -s`-এ `OSDMAP_FLAGS` হিসেবে দেখায়।

---

## 🧪 অনুশীলন (mini-ceph)

1. ৫০০ MB data রাখুন, `svc kill osd.2`, ৩০ সেকেন্ড পরে start: **recovery**। তারপর `ceph osd out 2`: **backfill**। `pg dump`-এর state মেলান।
2. `osd_max_backfills`-এর ফাঁদ নিজে দেখুন।

---

[⬅ পূর্ববর্তী: রোজকার কাজ](27-day2-operations.md) | [Course home](README.md) | [পরবর্তী: Performance ➡](29-performance.md)
