# Ceph: শূন্য থেকে Expert

> ২০ বছরের অভিজ্ঞ একজন Ceph administrator-এর দৃষ্টিভঙ্গি থেকে লেখা: installation থেকে troubleshooting পর্যন্ত পূর্ণাঙ্গ course।
> Storage সম্পর্কে কিছুই জানার দরকার **নেই**। সব ধারণা গল্প আর উপমায়, আর প্রতিটা command-এর মানে সহ।

**Version:** মূল course **Ceph Tentacle 20.2** ধরে। নতুন **Umbrella 21.2**-এর তফাত 🆕 চিহ্নে। তথ্য যাচাই: ডিসেম্বর ২০২৬।

---

## কীভাবে শিখবেন

1. **[Module 01](01-storage-and-ceph-intro.md), [Module 02](02-architecture.md), [Module 03](03-objects-pg-crush.md)** আগে পড়ুন। এই তিনটা বুঝলে বাকি সব সহজ।
2. **[Module 04](04-lab-mini-ceph.md)**-এর `mini-ceph` চালান: একটা laptop-এ Docker দিয়ে আসল Ceph, ৪ node, ৮ OSD। ভাঙুন, মুছুন, এক মিনিটে নতুন করে বানান।
3. Production-এর মতো installation ([Module 07](07-installation-cephadm.md)) শিখতে ৩–৪টা VM লাগবে।
4. হাতে চলন্ত cluster, আর কিছু ভেঙেছে? সোজা **[Module 34](34-troubleshooting-method.md)**। Command মনে নেই? **[Module 39](39-cheatsheet.md)**।
5. Linux একদম নতুন হলে আগে [Linux course](../linux/README.md)-এর Beginner অংশ।

### চিহ্নগুলোর মানে

| চিহ্ন | মানে |
|---|---|
| ⭐ | খুব গুরুত্বপূর্ণ |
| 💡 / ⚠️ | অভিজ্ঞতার টিপস / সাবধান, আগে পড়ুন |
| 🔥 | জরুরি বা data হারানোর ঝুঁকি |
| 🟠 / 🔴 | Debian-Ubuntu পরিবার / Red Hat পরিবার (command-এর পাশে) |
| 🆕 | Umbrella (21.2) বা সাম্প্রতিক নতুন |
| 🧪 | হাতে-কলমে অনুশীলন |

---

## Roadmap

### Level 1: Beginner (ধারণা, lab ও প্রথম installation)

| # | Module | যা শিখবেন |
|---|---|---|
| 01 | [Storage ও Ceph পরিচিতি: একটা Disk থেকে হাজার Disk](01-storage-and-ceph-intro.md) | Block, file, object; Ceph কেন, কখন নয়; release |
| 02 | [Ceph-এর ভেতরের মানুষগুলো: MON, MGR, OSD, MDS, RGW](02-architecture.md) | MON, MGR, OSD, MDS, RGW: কে কী করে, quorum |
| 03 | [Data কোথায় যায়: Object → PG → CRUSH → OSD](03-objects-pg-crush.md) | Object → PG → OSD, CRUSH, একটা write-এর যাত্রা |
| 04 | [Lab: ৫ মিনিটে নিজের laptop-এ আসল Ceph](04-lab-mini-ceph.md) | Laptop-এ ৮ OSD-র cluster, এক command-এ |
| 05 | [Hardware, Network ও Capacity: কেনার আগে হিসাব](05-hardware-and-capacity.md) | Disk, RAM, CPU, PLP, কত TB লাগবে তার হিসাব |
| 06 | [Server প্রস্তুতি: Install-এর আগের তালিকা](06-server-preparation.md) | OS, ঘড়ি, network, MTU, port, SSH |
| 07 | [Installation: cephadm দিয়ে পূর্ণ Cluster](07-installation-cephadm.md) | bootstrap থেকে HEALTH_OK, offline install, মুছে ফেলা |
| 08 | [CLI, `ceph -s` পড়া, Config ও Dashboard](08-cli-status-config-dashboard.md) | `ceph -s` প্রতিটা লাইন, `ceph config`, Dashboard |

### Level 2: Intermediate (Cluster-এর ভেতরের কাঠামো)

| # | Module | যা শিখবেন |
|---|---|---|
| 09 | [cephadm Orchestrator: Host, Label ও Service Spec](09-orchestrator-hosts-specs.md) | Host, label, placement, এক YAML-এ পুরো cluster |
| 10 | [OSD ও BlueStore: Disk-এর ভেতরের জগৎ](10-osd-and-bluestore.md) | BlueStore, DB/WAL, OSD spec, encryption, RAM |
| 11 | [Pool ও Replication: নিয়মের বাক্স](11-pools-and-replication.md) | size/min_size, quota, compression, মোছার তালা |
| 12 | [PG সংখ্যা, Autoscaler ও Balancer](12-pg-autoscaler-balancer.md) | Autoscaler, bulk, balancer, PG লক্ষ্য |
| 13 | [CRUSH Map: Rack, Device Class ও নিজের নিয়ম](13-crush-map.md) | Rack, device class, নিজের rule, crushtool পরীক্ষা |
| 14 | [Erasure Coding: কম জায়গায় একই নিরাপত্তা](14-erasure-coding.md) | k+m, FastEC, RBD/CephFS/S3-তে EC |
| 15 | [CephX: User, Key ও অনুমতি](15-cephx-users-and-keys.md) | User, caps, admin key উদ্ধার, aes256k |

### Level 3: Services (Block, File, Object ও কারা ব্যবহার করে)

| # | Module | যা শিখবেন |
|---|---|---|
| 16 | [RBD: Network-এর ওপারে একটা Hard Disk](16-rbd-basics.md) | Image, map, resize, trash, watcher |
| 17 | [RBD Advanced: Snapshot, Clone, Backup, Encryption](17-rbd-advanced.md) | Snapshot, clone, incremental backup, QoS, migration |
| 18 | [CephFS: সবাই মিলে একটা Folder](18-cephfs-basics.md) | MDS, mount, quota, .snap, schedule |
| 19 | [CephFS Advanced: Multi-MDS, Subvolume, Layout, Client নিয়ন্ত্রণ](19-cephfs-advanced.md) | Multi-MDS, pin, subvolume, layout, caps |
| 20 | [RGW: নিজের Amazon S3](20-rgw-s3-basics.md) | User, bucket, s3cmd/aws/boto3, HTTPS ingress |
| 21 | [RGW Advanced: Versioning, Policy, Lifecycle, Object Lock, Account](21-rgw-advanced.md) | Versioning, policy, lifecycle, Object Lock, reshard |
| 22 | [NFS, SMB ও NVMe-oF: যারা Ceph-এর ভাষা জানে না](22-nfs-smb-nvmeof.md) | NFS, Windows share, NVMe disk network-এ |
| 23 | [Proxmox, KVM/libvirt ও OpenStack-এর সাথে Ceph](23-proxmox-kvm-openstack.md) | Proxmox দুই পথে, libvirt secret, Cinder/Glance |
| 24 | [Kubernetes: Rook ও ceph-csi](24-kubernetes-rook-csi.md) | Rook, StorageClass, বাইরের Ceph + CSI |

### Level 4: Operations (চালানো, মাপা, বাড়ানো, বাঁচানো)

| # | Module | যা শিখবেন |
|---|---|---|
| 25 | [Monitoring: Prometheus, Grafana ও Alert](25-monitoring-and-alerting.md) | Prometheus, ১০টা সংখ্যা, নিজের alert |
| 26 | [Log ও Debug: ভেতরের খবর বের করা](26-logs-and-debug-tools.md) | কোন log কোথায়, crash, ধীর request ধরা |
| 27 | [রোজকার কাজ: Reboot, Disk বদল, Server যোগ-বিয়োগ](27-day2-operations.md) | Reboot, disk বদল, server যোগ-বিয়োগ, পুরো বন্ধ |
| 28 | [Recovery, Backfill, Scrub ও mClock](28-recovery-scrub-mclock.md) | Backfill, mClock profile ও তার ফাঁদ, scrub |
| 29 | [Performance: মাপা, খোঁজা, বাড়ানো](29-performance.md) | নিচ থেকে উপরে মাপা, অপরাধী খোঁজা |
| 30 | [Security: Ceph-কে তালা দেওয়া](30-security.md) | Firewall, msgr2 secure, LUKS, বাসি key |
| 31 | [Upgrade: চলন্ত গাড়ির চাকা বদল](31-upgrade.md) | cephadm ও হাতে upgrade, আটকে গেলে |
| 32 | [Backup ও Disaster Recovery: আগুন লাগলে কী হবে](32-backup-and-disaster-recovery.md) | RPO/RTO, mirroring, multisite, stretch |
| 33 | [হাতে বানানো Cluster: ভেতরের যন্ত্রাংশ চেনা](33-manual-deployment.md) | MON থেকে RGW, এক এক করে হাতে |

### Level 5: Troubleshooting (ভাঙলে সারানো)

| # | Module | যা শিখবেন |
|---|---|---|
| 34 | [Troubleshooting-এর পদ্ধতি ও Health Code অভিধান](34-troubleshooting-method.md) | ৬ ধাপ, প্রথম ৫ মিনিট, health code অভিধান |
| 35 | [Troubleshooting: OSD, Disk ও ভরা Cluster](35-troubleshooting-osd-disk.md) | OSD down, flapping, ধীর disk, cluster ভরা |
| 36 | [Troubleshooting: PG আটকে গেছে, নষ্ট বা হারানো Object](36-troubleshooting-pg.md) | down, inconsistent, unfound, incomplete |
| 37 | [Troubleshooting: MON, MGR ও পুরো Cluster উদ্ধার](37-troubleshooting-mon-mgr.md) | Quorum হারানো, monmap, সব MON হারিয়ে ফেরা |
| 38 | [Troubleshooting: Client, CephFS, RBD, S3, Network ও cephadm](38-troubleshooting-clients-services.md) | Mount, S3 403, MTU, orchestrator |

### Level 6: Mastery

| # | Module | যা শিখবেন |
|---|---|---|
| 39 | [Cheatsheet: দেয়ালে টাঙানোর পাতা](39-cheatsheet.md) | এক পাতায় সব: command, port, path, শব্দকোষ |
| 40 | [Capstone, Interview ও Roadmap](40-capstone-interview-roadmap.md) | হাসপাতালের storage project, ১৪ প্রশ্ন |

---

## বিষয় ধরে খুঁজুন

| আমি চাই | Module |
|---|---|
| Install | [Module 05](05-hardware-and-capacity.md), [Module 06](06-server-preparation.md), [Module 07](07-installation-cephadm.md), [Module 33](33-manual-deployment.md) |
| Proxmox / KVM | [Module 23](23-proxmox-kvm-openstack.md), [Module 16](16-rbd-basics.md), [Module 17](17-rbd-advanced.md) |
| Kubernetes | [Module 24](24-kubernetes-rook-csi.md) |
| S3 | [Module 20](20-rgw-s3-basics.md), [Module 21](21-rgw-advanced.md) |
| Disk বদল | [Module 27](27-day2-operations.md), [Module 35](35-troubleshooting-osd-disk.md) |
| Upgrade | [Module 31](31-upgrade.md) |
| Backup ও দ্বিতীয় site | [Module 17](17-rbd-advanced.md), [Module 32](32-backup-and-disaster-recovery.md) |
| Cluster মরে গেছে | [Module 34](34-troubleshooting-method.md), [Module 36](36-troubleshooting-pg.md), [Module 37](37-troubleshooting-mon-mgr.md) |
| ধীর | [Module 29](29-performance.md), [Module 28](28-recovery-scrub-mclock.md), [Module 26](26-logs-and-debug-tools.md) |

---

## Lab ও তৈরি file (`labs/`)

| File | কাজ |
|---|---|
| [`mini-ceph.sh`](labs/mini-ceph.sh) | Docker-এ ৪-node cluster (`up`, `sh node1`, `fresh`, `down`) |
| [`node.sh`](labs/node.sh) | Node-এর ভেতরের `svc` command: daemon চালু/বন্ধ/মারা, OSD/MON যোগ |
| [`Dockerfile`](labs/Dockerfile), [`fix-mgr.sh`](labs/fix-mgr.sh) | Lab-এর image ও তার দুটো ছোট মেরামত |
| [`Vagrantfile`](labs/Vagrantfile) | cephadm শেখার জন্য ৪টা VM |
| [`specs/cluster.yaml`](labs/specs/cluster.yaml) | Host, MON, MGR, MDS |
| [`specs/osd-hdd-nvme.yaml`](labs/specs/osd-hdd-nvme.yaml) | HDD + NVMe DB, আর flash OSD |
| [`specs/rgw-ha.yaml`](labs/specs/rgw-ha.yaml) | S3 + ভাসমান IP |
| [`specs/nfs-ha.yaml`](labs/specs/nfs-ha.yaml) | NFS + ভাসমান IP |
| [`specs/monitoring.yaml`](labs/specs/monitoring.yaml) | Prometheus, Grafana, Alertmanager |
| [`scripts/capacity.py`](labs/scripts/capacity.py) | কত TB কিনলে কত ব্যবহার করা যাবে |
| [`scripts/ceph-check.sh`](labs/scripts/ceph-check.sh) | সকালের স্বাস্থ্য পরীক্ষা, কিছু বদলায় না |

---

## কী পরীক্ষা করা, কী নয়

ডিসেম্বর ২০২৬-এ আসল **Ceph 20.2.0** daemon-এ (`mini-ceph`, Ubuntu 26.04-এর package) চালিয়ে দেখা: pool, CRUSH, device class, erasure coding, CephX, RBD (snapshot, clone, export-diff, trash; kernel `map` বাদে), CephFS (ceph-fuse, quota, snapshot, subvolume, multi-MDS), S3 (versioning, policy, lifecycle, Object Lock), dashboard, disk বদল, ভরা cluster, mClock-এর ফাঁদ। **Troubleshooting-এর এই ঘটনাগুলো ইচ্ছে করে ঘটিয়ে সারানো:** inconsistent, down, unfound PG, quorum হারানো, admin key হারানো, আর সব MON হারিয়ে OSD থেকে ফেরানো।

**চালিয়ে দেখা হয়নি**, official documentation ও প্রচলিত ব্যবহার থেকে লেখা: `cephadm bootstrap` ও `ceph orch` (spec file গুলো Ceph-এর নিজের code দিয়ে যাচাই করা), LVM/`ceph-volume` OSD, kernel RBD/CephFS mount, NFS, SMB, NVMe-oF, Proxmox, libvirt, OpenStack, Rook, mirroring, multisite, stretch, upgrade, aes256k বদল ও `Vagrantfile`। এগুলো আগে নিজের পরীক্ষার cluster-এ চালিয়ে নিন।

⚠️ `mini-ceph` শুধু শেখার জন্য। ওখানে আসল data রাখবেন না।

শুরু করুন: **[Module 01: Storage ও Ceph পরিচিতি: একটা Disk থেকে হাজার Disk](01-storage-and-ceph-intro.md)** 🚀
