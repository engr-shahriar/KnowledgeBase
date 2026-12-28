# Module 17: RBD Advanced: Snapshot, Clone, Backup, Encryption

[⬅ পূর্ববর্তী: RBD](16-rbd-basics.md) | [Course home](README.md) | [পরবর্তী: CephFS ➡](18-cephfs-basics.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 17.1 Snapshot ⭐

```bash
rbd snap create vms/web01@before-update
rbd snap ls vms/web01
rbd du vms/web01
```

Snapshot বানাতে এক সেকেন্ড, শুরুতে জায়গা শূন্য। পরে যেটুকু **বদলায়**, পুরনো কপিটুকু জমে।

ফেরত যাওয়া:

```bash
# VM বন্ধ করুন বা umount করুন ⚠️
rbd snap rollback vms/web01@before-update
```

⚠️ তিনটা কথা:

1. Rollback-এর পরে snapshot-এর পরের সব লেখা **চলে যায়**।
2. বড় image-এ rollback ধীর (সব টুকরো কপি)। দ্রুত পথ: snapshot থেকে clone (নিচে)।
3. চলন্ত VM-এর snapshot "হঠাৎ বিদ্যুৎ গেল"-র মতো। Database থাকলে আগে `fsfreeze -f /data`, snapshot, `fsfreeze -u /data`; বা QEMU guest agent।

⭐ **Snapshot backup নয়।** Pool মুছলে বা cluster মরলে snapshot-ও যায়।

---

## 17.2 Clone: এক template থেকে ১০০ VM ⭐⭐

```bash
rbd snap create vms/ubuntu-tpl@v1
rbd snap protect vms/ubuntu-tpl@v1        # এই snapshot মোছা নিষেধ
rbd clone vms/ubuntu-tpl@v1 vms/vm-101
rbd clone vms/ubuntu-tpl@v1 vms/vm-102
rbd children vms/ubuntu-tpl@v1
rbd info vms/vm-101 | grep parent
```

```
	parent: vms/ubuntu-tpl@v1
```

Clone সেকেন্ডে হয়, শুধু **বদলটুকু** নিজের কাছে রাখে। উপমা: সবাই একই বই পড়ছে, নিজের নোট আলাদা খাতায়।

বাবা থেকে আলাদা করতে:

```bash
rbd flatten vms/vm-101                    # সব কপি করে স্বাধীন হয়
rbd snap unprotect vms/ubuntu-tpl@v1      # কোনো সন্তান থাকলে হবে না
```

💡 নতুন clone format (v2) চালালে `protect` লাগে না: `ceph osd set-require-min-compat-client mimic` দেওয়া থাকলেই v2। তখন মোছা snapshot trash-এ থেকে যায় যতক্ষণ সন্তান আছে।

---

## 17.3 Backup: export ও incremental ⭐⭐

প্রথম দিন পুরোটা:

```bash
rbd snap create vms/web01@day1
rbd export vms/web01@day1 - | zstd > /backup/web01-day1.img.zst
```

পরের দিন শুধু বদল:

```bash
rbd snap create vms/web01@day2
rbd export-diff --from-snap day1 vms/web01@day2 - | zstd > /backup/web01-day2.diff.zst
rbd snap rm vms/web01@day1                # day2 রাখতে হবে, পরের বারের জন্য
```

ফেরত আনা:

```bash
zstd -dc /backup/web01-day1.img.zst | rbd import - restore/web01
rbd snap create restore/web01@day1        # diff এটা খোঁজে ⚠️
zstd -dc /backup/web01-day2.diff.zst | rbd import-diff - restore/web01
```

সরাসরি অন্য cluster-এ:

```bash
rbd export-diff --from-snap day1 vms/web01@day2 - | \
  ssh backup-node rbd import-diff - backup/web01
```

পুরো pool-এর জন্য হাতে লেখা script-এর বদলে তৈরি জিনিস নিন: Proxmox Backup Server, `backy2`-র উত্তরসূরি **Benji**, Kubernetes-এ Velero। আর restore **মাসে একবার করে দেখুন**; না করা backup শুধু আশা।

---

## 17.4 Snapshot-এর সময়সূচি

```bash
rbd mirror snapshot schedule add --pool vms --image web01 1h
```

এটা mirroring-এর জন্য (Module 32)। সাধারণ snapshot-এর schedule RBD-তে নিজে থেকে নেই: cron, Proxmox বা Kubernetes `VolumeSnapshot` ব্যবহার করুন।

Trash নিজে খালি হোক:

```bash
rbd trash purge schedule add --pool vms 1d
rbd trash purge schedule ls --pool vms --recursive
```

---

## 17.5 QoS: এক VM যেন সবার গতি না খায় ⭐

```bash
rbd config image set vms/web01 rbd_qos_iops_limit 2000
rbd config image set vms/web01 rbd_qos_bps_limit 209715200      # 200 MB/s
rbd config image ls vms/web01 | grep qos_iops_limit
rbd config pool set vms rbd_qos_iops_limit 5000                  # pool-এর সব image, প্রতিটায়
```

⚠️ এগুলো **librbd**-র জন্য (QEMU, Proxmox)। Kernel map (`/dev/rbd0`) মানে না; সেখানে cgroup `io.max`।

---

## 17.6 Live migration: চলন্ত অবস্থায় pool বদল

HDD pool থেকে NVMe pool-এ:

```bash
rbd migration prepare slow/web01 fast/web01
rbd migration execute fast/web01          # কপি, এ সময় ব্যবহার চলে
rbd migration commit fast/web01           # পুরনোটা মোছা
```

`prepare`-এর সময় client বন্ধ থাকতে হয়, তারপর **নতুন** নামে চালু। মাঝপথে মত বদলালে `commit`-এর আগে `rbd migration abort`।

পুরো pool একসাথে সরাতে আরও সহজ: CRUSH rule বদল (Module 13)।

---

## 17.7 Encryption

```bash
printf '%s' 'long-secret-phrase' > /root/pass.bin; chmod 600 /root/pass.bin
rbd encryption format vms/secret luks2 /root/pass.bin
sudo rbd device map -t nbd -o encryption-format=luks2,encryption-passphrase-file=/root/pass.bin vms/secret
```

এতে data client-এই তালাবদ্ধ হয়; Ceph admin-ও পড়তে পারে না। Passphrase হারালে **কেউ** পারবে না।

| Encryption কোথায় | কী ঠেকায় |
|---|---|
| OSD `encrypted: true` | ফেলে দেওয়া/চুরি যাওয়া disk |
| msgr2 `secure` | network-এ আড়ি পাতা |
| `rbd encryption` / VM-এর ভেতর LUKS | Ceph admin, hacked OSD |

---

## 17.8 কে lock ধরে আছে?

VM host মরে গেছে, অন্য host-এ VM চালু হচ্ছে না:

```bash
rbd status vms/web01
rbd lock ls vms/web01
ceph osd blocklist ls
```

নতুন client সাধারণত নিজেই মরা মালিককে blocklist করে lock নেয়। না পারলে কারণ প্রায় সবসময় CephX অনুমতি: user-এ `mon 'profile rbd'` নেই (পুরনো `allow r` আছে)। ঠিক করুন:

```bash
ceph auth caps client.proxmox mon 'profile rbd' osd 'profile rbd pool=vms' mgr 'profile rbd pool=vms'
```

---

## 🧪 অনুশীলন (mini-ceph)

1. একটা image-এ `rbd import` দিয়ে file রাখুন, snapshot, বদলান, rollback করুন।
2. template থেকে ৩টা clone, `rbd du` মেলান।
3. day1 + diff দিয়ে অন্য pool-এ restore করে `rbd export ... - | md5sum` মেলান।

---

[⬅ পূর্ববর্তী: RBD](16-rbd-basics.md) | [Course home](README.md) | [পরবর্তী: CephFS ➡](18-cephfs-basics.md)
