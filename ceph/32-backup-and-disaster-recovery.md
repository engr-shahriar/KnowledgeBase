# Module 32: Backup ও Disaster Recovery: আগুন লাগলে কী হবে

[⬅ পূর্ববর্তী: Upgrade](31-upgrade.md) | [Course home](README.md) | [পরবর্তী: হাতে বানানো Cluster ➡](33-manual-deployment.md)

**Level:** Advanced → Expert · **সময়:** ৪ ঘণ্টা · **Hands-on:** আংশিক (mirroring অংশ ডকুমেন্ট থেকে)

---

## 32.1 সবচেয়ে দামি বাক্য ⭐⭐

> **Replication backup নয়।** ভুল করে মুছলে তিন কপিই একসাথে মোছে।

| বিপদ | ৩ কপি | Snapshot | অন্য cluster-এ backup |
|---|---|---|---|
| Disk/server মরা | ✅ | ❌ | ✅ |
| ভুলে file মোছা | ❌ | ✅ | ✅ |
| Pool/cluster মোছা, bug | ❌ | ❌ | ✅ |
| Ransomware (admin key সহ) | ❌ | ❌ | ✅ যদি **আলাদা key** |
| Datacenter-এ আগুন | ❌ | ❌ | ✅ যদি অন্য ভবনে |

**৩-২-১**: ৩ কপি, ২ রকম জায়গায়, ১টা দূরে।

দুটো প্রশ্ন boss-কে করুন:
- **RPO**: কত পুরনো data-তে ফিরলে চলবে? (১ দিন? ১ ঘণ্টা?)
- **RTO**: কত সময়ে আবার চালু চাই?

---

## 32.2 Cluster-এর নিজের কাগজপত্র backup ⭐⭐

Data ছাড়াও এগুলো লাগে। রোজ, cluster-এর **বাইরে**:

```bash
D=/backup/ceph-meta/$(date +%F); mkdir -p "$D"; umask 077
ceph auth export > "$D/auth.keyring"            # সব key ⚠️ গোপন
ceph config dump --format json > "$D/config.json"
ceph config-key dump > "$D/config-key.json"     # LUKS, SSH key ⚠️ গোপন
ceph osd getcrushmap -o "$D/crush.bin"
ceph osd dump --format json > "$D/osd.json"
ceph fs dump --format json > "$D/fs.json"
ceph mon getmap -o "$D/monmap"
ceph orch ls --export > "$D/services.yaml"      # cephadm হলে
ceph orch host ls --format yaml > "$D/hosts.yaml"
```

### MON-এর পুরো database

একটা MON (leader নয়) থামিয়ে কপি:

```bash
ceph orch daemon stop mon.ceph3
sudo tar czf /backup/mon-ceph3-$(date +%F).tgz -C /var/lib/ceph/$(sudo ceph fsid) mon.ceph3
ceph orch daemon start mon.ceph3
```

⚠️ ৩টার একটা থামলে বাকি দুজনের একজন গেলেই quorum শেষ। ২ মিনিটের কাজ, শান্ত সময়ে।

🆕 Umbrella-য় চলন্ত অবস্থায়: `ceph tell mon.* backup`, আর নিজে নিজে (`mon_backup_interval`)। ফেরত `ceph-mon --restore-backup`।

---

## 32.3 কোন data কীভাবে backup

| Data | উপায় |
|---|---|
| RBD/VM | `export-diff` (Module 17), Proxmox Backup Server, Benji |
| CephFS | snapshot + `rsync`/`restic`/Borg অন্য জায়গায়, বা `cephfs-mirror` |
| S3 | `rclone sync` অন্য S3-তে, versioning + Object Lock |
| Kubernetes | Velero |

```bash
rclone sync ceph:photos backup-s3:photos --transfers 16 --checksum
```

---

## 32.4 RBD mirroring: দ্বিতীয় cluster-এ নিরন্তর কপি ⭐

| Mode | RPO | দাম |
|---|---|---|
| **snapshot** ⭐ | কয়েক মিনিট (schedule) | কম |
| **journal** | প্রায় ০ | প্রতিটা write দুইবার, ধীর |

দুই cluster-এই `rbd-mirror`, আর একই নামের pool:

```bash
ceph orch apply rbd-mirror --placement=1
rbd mirror pool enable vms image                                            # দুই দিকেই
rbd mirror pool peer bootstrap create --site-name dhaka vms > token         # ঢাকায়
rbd mirror pool peer bootstrap import --site-name ctg vms token             # চট্টগ্রামে
rbd mirror image enable vms/web01 snapshot                                  # ঢাকায়
rbd mirror snapshot schedule add --pool vms 15m
rbd mirror pool status vms --verbose
```

### ঢাকা গেলে (failover)

পরিকল্পিত: ঢাকায় `rbd mirror image demote vms/web01`, চট্টগ্রামে `rbd mirror image promote vms/web01`।

ঢাকা মৃত: চট্টগ্রামে `rbd mirror image promote --force vms/web01`।

ঢাকা ফিরলে দুইজনই ভাবে "আমি আসল" (**split-brain**)। ঢাকায়:

```bash
rbd mirror image demote vms/web01
rbd mirror image resync vms/web01        # ⚠️ ঢাকার কপি ফেলে চট্টগ্রাম থেকে নতুন
```

---

## 32.5 CephFS mirroring

```bash
ceph mgr module enable mirroring                       # দুই দিকেই
ceph orch apply cephfs-mirror                          # উৎসে
ceph fs snapshot mirror enable cephfs                  # উৎসে
# গন্তব্যে
ceph fs authorize backup_fs client.mirror_remote / rwps
ceph fs snapshot mirror peer_bootstrap create backup_fs client.mirror_remote ctg
# token নিয়ে উৎসে
ceph fs snapshot mirror peer_bootstrap import cephfs TOKEN
ceph fs snapshot mirror add cephfs /team-a
```

কপি হয় **snapshot**, তাই snapshot schedule চালু রাখুন (Module 18)।

---

## 32.6 RGW multisite: দুই শহরে একই bucket ⭐

```
realm: company
 └─ zonegroup: bd
     ├─ zone: dhaka (master)  ◄──── দুই দিকেই sync ────►  zone: ctg
```

দুই zone-ই লেখা নিতে পারে; user/bucket বানানো হয় master-এ।

cephadm-এর সহজ পথ:

```bash
# ঢাকা
ceph mgr module enable rgw
ceph rgw realm bootstrap --realm-name company --zonegroup-name bd --zone-name dhaka --port 8000 --placement="2 ceph1 ceph2" --start-radosgw
ceph rgw realm tokens
# চট্টগ্রাম, token সহ
ceph mgr module enable rgw
ceph rgw zone create -i ctg-zone.yaml
```

`ctg-zone.yaml`:

```yaml
rgw_realm: company
rgw_zonegroup: bd
rgw_zone: ctg
rgw_realm_token: TOKEN-HERE
placement: {hosts: [c1, c2]}
spec: {rgw_frontend_port: 8000}
```

দেখা:

```bash
radosgw-admin sync status
radosgw-admin sync error list
```

`caught up with source` = ভালো। Master মরলে চট্টগ্রামে:

```bash
radosgw-admin zone modify --rgw-zone=ctg --master --default
radosgw-admin period update --commit
ceph orch restart rgw.ctg
```

⚠️ Multisite-ও backup নয়: ঢাকায় মুছলে চট্টগ্রামেও মোছে। Versioning/Object Lock রাখুন।

---

## 32.7 Stretch cluster: এক cluster, দুই ভবন

দুই datacenter কাছাকাছি (RTT < ~১০ ms), আর একটা ছোট **tiebreaker** তৃতীয় জায়গায়:

```
DC1: 2 MON + OSD      DC2: 2 MON + OSD      DC3: 1 MON (tiebreaker)
      size=4 (2+2)  min_size=2
```

```bash
ceph mon set election_strategy connectivity
ceph mon set_location ceph1 datacenter=dc1          # প্রতিটা MON
ceph mon enable_stretch_mode ceph5 stretch_rule datacenter
```

(`stretch_rule` আগে বানানো CRUSH নিয়ম, দুই DC-তে ২টা করে; Module 13.5-এর মতো।)

⚠️ সব write দুই ভবনে গিয়ে ফেরে, তাই latency বাড়ে। দূর শহরে stretch **নয়**, mirroring। আর stretch mode চালু করলে সব pool-এ লাগে; Tentacle-এ আলাদা pool-এর জন্য `ceph osd pool stretch set` আছে।

---

## 32.8 মহড়া ⭐⭐

না করা restore = নেই। তিন মাসে একবার:

1. একটা VM image backup থেকে অন্য pool-এ ফেরান, boot করুন।
2. একটা S3 bucket থেকে ১০০ file ফিরিয়ে checksum মেলান।
3. কত সময় লাগল লিখুন। RTO-র চেয়ে বেশি?

---

## 🧪 অনুশীলন

1. Lab-এ 32.2-এর script চালান (`orch` লাইন বাদে)। `auth.keyring` খুলে দেখুন কেন গোপন।
2. নিজের প্রতিষ্ঠানের জন্য RPO/RTO টেবিল বানান।

---

[⬅ পূর্ববর্তী: Upgrade](31-upgrade.md) | [Course home](README.md) | [পরবর্তী: হাতে বানানো Cluster ➡](33-manual-deployment.md)
