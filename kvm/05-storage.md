# Module 05: Storage: qcow2, qemu-img, pool ও volume

[⬅ পূর্ববর্তী](04-virsh-and-domain-xml.md) | [Course home](README.md) | [পরবর্তী ➡](06-snapshots-clone-backup.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা

## ১. Disk format

| Format | বৈশিষ্ট্য | কখন |
|---|---|---|
| **qcow2** | ব্যবহার অনুযায়ী বাড়ে, snapshot, backing file, compression | বেশিরভাগ সময় |
| **raw** | সরল, দ্রুততম, ঐ সুবিধা নেই | high-performance, block device |

## ২. `qemu-img`

```bash
qemu-img create -f qcow2 data.qcow2 10G        # নতুন disk
qemu-img info data.qcow2                       # virtual size বনাম আসল disk size
qemu-img resize data.qcow2 +5G                 # ৫ GB বাড়ানো (VM বন্ধ রেখে)
qemu-img convert -p -O qcow2 -c big.qcow2 small.qcow2   # compress করে নতুন copy
qemu-img convert -p -O raw data.qcow2 data.raw
qemu-img check data.qcow2                      # ক্ষতি আছে কিনা
```

| অংশ | মানে |
|---|---|
| `create -f qcow2` | এই format-এ বানাও |
| `10G` | virtual (সর্বোচ্চ) আকার |
| `-p` | progress দেখাও |
| `-O` | output format (বড় হাতের O) |
| `-c` | compress |

⚠️ চালু VM-এর disk-এ `resize`/`convert`/`check -r` চালাবেন না; image নষ্ট হতে পারে।

### Backing file (thin clone)

```bash
qemu-img create -f qcow2 -b /var/lib/libvirt/images/noble-base.img -F qcow2 \
  /var/lib/libvirt/images/web1.qcow2 10G
qemu-img info --backing-chain /var/lib/libvirt/images/web1.qcow2
```

`-b` = মূল (base) image, `-F` = তার format। নতুন file-এ শুধু **পরিবর্তন** জমা হয়, তাই মুহূর্তে তৈরি।

⚠️ Base image বদলানো বা মোছা মানে তার উপর দাঁড়ানো **সব VM নষ্ট**।

## ৩. Guest-এর ভেতরে disk বড় করা

Host-এ বড় করলেই guest-এর partition বড় হয় না:

```bash
# host (চালু VM হলে)
virsh blockresize web1 vda 20G
# guest-এর ভেতরে (ext4 root, partition 1)
sudo growpart /dev/vda 1
sudo resize2fs /dev/vda1       # XFS হলে: sudo xfs_growfs /
```

`growpart /dev/vda 1` = ১ নম্বর partition বড় করো; `resize2fs` = filesystem বড় করো।

## ৪. নতুন disk যোগ (hot-plug)

```bash
sudo qemu-img create -f qcow2 /var/lib/libvirt/images/web1-data.qcow2 10G
virsh attach-disk web1 /var/lib/libvirt/images/web1-data.qcow2 vdb \
  --subdriver qcow2 --persistent
virsh detach-disk web1 vdb --persistent
```

`vdb` = guest-এ নাম; `--subdriver qcow2` **অবশ্যই** দিন, নাহলে raw ধরে নিতে পারে; `--persistent` = এখন ও পরের boot-এও।

Guest-এ: `lsblk` → `sudo mkfs.ext4 /dev/vdb` → `sudo mount /dev/vdb /mnt`। `mkfs` disk-এর সব data মোছে, তাই `lsblk` দেখে নিশ্চিত হোন।

## ৫. Storage pool ও volume

**Pool** = disk রাখার জায়গা (folder, LVM, NFS, iSCSI, Ceph RBD)। **Volume** = pool-এর ভেতরের একটা disk।

```bash
virsh pool-define-as vmpool dir --target /var/lib/libvirt/vmpool
virsh pool-build vmpool          # folder বানাও
virsh pool-start vmpool
virsh pool-autostart vmpool
virsh pool-list --all
virsh pool-info vmpool

virsh vol-create-as vmpool d1.qcow2 10G --format qcow2
virsh vol-list vmpool
virsh vol-resize d1.qcow2 20G --pool vmpool
virsh vol-delete d1.qcow2 --pool vmpool
virsh pool-refresh vmpool        # হাতে কপি করা file চিনতে
```

| Pool type | ব্যবহার |
|---|---|
| `dir` | সাধারণ folder |
| `logical` | LVM; VM-প্রতি একটা LV, ভালো performance |
| `netfs` | NFS; অনেক host-এ shared, migration সহজ |
| `rbd` | Ceph cluster; distributed, HA |

```bash
virsh pool-define-as nfspool netfs --source-host 192.168.1.10 \
  --source-path /export/vms --target /var/lib/libvirt/nfs
```

## ৬. বন্ধ VM-এর disk-এর ভেতরে দেখা

```bash
sudo virt-ls -d web1 /var/log
sudo virt-cat -d web1 /etc/hostname
sudo guestmount -d web1 -i --ro /mnt      # শেষে: sudo guestunmount /mnt
```

`-d` = কোন domain; `-i` = OS নিজে চিনে mount; `--ro` = read-only। চালু VM-এ লেখার mode কখনো নয়।

## 🧪 Practice

VM-এ ২য় disk যোগ করে format ও mount করুন, `/etc/fstab`-এ রাখুন (`blkid` থেকে UUID)।

---

[⬅ পূর্ববর্তী](04-virsh-and-domain-xml.md) | [Course home](README.md) | [পরবর্তী ➡](06-snapshots-clone-backup.md)
