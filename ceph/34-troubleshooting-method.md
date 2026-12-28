# Module 34: Troubleshooting-এর পদ্ধতি ও Health Code অভিধান

[⬅ পূর্ববর্তী: হাতে বানানো Cluster](33-manual-deployment.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](35-troubleshooting-osd-disk.md)

**Level:** Advanced ⭐⭐ · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 34.1 প্রথম নিয়ম: ক্ষতি বাড়াবেন না 🔥

Ceph নিজে সারে। বেশির ভাগ বড় data-loss ঘটেছে সমস্যা থেকে নয়, **তাড়াহুড়োর "সমাধান" থেকে**।

যা কখনো প্রথমে করবেন না:

- ❌ `ceph osd purge` / `zap`, যতক্ষণ PG `down` বা `unfound`
- ❌ `ceph osd lost`, `mark_unfound_lost`, `--force`, `--yes-i-really-mean-it`
- ❌ সব OSD একসাথে restart
- ❌ `ceph-bluestore-tool repair` না বুঝে
- ❌ মরা মনে হওয়া disk ফেলে দেওয়া। **শেষ পর্যন্ত রেখে দিন**, ওতেই হয়তো একমাত্র কপি।

---

## 34.2 ছয় ধাপ ⭐⭐

```
১. দেখা    ceph -s, ceph health detail
২. প্রশ্ন   data ঝুঁকিতে? IO আটকে? নাকি শুধু সতর্কতা?
৩. বদল     কী বদলেছিল? (audit log, নতুন server, switch, update)
৪. মিল     অসুস্থরা কি একই host / rack / disk model / switch-এ?
৫. একটা    একবারে একটাই বদল, তারপর দেখা
৬. লেখা    সময়, command, ফল
```

### জরুরি বিভাগের বাছাই

| দেখলে | জরুরি? |
|---|---|
| `inactive`, `down`, `incomplete`, `unfound`, `OSD_FULL`, `ceph -s` ঝুলে | 🔥 এখনই |
| `inconsistent`, `OSD_NEARFULL`, `MON_DOWN` | আজ, ঘণ্টার মধ্যে |
| `degraded`, কিন্তু recovery চলছে | নজর রাখুন |
| `misplaced`, `not scrubbed`, `RECENT_CRASH` | সময়মতো |

---

## 34.3 প্রথম ৫ মিনিটের script ⭐

```bash
ceph -s
ceph health detail | head -40
ceph osd tree down                                   # মরারা একই host-এ?
ceph osd df tree | sort -k17 -n | tail -5            # কে ভরা?
ceph pg dump_stuck inactive 2>/dev/null | head
ceph osd perf | sort -k2 -n | tail -5
ceph crash ls-new
ceph osd dump | grep -E '^flags|full_ratio'
ceph log last 30
ceph log last 20 info audit                          # কে কী করেছে ⭐
```

`ceph -s` উত্তর না দিলে সরাসরি Module 37।

### মিল খোঁজা

```bash
ceph osd tree down                      # সব এক host → server/NIC/power
ceph osd metadata | jq -r '.[] | [.id, .hostname, .device_ids] | @tsv'     # একই model?
ceph versions                           # আধা-upgrade?
```

---

## 34.4 Health code অভিধান ⭐⭐

`ceph health detail`-এর code ধরে খুঁজুন।

### MON / MGR

| Code | মানে | প্রথম কাজ | Module |
|---|---|---|---|
| `MON_DOWN` | একটা MON quorum-এ নেই | ওই host, disk, ঘড়ি | 37 |
| `MON_CLOCK_SKEW` | ঘড়ির ফারাক | `chronyc tracking` | 06 |
| `MON_DISK_LOW` / `MON_DISK_CRIT` | MON-এর disk ভরছে | log মুছুন | 37 |
| `MON_DISK_BIG` | MON database বড় | PG clean করুন, `ceph tell mon.X compact` | 37 |
| `MGR_DOWN` | কোনো active MGR নেই | MGR চালু | 37 |
| `MGR_MODULE_ERROR` | একটা module crash | `ceph mgr fail`; `health detail` | 37 |
| `MGR_MODULE_DEPENDENCY` | Python library নেই | module বন্ধ বা package | 37 |
| `MON_MSGR2_NOT_ENABLED` | পুরনো protocol | `ceph mon enable-msgr2` | |
| `AUTH_INSECURE_GLOBAL_ID_RECLAIM_ALLOWED` | পুরনো client-এর জন্য খোলা দরজা | সব client নতুন হলে `auth_allow_insecure_global_id_reclaim false` | 30 |
| `AUTH_INSECURE_CLIENT_KEY_TYPE` ইত্যাদি | key পুরনো ধরনের | aes256k পরিকল্পনা | 15 |

### OSD

| Code | মানে | প্রথম কাজ | Module |
|---|---|---|---|
| `OSD_DOWN`, `OSD_HOST_DOWN` | OSD/server নেই | log, dmesg | 35 |
| `OSD_NEARFULL` (৮৫%) | ভরে আসছে | balancer, জায়গা | 35 |
| `OSD_BACKFILLFULL` (৯০%) | নতুন কপি নিচ্ছে না | জায়গা | 35 |
| `OSD_FULL` (৯৫%) | **write বন্ধ** 🔥 | Module 35.5 | 35 |
| `OSDMAP_FLAGS` | কেউ `noout` ইত্যাদি দিয়েছে | `unset` | 28 |
| `OSD_FLAGS` | host-ভিত্তিক flag | `unset-group` | 27 |
| `OSD_SCRUB_ERRORS`, `PG_DAMAGED` | কপি মেলে না | `list-inconsistent-obj` | 36 |
| `OSD_TOO_MANY_REPAIRS` | একই OSD বারবার ভুল | **disk বদলান** | 35 |
| `BLUEFS_SPILLOVER` | DB উপচে পড়ছে | compact, বড় DB | 10 |
| `BLUESTORE_SLOW_OP_ALERT` | disk ধীর | SMART, latency | 35 |
| `DB_DEVICE_STALLED_READ_ALERT` | DB disk থমকাচ্ছে | ঐ disk | 35 |
| `DEVICE_HEALTH` | disk মরবে বলে ধারণা | বদলের পরিকল্পনা | 27 |
| `OSD_SLOW_PING_TIME_FRONT/BACK` | network ধীর | MTU, switch | 38 |
| `OLD_CRUSH_TUNABLES` | পুরনো নিয়ম | client দেখে `tunables optimal` (data নড়বে) | 13 |

### PG / Pool

| Code | মানে | প্রথম কাজ | Module |
|---|---|---|---|
| `PG_AVAILABILITY` | কিছু PG inactive 🔥 | কোন OSD নেই? | 36 |
| `PG_DEGRADED` | কপি কম | recovery চলছে? | 28 |
| `PG_BACKFILL_FULL`, `PG_RECOVERY_FULL` | জায়গার অভাবে সারছে না | জায়গা | 35 |
| `OBJECT_UNFOUND` | object-এর খোঁজ নেই 🔥 | মরা OSD ফেরান | 36 |
| `OBJECT_MISPLACED` | জায়গা বদলাচ্ছে | অপেক্ষা | 28 |
| `SLOW_OPS` | request ৩০+ সেকেন্ড আটকে | `dump_ops_in_flight` | 26 |
| `POOL_FULL` | quota বা cluster ভরা | quota | 11 |
| `POOL_NO_REDUNDANCY` | size 1 🔥 | `size 3` | 11 |
| `POOL_APP_NOT_ENABLED` | app লেবেল নেই | `application enable` | 11 |
| `POOL_TOO_FEW_PGS`, `TOO_MANY_PGS` | PG সংখ্যা | autoscaler | 12 |
| `LARGE_OMAP_OBJECTS` | S3 index বড় | reshard | 21 |
| `PG_NOT_SCRUBBED`, `PG_NOT_DEEP_SCRUBBED` | পরীক্ষা পিছিয়ে | সময়সূচি | 28 |
| `CACHE_POOL_NEAR_FULL` | cache tier (বাতিলের পথে) | সরিয়ে ফেলুন | |

### CephFS, cephadm, অন্যান্য

| Code | Module |
|---|---|
| `MDS_*`, `FS_*` | 19, 38 |
| `CEPHADM_*` | 09, 38 |
| `UPGRADE_*` | 31 |
| `RECENT_CRASH` | 26 |
| `TELEMETRY_CHANGED` | `ceph telemetry on` বা `off` |

সব code-এর পুরো তালিকা: https://docs.ceph.com/en/latest/rados/operations/health-checks/

---

## 34.5 একটা সতর্কতা চুপ করানো

```bash
ceph health mute PG_NOT_DEEP_SCRUBBED 1w
ceph health unmute PG_NOT_DEEP_SCRUBBED
```

অবস্থা আরও খারাপ হলে mute নিজেই ভাঙে (`--sticky` না দিলে)। Mute মানে সমাধান নয়, "জানি, পরে দেখছি"।

---

## 34.6 সমাধানের পরে

পাঁচ লাইন লিখুন: কী দেখলাম, আসল কারণ, কী করলাম, কত সময়, আবার না হওয়ার জন্য কী। ছয় মাস পরে এই পাঁচ লাইন সোনা।

---

## 🧪 অনুশীলন: "কেস ফাইল" (mini-ceph)

বন্ধুকে বলুন চুপিচুপি একটা চালাতে, আপনি শুধু 34.3 দিয়ে বের করুন:

1. `svc kill osd.4`
2. `ceph osd set norecover`
3. `ceph osd pool set-quota test max_objects 1`
4. `ceph osd crush reweight osd.1 0`
5. `docker pause node3`

---

[⬅ পূর্ববর্তী: হাতে বানানো Cluster](33-manual-deployment.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](35-troubleshooting-osd-disk.md)
