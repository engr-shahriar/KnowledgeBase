# Module 18: CephFS: সবাই মিলে একটা Folder

[⬅ পূর্ববর্তী: RBD Advanced](17-rbd-advanced.md) | [Course home](README.md) | [পরবর্তী: CephFS Advanced ➡](19-cephfs-advanced.md)

**Level:** Intermediate · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 18.1 RBD আর CephFS-এর তফাত ⭐

| | RBD | CephFS |
|---|---|---|
| কী দেয় | একটা disk | একটা folder |
| একসাথে কতজন | ১ জন | **হাজার জন** |
| Filesystem | আপনি বানান (ext4) | তৈরিই আছে |
| ভালো | VM, database | shared file, home, ML data |

---

## 18.2 ভেতরে কী হয়?

```
        "photo.jpg কোথায়?"           "এই object গুলো দাও"
client ───────────────► MDS        client ───────────────► OSD
        ◄─────────────── (শুধু নাম-ঠিকানা)       ◄───────── (আসল data)
```

MDS = লাইব্রেরিয়ান। বইয়ের তালিকা জানে, বই নিজে বয় না। Data সরাসরি OSD থেকে।

দুটো pool:

| Pool | কী | কোথায় |
|---|---|---|
| metadata | নাম, মালিক, folder গঠন | **NVMe/SSD, ৩ কপি** ⭐ |
| data | file-এর ভেতর | HDD/EC চলবে |

⚠️ Metadata pool হারালে পুরো filesystem হারায়, data থাকলেও। ওখানে কিপটেমি নয়।

---

## 18.3 বানানো

**cephadm-এ এক command:**

```bash
ceph fs volume create cephfs --placement="label:mds count:2"
```

Pool, filesystem, MDS সব হয়ে যায়।

**হাতে (নিজের pool চাইলে):**

```bash
ceph osd pool create cephfs_meta
ceph osd pool create cephfs_data --bulk
ceph osd pool set cephfs_meta crush_rule fast          # SSD নিয়ম (Module 13)
ceph fs new cephfs cephfs_meta cephfs_data
ceph orch apply mds cephfs --placement="label:mds count:2"
```

⭐ EC চাইলে প্রথম data pool ৩ কপিতেই রাখুন (প্রতিটা file-এর একটা ছোট তথ্য সেখানে থাকে), EC-টা **দ্বিতীয়** data pool হিসেবে যোগ করুন (Module 14)।

```bash
ceph fs status
```

```
labfs - 0 clients
RANK  STATE    MDS      ACTIVITY     DNS    INOS   DIRS   CAPS
 0    active  node1  Reqs:    0 /s    10     13     12      0
STANDBY MDS
   node2
```

| শব্দ | মানে |
|---|---|
| `RANK 0 active` | কাজ করছে |
| `STANDBY` | বদলি, active মরলে বসে |
| `CAPS` | client-দের দেওয়া অনুমতি/cache কত |

⚠️ standby না থাকলে `MDS_INSUFFICIENT_STANDBY`। একটা অন্তত রাখুন।

---

## 18.4 User ও mount ⭐⭐

```bash
ceph fs authorize cephfs client.web / rw -o /etc/ceph/ceph.client.web.keyring
```

(command-এর ছাপানো key-ই keyring; `>` দিয়েও file-এ নিতে পারেন।)

**Kernel mount (দ্রুত, production)**:

```bash
sudo mkdir -p /mnt/cephfs
sudo mount -t ceph web@.cephfs=/ /mnt/cephfs
```

```
web @ . cephfs = /
│   │ │ │        └─ filesystem-এর ভেতরের কোন folder
│   │ │ └─ filesystem-এর নাম
│   │ └─ fsid (খালি রাখলে ceph.conf থেকে নেয়)
└─ client.web-এর ID
```

`ceph.conf` না থাকলে MON ও key নিজে দিন:

```bash
sudo mount -t ceph web@.cephfs=/ /mnt/cephfs -o mon_addr=192.168.50.11:6789/192.168.50.12:6789,secretfile=/etc/ceph/web.secret
```

`/etc/fstab`:

```
web@.cephfs=/  /mnt/cephfs  ceph  noatime,_netdev  0 0
```

`_netdev` = network আসার পরে mount করো।

**FUSE mount** (ধীর, কিন্তু kernel-এর উপর নির্ভর নেই, আমাদের lab-এ এটাই):

```bash
ceph-fuse --id admin /mnt/fs
df -h /mnt/fs
fusermount3 -u /mnt/fs
```

---

## 18.5 Quota: folder-এ সীমা ⭐

```bash
sudo setfattr -n ceph.quota.max_bytes -v 107374182400 /mnt/cephfs/team-a     # 100 GiB
sudo setfattr -n ceph.quota.max_files -v 1000000 /mnt/cephfs/team-a
getfattr -n ceph.quota.max_bytes /mnt/cephfs/team-a
sudo setfattr -n ceph.quota.max_bytes -v 0 /mnt/cephfs/team-a                # তুলে নেওয়া
```

ভরলে: `Disk quota exceeded`। 

⚠️ সীমা **আনুমানিক**। Client নিজে হিসাব রাখে, তাই থামার আগে একটু বেশি লেখা হয়ে যেতে পারে। Lab-এ ২০ MB সীমায় একটু বেশি ঢুকেছিল। আর quota বসাতে user-এর `p` অনুমতি লাগে: `ceph fs authorize cephfs client.boss / rwp`।

---

## 18.6 জাদুর command: folder-এর মাপ এক নিমেষে

`du -sh` লাখ file ঘেঁটে মিনিট লাগায়। CephFS আগে থেকেই জানে:

```bash
getfattr -n ceph.dir.rbytes /mnt/cephfs/team-a       # মোট byte
getfattr -n ceph.dir.rfiles /mnt/cephfs/team-a       # মোট file
getfattr -n ceph.dir.rctime /mnt/cephfs/team-a       # শেষ বদল
```

(মান কয়েক সেকেন্ড পিছিয়ে থাকতে পারে।)

---

## 18.7 Snapshot: `.snap` নামের গোপন folder ⭐

```bash
mkdir /mnt/cephfs/team-a/.snap/monday          # snapshot হয়ে গেল!
rm /mnt/cephfs/team-a/report.txt               # উফ
cp /mnt/cephfs/team-a/.snap/monday/report.txt /mnt/cephfs/team-a/
rmdir /mnt/cephfs/team-a/.snap/monday          # snapshot মোছা
```

Admin-কে ডাকার দরকার নেই, user নিজেই ফেরাতে পারে। `ls -a`-তে `.snap` দেখায় না, কিন্তু `cd .snap` চলে।

(User-এর `s` অনুমতি লাগে: `rws`।)

সময়সূচি:

```bash
ceph mgr module enable snap_schedule
ceph fs snap-schedule add / 1h
ceph fs snap-schedule retention add / h 24
ceph fs snap-schedule retention add / d 7
ceph fs snap-schedule status /
```

ঘণ্টায় একটা, শেষ ২৪টা ঘণ্টার আর ৭টা দিনের রাখো।

---

## 🧪 অনুশীলন (mini-ceph)

1. `ceph-fuse` দিয়ে node1 ও node2-তে mount করুন। একটায় file লিখে অন্যটায় পড়ুন।
2. Quota ২০ MB দিয়ে ৪০ MB লিখুন।
3. Snapshot নিয়ে file মুছে ফেরান।
4. `svc kill mds.node1`, তারপর `ceph fs status` বারবার। Standby কত সেকেন্ডে বসে? Mount কি টের পেল?

---

[⬅ পূর্ববর্তী: RBD Advanced](17-rbd-advanced.md) | [Course home](README.md) | [পরবর্তী: CephFS Advanced ➡](19-cephfs-advanced.md)
