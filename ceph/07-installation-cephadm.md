# Module 07: Installation: cephadm দিয়ে পূর্ণ Cluster

[⬅ পূর্ববর্তী: Server প্রস্তুতি](06-server-preparation.md) | [Course home](README.md) | [পরবর্তী: CLI, `ceph -s` পড়া, Config ও Dashboard ➡](08-cli-status-config-dashboard.md)

**Level:** Beginner → Intermediate · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ ⭐⭐

---

## 07.1 কয় রকমে install করা যায়?

| উপায় | কখন |
|---|---|
| **cephadm** ⭐ | নতুন সব cluster। এই module |
| **Rook** | Kubernetes-এর ভেতরে (Module 24) |
| **Proxmox `pveceph`** | Proxmox VE-তে (Module 23) |
| Package দিয়ে হাতে | শেখার জন্য, ভেতরটা বুঝতে (Module 33) |
| ceph-deploy, ceph-ansible | ❌ পুরনো, নতুন কাজে নয় |

**cephadm** কী করে: প্রথম server-এ একটা ছোট cluster বানায় (**bootstrap**), তারপর সেই cluster-এর MGR নিজেই SSH দিয়ে বাকি server-এ container বসায়। আপনি বলেন "কী চাই", সে করে।

---

## 07.2 ধাপ ০: নকশা

Module 06-এর তালিকা শেষ তো? ৪টা server, ঘড়ি ঠিক, disk খালি, SSH চলছে।

---

## 07.3 ধাপ ১: cephadm আনা (শুধু ceph1-এ) ⭐

⚠️ **ফাঁদ:** Ubuntu 24.04-এর `apt install cephadm` দেয় **19.2.3 (Squid)**, যার মেয়াদ প্রায় শেষ। cephadm-এর version-ই ঠিক করে কোন Ceph বসবে। তাই সরাসরি আনুন:

```bash
CEPH_RELEASE=20.2.6
curl --fail --silent --show-error --remote-name --location \
  https://download.ceph.com/rpm-${CEPH_RELEASE}/el9/noarch/cephadm
chmod +x cephadm
sudo ./cephadm version
```

```
cephadm version 20.2.6 (...) tentacle (stable)
```

Path-এ `rpm` ও `el9` দেখে ঘাবড়াবেন না: এটা একটা Python file, Ubuntu-তেও চলে।

এবার system-এ বসিয়ে নিন, সাথে `ceph` command:

```bash
sudo ./cephadm add-repo --release tentacle
sudo ./cephadm install
sudo ./cephadm install ceph-common
which cephadm ceph
```

---

## 07.4 ধাপ ২: Bootstrap ⭐⭐

```bash
sudo cephadm bootstrap --mon-ip 192.168.50.11
```

২–৫ মিনিটে যা ঘটে:

1. Podman, LVM, ঘড়ি আছে কি না দেখে
2. Ceph image (`quay.io/ceph/ceph:v20.2.6`) নামায়
3. প্রথম MON ও MGR চালু
4. নিজের জন্য SSH key বানায় (`/etc/ceph/ceph.pub`)
5. Dashboard, Prometheus, Grafana, Alertmanager বসায়

শেষে:

```
Ceph Dashboard is now available at:

             URL: https://ceph1:8443/
            User: admin
        Password: x7k2m9qp4z

Enabling client.admin keyring and conf on hosts with "admin" label
...
Bootstrap complete.
```

⭐ **Password-টা এখনই লিখে রাখুন।** প্রথম login-এ বদলাতে বলবে।

### দরকারি option

| Option | কখন |
|---|---|
| `--cluster-network 10.10.0.0/24` | আলাদা cluster network সত্যিই চাইলে |
| `--ssh-user cephadmin` | root ছাড়া |
| `--skip-monitoring-stack` | আগে থেকেই নিজের Prometheus আছে |
| `--single-host-defaults` | একটামাত্র server-এ পরীক্ষা |
| `--registry-json file` | নিজের registry |
| `--apply-spec cluster.yaml` | host ও service সব একবারে (Module 09) |
| `--allow-fqdn-hostname` | hostname-এ dot থাকলে |

### যাচাই

```bash
sudo ceph -s
```

```
  cluster:
    id:     ...
    health: HEALTH_WARN
            OSD count 0 < osd_pool_default_size 3
  services:
    mon: 1 daemons, quorum ceph1
    mgr: ceph1.abcdef(active)
    osd: 0 osds: 0 up, 0 in
```

`HEALTH_WARN` স্বাভাবিক: এখনো একটাও disk নেই।

---

## 07.5 ধাপ ৩: বাকি server যোগ

**ক. SSH key পাঠান** (ceph1 থেকে):

```bash
for h in ceph2 ceph3 ceph4; do sudo ssh-copy-id -f -i /etc/ceph/ceph.pub root@$h; done
```

`Permission denied` এলে (root password বন্ধ): `sudo cat /etc/ceph/ceph.pub`-এর লাইনটা অন্য server-এর `/root/.ssh/authorized_keys`-এ হাতে বসান।

**খ. Cluster-কে জানান:**

```bash
sudo ceph orch host add ceph2 192.168.50.12
sudo ceph orch host add ceph3 192.168.50.13
sudo ceph orch host add ceph4 192.168.50.14
sudo ceph orch host label add ceph2 _admin
sudo ceph orch host ls
```

```
HOST   ADDR           LABELS  STATUS
ceph1  192.168.50.11  _admin
ceph2  192.168.50.12  _admin
ceph3  192.168.50.13
ceph4  192.168.50.14
4 hosts in cluster
```

| অংশ | মানে |
|---|---|
| নাম | `hostname`-এর উত্তরের সাথে হুবহু |
| IP | সবসময় দিন, DNS-এর ভরসায় নয় |
| `_admin` | এই host-এ admin key রাখো। শুধু বিশ্বস্ত ২টায় |

কয়েক মিনিট পর MON নিজে ৩টা হয়ে যাবে (সর্বোচ্চ ৫ পর্যন্ত):

```bash
sudo ceph orch ls
sudo ceph mon stat
```

৩টায় বেঁধে রাখতে:

```bash
sudo ceph orch apply mon --placement="3 ceph1 ceph2 ceph3"
sudo ceph orch apply mgr --placement="2 ceph1 ceph2"
```

---

## 07.6 ধাপ ৪: Disk → OSD ⭐

আগে দেখুন Ceph কী দেখছে:

```bash
sudo ceph orch device ls
```

```
HOST   PATH      TYPE  DEVICE ID    SIZE  AVAILABLE  REFRESHED  REJECT REASONS
ceph1  /dev/sdb  hdd   ...         20.0G  Yes        1m ago
ceph1  /dev/sdc  hdd   ...         20.0G  Yes        1m ago
ceph2  /dev/sdb  hdd   ...         20.0G  No         1m ago     Has a FileSystem
```

`No` হলে কারণ ডানে। সারাতে (⚠️ data মোছে):

```bash
sudo ceph orch device zap ceph2 /dev/sdb --force
```

**পথ ক: একটা একটা করে** (শেখার জন্য, আর সাবধানী মানুষের জন্য):

```bash
sudo ceph orch daemon add osd ceph1:/dev/sdb
```

**পথ খ: সব খালি disk** ⚠️ আগে মহড়া:

```bash
sudo ceph orch apply osd --all-available-devices --dry-run
sudo ceph orch apply osd --all-available-devices
```

⚠️⚠️ **পথ খ একটা চিরস্থায়ী আদেশ।** কাল কেউ backup-এর জন্য একটা নতুন disk লাগালে Ceph সেটাও খেয়ে ফেলবে! তাই কাজ শেষে বন্ধ করুন:

```bash
sudo ceph orch apply osd --all-available-devices --unmanaged=true
```

**পথ গ: spec file** (production-এর ঠিক পথ), Module 10।

---

## 07.7 ধাপ ৫: সবুজ হওয়া দেখা

```bash
sudo ceph -s
sudo ceph osd tree
sudo ceph orch ps
```

```
    health: HEALTH_OK
    osd: 8 osds: 8 up (since 2m), 8 in (since 3m)
```

🎉 আপনার নিজের Ceph cluster!

---

## 07.8 ধাপ ৬: প্রথম দিনের ৭টা কাজ ⭐

```bash
# ১. pool মুছা বন্ধ থাকুক (default-ই তাই, নিশ্চিত হোন)
sudo ceph config get mon mon_allow_pool_delete

# ২. converged server (VM-ও চলে) হলে Ceph-এর RAM কমান
sudo ceph config set mgr mgr/cephadm/autotune_memory_target_ratio 0.2

# ৩. host-এর গরমিল নিজে ধরুক
sudo ceph config set mgr mgr/cephadm/config_checks_enabled true

# ৪. PG-র লক্ষ্য ২০০ (ছোটখাটো cluster ছাড়া সবার জন্য পরামর্শ)
sudo ceph config set global mon_target_pg_per_osd 200
sudo ceph config set global mon_max_pg_per_osd 500

# ৫. cluster-এর নকশা file-এ রাখুন, Git-এ তুলুন
sudo ceph orch ls --export > my-cluster.yaml
```

৬. `/etc/ceph/ceph.client.admin.keyring`-এর কপি password manager-এ।
৭. একবার disk মরার মহড়া: `sudo ceph orch daemon stop osd.3`, দেখুন, `start`।

⚠️ `autotune_memory_target_ratio` default 0.7: মানে cephadm ধরে নেয় server-এর ৭০% RAM Ceph-এর। VM-ও একই server-এ থাকলে OOM!

---

## 07.9 আটকে গেলে

| Error | ওষুধ |
|---|---|
| `cephadm should be run as root` | `sudo` |
| `curl: (22) ... 404` | version নম্বর ভুল |
| `... already exists; delete or pass --allow-overwrite` | `/etc/ceph`-এ আগের চেষ্টার file |
| `hostname is a fully qualified domain name` | ছোট hostname দিন |
| `Cannot assign requested address` | `--mon-ip` এই server-এর IP নয় |
| `No time synchronization is active` | chrony চালু করুন |
| `Failed to connect to ... Please make sure that the host is reachable` | SSH key বসেনি |
| `does not match expected hostname` | `hostname` যা বলে সেই নাম দিন |
| `device ls` খালি | এক মিনিট পরে `ceph orch device ls --refresh` |
| `Failed to pull container image` | Internet/registry/proxy |

Log: `/var/log/ceph/cephadm.log`, আর চলন্ত: `sudo ceph -W cephadm`।

---

## 07.10 একদম মুছে নতুন করে শুরু

⚠️⚠️ **সব data চিরতরে যাবে। শুধু lab-এ।** প্রথমে cephadm যেন নতুন কিছু না বসায়:

```bash
FSID=$(sudo ceph fsid)
sudo ceph mgr module disable cephadm
```

তারপর **প্রতিটা** host-এ (একই FSID দিয়ে):

```bash
sudo cephadm rm-cluster --force --zap-osds --fsid "$FSID"
```

---

## 🧪 অনুশীলন

1. Bootstrap থেকে `HEALTH_OK` পর্যন্ত সময় মাপুন। মুছে আবার করুন, এবার দেখে না দেখে।
2. ইচ্ছা করে একটা disk-এ `mkfs.ext4` করে দেখুন `device ls` কী বলে। তারপর zap।
3. ভুল hostname দিয়ে `host add` করে error-টা চিনে রাখুন।

---

[⬅ পূর্ববর্তী: Server প্রস্তুতি](06-server-preparation.md) | [Course home](README.md) | [পরবর্তী: CLI, `ceph -s` পড়া, Config ও Dashboard ➡](08-cli-status-config-dashboard.md)
