# Module 31: Upgrade: চলন্ত গাড়ির চাকা বদল

[⬅ পূর্ববর্তী: Security](30-security.md) | [Course home](README.md) | [পরবর্তী: Backup ও Disaster Recovery ➡](32-backup-and-disaster-recovery.md)

**Level:** Advanced ⭐ · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** VM cluster (ডকুমেন্ট থেকে)

---

## 31.1 দুই রকম

| | উদাহরণ | ঝুঁকি |
|---|---|---|
| **Point release** | 20.2.4 → 20.2.6 | কম, নিয়মিত করুন |
| **Major** | 19.2 Squid → 20.2 Tentacle | পরিকল্পনা লাগে |

নিয়ম:
- একবারে সর্বোচ্চ **দুই** major লাফ (Reef → Tentacle ✅, Quincy → Tentacle ❌)।
- 🔥 **পেছনে ফেরা যায় না।** Major upgrade-এর পর downgrade নেই।
- `.0` release production-এ নয়; `.1`/`.2`-এর জন্য অপেক্ষা।

ডিসেম্বর ২০২৬-এ: Squid-এর শেষ সময় এসে গেছে। Squid-এ থাকলে Tentacle-এ যাওয়াই এখন কাজ। Reef EOL হয়েছে মার্চে।

---

## 31.2 আগের checklist ⭐⭐

```bash
ceph -s                                   # HEALTH_OK, সব active+clean
ceph versions                             # সবাই একই version-এ?
ceph osd dump | grep -E 'require_osd_release|^flags'
ceph crash ls-new
ceph df                                   # ৭৫%-এর কম
ceph features                             # পুরনো client আছে?
```

- [ ] নতুন version-এর **release notes "Upgrade notes" অংশ** পুরোটা পড়েছেন
- [ ] Host OS ও podman সমর্থিত (🆕 Umbrella: x86-64-v3 CPU, Python 3.9+)
- [ ] MON backup নিয়েছেন (Module 32)
- [ ] সব host online; একটাও offline থাকলে থেমে যাবে
- [ ] Lab-এ একবার মহড়া
- [ ] MGR দুটো আছে, standby সহ
- [ ] Client-দের সময় জানানো

CPU পরীক্ষা: `/lib64/ld-linux-x86-64.so.2 --help | grep v3` → `x86-64-v3 (supported, searched)`।

---

## 31.3 cephadm দিয়ে ⭐⭐

```bash
ceph osd pool set noautoscale                       # চলার সময় PG না নড়ুক
ceph orch upgrade check --ceph-version 20.2.6       # কী কী বদলাবে, শুধু দেখা
ceph orch upgrade start --ceph-version 20.2.6
ceph orch upgrade status
ceph -W cephadm                                     # সরাসরি দেখা
```

Docker ব্যবহার করলে পুরো নাম: `--image quay.io/ceph/ceph:v20.2.6`।

ক্রম নিজেই মানে: **MGR → MON → crash → OSD → MDS → RGW → বাকি**। প্রতিটা OSD-র আগে `ok-to-stop` দেখে, তাই IO থামে না।

| Command | কাজ |
|---|---|
| `ceph orch upgrade pause` | থামো, ভাবি |
| `ceph orch upgrade resume` | চলো |
| `ceph orch upgrade stop` | বাতিল (যা হয়ে গেছে তা নতুনই থাকবে) |

ভাগে ভাগে (বড় cluster):

```bash
ceph orch upgrade start --ceph-version 20.2.6 --daemon-types mgr,mon
ceph orch upgrade start --ceph-version 20.2.6 --daemon-types osd --hosts ceph1,ceph2
ceph orch upgrade start --ceph-version 20.2.6 --daemon-types osd --limit 5
```

🆕 Umbrella: rack ধরে, `--crush_bucket_type rack`।

শেষে:

```bash
ceph versions                                       # একটাই version
ceph osd require-osd-release tentacle               # সাধারণত cephadm নিজে করে, মিলিয়ে দেখুন
ceph osd pool unset noautoscale
```

তারপর host-এর `ceph-common`, আর client-রা।

---

## 31.4 cephadm ছাড়া (Proxmox / manual)

ক্রম নিজে মানতে হবে:

```bash
ceph osd set noout
# ১. সব node-এ repository বদলে package upgrade (daemon পুরনোটাই চলে)
# ২. একে একে, প্রতিবার quorum দেখে:
sudo systemctl restart ceph-mon.target
ceph mon dump | grep min_mon_release
# ৩.
sudo systemctl restart ceph-mgr.target
# ৪. এক node-এর সব OSD, তারপর active+clean অপেক্ষা, তারপর পরের node
sudo systemctl restart ceph-osd.target
ceph osd require-osd-release tentacle
# ৫. MDS: আগে max_mds 1, standby বন্ধ, active restart, তারপর ফেরত
# ৬. RGW
ceph osd unset noout
```

Proxmox-এ নিজের wiki পাতা ধরে চলুন: "Ceph Squid to Tentacle" (PVE 9.2 বা নতুন লাগে)।

---

## 31.5 আটকে গেলে ⭐

```bash
ceph orch upgrade status
ceph health detail
ceph orch ps | grep -v running
ceph log last 50 info cephadm
```

| Health code | কারণ ও ওষুধ |
|---|---|
| `UPGRADE_NO_STANDBY_MGR` | দ্বিতীয় MGR দিন: `ceph orch apply mgr 2` |
| `UPGRADE_FAILED_PULL` | host থেকে quay.io-তে পৌঁছায় না; `podman pull` হাতে করে দেখুন |
| `UPGRADE_REDEPLOY_DAEMON` | একটা daemon ওঠেনি; তার log |
| `UPGRADE_OFFLINE_HOST` | host-এ SSH হচ্ছে না |
| `UPGRADE_BAD_TARGET_VERSION` | version ভুল বা লাফ বেশি বড় |
| কোনো ভুল নেই, নড়ছেও না | `ok-to-stop` কোনো OSD-তে "না" বলছে: PG clean নয়, বা কোনো pool `size=min_size`। অথবা `ceph mgr fail` দিয়ে MGR-কে ঝাঁকুনি |

ঠিক করে: `ceph orch upgrade resume`।

---

## 31.6 Upgrade-এর পরে যা বদলায়

**Tentacle-এ এলে:** `restful` ও `zabbix` module নেই; নতুন EC pool-এর plugin `isa`; পুরনো EC pool-এ FastEC চাইলে নিজে চালু করুন (ফেরত নেই)।

**🆕 Umbrella-য় গেলে:** প্রতি OSD-তে PG লক্ষ্য ১০০ → ২০০, তাই autoscaler PG বাড়াবে, data নড়বে। আগে থেকে Tentacle-এই ২০০ করে নিন, বা `noautoscale` রেখে সুবিধামতো সময়ে তুলুন। `shec`, `clay` plugin-এ সতর্কতা আসবে।

**20.2.4+/19.2.6+-এ এলে:** `AUTH_INSECURE_...` সতর্কতা আসবে। Cluster ভাঙেনি; Module 15.6 ধরে key বদলান।

💡 upgrade-এর পরদিন OSD প্রথমবার চালুতে ধীর হলে সাধারণত ভেতরের format বদলাচ্ছে, অপেক্ষা করুন।

---

## ✅ Checkpoint

1. Upgrade মাঝপথে, অর্ধেক OSD নতুন। একটা host মরল। কী করবেন?
2. "20.2 ভালো লাগছে না, 19.2-তে ফিরি।" উত্তর?

<details><summary>উত্তর</summary>

1. `pause`। মিশ্র version কিছুদিন চলতে পারে। Host ফেরান বা সরান, `HEALTH_OK`, তারপর `resume`।
2. যায় না। সমস্যাটা কী বের করে সমাধান, বা পরের point release।

</details>

---

[⬅ পূর্ববর্তী: Security](30-security.md) | [Course home](README.md) | [পরবর্তী: Backup ও Disaster Recovery ➡](32-backup-and-disaster-recovery.md)
