# Module 19: CephFS Advanced: Multi-MDS, Subvolume, Layout, Client নিয়ন্ত্রণ

[⬅ পূর্ববর্তী: CephFS](18-cephfs-basics.md) | [Course home](README.md) | [পরবর্তী: RGW ➡](20-rgw-s3-basics.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 19.1 একটা MDS-এ না কুলালে ⭐

MDS মূলত **এক CPU core** ব্যবহার করে। একটা ৬৪-core server দিলেও লাভ নেই; লাগে দ্রুত core আর অনেক RAM।

আগে RAM:

```bash
ceph config set mds mds_cache_memory_limit 16G        # default 4G ⭐
```

আসল ব্যবহার এর দেড় গুণ পর্যন্ত যেতে পারে, server-এ জায়গা রাখুন।

তারপর একাধিক active MDS:

```bash
ceph fs set cephfs max_mds 2
ceph fs status
ceph fs set cephfs max_mds 1          # কমানো (upgrade-এর আগেও লাগে)
```

Active বাড়ালে standby-ও রাখুন: `placement count = active + 1` অন্তত।

### কোন folder কোন MDS: pin ⭐

নিজে ভাগাভাগি করতে দিলে MDS-রা folder নিয়ে টানাটানি করে। ভাগ বলে দেওয়া ভালো:

```bash
setfattr -n ceph.dir.pin -v 0 /mnt/fs/home
setfattr -n ceph.dir.pin -v 1 /mnt/fs/projects
setfattr -n ceph.dir.pin.distributed -v 1 /mnt/fs/users      # ভেতরের folder গুলো ছড়াও
```

### দ্রুত বদলি: standby-replay

```bash
ceph fs set cephfs allow_standby_replay true
```

বদলি MDS আগে থেকে পড়ে রাখে, বসতে সময় কম। দাম: তার RAM-ও active-এর সমান।

---

## 19.2 Subvolume: ভাড়াটিয়াদের আলাদা ঘর ⭐⭐

Kubernetes, OpenStack, NFS এগুলোই ব্যবহার করে:

```bash
ceph fs subvolumegroup create cephfs customers
ceph fs subvolume create cephfs acme --group_name customers --size 10737418240 --mode 770
ceph fs subvolume getpath cephfs acme --group_name customers
ceph fs subvolume info cephfs acme --group_name customers
ceph fs subvolume resize cephfs acme 21474836480 --group_name customers
```

Snapshot ও clone:

```bash
ceph fs subvolume snapshot create cephfs acme snap1 --group_name customers
ceph fs subvolume snapshot clone cephfs acme snap1 acme-test --group_name customers
ceph fs clone status cephfs acme-test
```

Clone এখানে **পুরো কপি**, RBD-র মতো তাৎক্ষণিক নয়।

---

## 19.3 File layout: কোন folder কোন disk-এ ⭐

```bash
ceph fs add_data_pool cephfs fs_nvme
setfattr -n ceph.dir.layout.pool -v fs_nvme /mnt/fs/database-dumps
getfattr -n ceph.dir.layout /mnt/fs/database-dumps
```

⚠️ শুধু **নতুন** file-এ কাজ করে। পুরনো file সরাতে নতুন করে কপি করুন:

```bash
cp -a big.iso big.iso.new && mv big.iso.new big.iso
```

---

## 19.4 Client-রা কী করছে?

```bash
ceph tell mds.cephfs:0 session ls | jq -r '.[] | [.id, .client_metadata.hostname, .num_caps, .state] | @tsv'
ceph fs perf stats | head -c 600
cephfs-top                             # top-এর মতো (cephfs-top package, mgr stats module)
```

(আমাদের lab-এর Ubuntu 20.2.0 package-এ `ceph tell mds.*` crash করে, lab-এ লিখুন `ceph daemon mds.node1 session ls`।)

**Caps** = MDS-এর দেওয়া অনুমতি: "এই file তুমি cache-এ রাখতে পারো"। একজন client লাখ লাখ caps আটকে রাখলে MDS-এর RAM শেষ।

### দুষ্ট client তাড়ানো (evict)

```bash
ceph tell mds.cephfs:0 client evict id=24123
```

⚠️ evict করলে client blocklist-এ যায়, তার mount নষ্ট হয়; ওই machine-এ আবার mount করতে হবে। শেষ অস্ত্র।

---

## 19.5 CephFS-এর সাধারণ সতর্কতা ⭐

| Health code | মানে | প্রথম কাজ |
|---|---|---|
| `MDS_CLIENT_LATE_RELEASE` | client caps ফেরত দিচ্ছে না | ঐ client-এর kernel পুরনো বা network খারাপ |
| `MDS_CLIENT_RECALL` | client অনেক cache ধরে আছে | backup বা `find /` চলছে? |
| `MDS_CLIENT_OLDEST_TID` | client পুরনো request নিশ্চিত করছে না | client restart |
| `MDS_CACHE_OVERSIZED` | cache সীমা ছাড়িয়েছে | RAM বাড়ান, active MDS বাড়ান |
| `MDS_TRIM` | journal জমছে | OSD ধীর? |
| `MDS_SLOW_METADATA_IO` | metadata pool ধীর | NVMe-তে নিন |
| `MDS_SLOW_REQUEST` | request আটকে | `dump_ops_in_flight` |
| `FS_DEGRADED` | কোনো rank নেই | standby আছে? |
| `MDS_ALL_DOWN` | সব MDS বন্ধ | MDS চালু করুন |

ঘরের ওষুধ (Module 38-এ বিস্তারিত)।

---

## 19.6 ভালো অভ্যাস

1. এক folder-এ লাখ লাখ file নয়; ভাগ করুন (`a1/`, `a2/`...)।
2. `ls` রঙ সহ প্রতিটা file-এ `stat` করে। বড় folder-এ `ls -U --color=never`।
3. `updatedb`/`locate`-এর তালিকা থেকে CephFS বাদ দিন (`/etc/updatedb.conf`-এর `PRUNEFS`-এ `ceph fuse.ceph-fuse`)। না হলে প্রতি রাতে ১০০ server একসাথে সব ঘাঁটবে।
4. একই file-এ অনেকে লিখলে ধীর হবেই, সেটা স্বাভাবিক।
5. Database CephFS-এ নয়, RBD-তে।

---

## 19.7 একাধিক filesystem ও server দূরে

```bash
ceph fs volume create archive
ceph fs ls
```

আলাদা filesystem মানে আলাদা MDS, আলাদা বিপদ। Team-দের আলাদা করতে subvolume-ই যথেষ্ট।

দূরের datacenter-এ কপি: `cephfs-mirror`, Module 32।

---

## 🧪 অনুশীলন (mini-ceph)

1. `max_mds 2` করে দুই folder দুই rank-এ pin করুন, `ceph fs status`-এ দেখুন।
2. Subvolume বানিয়ে, snapshot নিয়ে clone করুন।
3. `ceph fs fail labfs`, তারপর `ceph fs set labfs joinable true`। মাঝে mount-এর কী হলো?

---

[⬅ পূর্ববর্তী: CephFS](18-cephfs-basics.md) | [Course home](README.md) | [পরবর্তী: RGW ➡](20-rgw-s3-basics.md)
