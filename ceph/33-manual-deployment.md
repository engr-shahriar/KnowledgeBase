# Module 33: হাতে বানানো Cluster: ভেতরের যন্ত্রাংশ চেনা

[⬅ পূর্ববর্তী: Backup ও Disaster Recovery](32-backup-and-disaster-recovery.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting-এর পদ্ধতি ও Health Code অভিধান ➡](34-troubleshooting-method.md)

**Level:** Expert · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph-ই তো হাতে বানানো!)

---

## 33.1 কেন শিখব, cephadm তো আছেই? ⭐

- Proxmox, পুরনো cluster, embedded system: সব package-ভিত্তিক।
- MON হারালে, MGR মরলে cephadm-ও মরা। তখন হাতই ভরসা (Module 37)।
- একবার হাতে বানালে "daemon" আর জাদু থাকে না।

Production-এ নতুন cluster? cephadm-ই নিন।

---

## 33.2 প্রথম MON

```bash
sudo apt install ceph-mon ceph-mgr ceph-osd ceph-mds ceph-volume radosgw      # সব host-এ
uuidgen                                                                        # fsid
```

`/etc/ceph/ceph.conf`:

```ini
[global]
fsid = a7f64266-0894-4f1e-a635-d0aeaca0e993
mon_host = 192.168.50.11,192.168.50.12,192.168.50.13
public_network = 192.168.50.0/24
```

তিনটা key বানিয়ে এক file-এ:

```bash
sudo ceph-authtool --create-keyring /tmp/ceph.mon.keyring --gen-key -n mon. --cap mon 'allow *'
sudo ceph-authtool --create-keyring /etc/ceph/ceph.client.admin.keyring --gen-key -n client.admin \
  --cap mon 'allow *' --cap osd 'allow *' --cap mds 'allow *' --cap mgr 'allow *'
sudo mkdir -p /var/lib/ceph/bootstrap-osd
sudo ceph-authtool --create-keyring /var/lib/ceph/bootstrap-osd/ceph.keyring --gen-key -n client.bootstrap-osd \
  --cap mon 'profile bootstrap-osd' --cap mgr 'allow r'
sudo ceph-authtool /tmp/ceph.mon.keyring --import-keyring /etc/ceph/ceph.client.admin.keyring
sudo ceph-authtool /tmp/ceph.mon.keyring --import-keyring /var/lib/ceph/bootstrap-osd/ceph.keyring
sudo chown ceph:ceph /tmp/ceph.mon.keyring
```

মানচিত্র বানিয়ে MON-এর জন্ম:

```bash
FSID=a7f64266-0894-4f1e-a635-d0aeaca0e993
monmaptool --create --fsid $FSID --addv ceph1 '[v2:192.168.50.11:3300,v1:192.168.50.11:6789]' /tmp/monmap
sudo chown ceph:ceph /tmp/monmap
sudo -u ceph mkdir -p /var/lib/ceph/mon/ceph-ceph1
sudo -u ceph ceph-mon --mkfs -i ceph1 --monmap /tmp/monmap --keyring /tmp/ceph.mon.keyring
sudo systemctl enable --now ceph-mon@ceph1
sudo ceph -s
sudo ceph mon enable-msgr2
sudo ceph config set mon auth_allow_insecure_global_id_reclaim false
```

⭐ `--mkfs` নামটা ভয়ের, কিন্তু এটা disk format করে না; MON-এর খালি database বানায়।

---

## 33.3 আরও MON

ceph2-তে (`ceph.conf` ও admin keyring কপি করে):

```bash
sudo ceph auth get mon. -o /tmp/mon.key
sudo ceph mon getmap -o /tmp/monmap
sudo chown ceph:ceph /tmp/mon.key /tmp/monmap
sudo -u ceph mkdir -p /var/lib/ceph/mon/ceph-ceph2
sudo -u ceph ceph-mon --mkfs -i ceph2 --monmap /tmp/monmap --keyring /tmp/mon.key
sudo systemctl enable --now ceph-mon@ceph2
sudo rm /tmp/mon.key /tmp/monmap
sudo ceph quorum_status | jq -r '.quorum_names[]'
```

💡 `public_network` না দিলে MON জানে না কোন IP-তে বসবে, আর quorum-এ যোগ হয় না। Lab বানাতে গিয়ে আমাদের ঠিক এটাই হয়েছিল।

---

## 33.4 MGR

```bash
sudo -u ceph mkdir -p /var/lib/ceph/mgr/ceph-ceph1
sudo ceph auth get-or-create mgr.ceph1 mon 'allow profile mgr' osd 'allow *' mds 'allow *' \
  -o /var/lib/ceph/mgr/ceph-ceph1/keyring
sudo chown ceph:ceph /var/lib/ceph/mgr/ceph-ceph1/keyring
sudo systemctl enable --now ceph-mgr@ceph1
```

---

## 33.5 OSD: `ceph-volume` ⭐⭐

```bash
sudo ceph-volume lvm create --data /dev/sdb
sudo ceph-volume lvm create --data /dev/sdc --block.db /dev/nvme0n1p1
sudo ceph-volume lvm create --data /dev/sdd --dmcrypt
sudo ceph-volume lvm batch --bluestore /dev/sd[b-e] --db-devices /dev/nvme0n1 --report     # মহড়া
sudo ceph-volume lvm list                         # কোন disk কোন OSD ⭐
```

এই এক command ভেতরে যা করে:

1. LVM logical volume বানায়, গায়ে লিখে রাখে "আমি osd.0, cluster অমুক" (LVM tag)
2. `ceph osd new` → MON থেকে নম্বর
3. `/var/lib/ceph/osd/ceph-0/`-এ keyring, `block` link
4. `ceph-osd --mkfs`
5. systemd service চালু

⭐ Tag গুলো **disk-এই** থাকে। তাই OS মরে গেলেও OSD disk অন্য/নতুন OS-এ বাঁচে:

```bash
sudo ceph-volume lvm activate --all               # package/Proxmox
sudo cephadm ceph-volume lvm list                 # cephadm host-এ দেখা
ceph cephadm osd activate ceph2                   # cephadm: নতুন OS-ওয়ালা host-এ পুরনো OSD জাগানো ⭐
```

---

## 33.6 MDS ও RGW

```bash
sudo -u ceph mkdir -p /var/lib/ceph/mds/ceph-ceph1
sudo ceph auth get-or-create mds.ceph1 mon 'allow profile mds' mgr 'allow profile mds' osd 'allow rw tag cephfs *=*' mds 'allow' \
  -o /var/lib/ceph/mds/ceph-ceph1/keyring
sudo chown ceph:ceph /var/lib/ceph/mds/ceph-ceph1/keyring
sudo systemctl enable --now ceph-mds@ceph1

sudo -u ceph mkdir -p /var/lib/ceph/radosgw/ceph-rgw.ceph1
sudo ceph auth get-or-create client.rgw.ceph1 mon 'profile rgw' osd 'profile rgw' \
  -o /var/lib/ceph/radosgw/ceph-rgw.ceph1/keyring
sudo chown ceph:ceph /var/lib/ceph/radosgw/ceph-rgw.ceph1/keyring
sudo ceph config set client.rgw.ceph1 rgw_frontends 'beast port=8000'
sudo systemctl enable --now ceph-radosgw@rgw.ceph1
```

---

## 33.7 `labs/node.sh` পড়ুন 🔍

আমাদের lab-এর `svc` command ঠিক এই কাজগুলোই করে, ১০০ লাইনের কম bash-এ। প্রতিটা লাইন এখন চিনতে পারবেন। একমাত্র বড় তফাত: LVM disk-এর বদলে একটা **file** (`bluestore_block_size`)।

---

## 33.8 পুরনো cluster-কে cephadm-এ আনা

```bash
sudo cephadm ls                                        # style: legacy
sudo cephadm adopt --style legacy --name mon.ceph1     # MON, তারপর MGR
ceph mgr module enable cephadm && ceph orch set backend cephadm
ceph cephadm generate-key
ceph cephadm get-pub-key > ceph.pub                    # সব host-এ ssh-copy-id
ceph orch host add ceph1 192.168.50.11
sudo cephadm adopt --style legacy --name osd.0         # একটা একটা করে
```

MDS ও RGW adopt হয় না; নতুন করে `ceph orch apply` দিয়ে, পুরনোটা বন্ধ। বিস্তারিত: https://docs.ceph.com/en/latest/cephadm/adoption/। ⚠️ Proxmox-এর Ceph-এ এটা করবেন না।

---

## 🧪 অনুশীলন

1. `docker exec -it node4 bash`-এ 33.3 হুবহু হাতে চালিয়ে চতুর্থ MON বসান, `ceph quorum_status`-এ নাম আসতে ১০–১৫ সেকেন্ড লাগে। তারপর `svc stop mon.node4` ও `ceph mon rm node4`।
2. `node.sh`-এর `add-osd` অংশ পড়ে প্রতিটা লাইনের পাশে বাংলায় মন্তব্য লিখুন।

---

[⬅ পূর্ববর্তী: Backup ও Disaster Recovery](32-backup-and-disaster-recovery.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting-এর পদ্ধতি ও Health Code অভিধান ➡](34-troubleshooting-method.md)
