# Module 29: Performance: মাপা, খোঁজা, বাড়ানো

[⬅ পূর্ববর্তী: Recovery, Backfill, Scrub ও mClock](28-recovery-scrub-mclock.md) | [Course home](README.md) | [পরবর্তী: Security ➡](30-security.md)

**Level:** Advanced → Expert · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 29.1 আগে মাপুন ⭐

"Ceph ধীর" কোনো রোগ নয়, উপসর্গ। আগে তিনটা প্রশ্ন:

- **IOPS** (ছোট ছোট কত কাজ), **throughput** (কত MB/s), না **latency** (একটায় কত সময়)?
- কার জন্য ধীর: একজন, না সবাই?
- **কবে থেকে**? কী বদলেছিল?

---

## 29.2 নিচ থেকে উপরে মাপা ⭐⭐

প্রতি স্তরে মাপুন। যেখানে সংখ্যা হঠাৎ পড়ে, রোগ সেখানে।

```bash
# ১. খালি disk (⚠️ data মোছে! শুধু নতুন disk-এ)
sudo fio --name=raw --filename=/dev/nvme1n1 --direct=1 --sync=1 --rw=randwrite --bs=4k --iodepth=1 --runtime=30 --time_based

# ২. Network
iperf3 -c 192.168.50.12 -P 4

# ৩. একটা OSD
ceph tell osd.0 bench 12288000 4096 4194304 100

# ৪. RADOS
ceph osd pool create bench
rados bench -p bench 30 write -b 4M -t 16 --no-cleanup
rados bench -p bench 30 rand -t 16
rados bench -p bench 30 write -b 4K -t 64
rados -p bench cleanup

# ৫. RBD
rbd create bench/img --size 10G
fio --ioengine=rbd --clientname=admin --pool=bench --rbdname=img --name=t --rw=randwrite --bs=4k --iodepth=32 --runtime=30 --time_based

# ৬. VM-এর ভেতরে
fio --name=vm --filename=/data/test --size=4G --direct=1 --rw=randrw --rwmixread=70 --bs=4k --iodepth=32 --runtime=30 --time_based
```

### কত পাওয়া স্বাভাবিক? (মোটামুটি, ৩ কপি)

| | 4K write, এক সারি (iodepth 1) | কারণ |
|---|---|---|
| HDD | ৫০–১৫০ IOPS | হাত নাড়াতে ১০ ms |
| HDD + NVMe DB | ৩০০–৮০০ | ছোট লেখা আগে NVMe-তে |
| Enterprise NVMe | ৮০০–২৫০০ | ~০.৫–১ ms: network + ৩ কপি |
| **Consumer SSD** | ৫০–৩০০ ❌ | PLP নেই (Module 05) |

⭐ নিজের NVMe-তে ৫ লাখ IOPS, অথচ এক VM-এ ২০০০, এটা **ভাঙা নয়**। iodepth 1-এ প্রতিটা write-কে network ঘুরে ৩ disk-এ যেতে হয়। Ceph জেতে যখন ১০০ VM **একসাথে** কাজ করে। একজনের latency চাইলে local disk-ই দ্রুত।

---

## 29.3 অপরাধী খোঁজা

```bash
ceph osd perf | sort -k2 -n | tail -5          # সবচেয়ে ধীর OSD ⭐
ceph health detail | grep -i slow
rbd perf image iotop                           # কোন VM খাচ্ছে
iostat -x 2                                    # host-এ: %util, w_await
ceph tell osd.3 dump_historic_ops              # Module 26
```

⭐ **একটা** ধীর disk পুরো cluster-কে ধীর করে, কারণ প্রতিটা write সবচেয়ে ধীর কপির জন্য অপেক্ষা করে। একজন ৩০০ ms, বাকিরা ৩: ওকে `ceph osd out` করে দেখুন। প্রায়ই জাদুর মতো কাজ হয়।

---

## 29.4 যেখানে সত্যিই লাভ হয় (বড় থেকে ছোট) ⭐⭐

| # | কাজ | লাভ |
|---|---|---|
| 1 | Consumer SSD → enterprise (PLP) | ১০–৫০ গুণ (sync write) |
| 2 | HDD-র DB NVMe-তে | ২–৫ গুণ ছোট write |
| 3 | CPU power saving বন্ধ (`tuned-adm profile latency-performance`) | latency ২০–৫০% কম |
| 4 | OSD বাড়ানো (বেশি ছোট, কম বড় নয়) | সরলরৈখিক |
| 5 | Network ১০ → ২৫ GbE | latency ও throughput |
| 6 | `osd_memory_target` বাড়ানো | read cache |
| 7 | VM-এ iodepth/iothread, একাধিক disk | এক VM-এর সীমা |
| 8 | SATA SSD: controller cache, volatile write cache বন্ধ | কিছু model-এ অনেক |

SSD-র volatile write cache (enterprise disk-এ বন্ধ করলে প্রায়ই **দ্রুত** হয়):

```bash
sudo hdparm -W0 /dev/sdb                       # SATA
sudo smartctl -g wcache /dev/sdb
```

আগে-পরে মাপুন, reboot-এ ফেরে, তাই udev rule লাগবে।

### যেগুলোতে লাভ কম বা ক্ষতি

- ইন্টারনেট থেকে পাওয়া ৮০ লাইনের `ceph.conf`। পুরনো version-এর জন্য লেখা; আজ ক্ষতি করে।
- `osd_op_num_threads...` নিজে নিজে বদলানো।
- PG হাজার হাজার করা।
- size 2 করা।

```bash
ceph config dump          # এখানে ২০টার বেশি নিজের সেটিং? কেন, প্রতিটার কারণ বলতে পারেন? ⭐
```

---

## 29.5 কাজ অনুযায়ী

**Database/VM**: NVMe, ৩ কপি, `cache=none`/`writeback`, iothread। PostgreSQL/MySQL-এ `fio --sync=1 --iodepth=1` সংখ্যাটাই বলে দেয় commit/সেকেন্ড।

**S3**: index pool NVMe-তে, একাধিক RGW + load balancer, client-এ multipart ও parallel। ছোট object (<64 KB) EC-তে জায়গা নষ্ট করে।

**CephFS, লাখো ছোট file**: MDS RAM, দ্রুত core, metadata NVMe-তে, folder ভাগ।

**Backup/video**: HDD + EC, বড় block। মাপুন MB/s-এ, IOPS-এ নয়।

---

## 29.6 Host tuning (কারণ জেনে)

```bash
sudo tuned-adm profile latency-performance          # 🔴; 🟠 sudo apt install tuned
cat /sys/block/nvme0n1/queue/scheduler              # NVMe: none, HDD: mq-deadline
sudo sysctl vm.swappiness=10
lscpu | grep -i numa
```

BIOS: power profile "Maximum performance", C-state সীমিত। আলাদা `ceph.conf` tuning-এর চেয়ে এটার লাভ বেশি।

---

## 29.7 রিপোর্ট লেখার নিয়ম

মাপলে লিখে রাখুন: তারিখ, version, disk model, কয়টা OSD, block size, iodepth, কত সেকেন্ড, **HEALTH_OK ছিল কি না**। তিনবার চালান, মাঝেরটা নিন। ৬ মাস পরে "ধীর হয়ে গেছে" বললে তুলনার কিছু থাকবে।

---

## 🧪 অনুশীলন (mini-ceph)

1. `rados bench` 4K ও 4M চালিয়ে IOPS × মাপ = MB/s মেলান।
2. `-t 1`, `-t 16`, `-t 64`: IOPS ও latency টেবিল বানান। কোথায় IOPS আর বাড়ে না, শুধু latency বাড়ে?

⚠️ Lab-এর সংখ্যা (আমরা ৪৮৯ MB/s write পেয়েছি) আপনার laptop-এর RAM/disk মাপে, Ceph-এর ক্ষমতা নয়।

---

[⬅ পূর্ববর্তী: Recovery, Backfill, Scrub ও mClock](28-recovery-scrub-mclock.md) | [Course home](README.md) | [পরবর্তী: Security ➡](30-security.md)
