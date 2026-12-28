# Module 36: Troubleshooting: PG আটকে গেছে, নষ্ট বা হারানো Object

[⬅ পূর্ববর্তী: Troubleshooting](35-troubleshooting-osd-disk.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](37-troubleshooting-mon-mgr.md)

**Level:** Expert ⭐⭐⭐ · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph; সব ঘটনা lab-এ ঘটিয়ে সারানো)

---

## 36.1 PG-র অবস্থা পড়া

| অবস্থা | IO | মানে |
|---|---|---|
| `active+clean` | ✅ | সব ঠিক |
| `active+undersized+degraded` | ✅ | কপি কম, চলছে |
| `active+remapped+backfilling` | ✅ | সরছে |
| `active+clean+inconsistent` | ✅ | কপিতে অমিল |
| `undersized+degraded+peered` | ❌ | জীবিত কপি < `min_size` |
| `down` | ❌ 🔥 | এমন একটা OSD নেই যার কাছে নতুন লেখা থাকতে পারে |
| `incomplete` | ❌ 🔥 | কারো কাছেই পুরো ইতিহাস নেই |
| `stale` | ❌ 🔥 | PG-র সব OSD-ই নেই |
| `recovery_unfound` | আংশিক 🔥 | কোনো object-এর নতুন কপি পাওয়া যাচ্ছে না |
| `peering` / `activating` অনেকক্ষণ | ❌ | network, বা PG/OSD সীমা ছাড়িয়েছে |

```bash
ceph pg dump_stuck inactive
ceph pg dump_stuck unclean
ceph pg ls inconsistent
```

---

## 36.2 `ceph pg query`: PG-কে জেরা করা ⭐⭐

```bash
ceph pg 2.1a query | jq '{state, up, acting, blocked: .recovery_state[0]}'
```

খুঁজুন:

| Field | মানে |
|---|---|
| `blocked_by` | কোন OSD-র অপেক্ষা |
| `down_osds_we_would_probe` ⭐ | এই OSD-রা ফিরলেই সমাধান |
| `peering_blocked_by` | "এই OSD-কে ফেরাও, না হয় lost বলো" |
| `might_have_unfound` | হারানো object এদের কাছে থাকতে পারে |

---

## 36.3 কেস ১: `undersized+peered`, IO বন্ধ

Lab-এ দুটো host বন্ধ:

```bash
docker stop node3 node4
ceph -s
timeout 5 rados -p p1 put x /etc/hosts; echo $?        # 124, ঝুলে
docker start node3 node4
```

ওষুধ: OSD ফেরান। সেটা একদমই না পারলে, আর একটাই কপি বেঁচে থাকলে, **শেষ উপায়** সাময়িক `min_size 1`, শুধু সেরে ওঠা পর্যন্ত:

```bash
ceph osd pool set p1 min_size 1
# recovery শেষ
ceph osd pool set p1 min_size 2
```

---

## 36.4 কেস ২: `inconsistent`, পচা কপি ⭐⭐

```
HEALTH_ERR 1 scrub errors; Possible data damage: 1 pg inconsistent
    pg 8.3 is active+clean+inconsistent, acting [1,6,3]
```

কে ভুল?

```bash
ceph pg ls inconsistent
rados list-inconsistent-obj 8.3 --format=json-pretty | jq '.inconsistents[] | {object: .object.name, union_shard_errors, shards: [.shards[] | {osd, errors, size}]}'
```

Lab-এ আমরা একটা কপি নষ্ট করেছিলাম:

```
"errors": ["data_digest_mismatch","size_mismatch"]
"shards": [{"osd":1, "errors":["data_digest_mismatch_info","size_mismatch_info"]}, {"osd":3,"errors":[]}, {"osd":6,"errors":[]}]
```

osd.1 একা ভুল। সারানো:

```bash
ceph pg repair 8.3
ceph -w                        # "repair ... 1 fixed"
```

⚠️ `repair` চালানোর আগে দেখুন **কে** ভুল, আর তার disk (`dmesg`, SMART)। একই OSD বারবার এলে repair নয়, disk বদল। `list-inconsistent-obj` খালি দেখালে আগে `ceph pg deep-scrub 8.3`।

---

## 36.5 কেস ৩: `down`, "peering is blocked due to down osds" 🔥

কী ঘটেছিল (size 2, min_size 1 দিয়ে lab-এ):

```
১. OSD A ও B দুজনের কাছেই data
২. A মরল। B একা লেখা নিল (নতুন data শুধু B-তে!)
৩. B মরল। A ফিরল।
৪. A বলে: "আমি পুরনো। B-র কাছে নতুন কিছু ছিল। আমি চালু হব না।" → down
```

Ceph ঠিকই করছে। **সমাধান: B-কে ফেরান।** যেভাবেই হোক: restart, disk অন্য server-এ লাগানো, ddrescue দিয়ে disk clone, বা B-র disk থেকে PG export করে অন্য OSD-তে import:

```bash
# B-র disk পড়া যায়, কিন্তু OSD চালু হয় না:
ceph-objectstore-tool --data-path /var/lib/ceph/osd/ceph-B --pgid 9.4 --op export --file /tmp/9.4.export
# অন্য একটা থামানো OSD-তে (যেখানে এই PG নেই):
ceph-objectstore-tool --data-path /var/lib/ceph/osd/ceph-C --op import --file /tmp/9.4.export
chown -R ceph:ceph /var/lib/ceph/osd/ceph-C            # তারপর C চালু
```

⭐ এই export/import-ই বহু cluster বাঁচিয়েছে।

B সত্যিই ছাই হয়ে গেলে, **data হারানো মেনে নিয়ে**:

```bash
ceph osd lost 5 --yes-i-really-mean-it                  # 🔴 B-র নতুন লেখা চিরতরে শেষ
```

---

## 36.6 কেস ৪: `unfound` 🔥

```
HEALTH_ERR 1/3 objects unfound; pg 9.4 is active+recovery_unfound+degraded, 1 unfound
```

"জানি এই object-এর নতুন version আছে, কিন্তু কারো কাছে পাচ্ছি না।"

```bash
ceph pg 9.4 list_unfound
ceph pg 9.4 query | jq '.recovery_state[0].might_have_unfound'
```

১. তালিকার down OSD-দের ফেরান। ৯০% ক্ষেত্রে এখানেই শেষ।

২. সব চেষ্টা শেষে:

```bash
ceph pg 9.4 mark_unfound_lost revert      # আগের version-এ ফেরত
ceph pg 9.4 mark_unfound_lost delete      # ভুলে যাও (EC pool-এ শুধু এটাই)
```

Lab-এ প্রথমে মানা করেছিল: `pg has 1 unfound objects but we haven't probed all sources, not marking lost`। Ceph নিজেই বলছে "আগে সবাইকে জিজ্ঞেস করো"।

আর `revert`-এর পরে object-এ ছিল **"old"**, যদিও client-কে "new" লেখার সফল উত্তর দেওয়া হয়েছিল। **এটাই `min_size=1`-এর দাম।** নিশ্চিত-করা write উধাও।

`revert`/`delete`-এর আগে তালিকাটা রাখুন, কোন VM/file ক্ষতিগ্রস্ত জানতে:

```bash
rados -p vms ls | head -2                 # rbd_data.PREFIX... → rbd info দিয়ে কোন image
```

---

## 36.7 কেস ৫: `incomplete`

কোনো জীবিত OSD-তে পুরো ইতিহাস নেই। ক্রম: (১) সব পুরনো OSD/disk ফেরান; (২) export/import (36.5); (৩) EC pool-এ `min_size` বেশি হলে সাময়িক k; (৪) সবচেয়ে ভালো কপিওয়ালা OSD-তে `ceph-objectstore-tool --op mark-complete`, যা মানে "এটাকেই সত্যি ধরো" 🔴। (৪)-এর আগে export করে রাখুন, আর সম্ভব হলে `ceph-users`-এ জিজ্ঞেস করুন।

PG একেবারেই গেলে খালি নতুন PG: `ceph osd force-create-pg 9.4 --yes-i-really-mean-it` 🔴 ওই PG-র সব data শেষ।

---

## 36.8 কেস ৬: `activating`/`peering`-এ আটকে, কোনো OSD down নয়

- **PG/OSD সীমা** (নতুন OSD যোগ বা অনেক OSD হারানোর পর) ⭐: `ceph config set global mon_max_pg_per_osd 500`
- **MTU**: ছোট message যায়, বড় যায় না (Module 26)
- `acting`-এ `2147483647`/`NONE`: CRUSH যথেষ্ট host পাচ্ছে না (Module 13)
- একটা OSD গোলমেলে: `ceph osd down 4` (শুধু আবার peering করায়, নিরাপদ) ⭐

---

## 36.9 এক টেবিলে

| লক্ষণ | প্রথম | কখনো প্রথমে নয় |
|---|---|---|
| peered/undersized | OSD ফেরাও | min_size 1 |
| inconsistent | `list-inconsistent-obj`, তারপর repair | চোখ বুজে repair |
| down | যাকে খুঁজছে তাকে ফেরাও | `osd lost` |
| unfound | `might_have_unfound`-দের ফেরাও | `mark_unfound_lost` |
| incomplete | export/import | `force-create-pg` |

---

## 🧪 অনুশীলন (শুধু mini-ceph!)

**inconsistent নিজে ঘটান:**

```bash
ceph osd pool create p1 32; echo hello | rados -p p1 put obj7 -
ceph osd map p1 obj7                          # ধরুন [1,6,3]; osd.1 কোন node-এ? ceph osd find 1
# ওই node-এ:
svc stop osd.1
echo BAD | ceph-objectstore-tool --data-path /var/lib/ceph/osd/ceph-1 --pgid 8.3 obj7 set-bytes
chown -R ceph:ceph /var/lib/ceph/osd/ceph-1; svc start osd.1
ceph pg deep-scrub 8.3
```

(PG নম্বর আপনার `ceph osd map` থেকে নিন।) এবার 36.4 দিয়ে সারান।

---

[⬅ পূর্ববর্তী: Troubleshooting](35-troubleshooting-osd-disk.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](37-troubleshooting-mon-mgr.md)
