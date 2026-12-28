# Module 38: Troubleshooting: Client, CephFS, RBD, S3, Network ও cephadm

[⬅ পূর্ববর্তী: Troubleshooting](37-troubleshooting-mon-mgr.md) | [Course home](README.md) | [পরবর্তী: Cheatsheet ➡](39-cheatsheet.md)

**Level:** Expert ⭐⭐ · **সময়:** ৪ ঘণ্টা · **Hands-on:** আংশিক

---

## 38.1 "Ceph ঠিক আছে, আমারটা চলে না" ⭐⭐

`ceph -s` HEALTH_OK, কিন্তু একজন client পারছে না। ঐ **client machine থেকে** চার ধাপ:

```bash
nc -zv 192.168.50.11 3300                  # ১. MON পর্যন্ত রাস্তা?
nc -zv 192.168.50.13 6800                  # ২. OSD পর্যন্তও? (অনেকেই ভোলে ⭐)
ceph --id web -s                           # ৩. পরিচয় ঠিক?
rbd --id web ls vms                        # ৪. অনুমতি ঠিক?
```

| ভুল | মানে |
|---|---|
| ঝুলে, `timed out` | রাস্তা/firewall |
| `RADOS permission denied` / `Operation not permitted` | key ভুল, বা caps কম |
| `RADOS object not found (error connecting)` | keyring/conf file পাচ্ছে না |
| `invalid argument (error connecting)` | keyring-এর লেখা নষ্ট |
| `ls` চলে, পড়া-লেখা **ঝুলে** | MON খোলা, **OSD port বন্ধ** (6800–7568) বা MTU |

Client কি blocklist-এ?

```bash
ceph osd blocklist ls | grep 192.168.50.21
ceph osd blocklist rm 192.168.50.21:0/3710147553
```

---

## 38.2 RBD

| লক্ষণ | কারণ ও ওষুধ |
|---|---|
| `rbd map` ঝুলে, `dmesg`-এ `libceph: ... socket closed` | OSD port, MTU |
| `feature set mismatch` | kernel পুরনো; `dmesg \| tail` দেখে feature বন্ধ |
| `key type not supported`, `error 524` | aes256k key, পুরনো kernel (Module 15.6) |
| `rbd unmap: Device or resource busy` | mount আছে? `lsof`, `dmsetup ls`, LVM VG সক্রিয় (`vgchange -an`) |
| VM জমে গেছে, Ceph-এ `slow ops` | ঐ image-এর PG: `ceph osd map vms rbd_data.PREFIX.0000000000000000` |
| Host crash-এর পর disk read-only | `rbd lock ls`, blocklist, caps-এ `profile rbd` (Module 17.8) |
| Reboot-এ আটকে যায় | fstab-এ `noauto`, `rbdmap.service` |

kernel client-এর ভেতরের খবর:

```bash
sudo cat /sys/kernel/debug/ceph/*/osdc | head        # কোন OSD-র জন্য অপেক্ষা ⭐
sudo dmesg -T | grep -E 'libceph|rbd' | tail
```

---

## 38.3 CephFS ⭐

### Mount হয় না

| ভুল | ওষুধ |
|---|---|
| `mount error 2 = No such file` | path/fs নাম ভুল: `ceph fs ls` |
| `mount error 13 = Permission denied` | user caps: `ceph fs authorize` |
| `mount error 110 = Connection timed out` | MON/MDS port, বা MDS active নেই |
| `mount error: no mds server is up` | `ceph fs status` |
| `unknown filesystem type 'ceph'` | `ceph-common` ও kernel module |

### Mount ঝুলে আছে

```bash
ceph fs status; ceph health detail
ceph tell mds.cephfs:0 dump_ops_in_flight | jq '.ops[] | {description, age, flag: .type_data.flag_point}' | head -40
ceph tell mds.cephfs:0 session ls | jq -r '.[] | select(.state!="open") | [.id,.state,.client_metadata.hostname] | @tsv'
sudo cat /sys/kernel/debug/ceph/*/mdsc               # client-এ
```

ক্রম: (১) metadata pool-এর PG ঠিক? (২) কোনো client caps ছাড়ছে না? তাকে restart/evict (৩) MDS `ceph mds fail cephfs:0` দিয়ে বদলি বসানো।

Client evict হয়ে গেলে: `sudo umount -f -l /mnt/cephfs`, আবার mount। (`recover_session=clean` mount option দিলে নিজে ফেরে, তবে না-লেখা data যায়।)

### MDS বারবার crash / damaged 🔥

```bash
ceph fs status
ceph tell mds.cephfs:0 damage ls
ceph fs fail cephfs                                         # চলন্ত filesystem-এ পরের দুটো চলে না
cephfs-journal-tool --rank=cephfs:0 journal inspect        # "OK" চাই
cephfs-journal-tool --rank=cephfs:0 journal export /backup/journal.bin
```

⚠️ `journal reset`, `cephfs-table-tool ... reset`, `cephfs-data-scan` হলো অপারেশন টেবিলের ছুরি। আগে metadata pool-এর কপি, https://docs.ceph.com/en/latest/cephfs/disaster-recovery-experts/ পুরো পড়া, সম্ভব হলে mailing list। Journal ঠিক থাকলে `ceph fs set cephfs joinable true` দিয়ে আবার চালু করুন, তারপর নিরাপদ পরীক্ষা:

```bash
ceph tell mds.cephfs:0 scrub start / recursive
ceph tell mds.cephfs:0 scrub status
```

### MDS RAM খেয়ে মরছে

চালু হতে গিয়ে OOM হলে: `mds_cache_memory_limit` বাড়ান, server-এ সাময়িক swap দিন, client-দের অধিকাংশ বন্ধ রাখুন।

---

## 38.4 RGW / S3 ⭐

| লক্ষণ | কারণ |
|---|---|
| `403 SignatureDoesNotMatch` | secret ভুল; `rgw_dns_name`/Host header মেলে না; proxy header বদলাচ্ছে |
| `403 RequestTimeTooSkewed` ⭐ | client-এর **ঘড়ি** ১৫ মিনিটের বেশি ভুল |
| `403 AccessDenied` | policy, অন্যের bucket |
| `403 QuotaExceeded` | quota |
| `404 NoSuchBucket`, অথচ আছে | virtual-host vs path style; `rgw_dns_name` |
| `503 SlowDown` | OSD/index ধীর, RGW thread শেষ |
| `500`/চালুই হয় না | pool বানাতে পারছে না: PG সীমা; `ceph osd pool ls \| grep rgw` |
| `411`/বড় upload ভাঙে | সামনের nginx: `client_max_body_size 0; proxy_request_buffering off;` |
| Bucket `ls` ধীর | shard (Module 21.6) |
| জায়গা ফেরে না | GC, multipart, পুরনো version |

```bash
radosgw-admin gc list --include-all | jq length
radosgw-admin bucket check --bucket=photos            # শুধু দেখা; --fix সাবধানে
ceph config set client.rgw debug_rgw 20               # তারপর request, তারপর:
ceph config rm client.rgw debug_rgw
```

Client দিক: `aws --debug s3 ls ... 2>&1 | grep -iE 'host:|canonical|status'`।

---

## 38.5 Network: নীরব খুনি ⭐⭐

| লক্ষণ | সন্দেহ |
|---|---|
| Heartbeat ঠিক, IO ঝুলে | **MTU** কোথাও ১৫০০ |
| `wrongly marked me down` | packet হারাচ্ছে |
| শুধু এক জোড়া host-এর মধ্যে | cable, bond-এর এক পা, switch port |
| শুধু কিছু সংযোগ ধীর | LACP hash, এক link পূর্ণ |
| নতুন server যোগের পর | duplicate IP, MTU, ভুল VLAN |

সব জোড়া একবারে:

```bash
for a in ceph1 ceph2 ceph3; do for b in 11 12 13; do
  ssh $a "ping -M do -s 8972 -c 2 -W 1 -q 192.168.50.$b >/dev/null && echo '$a → .$b OK' || echo '$a → .$b FAIL'"
done; done
ip -s link | grep -A1 -E 'RX:|TX:'
cat /proc/net/bonding/bond0 | grep -E 'Slave|Status|Speed'
```

MTU ঠিক করা না গেলে সবাইকে ১৫০০-তে নামান। মিশ্রের চেয়ে ধীর-কিন্তু-সমান ভালো।

---

## 38.6 cephadm ⭐

| লক্ষণ | ওষুধ |
|---|---|
| `ceph orch` ঝুলে | `ceph mgr fail` |
| `No orchestrator configured` | `ceph mgr module enable cephadm; ceph orch set backend cephadm` |
| কিছু বললে হয় না, error-ও নেই | `ceph orch status` → `Paused`? `ceph orch resume` ⭐ |
| `CEPHADM_HOST_CHECK_FAILED` | `ceph cephadm check-host ceph3`; hostname, podman, chrony |
| Host `Offline` | SSH (নিচে) |
| `Failed to infer CIDR network` | `ceph config set mon public_network 192.168.50.0/24` |
| Daemon `error` | `sudo cephadm logs --name NAME`; `ceph orch daemon redeploy NAME` |
| Port already in use | `sudo ss -tlnp \| grep 9100` |
| Image pull ব্যর্থ | `sudo podman pull quay.io/ceph/ceph:v20.2.6`; proxy, disk |
| `CEPHADM_STRAY_DAEMON` | পুরনো/ম্যানুয়াল daemon; adopt করুন বা সরান |

**SSH নিজে পরীক্ষা, cephadm যেভাবে করে:**

```bash
ceph cephadm get-ssh-config > /tmp/ssh_config
ceph config-key get mgr/cephadm/ssh_identity_key > /tmp/k; chmod 600 /tmp/k
ssh -F /tmp/ssh_config -i /tmp/k root@ceph3 hostname
rm -f /tmp/k
```

**Bootstrap মাঝপথে ব্যর্থ, আবার শুরু:**

```bash
sudo cephadm ls | jq -r '.[0].fsid'
sudo cephadm rm-cluster --fsid THAT-FSID --force              # 🔥 ঐ host-এর সব Ceph; fsid তিনবার মেলান
```

`--zap-osds` যোগ করলে disk-ও মোছে।

---

## 38.7 Dashboard

| লক্ষণ | ওষুধ |
|---|---|
| Page আসে না | `ceph mgr services`; URL **active** MGR-এর, বদলায় ⭐ |
| `Module 'dashboard' has failed` | `ceph mgr module disable dashboard; ceph mgr module enable dashboard`; package নেই কি? |
| Password ভুলে গেছি | `ceph dashboard ac-user-set-password admin -i pass.txt` |
| Account locked | `ceph dashboard ac-user-enable admin` |
| Grafana খালি | `ceph dashboard set-grafana-frontend-api-url`, certificate browser-এ একবার মেনে নিন |

---

## 🧪 অনুশীলন (mini-ceph)

1. `iptables -A OUTPUT -p tcp --dport 6800:7568 -j DROP`-এর মতো অবস্থা ভাবুন: `ceph -s` চলবে? `rados put`? কেন?
2. একটা keyring-এ একটা অক্ষর বদলে কোন error আসে দেখুন।
3. S3 client-এর ঘড়ি ২০ মিনিট এগিয়ে (`faketime`) request করুন।

---

[⬅ পূর্ববর্তী: Troubleshooting](37-troubleshooting-mon-mgr.md) | [Course home](README.md) | [পরবর্তী: Cheatsheet ➡](39-cheatsheet.md)
