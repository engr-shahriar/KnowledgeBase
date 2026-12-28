# Module 16: RBD: Network-এর ওপারে একটা Hard Disk

[⬅ পূর্ববর্তী: CephX](15-cephx-users-and-keys.md) | [Course home](README.md) | [পরবর্তী: RBD Advanced ➡](17-rbd-advanced.md)

**Level:** Intermediate · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph; `map` অংশে VM)

---

## 16.1 RBD কী? ⭐

RBD (RADOS Block Device) = Ceph-এর ভেতরে রাখা **নকল hard disk**। আপনার server বা VM ভাবে তার গায়ে একটা `/dev/...` লেগে আছে, আসলে সেটা ৪ MB করে টুকরো হয়ে সারা cluster-এ ছড়ানো।

| শব্দ | মানে |
|---|---|
| **image** | একটা নকল disk |
| **thin provisioning** | ১০০ GB-র disk বানালেও খালি অবস্থায় প্রায় ০ জায়গা |
| **map** | server-এ `/dev/rbd0` হিসেবে লাগানো |
| **snapshot** | ওই মুহূর্তের ছবি |

⚠️ সবচেয়ে বড় ভুল: একই image দুই server-এ লাগিয়ে দুটোতেই ext4 mount। ext4 জানে না অন্য কেউ লিখছে, filesystem **নষ্ট** হবে। ভাগাভাগি লাগলে CephFS (Module 18)।

---

## 16.2 প্রথম image

```bash
ceph osd pool create vms
rbd pool init vms                     # application = rbd বসিয়ে দেয়
rbd create vms/web01 --size 20G
rbd ls -l vms
rbd info vms/web01
```

```
rbd image 'web01':
	size 20 GiB in 5120 objects
	order 22 (4 MiB objects)
	snapshot_count: 0
	block_name_prefix: rbd_data.5e1b2f3c4d5e
	format: 2
	features: layering, exclusive-lock, object-map, fast-diff, deep-flatten
```

| লাইন | মানে |
|---|---|
| `5120 objects` | পুরো ভরলে এত টুকরো |
| `block_name_prefix` | RADOS-এ object-এর নাম এভাবে শুরু |
| `features` | নিচে |

| Feature | কাজ |
|---|---|
| `layering` | clone সম্ভব |
| `exclusive-lock` | একসাথে একজন লেখক |
| `object-map` | কোন টুকরো আছে তার তালিকা, `du` ও `diff` দ্রুত |
| `fast-diff` | backup দ্রুত |
| `deep-flatten` | snapshot সহ clone আলাদা করা |

---

## 16.3 জায়গার হিসাব

```bash
rbd du vms
```

```
NAME   PROVISIONED  USED
web01       20 GiB   0 B
```

File মুছলে জায়গা ফেরে না কেন? Filesystem শুধু সূচি থেকে নাম কাটে। Ceph-কে জানাতে **TRIM/discard** লাগে:

```bash
sudo fstrim -av                  # VM-এর ভেতরে
sudo systemctl enable --now fstrim.timer
```

VM-এর disk-এ discard চালু থাকতে হবে (Module 23)।

---

## 16.4 Linux server-এ লাগানো (kernel client) ⭐

(Kernel module দরকার, তাই container lab-এ নয়, VM বা আসল server-এ।)

```bash
sudo apt install ceph-common                      # 🟠 Ubuntu/Debian
sudo dnf install ceph-common                      # 🔴 RHEL (Ceph repo লাগবে)
# /etc/ceph/ceph.conf ও ceph.client.web.keyring রাখুন (Module 15)
sudo rbd --id web device map vms/web01
```

```
/dev/rbd0
```

```bash
sudo mkfs.xfs -K /dev/rbd0                        # শুধু প্রথমবার! সব মোছে ⚠️
sudo mkdir -p /data && sudo mount /dev/rbd0 /data
rbd device ls
sudo umount /data && sudo rbd device unmap /dev/rbd0
```

`-K` মানে mkfs-এর শুরুতে discard কোরো না, বড় image-এ সময় বাঁচে।

### Reboot-এর পরেও লাগুক

`/etc/ceph/rbdmap`:

```
vms/web01  id=web,keyring=/etc/ceph/ceph.client.web.keyring
```

`/etc/fstab`:

```
/dev/rbd/vms/web01  /data  xfs  noauto,noatime  0 0
```

```bash
sudo systemctl enable --now rbdmap.service
```

💡 `/dev/rbd/vms/web01` নামটা স্থায়ী; `/dev/rbd0`-র নম্বর বদলাতে পারে। আর `noauto`, কারণ mount করবে `rbdmap`, network আসার পরে। বাদ দিলে server boot-এ আটকাতে পারে।

### "RBD image feature set mismatch"

```
rbd: sysfs write failed
RBD image feature set mismatch. You can disable features unsupported by the kernel with "rbd feature disable vms/web01 ..."
```

Kernel পুরনো। message-এ যা বলেছে তাই করুন, বা kernel নতুন করুন। Tentacle থেকে `map` msgr2 চায়, তার জন্য kernel 5.11+।

---

## 16.5 বড় করা

```bash
rbd resize vms/web01 --size 40G
sudo xfs_growfs /data                 # XFS: mount point
sudo resize2fs /dev/rbd0              # ext4: device
```

দুই ধাপ: আগে disk, পরে filesystem। Data নড়ে না, mount খোলা রেখেই হয়।

⚠️ ছোট করা (`--allow-shrink`) মানে শেষ অংশ কেটে ফেলা। Filesystem আগে ছোট না করলে data শেষ। XFS ছোটই হয় না।

---

## 16.6 মোছা, আর Trash ⭐

```bash
rbd trash mv vms/web01                # recycle bin
rbd trash ls vms
rbd trash restore vms/5e1b2f3c4d5e    # id দিয়ে ফেরত
rbd trash purge vms                   # bin খালি
rbd rm vms/old                        # সরাসরি, ফেরে না
```

`rbd rm`-এর বদলে `rbd trash mv` অভ্যাস করুন। মেয়াদ দেওয়া যায়: `rbd trash mv vms/web01 --expires-at "7 days"`।

### "image has watchers"

```
rbd: error: image still has watchers
```

কেউ এখনো ব্যবহার করছে। কে?

```bash
rbd status vms/web01
```

```
Watchers:
	watcher=192.168.50.21:0/2912 client.24123 cookie=18446462598732840961
```

ওই IP-তে গিয়ে unmap করুন বা VM বন্ধ করুন। Client machine মরে গিয়ে থাকলে ৩০ সেকেন্ডে watcher নিজে যায়।

---

## 16.7 গতি মাপা

```bash
rbd bench --io-type write --io-size 4K --io-threads 16 --io-total 200M vms/web01
rbd bench --io-type read --io-pattern rand --io-size 4K --io-total 200M vms/web01
rbd perf image iotop                  # কোন VM সবচেয়ে ব্যস্ত (mgr rbd_support)
```

⚠️ `bench --io-type write` image-এর ভেতরে **লেখে**। Data-ওয়ালা image-এ কখনো নয়।

---

## 🧪 অনুশীলন (mini-ceph)

1. ১০ GB image বানান, `rbd du` দেখুন, `rbd bench` দিয়ে ১০০ MB লিখুন, আবার দেখুন।
2. Trash-এ ফেলে ফেরত আনুন।
3. `rbd info`-র prefix নিয়ে `rados -p vms ls | grep PREFIX | wc -l` দিয়ে টুকরো গুনুন।

---

[⬅ পূর্ববর্তী: CephX](15-cephx-users-and-keys.md) | [Course home](README.md) | [পরবর্তী: RBD Advanced ➡](17-rbd-advanced.md)
