# Module 05: Hardware, Network ও Capacity: কেনার আগে হিসাব

[⬅ পূর্ববর্তী: Lab](04-lab-mini-ceph.md) | [Course home](README.md) | [পরবর্তী: Server প্রস্তুতি ➡](06-server-preparation.md)

**Level:** Beginner → Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হিসাবের script

---

## 05.1 একটা কথা আগে

Ceph-এর অর্ধেক বিপদ শুরু হয় **কেনার দিন**। সবচেয়ে সাধারণ তিন ভুল:

1. Consumer SSD (Samsung EVO ধরনের) কেনা ❌
2. 1 Gbps network ❌
3. জায়গার হিসাবে শুধু ৩ দিয়ে ভাগ, recovery-র জায়গা ভুলে যাওয়া ❌

---

## 05.2 CPU ও RAM

Official নিচের সীমা ও পরামর্শ (ডিসেম্বর ২০২৬):

| Daemon | CPU (thread) | RAM |
|---|---|---|
| OSD, HDD | ১ ন্যূনতম, **৩ পরামর্শ** | ৪ GB+ প্রতি OSD |
| OSD, NVMe | ৪ ন্যূনতম, **৬ পরামর্শ** | ৪ GB+ (৮ GB ভালো) |
| MON | ২ core | ৫ GB+, disk ১০০ GB SSD |
| MDS | ২ core, **বেশি GHz** (বেশি core নয়) | ৮ GB+ |

RAM-এর সহজ সূত্র: **OSD সংখ্যা × 4 GB × 2**, তারপর উপরে গোল করুন। ২ গুণ কেন? Recovery-র সময় RAM লাফ দেয়, আর OS-কেও বাঁচতে হয়।

উদাহরণ: ১০টা OSD-র server → 10 × 4 × 2 = ৮০ GB → **১২৮ GB** কিনুন।

🆕 Umbrella-র container image Rocky Linux 10-এর উপর, তাই CPU-তে **x86-64-v3** লাগে (Intel Haswell ২০১৩ বা পরের)। পুরনো CPU থাকলে upgrade-এর আগে দেখুন:

```bash
/lib64/ld-linux-x86-64.so.2 --help | grep supported
```

---

## 05.3 Disk ⭐⭐

### সোনার নিয়ম

| নিয়ম | কেন |
|---|---|
| **Enterprise SSD/NVMe, PLP সহ** | Ceph প্রতিটা write-এ `fsync` করে। PLP (বিদ্যুৎ গেলেও বাঁচার capacitor) ছাড়া SSD তখন HDD-র মতো ধীর |
| **RAID card নয়, HBA (IT mode)** | Ceph নিজে কপি রাখে। RAID card disk-এর আসল স্বাস্থ্য লুকায় |
| OS আলাদা disk-এ (mirror করা) | OS ও OSD একসাথে মানে "slow OSD"-র সাধারণ কারণ |
| প্রতি server-এ একই রকম disk | ভারসাম্য সহজ |
| ১ TB-র ছোট disk নয় | Metadata-তেই অনেক জায়গা যায় |

### কেনার আগে পরীক্ষা

⚠️ এই command disk-এর সব data মুছে দেয়:

```bash
sudo fio --name=osd-test --filename=/dev/sdX --ioengine=libaio --direct=1 --fsync=1 \
  --rw=randwrite --bs=4k --iodepth=1 --runtime=60 --time_based
```

| ফল (IOPS) | রায় |
|---|---|
| ১০,০০০+ | চমৎকার, enterprise |
| ১,০০০–১০,০০০ | চলবে |
| ৫০০-এর নিচে (SSD হয়েও) | Consumer SSD, Ceph-এ কষ্ট পাবেন ❌ |

এগুলো আমার অভিজ্ঞতার মাপকাঠি, official সীমা নয়।

### HDD-র সাথে NVMe: DB/WAL

HDD cluster-এ BlueStore-এর সূচিপত্র (**DB/WAL**) একটা ভাগ করা SSD/NVMe-তে রাখলে ছোট write অনেক দ্রুত হয়।

| DB disk | সর্বোচ্চ কয়টা HDD |
|---|---|
| SATA/SAS SSD | ৫ |
| NVMe (PCIe Gen4+) | ১৫ |

মাপ: HDD-র অন্তত **২.৫%** (Squid থেকে পরামর্শ)। ১৬ TB HDD → ৪০০ GB DB। RBD-তে কম, RGW/CephFS-এ বেশি লাগে।

⚠️ সেই একটা NVMe মরলে তার উপর নির্ভর করা **সব** HDD-র OSD একসাথে মরে। ১৫টা একসাথে হারানো সহ্য হবে তো?

---

## 05.4 Network

| ব্যবহার | ন্যূনতম | ভালো |
|---|---|---|
| শেখা, HDD ছোট | 1 GbE | 10 GbE |
| HDD production | 10 GbE | 25 GbE |
| NVMe | 25 GbE | 100 GbE |

- **২টা port bond (LACP), ২টা আলাদা switch-এ।** এক switch মরলেও server বাঁচে।
- **MTU সব জায়গায় সমান**: হয় সবখানে 1500, নয় সবখানে 9000। মেশালে ভূতুড়ে সমস্যা (Module 38)।

একটা হিসাব: একটা NVMe ৩ GB/s পড়ে। 10 GbE মোটে ~1.2 GB/s। মানে **একটা** NVMe-ই পুরো network ভরে ফেলে! NVMe কিনলে network-এও খরচ করুন।

---

## 05.5 Capacity-র আসল হিসাব ⭐⭐

৪ server × ৪ disk × ৪ TB = ৬৪ TB raw। ব্যবহার করতে পারবেন কত?

| ধাপ | হিসাব | থাকল |
|---|---|---|
| Raw | 4 × 4 × 4 | ৬৪ TB |
| একটা server মরলেও বাকিরা যেন সব কপি রাখতে পারে | 64 − 16 | ৪৮ TB |
| ৮৫%-এ সতর্কতা (`nearfull`), তার নিচে থাকব | × 0.85 | ৪০.৮ TB |
| ৩ কপি | ÷ 3 | **১৩.৬ TB** ✅ |

৬৪ TB কিনে নিশ্চিন্তে ১৩.৬ TB! এই সংখ্যাটা কেনার **আগে** boss-কে দেখান।

Script দিয়ে (`labs/scripts/capacity.py`):

```bash
python3 capacity.py --hosts 4 --disks 4 --size-tb 4 --replica 3
python3 capacity.py --hosts 7 --disks 12 --size-tb 16 --ec 4+2
```

```
Raw                      : 64.0 TB
১ host হারানোর জায়গা রেখে : 48.0 TB
85% সীমা                 : 40.8 TB
নিরাপদ ব্যবহারযোগ্য       : 13.6 TB  (raw-এর 21%)
```

💡 Disk-এর গায়ে লেখা TB (১০০০-এর গুণে), Ceph দেখায় TiB (১০২৪-এর গুণে)। ৪ TB disk = ৩.৬৪ TiB। "জায়গা চুরি গেছে" নয়!

---

## 05.6 কতগুলো server?

| Server | কী হয় |
|---|---|
| ৩ | চলে। একটা মরলে সেরে উঠতে পারে না (চতুর্থ জায়গা নেই), শুধু অপেক্ষা |
| **৪** | একটা মরলে নিজে সেরে ওঠে ⭐ |
| ৫+ | EC 2+2 আরামে, একটা মরলে ক্ষতি কম |
| ৭+ | EC 4+2 আরামে (৬ লাগে, ১টা বাড়তি) |

💡 **একই টাকায় কম বড় server-এর চেয়ে বেশি ছোট server ভালো।** ৪টার একটা মরলে ২৫% data নতুন করে কপি হবে; ১০টার একটা মরলে মাত্র ১০%।

---

## 05.7 তিনটা নমুনা ফর্দ

| | ছোট অফিস (Proxmox) | মাঝারি (VM + S3) | বড় archive |
|---|---|---|---|
| Server | ৪ | ৬ | ১০ |
| Disk (প্রতি server) | ৪× ৩.৮ TB NVMe | ৬× NVMe | ১২× ২০ TB HDD + ২× NVMe (DB) |
| RAM | ১২৮ GB (VM সহ আরও) | ১২৮ GB | ১৯২ GB |
| Network | ২× 25 GbE | ২× 25 GbE | ২× 25 GbE |
| নিয়ম | ৩ কপি | ৩ কপি (VM), EC 2+2 (S3) | EC 6+2 |

---

## ✅ Checkpoint

1. ৫ host × ৬ disk × ৮ TB, ৩ কপি: নিরাপদ জায়গা? (script দিয়ে মেলান: ৫৪.৪ TB)
2. একটা বন্ধু সস্তা consumer NVMe কিনতে চায়। তাকে কোন দুটো শব্দ বলবেন? (**PLP**, `fsync`)
3. ১৫টা HDD-র DB একটা NVMe-তে: ঝুঁকি কী?

---

[⬅ পূর্ববর্তী: Lab](04-lab-mini-ceph.md) | [Course home](README.md) | [পরবর্তী: Server প্রস্তুতি ➡](06-server-preparation.md)
