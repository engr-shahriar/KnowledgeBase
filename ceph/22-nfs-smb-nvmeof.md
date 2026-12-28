# Module 22: NFS, SMB ও NVMe-oF: যারা Ceph-এর ভাষা জানে না

[⬅ পূর্ববর্তী: RGW Advanced](21-rgw-advanced.md) | [Course home](README.md) | [পরবর্তী: Proxmox, KVM/libvirt ও OpenStack-এর সাথে Ceph ➡](23-proxmox-kvm-openstack.md)

**Level:** Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** VM cluster (এ অংশ আমাদের container lab-এ চালানো হয়নি)

---

## 22.1 দোভাষী দরকার কেন?

VMware, Windows, পুরনো scanner, Mac: এরা `rbd` বা `cephfs` বোঝে না। Ceph তিনজন দোভাষী রাখে:

| কে আসছে | দোভাষী | পেছনে |
|---|---|---|
| Linux/Unix, VMware | **NFS** (Ganesha) | CephFS বা S3 bucket |
| Windows, Mac | **SMB** (Samba) | CephFS |
| VMware, যেকোনো OS (block) | **NVMe-oF** | RBD |

⚠️ সরাসরি CephFS/RBD mount করা গেলে সেটাই দ্রুত ও মজবুত। দোভাষী শুধু যখন উপায় নেই। **iSCSI gateway** বাতিলের পথে, নতুন কাজে NVMe-oF।

---

## 22.2 NFS ⭐

```bash
ceph nfs cluster create mynfs "2 ceph1 ceph2" --ingress --virtual_ip 192.168.50.101/24
ceph nfs cluster info mynfs
ceph nfs export create cephfs --cluster-id mynfs --pseudo-path /team --fsname cephfs --path=/team-a --client_addr 192.168.50.0/24
ceph nfs export ls mynfs --detailed
```

| অংশ | মানে |
|---|---|
| `"2 ceph1 ceph2"` | ২টা NFS server |
| `--ingress --virtual_ip` | ভাসমান IP, একটা মরলে অন্যটা |
| `--pseudo-path /team` | client যা দেখবে |
| `--path=/team-a` | CephFS-এর আসল folder |
| `--client_addr` | শুধু এই network ⭐ |

Client-এ:

```bash
sudo apt install nfs-common         # 🔴 nfs-utils
sudo mount -t nfs -o nfsvers=4.1,proto=tcp 192.168.50.101:/team /mnt/team
```

S3 bucket-ও NFS দিয়ে দেখানো যায়:

```bash
ceph nfs export create rgw --cluster-id mynfs --pseudo-path /photos --bucket photos
```

### NFS ঝামেলা

| লক্ষণ | দেখুন |
|---|---|
| `access denied by server` | `--client_addr`; pseudo-path বানান |
| `No such file or directory` | CephFS-এ folder আগে বানিয়েছেন? |
| Export তৈরি, তবু পুরনো | `ceph orch restart nfs.mynfs` |
| Port busy | host-এ kernel `nfs-server` চলছে (2049)। বন্ধ করুন |
| Failover-এ ~১ মিনিট থামে | NFS grace period, স্বাভাবিক |

```bash
ceph orch ps --daemon-type nfs
sudo cephadm logs --name nfs.mynfs.0.0.ceph1.abcdef -- --tail 50
```

---

## 22.3 SMB (Tentacle থেকে cephadm-এ) 🆕

```bash
ceph mgr module enable smb
ceph orch host label add ceph1 smb
ceph smb cluster create office user --define-user-pass=rahim%Str0ngPass --placement="label:smb"
ceph fs subvolumegroup create cephfs smbshares
ceph fs subvolume create cephfs docs --group_name smbshares --mode 777
ceph smb share create office docs cephfs --subvolume=smbshares/docs --path=/
ceph smb show
```

Windows-এ: `\\192.168.50.11\docs`। Linux থেকে পরীক্ষা:

```bash
smbclient //192.168.50.11/docs -U rahim -c 'ls'
```

Active Directory-তে যোগ:

```bash
ceph smb cluster create corp active-directory \
  --domain-realm=CORP.EXAMPLE.COM \
  --domain-join-user-pass=Administrator%Secret \
  --custom-dns=192.168.50.5 --placement="label:smb"
```

⚠️ Password command history-তে থেকে যায়। আসল কাজে YAML (`ceph smb apply -i file.yaml`) আর file-এর অনুমতি 600।

---

## 22.4 NVMe-oF: network-এর ওপারে NVMe disk ⭐

```bash
ceph osd pool create nvme-pool && rbd pool init nvme-pool
rbd create nvme-pool/esx-ds1 --size 500G
ceph orch apply nvmeof --group gw1 --placement="ceph1 ceph2"
```

তারপর চার ধাপ: subsystem → listener → host → namespace।

```bash
NQN=nqn.2016-06.io.spdk:prod
ceph nvmeof subsystem add  --nqn $NQN --gw-group gw1
ceph nvmeof listener add   --nqn $NQN --gw-group gw1 --host-name ceph1 --traddr 192.168.50.11 --trsvcid 4420
ceph nvmeof listener add   --nqn $NQN --gw-group gw1 --host-name ceph2 --traddr 192.168.50.12 --trsvcid 4420
ceph nvmeof host add       --nqn $NQN --gw-group gw1 --host-nqn nqn.2014-08.org.nvmexpress:uuid:client1
ceph nvmeof namespace add  --nqn $NQN --gw-group gw1 --rbd-pool nvme-pool --rbd-image-name esx-ds1
```

| শব্দ | উপমা |
|---|---|
| NQN | ঠিকানা (এই জগতের নাম) |
| subsystem | দোকান |
| listener | দোকানের দরজা (IP:port) |
| host | কোন খদ্দের ঢুকতে পারবে |
| namespace | তাকের জিনিস (disk) |

Linux client-এ:

```bash
sudo modprobe nvme-fabrics && sudo modprobe nvme-tcp
cat /etc/nvme/hostnqn                      # এটাই উপরের --host-nqn
sudo nvme connect-all --traddr 192.168.50.11 --transport tcp -l 1800 -s 8009
sudo nvme list
```

দুটো listener মানে **multipath**: একটা gateway মরলে অন্য পথে চলে।

⚠️ `--host-nqn "*"` মানে সবাই ঢুকতে পারে। শুধু lab-এ।

---

## 22.5 কোনটা কবে?

```
Linux server, নিজের নিয়ন্ত্রণে?  → সরাসরি CephFS / RBD
Windows/Mac user-দের folder?      → SMB
VMware datastore?                 → NVMe-oF (নয়তো NFS)
পুরনো Unix, printer, scanner?     → NFS / SMB
Application নতুন লিখছেন?          → S3
```

---

## ✅ Checkpoint

1. Linux web server-কে CephFS দেবেন, NFS দিয়ে না সরাসরি? কেন?
2. NFS client `access denied`। প্রথম দুটো জায়গা?

---

[⬅ পূর্ববর্তী: RGW Advanced](21-rgw-advanced.md) | [Course home](README.md) | [পরবর্তী: Proxmox, KVM/libvirt ও OpenStack-এর সাথে Ceph ➡](23-proxmox-kvm-openstack.md)
