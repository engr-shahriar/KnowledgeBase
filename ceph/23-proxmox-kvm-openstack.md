# Module 23: Proxmox, KVM/libvirt ও OpenStack-এর সাথে Ceph

[⬅ পূর্ববর্তী: NFS, SMB ও NVMe-oF](22-nfs-smb-nvmeof.md) | [Course home](README.md) | [পরবর্তী: Kubernetes ➡](24-kubernetes-rook-csi.md)

**Level:** Intermediate → Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** VM / আসল server (ডকুমেন্ট থেকে; আমাদের lab-এ চালানো হয়নি)

---

## 23.1 VM-এর disk Ceph-এ রাখলে কী পান? ⭐⭐

- **Live migration**: চলন্ত VM এক server থেকে অন্যটায়, disk কপি লাগে না।
- **HA**: server মরলে VM অন্যটায় চালু, disk তো Ceph-এই।
- **Snapshot, clone** সেকেন্ডে।

QEMU সরাসরি **librbd** দিয়ে কথা বলে; `/dev/rbd0` লাগে না।

---

## 23.2 Proxmox VE ⭐⭐

Proxmox VE 9.2-তে নতুন Ceph installation-এর default **Tentacle 20.2**, Squid-ও বেছে নেওয়া যায়।

### পথ ১: Proxmox নিজেই Ceph চালাবে (hyper-converged)

৩+ node, প্রতিটায় খালি disk, আলাদা ১০/২৫ GbE network। GUI: **Datacenter → Node → Ceph → Install**। CLI-তে:

```bash
pveceph install --repository no-subscription       # প্রতি node-এ
pveceph init --network 10.10.10.0/24               # একবার, প্রথম node-এ
pveceph mon create                                 # ৩ node-এ
pveceph mgr create                                 # ২+ node-এ
pveceph osd create /dev/nvme1n1                    # প্রতি disk
pveceph pool create vms --add_storages             # pool + Proxmox storage একসাথে
```

⭐ Proxmox-এর Ceph-এ `cephadm` বা `ceph orch` নেই। Daemon সরাসরি systemd: `systemctl restart ceph-osd@3`, log `/var/log/ceph/`। এই course-এর `ceph ...` command সব চলে, `ceph orch ...` গুলো বাদে।

| কাজ | cephadm | Proxmox |
|---|---|---|
| OSD বানানো | `ceph orch apply osd` | `pveceph osd create` |
| OSD সরানো | `ceph orch osd rm` | `pveceph osd destroy` |
| Upgrade | `ceph orch upgrade` | apt + wiki-র ধাপ |
| Config | `ceph config set` | একই, আর `/etc/pve/ceph.conf` |

⚠️ তিন-node Proxmox + Ceph জনপ্রিয়, কিন্তু মনে রাখুন: এক node মরলে নিজে সেরে ওঠার জায়গা নেই (৩ কপি, ৩ host)। আর Corosync-কে Ceph-এর network-এ রাখবেন না; recovery-র চাপে Corosync হাঁফিয়ে উঠলে node-রা reboot নিতে পারে।

### পথ ২: বাইরের Ceph (যেমন আমাদের cephadm cluster)

Ceph-এ:

```bash
ceph osd pool create vms && rbd pool init vms
ceph auth get-or-create client.proxmox mon 'profile rbd' osd 'profile rbd pool=vms' mgr 'profile rbd pool=vms'
```

Proxmox-এ keyring রাখুন `/etc/pve/priv/ceph/ceph-ext.keyring` নামে (**storage-এর ID-র নামেই**), আর `/etc/pve/storage.cfg`:

```
rbd: ceph-ext
	monhost 192.168.50.11 192.168.50.12 192.168.50.13
	pool vms
	content images,rootdir
	username proxmox
	krbd 0
```

```bash
pvesm status
```

### VM disk-এর সঠিক সেটিং ⭐

- Controller **VirtIO SCSI single**, `discard=on`, `iothread=1`, `ssd=1`
- `cache=none` (default), বা বেশি write গতির জন্য `writeback` (librbd flush মানে, তাই journaling filesystem-এ নিরাপদ)

### aes256k key-বদল

নতুন Ceph-এ `AUTH_INSECURE_...` সতর্কতা দেখলে হাতে কিছু করবেন না। Proxmox-এর reference documentation-এর `pveceph_cephx_migration` অংশে তৈরি script আছে, চলন্ত VM সহ ধাপে ধাপে সারে। Kernel RBD/CephFS client-এর জন্য kernel 7.0+ লাগে।

---

## 23.3 KVM / libvirt ⭐

১. User ও pool:

```bash
ceph auth get-or-create client.libvirt mon 'profile rbd' osd 'profile rbd pool=vms' -o /etc/ceph/ceph.client.libvirt.keyring
sudo apt install qemu-system-x86 libvirt-daemon-system qemu-block-extra      # 🟠 rbd driver শেষেরটায়
sudo dnf install qemu-kvm libvirt libvirt-daemon-driver-storage-rbd          # 🔴
```

২. libvirt-কে key জানানো (**secret**):

```bash
UUID=$(uuidgen)
cat > secret.xml <<EOF
<secret ephemeral='no' private='no'>
  <uuid>$UUID</uuid>
  <usage type='ceph'><name>client.libvirt secret</name></usage>
</secret>
EOF
sudo virsh secret-define secret.xml
sudo virsh secret-set-value --secret $UUID --base64 "$(sudo ceph auth get-key client.libvirt)"
```

৩. VM-এর XML-এ (`virsh edit web01`):

```xml
<disk type='network' device='disk'>
  <driver name='qemu' type='raw' cache='none' discard='unmap'/>
  <source protocol='rbd' name='vms/web01'>
    <host name='192.168.50.11' port='6789'/>
    <host name='192.168.50.12' port='6789'/>
    <host name='192.168.50.13' port='6789'/>
  </source>
  <auth username='libvirt'>
    <secret type='ceph' uuid='UUID-HERE'/>
  </auth>
  <target dev='vda' bus='virtio'/>
</disk>
```

তৈরি disk image ঢোকানো:

```bash
qemu-img convert -p -O raw ubuntu.qcow2 rbd:vms/web01:id=libvirt
```

⚠️ RBD-তে সবসময় **raw**। qcow2-র ভেতরে RBD মানে দুইবার একই কাজ, ধীর।

৪. Storage pool হিসেবে (virt-manager-এ দেখাবে):

```bash
cat > rbdpool.xml <<EOF
<pool type='rbd'>
  <name>ceph-vms</name>
  <source>
    <name>vms</name>
    <host name='192.168.50.11' port='6789'/>
    <auth username='libvirt' type='ceph'><secret uuid='$UUID'/></auth>
  </source>
</pool>
EOF
sudo virsh pool-define rbdpool.xml && sudo virsh pool-start ceph-vms && sudo virsh pool-autostart ceph-vms
```

### ভুল ও ওষুধ

| ভুল | কারণ |
|---|---|
| `Unknown protocol 'rbd'` | `qemu-block-extra` / rbd driver নেই |
| `error connecting: Operation not permitted` | key/username মেলে না। `username='libvirt'`, `client.` নয় |
| `error connecting: Connection timed out` | MON-এর 3300/6789 বন্ধ |
| `Secret not found` | UUID এক নয়, বা অন্য host-এ secret বসাননি |

---

## 23.4 OpenStack (মূল ছবি)

| Service | Pool | কী |
|---|---|---|
| Glance | `images` | OS image (raw রাখুন ⭐) |
| Cinder | `volumes` | disk |
| Nova | `vms` | VM-এর নিজের disk |
| Cinder Backup | `backups` | backup |

```bash
ceph auth get-or-create client.glance mon 'profile rbd' osd 'profile rbd pool=images' mgr 'profile rbd pool=images'
ceph auth get-or-create client.cinder mon 'profile rbd' osd 'profile rbd pool=volumes, profile rbd pool=vms, profile rbd-read-only pool=images' mgr 'profile rbd pool=volumes, profile rbd pool=vms'
```

`cinder.conf`:

```ini
[ceph]
volume_driver = cinder.volume.drivers.rbd.RBDDriver
rbd_pool = volumes
rbd_ceph_conf = /etc/ceph/ceph.conf
rbd_user = cinder
rbd_secret_uuid = UUID-HERE
```

Glance-এ image raw থাকলে নতুন VM = RBD clone, মানে ২ সেকেন্ডে তৈরি। qcow2 হলে প্রতিবার পুরো কপি। Kolla-Ansible দিয়ে বসালে "external Ceph" অংশে keyring গুলো দিলেই হয়।

---

## ✅ Checkpoint

1. VM-এ ৫০ GB মুছলেন, `rbd du` কমল না। দুটো জিনিস দেখবেন, কী কী?
2. Proxmox cluster-এ `ceph orch ps` ভুল দেয়। সমস্যা?

<details><summary>উত্তর</summary>

1. VM disk-এ `discard=on` আছে কি না, আর VM-এর ভেতরে `fstrim` চলেছে কি না।
2. না। Proxmox-এর Ceph-এ orchestrator নেই। `systemctl` ও `pveceph` ব্যবহার করুন।

</details>

---

[⬅ পূর্ববর্তী: NFS, SMB ও NVMe-oF](22-nfs-smb-nvmeof.md) | [Course home](README.md) | [পরবর্তী: Kubernetes ➡](24-kubernetes-rook-csi.md)
