# Module 39: Cheatsheet: দেয়ালে টাঙানোর পাতা

[⬅ পূর্ববর্তী: Troubleshooting](38-troubleshooting-clients-services.md) | [Course home](README.md) | [পরবর্তী: Capstone, Interview ও Roadmap ➡](40-capstone-interview-roadmap.md)

**Level:** সবার জন্য · **সময়:** হাতের কাছে রাখুন · **Hands-on:** না

---

## 39.1 প্রথম দেখা ⭐

```bash
ceph -s
ceph health detail
ceph osd tree
ceph osd df tree
ceph df
ceph orch ps
ceph log last 50
ceph crash ls-new
```

## 39.2 "আমি চাই..." ⭐⭐

| আমি চাই | Command |
|---|---|
| Host যোগ | `ceph orch host add ceph5 192.168.50.15 --labels osd` |
| Host reboot | `ceph orch host maintenance enter ceph2` … `exit ceph2` |
| Host বিদায় | `ceph orch host drain ceph2` → `ceph orch host rm ceph2` |
| খালি disk দেখা | `ceph orch device ls` |
| OSD যোগ | `ceph orch daemon add osd ceph1:/dev/sdb` |
| মরা disk বদল | `ceph orch osd rm 7 --replace --zap` |
| থামালে ক্ষতি? | `ceph osd ok-to-stop 7` |
| মোছা নিরাপদ? | `ceph osd safe-to-destroy 7` |
| OSD কোন host-এ | `ceph osd find 7` |
| Pool বানানো | `ceph osd pool create vms --bulk` |
| Pool-এর সব নিয়ম | `ceph osd pool get vms all` |
| Object কোথায় | `ceph osd map vms OBJECT` |
| VM disk | `rbd create vms/d1 --size 20G` |
| কে লাগিয়ে রেখেছে | `rbd status vms/d1` |
| Snapshot | `rbd snap create vms/d1@s1` |
| CephFS | `ceph fs volume create cephfs` |
| CephFS user | `ceph fs authorize cephfs client.web / rw` |
| S3 user | `radosgw-admin user create --uid=u --display-name=U` |
| Block user | `ceph auth get-or-create client.x mon 'profile rbd' osd 'profile rbd pool=vms'` |
| Upgrade | `ceph orch upgrade start --ceph-version 20.2.6` |
| Setting | `ceph config set osd osd_memory_target 6G` |
| আসলে কোনটা চলছে | `ceph tell osd.3 config get osd_memory_target` |
| ধীর OSD | `ceph osd perf \| sort -k2 -n \| tail` |
| Dashboard URL | `ceph mgr services` |
| MGR ঝাঁকুনি | `ceph mgr fail` |

## 39.3 বিপদের পাতা 🔥

| অবস্থা | প্রথম কাজ | Module |
|---|---|---|
| `ceph -s` ঝুলে | MON host, ঘড়ি, `df -h`, `ceph daemon mon.X mon_status` | 37 |
| OSD down | `dmesg -T`, `cephadm logs --name osd.N` | 35 |
| OSD_FULL | `osd df tree`, জায়গা বা ratio 0.96 সাময়িক | 35 |
| PG inactive | `pg dump_stuck`, `pg query` → কোন OSD চাই | 36 |
| inconsistent | `list-inconsistent-obj` → `pg repair` | 36 |
| unfound | মরা OSD ফেরান; `mark_unfound_lost` শেষে | 36 |
| Client ঝুলে, Ceph OK | OSD port, MTU, blocklist | 38 |
| `orch` কাজ করে না | `orch status` paused? `mgr fail` | 38 |
| VM ধীর | `osd perf`, `rbd perf image iotop` | 29 |

## 39.4 লাল command: দুইবার ভাবুন 🔴

`osd lost` · `osd purge` · `pool delete` · `device zap` · `mark_unfound_lost` · `force-create-pg` · `fs reset` · `journal reset` · `rm-cluster` · `--force` · `--yes-i-really-mean-it`

## 39.5 Port

| Port | কী |
|---|---|
| 3300 / 6789 | MON (msgr2 / পুরনো) |
| 6800–7568 | OSD, MGR, MDS |
| 8443 | Dashboard |
| 9283 / 9926 / 9100 | mgr, ceph, node exporter |
| 9095 / 9093 / 3000 | Prometheus / Alertmanager / Grafana |
| 2049 | NFS |
| 4420 / 8009 | NVMe-oF data / discovery |

## 39.6 সংখ্যা

| কী | মান |
|---|---|
| MON | ৩ বা ৫ |
| size / min_size | ৩ / ২ |
| nearfull / backfillfull / full | ৮৫ / ৯০ / ৯৫% |
| ভরা রাখুন | ৭০–৭৫% পর্যন্ত |
| RAM / OSD | ৪ GB লক্ষ্য, ৬–৮ রাখুন |
| PG / OSD | ১০০–২০০ |
| down → out | ১০ মিনিট |
| Object | ৪ MB |

## 39.7 Path

| | cephadm | package / Proxmox |
|---|---|---|
| Config | `/etc/ceph/ceph.conf` | একই |
| Data | `/var/lib/ceph/FSID/osd.3/` | `/var/lib/ceph/osd/ceph-3/` |
| Log | `journalctl -u ceph-FSID@osd.3` | `/var/log/ceph/ceph-osd.3.log` |
| Service | `ceph-FSID@osd.3` | `ceph-osd@3` |
| Shell | `sudo cephadm shell` | সরাসরি |

## 39.8 জ্যোতিষী `jq` ⭐

```bash
ceph osd tree -f json | jq -r '.nodes[] | select(.type=="osd" and .status=="down") | .name'
ceph osd df -f json | jq -r '.nodes | sort_by(-.utilization)[:5][] | "\(.name) \(.utilization|floor)%"'
ceph pg ls -f json | jq -r '.pg_stats[] | select(.state!="active+clean") | "\(.pgid) \(.state) \(.acting)"'
ceph osd metadata | jq -r '.[] | [.id,.hostname,.device_ids] | @tsv'
ceph config dump -f json | jq -r '.[] | [.section,.name,.value] | @tsv'
```

## 39.9 শব্দকোষ

| শব্দ | এক লাইনে |
|---|---|
| RADOS | সব কিছুর নিচের object ভাণ্ডার |
| MON / MGR / OSD / MDS / RGW | ভোটার / ম্যানেজার / disk-রক্ষী / CephFS লাইব্রেরিয়ান / S3 দরজা |
| CRUSH | কোথায় রাখব তার অঙ্ক |
| PG | object-এর ঝুড়ি |
| up / in | চলছে / data রাখার দলে আছে |
| acting set | এখন যে OSD-রা PG সামলাচ্ছে |
| peering | OSD-দের মিটিং: কার কাছে কী আছে |
| backfill / recovery | পুরোটা কপি / বাদ পড়াটুকু কপি |
| scrub | কপি মিলিয়ে দেখা |
| epoch | মানচিত্রের সংস্করণ নম্বর |
| quorum | MON-দের সংখ্যাগরিষ্ঠতা |
| BlueStore | OSD-র নিজের disk-লেখার পদ্ধতি |
| failure domain | যা একসাথে মরতে পারে |

---

[⬅ পূর্ববর্তী: Troubleshooting](38-troubleshooting-clients-services.md) | [Course home](README.md) | [পরবর্তী: Capstone, Interview ও Roadmap ➡](40-capstone-interview-roadmap.md)
