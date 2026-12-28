# Module 35: Troubleshooting: OSD, Disk ও ভরা Cluster

[⬅ পূর্ববর্তী: Troubleshooting-এর পদ্ধতি ও Health Code অভিধান](34-troubleshooting-method.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](36-troubleshooting-pg.md)

**Level:** Expert ⭐⭐ · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 35.1 OSD down: সিদ্ধান্তের গাছ ⭐⭐

```
OSD down
 ├─ পুরো host-এর সব OSD?  → server/NIC/power। ping, console
 ├─ একই মডেলের অনেক?     → firmware, controller
 └─ একটাই
     ├─ dmesg-এ I/O error?  → disk মরছে → বদলান (Module 27)
     ├─ oom-kill?           → RAM কম → osd_memory_target
     ├─ log-এ crash?        → ceph crash info
     └─ কিছুই না            → restart করে দেখুন
```

```bash
ceph osd tree down
ceph osd find 7 | jq '{host, crush_location}'
# ঐ host-এ:
sudo dmesg -T | grep -iE 'i/o error|medium|nvme|oom' | tail
sudo cephadm logs --name osd.7 -- --no-pager -n 80         # package: tail /var/log/ceph/ceph-osd.7.log
sudo smartctl -H -A /dev/sdd
```

চালু করা:

```bash
ceph orch daemon restart osd.7
sudo systemctl reset-failed "ceph-$(sudo ceph fsid)@osd.7"; sudo systemctl start "ceph-$(sudo ceph fsid)@osd.7"
```

💡 `Start request repeated too quickly`: systemd বারবার ব্যর্থ দেখে হাল ছেড়েছে। `reset-failed` দিয়ে আবার সুযোগ দিন, তবে আগে কারণ দেখুন।

---

## 35.2 OSD log-এর চেনা বাক্য

| Log-এ | মানে | ওষুধ |
|---|---|---|
| `unable to open OSD superblock ... (2) No such file` | disk/LV নেই | `lsblk`, `ceph-volume lvm list`, `vgchange -ay` |
| `(13) Permission denied` | মালিকানা | `chown -R ceph:ceph /var/lib/ceph/osd/ceph-7` |
| `(5) Input/output error` | disk মরা | বদলান |
| `_verify_csum bad crc32c` | disk ভুল data দিয়েছে | এক-দুবার: scrub/repair; বারবার: বদলান |
| `heartbeat_map ... had timed out` / `suicide` | ধীর disk/CPU | latency, SMART |
| `wrongly marked me down` ⭐ | OSD বেঁচে আছে, অন্যরা শুনছে না | **network** |
| `osd_superblock ... different fsid` | অন্য cluster-এর disk | ভুল disk, সাবধান |
| `Cannot allocate memory` / `ENOSPC` (bluefs) | OSD পুরো ভরা, চালুই হচ্ছে না | 35.6 |

---

## 35.3 Flapping: up, down, up, down ⭐

প্রায় সবসময় network বা অতি-চাপ।

```bash
ceph log last 200 | grep -E 'osd\.[0-9]+ .*(boot|failed)' | tail
ceph osd dump | grep -E '^osd\.' | sort -t' ' -k1 | head
ping -M do -s 8972 -c 5 192.168.50.13                # MTU
ip -s link show ens18                                # errors, dropped
ethtool -S ens18 | grep -iE 'err|drop|crc' | grep -v ': 0'
```

রক্তক্ষরণ থামাতে সাময়িক: `ceph osd set nodown`, `ceph osd set noout`। কারণ সারিয়ে **দুটোই** তুলুন। `nodown` রেখে সত্যিই মরা OSD থাকলে client আটকে থাকবে।

---

## 35.4 ধীর disk (মরেনি, কিন্তু সবাইকে ভোগাচ্ছে) ⭐

সবচেয়ে বিরক্তিকর: health `OK`, অথচ সব ধীর।

```bash
ceph osd perf | sort -k2 -n | tail -3
iostat -x 2 3                        # host-এ: একটার w_await অন্যদের ২০ গুণ?
sudo smartctl -a /dev/sdd | grep -iE 'pending|realloc|uncorr|media|percentage'
```

নিশ্চিত হতে: `ceph osd out 7`। গতি ফিরলে ওটাই অপরাধী। বদলান।

---

## 35.5 Cluster ভরে গেছে 🔥 `OSD_FULL` ⭐⭐⭐

৯৫%-এ একটা OSD পৌঁছালেই ঐ pool-এর **সব write থেমে যায়**। মজা হলো, file মুছতেও কখনো কখনো write লাগে।

ক্রম ধরে:

**১. একটা OSD, না সবাই?**

```bash
ceph osd df tree | sort -k17 -n | tail -5
ceph df
ceph osd dump | grep ratio
```

**২ক. একটা/কয়েকটা ভরা, বাকিরা খালি:** অসমতা।

```bash
ceph balancer status
ceph osd reweight 3 0.85               # ভরা OSD থেকে কিছু সরাও
ceph pg dump pgs_brief 2>/dev/null | grep backfill_toofull | head
```

**২খ. সবাই ভরা:** জায়গা বের করুন:
- পুরনো snapshot: `rbd snap ls`, `ceph fs subvolume snapshot ls`
- Trash: `rbd trash ls --all`, `rbd trash purge`
- S3: `radosgw-admin gc process --include-all`, আধা upload (Module 21)
- `rados bench`-এর ফেলে রাখা object: `rados -p bench cleanup`
- VM-এ `fstrim`
- সবচেয়ে ভালো: **disk যোগ**

**৩. Write এতটাই বন্ধ যে মুছতেও পারছেন না?** একটু দম নেওয়ার জায়গা:

```bash
ceph osd set-full-ratio 0.96           # ০.৯৭-এর উপরে কখনো নয় ⚠️
# এখনই মুছুন / disk যোগ করুন
ceph osd set-full-ratio 0.95
```

⚠️ Ratio বাড়ানো মানে পেট্রোল শেষের পর reserve। ১০০%-এ পৌঁছালে OSD **আর চালুই হয় না**।

**Lab-এ নিরাপদে দেখুন** (ratio কমিয়ে):

```bash
ceph osd set-nearfull-ratio 0.001; ceph osd set-backfillfull-ratio 0.002; ceph osd set-full-ratio 0.003
ceph health detail | head
timeout 5 rados -p p1 put x /etc/hosts; echo "exit=$?"
ceph osd set-full-ratio 0.95; ceph osd set-backfillfull-ratio 0.90; ceph osd set-nearfull-ratio 0.85
```

`exit=124`: error নয়, write চিরকাল **ঝুলে** থাকে। VM-গুলোও এভাবেই "জমে" যায়।

---

## 35.6 OSD ১০০% ভরে চালুই হচ্ছে না 😱

OSD বন্ধ রেখে, একটা PG সরিয়ে জায়গা করা যায়, **যদি ওই PG-র অন্য কপি সুস্থ থাকে**:

```bash
P=/var/lib/ceph/osd/ceph-7
ceph-objectstore-tool --data-path $P --op list-pgs
ceph pg 2.1a query | jq '.state, .acting'                       # অন্য কপি ঠিক আছে? ⚠️
ceph-objectstore-tool --data-path $P --pgid 2.1a --op export --file /backup/2.1a.export     # আগে backup
ceph-objectstore-tool --data-path $P --pgid 2.1a --op remove --force
chown -R ceph:ceph $P
```

তারপর OSD চালু, আর সাথে সাথে জায়গা বাড়ান। LVM হলে আরও ভালো পথ: LV বড় করে `ceph-bluestore-tool bluefs-bdev-expand --path $P`।

(export → remove → import পুরোটা lab-এ চালিয়ে দেখা হয়েছে, PG আবার `active+clean`।)

---

## 35.7 OSD তৈরি হচ্ছে না ⭐

| লক্ষণ | কারণ/ওষুধ |
|---|---|
| `orch device ls`-এ disk `Available No` | REJECT REASONS পড়ুন: LVM, partition, filesystem, <5GB |
| আগে ব্যবহার হওয়া disk | `ceph orch device zap ceph3 /dev/sdd --force` ⚠️ |
| Disk তালিকাতেই নেই | `--refresh`; host-এ `lsblk`; RAID controller-এ JBOD/HBA mode? |
| Spec দিয়েছি, কিছু হয় না | `ceph orch ls osd --export`; `unmanaged: true`? `orch pause`? filter-এ দশমিক? |
| `No filters applied` | size filter-এর লেখা ভুল (Module 10) |
| `auth: unable to find keyring ... bootstrap-osd` | `ceph auth get client.bootstrap-osd -o /var/lib/ceph/bootstrap-osd/ceph.keyring` |
| OSD হলো, কিন্তু class `ssd` না `hdd` | RAID controller/VM ভুল বলে: `rm-device-class`, `set-device-class` |

`zap` না হলে host-এ হাতে: `sudo wipefs -a /dev/sdd; sudo sgdisk --zap-all /dev/sdd; sudo dd if=/dev/zero of=/dev/sdd bs=1M count=200 oflag=direct`। **তিনবার নাম মেলান।**

---

## 35.8 Host-এর OS মরেছে, disk গুলো ভালো ⭐

Data আছে! নতুন OS বসান, podman দিন, তারপর:

```bash
ssh-copy-id -f -i /etc/ceph/ceph.pub root@ceph2
ceph orch host add ceph2 192.168.50.12
ceph cephadm osd activate ceph2
```

Package/Proxmox: `ceph.conf` ও bootstrap key রেখে `sudo ceph-volume lvm activate --all`। শত GB recovery বেঁচে গেল।

---

## ✅ Checkpoint

1. `wrongly marked me down` দেখলেন। Disk বদলাবেন?
2. `ceph df` বলে ৬০% ভরা, তবু `OSD_FULL`। কীভাবে?

<details><summary>উত্তর</summary>

1. না। OSD সুস্থ, network দেখুন।
2. একটা OSD ৯৫%-এ, গড় ৬০। অসমতা: ছোট disk, কম PG, বা balancer বন্ধ।

</details>

---

[⬅ পূর্ববর্তী: Troubleshooting-এর পদ্ধতি ও Health Code অভিধান](34-troubleshooting-method.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](36-troubleshooting-pg.md)
