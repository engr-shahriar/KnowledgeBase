# Module 06: Snapshot, Clone ও Backup

[⬅ পূর্ববর্তী](05-storage.md) | [Course home](README.md) | [পরবর্তী ➡](07-networking.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা

## ১. তিনটি জিনিস, তিন কাজ

| জিনিস | কী | Backup? |
|---|---|---|
| Snapshot | একটা মুহূর্তে ফেরার বিন্দু, একই storage-এ | ❌ না |
| Clone | আলাদা নতুন VM | ❌ নিজে নয় |
| Backup | অন্য জায়গায় স্বাধীন copy | ✅ |

## ২. Internal snapshot (সবচেয়ে সহজ)

```bash
virsh snapshot-create-as web1 before-update --description "apt upgrade-এর আগে"
virsh snapshot-list web1
virsh snapshot-revert web1 before-update
virsh snapshot-delete web1 before-update
```

সব তথ্য qcow2 file-এর ভেতরেই থাকে। raw disk-এ হয় না, আর UEFI VM-এ পুরনো libvirt/QEMU-তে ব্যর্থ হতে পারে।

## ৩. External (disk-only) snapshot

পুরনো file স্থির হয়ে যায়, নতুন লেখা যায় নতুন overlay file-এ।

```bash
virsh snapshot-create-as web1 pre --disk-only --atomic \
  --diskspec vda,snapshot=external
virsh domblklist web1          # vda এখন web1.pre দেখাচ্ছে
```

| অংশ | মানে |
|---|---|
| `--disk-only` | RAM নয়, শুধু disk |
| `--atomic` | সব হবে, নাহলে কিছুই না |
| `--diskspec vda,snapshot=external` | কোন disk, কীভাবে। বাদ দিতে `sda,snapshot=no` |
| `--quiesce` | guest agent দিয়ে filesystem flush করিয়ে নেয় (agent লাগে) |

### Overlay মিশিয়ে ফেলা (blockcommit)

```bash
virsh blockcommit web1 vda --active --pivot --shallow --wait
virsh domblklist web1                       # আবার web1.qcow2
virsh snapshot-delete web1 pre --metadata
sudo rm /var/lib/libvirt/images/web1.pre    # পড়ে থাকা overlay file
```

| অংশ | মানে |
|---|---|
| `--active` | যে file-এ এখন লেখা হচ্ছে সেটা commit করো |
| `--pivot` | শেষে VM-কে নিচের file-এ ফিরিয়ে আনো |
| **`--shallow`** | **শুধু ঠিক নিচের এক স্তরে** মেশাও |
| `--wait` | শেষ না হওয়া পর্যন্ত থাকো |

⚠️ **বড় ফাঁদ:** `--shallow` না দিলে সব পরিবর্তন chain-এর একদম নিচের **base image**-এ লেখা হয়। সেই base অন্য VM-ও ব্যবহার করলে সেগুলো নষ্ট হবে। সবসময় আগে `qemu-img info --backing-chain` দেখুন।

## ৪. Clone

```bash
virsh shutdown web1
sudo virt-clone --original web1 --name web2 --auto-clone
```

`--original` = কোন VM থেকে; `--auto-clone` = নতুন disk-এর নাম নিজে ঠিক করো। MAC address নতুন হয়, কিন্তু **hostname, SSH host key, machine-id একই থাকে**। বন্ধ অবস্থায় পরিষ্কার করুন:

```bash
sudo virt-sysprep -d web2 --hostname web2
```

`virt-sysprep` host key, log, machine-id ইত্যাদি মুছে VM-কে "নতুন" বানায়। ⚠️ এটা data মোছে, তাই শুধু clone/template-এ চালান। `--list-operations` দিলে কী কী করবে দেখা যায়।

## ৫. চালু VM-এর backup: `backup-begin`

```xml
<!-- backup.xml -->
<domainbackup mode='push'>
  <disks>
    <disk name='vda' backup='yes' type='file'>
      <target file='/backup/web1-full.qcow2'/>
      <driver type='qcow2'/>
    </disk>
  </disks>
</domainbackup>
```

```bash
virsh backup-begin web1 backup.xml
virsh domjobinfo web1              # অগ্রগতি
virsh domjobinfo web1 --completed  # শেষ ফল
virsh dumpxml web1 > /backup/web1.xml
```

`push` mode-এ libvirt নিজেই target file লেখে; VM চলতে থাকে। একাধিক disk থাকলে প্রতিটির নাম দিন, বাদ দিতে `backup='no'`। Target folder-এ QEMU user-এর লেখার অনুমতি লাগবে।

⚠️ Guest agent ছাড়া backup "crash-consistent" (হঠাৎ বিদ্যুৎ যাওয়ার মতো অবস্থা)। Database থাকলে DB-র নিজস্ব dump-ও নিন।

### Restore

```bash
virsh destroy web1
sudo cp /backup/web1-full.qcow2 /var/lib/libvirt/images/web1.qcow2
virsh define /backup/web1.xml      # VM মুছে গিয়ে থাকলে
virsh start web1
```

Restore পরীক্ষা না করা backup-কে backup ধরবেন না।

## 🧪 Practice

Snapshot → ইচ্ছা করে `sudo rm -rf /etc/nginx` → revert করে ফেরান।

---

[⬅ পূর্ববর্তী](05-storage.md) | [Course home](README.md) | [পরবর্তী ➡](07-networking.md)
