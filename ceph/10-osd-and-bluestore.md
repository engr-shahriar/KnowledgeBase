# Module 10: OSD ও BlueStore: Disk-এর ভেতরের জগৎ

[⬅ পূর্ববর্তী: cephadm Orchestrator](09-orchestrator-hosts-specs.md) | [Course home](README.md) | [পরবর্তী: Pool ও Replication ➡](11-pools-and-replication.md)

**Level:** Intermediate · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 10.1 BlueStore কী? ⭐

আগে Ceph disk-এ XFS বানিয়ে তার উপর file রাখত: দোকানের ভেতরে আরেকটা দোকান। **BlueStore** সরাসরি খালি disk-এ লেখে।

তিনটা ভাগ:

| ভাগ | উপমা | কোথায় রাখা ভালো |
|---|---|---|
| **block** (data) | গুদামের তাক | বড় disk |
| **block.db** (RocksDB) | সূচিপত্র: কোন জিনিস কোন তাকে | SSD/NVMe |
| **block.wal** | দ্রুত নোট লেখার চিরকুট | DB-র সাথেই থাকে |

SSD/NVMe OSD-তে তিনটাই এক disk-এ, আলাদা করার লাভ নেই। HDD-তে DB আলাদা SSD-তে দিলে বড় লাভ।

বাড়তি উপহার: প্রতিটা block-এর **checksum**। Disk চুপচাপ ভুল data দিলে (bit rot) পড়ার সময়ই ধরা পড়ে, আর ভালো কপি থেকে সারানো হয়।

---

## 10.2 OSD বানানোর চার পথ

```bash
# ১. একটা disk
ceph orch daemon add osd ceph1:/dev/sdb

# ২. নিজে বলে দেওয়া: data, DB, ভাগ
ceph orch daemon add osd ceph1:data_devices=/dev/sdb,/dev/sdc,db_devices=/dev/nvme0n1

# ৩. সব খালি disk (সাবধান, Module 07)
ceph orch apply osd --all-available-devices --dry-run

# ৪. spec file ⭐
ceph orch apply -i osd-hdd-nvme.yaml --dry-run
```

---

## 10.3 OSD spec: production-এর পথ ⭐⭐

`labs/specs/osd-hdd-nvme.yaml`:

```yaml
service_type: osd
service_id: hdd-with-nvme-db
placement: {label: osd}
spec:
  data_devices:
    rotational: 1        # ঘোরে, মানে HDD
    size: '1T:'          # ১ TB বা বড়
  db_devices:
    rotational: 0        # SSD/NVMe
    size: '400G:'
  db_slots: 5            # প্রতি DB disk ৫ ভাগ
  encrypted: false
```

বাংলায়: "`osd` স্টিকারওয়ালা সব server-এ, সব HDD-তে OSD বানাও, আর তাদের সূচিপত্র রাখো NVMe-তে, প্রতি NVMe-তে ৫টা করে।"

### ছাঁকনি (filter)

| লেখা | মানে |
|---|---|
| `all: true` | সব খালি disk |
| `rotational: 1` / `0` | HDD / SSD |
| `size: '3.64T'` | ঠিক এই মাপ |
| `size: '1T:4T'` | ১ থেকে ৪ TB |
| `size: ':2T'` / `'2T:'` | সর্বোচ্চ / অন্তত |
| `model: MZ7L33T8` | এই model |
| `vendor: SAMSUNG` | এই কোম্পানি |
| `limit: 2` | প্রতি host সর্বোচ্চ ২টা |
| `paths: [/dev/sdb]` | নাম ধরে |

⚠️ **দুটো ফাঁদ:**

- Range-এ দশমিক চলে না। `'9.1T:15T'` লিখলে spec নেবে, কিন্তু OSD হবে **শূন্য**, আর `CEPHADM_APPLY_SPEC_FAIL: No filters applied`। লিখুন `'9T:15T'`।
- `model`, `size` মেলাতে ceph যা দেখে সেটাই লিখুন: `sudo cephadm shell ceph-volume inventory /dev/sdb`

### অন্যান্য

| Option | মানে |
|---|---|
| `encrypted: true` | LUKS। Disk ফেলে দিলেও data পড়া যাবে না ⭐ |
| `osds_per_device: 2` | এক NVMe-তে ২ OSD (খুব বড় NVMe-তে) |
| `block_db_size: 400G` | DB-র মাপ নিজে দেওয়া |
| `crush_device_class: nvme` | class নিজে বলা |

⭐ Spec বদলালে **পুরনো OSD বদলায় না**, শুধু নতুনগুলো। `encrypted: true` পরে যোগ করলে আগেরগুলো encrypted হবে না; একটা একটা করে replace করতে হবে।

---

## 10.4 Lab-এ OSD বানানো ও দেখা

```bash
svc add-osd 10G hdd
ceph osd tree
ceph osd metadata 0 | jq '{hostname, osd_objectstore, bluefs, device_ids, bluestore_bdev_type, osd_mclock_max_capacity_iops_ssd}'
```

### `ceph osd df tree`: সবচেয়ে কাজের টেবিল ⭐

```
ID  CLASS  WEIGHT   REWEIGHT  SIZE    RAW USE  DATA     OMAP     META    AVAIL   %USE  VAR   PGS  STATUS  TYPE NAME
 0    hdd  0.00980   1.00000  10 GiB   27 MiB  356 KiB   26 KiB  26 MiB  10 GiB  0.26  0.99    1      up  osd.0
 1    hdd  0.00980   1.00000  10 GiB   27 MiB  1.0 MiB   18 KiB  26 MiB  10 GiB  0.27  1.02    3      up  osd.1
MIN/MAX VAR: 0.99/1.02  STDDEV: 0.00
```

| Column | মানে |
|---|---|
| `WEIGHT` | CRUSH ওজন = মাপ, TiB-এ (10 GiB = 0.0098) |
| `REWEIGHT` | ০–১, সাময়িক সমন্বয় |
| `OMAP` / `META` | RocksDB-তে কত |
| `%USE` | কতটা ভরা ⭐ |
| `VAR` | গড়ের তুলনায়। ১.২ মানে ২০% বেশি ভরা |
| `PGS` | এই OSD-তে কয়টা PG (কয়েকটা pool মিলে ১০০–২০০ ভালো) |

---

## 10.5 RAM: `osd_memory_target`

প্রতি OSD default ৪ GB **লক্ষ্য** রাখে (কঠিন সীমা নয়, সাময়িক বেশি হতে পারে)।

```bash
ceph config get osd osd_memory_target
ceph config set osd osd_memory_target 6G
ceph orch ps --daemon-type osd           # MEM USE, MEM LIM column
ceph tell osd.0 heap stats               # আসল RAM
ceph tell osd.0 dump_mempools | jq .mempool.total
```

cephadm নিজে ঠিক করতে চাইলে (`osd_memory_target_autotune`, default চালু) server-এর RAM × ০.৭ ভাগ করে দেয়। VM-ও থাকলে ০.২ করুন (Module 07)।

⚠️ ২ GB-র নিচে নামাবেন না। Lab-এ আমরা ৮৯৬ MB দিয়েছি, শুধু শেখার জন্য।

---

## 10.6 BlueStore-এর ভেতর দেখার tool 🔍

⚠️ এগুলো OSD **থামিয়ে** চালাতে হয়।

```bash
svc stop osd.1
ceph-bluestore-tool show-label --path /var/lib/ceph/osd/ceph-1 | head
ceph-bluestore-tool fsck --path /var/lib/ceph/osd/ceph-1        # শেষে: fsck success
ceph-bluestore-tool bluefs-bdev-sizes --path /var/lib/ceph/osd/ceph-1
chown -R ceph:ceph /var/lib/ceph/osd/ceph-1
svc start osd.1
```

cephadm cluster-এ একই কাজ:

```bash
sudo ceph orch daemon stop osd.1
sudo cephadm shell --name osd.1 -- ceph-bluestore-tool fsck --path /var/lib/ceph/osd/ceph-1
sudo ceph orch daemon start osd.1
```

💡 lab-এ `chown` কেন? tool চালিয়েছি root হয়ে, OSD চলে `ceph` user হয়ে। মালিকানা না ফেরালে OSD চালু হবে না: `Permission denied`।

### DB উপচে পড়া (spillover)

DB-র SSD ভরে গেলে সূচিপত্র HDD-তে গড়ায়, ধীর হয়: `BLUEFS_SPILLOVER`।

```bash
ceph health detail | grep -A3 SPILLOVER
ceph tell osd.0 perf dump bluefs | jq '.bluefs | {db_total_bytes, db_used_bytes, slow_used_bytes}'
ceph tell osd.0 compact                  # প্রথম চেষ্টা: গোছানো
```

`slow_used_bytes` > 0 মানে গড়িয়েছে। বারবার হলে বড় DB লাগবে (`ceph-volume lvm migrate` / `new-db`, বা OSD নতুন করে)।

---

## 10.7 Disk-এর স্বাস্থ্য

```bash
ceph device ls                                   # কোন disk কোন OSD
ceph device ls-by-host ceph1
ceph device monitoring on
ceph device get-health-metrics SEAGATE_ST4000_ABC123
sudo smartctl -a /dev/sdb | grep -Ei 'realloc|pending|uncorrect|wear|percentage used'
```

`Reallocated` বা `Pending` **বাড়তে থাকলে** disk বিদায়ের পথে। মরার আগেই বদলান।

Tray-তে কোন disk, আলো জ্বালিয়ে চেনা (hardware সমর্থন করলে):

```bash
ceph device light on SEAGATE_ST4000_ABC123
```

---

## ✅ Checkpoint

1. NVMe-only server-এ DB আলাদা করবেন? (না)
2. Spec-এ `encrypted: true` যোগ করলেন। আগের ২০টা OSD কি encrypted? (না)
3. `VAR 1.35` মানে? (গড়ের চেয়ে ৩৫% বেশি ভরা; balancer দেখুন, Module 12)

---

[⬅ পূর্ববর্তী: cephadm Orchestrator](09-orchestrator-hosts-specs.md) | [Course home](README.md) | [পরবর্তী: Pool ও Replication ➡](11-pools-and-replication.md)
