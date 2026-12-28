# Module 09: cephadm Orchestrator: Host, Label ও Service Spec

[⬅ পূর্ববর্তী: CLI, `ceph -s` পড়া, Config ও Dashboard](08-cli-status-config-dashboard.md) | [Course home](README.md) | [পরবর্তী: OSD ও BlueStore ➡](10-osd-and-bluestore.md)

**Level:** Intermediate · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (VM cluster)

---

## 09.1 মূল দর্শন: "কীভাবে" নয়, "কী চাই" ⭐

রেস্তোরাঁয় আপনি বলেন "দুই প্লেট বিরিয়ানি", রান্নাঘরে গিয়ে চাল ধোন না। `ceph orch` তেমন:

> "আমার ৩টা MON চাই, `mon` label-ওয়ালা server-এ।"

cephadm প্রতি মিনিটে মিলিয়ে দেখে: চাওয়া আর বাস্তব এক কি না। না হলে ঠিক করে। তাই হাতে container মুছলে সে আবার বানায়!

---

## 09.2 দেখা

```bash
ceph orch status                         # orchestrator চালু?
ceph orch host ls --detail               # server, CPU, RAM, disk
ceph orch ls                             # service (চাওয়া)
ceph orch ps                             # daemon (বাস্তব) ⭐
ceph orch ps ceph2                       # শুধু ceph2-র
ceph orch ps --daemon-type osd
ceph orch device ls --wide
ceph -W cephadm                          # চলন্ত log
```

| `orch ls`-এ | মানে |
|---|---|
| `RUNNING 2/3` | ৩টা চাই, ২টা চলছে |
| `PLACEMENT label:mon` | কোথায় বসবে |
| `<unmanaged>` | cephadm এটাতে হাত দেবে না |

---

## 09.3 Label: server-এর গায়ে স্টিকার ⭐

```bash
ceph orch host label add ceph1 mon
ceph orch host label add ceph2 mon
ceph orch host label add ceph3 mon
ceph orch apply mon --placement="label:mon count:3"
```

নতুন server বসলে শুধু স্টিকার লাগান, service নিজে চলে যাবে।

বিশেষ (underscore দিয়ে শুরু) label:

| Label | মানে |
|---|---|
| `_admin` | admin key ও `ceph.conf` রাখো |
| `_no_schedule` | নতুন কিছু বসিও না, যা আছে সরাও |
| `_no_autotune_memory` | OSD-র RAM নিজে নিজে ঠিক কোরো না |
| `_no_conf_keyring` | conf ও key রেখো না |

---

## 09.4 Placement লেখার ধরন

| লেখা | মানে |
|---|---|
| `--placement=3` | যেকোনো ৩টায় |
| `--placement="ceph1 ceph2"` | ঠিক এই দুইটায় |
| `--placement="2 ceph1 ceph2 ceph3"` | এই তিনের মধ্যে ২টায় |
| `--placement="label:rgw"` | স্টিকার-ওয়ালা সব |
| `--placement="label:rgw count-per-host:2"` | প্রতিটায় ২টা করে |
| `--placement="*"` | সবখানে |

---

## 09.5 Spec file: পুরো cluster এক YAML-এ ⭐⭐

`labs/specs/cluster.yaml`:

```yaml
service_type: host
hostname: ceph1
addr: 192.168.50.11
labels: [_admin, mon, mgr, osd]
location: {root: default, rack: rack1}
---
service_type: mon
placement: {label: mon, count: 3}
---
service_type: mds
service_id: cephfs
placement: {label: mds, count: 2}
```

| Field | মানে |
|---|---|
| `service_type` | কী জিনিস: host, mon, mgr, osd, mds, rgw, nfs, ingress, prometheus... |
| `service_id` | আপনার দেওয়া নাম (mds, rgw, osd, nfs-এ লাগে) |
| `placement` | কোথায় |
| `spec` | সেই service-এর নিজের নিয়ম |
| `location` | CRUSH-এ কোন rack-এ। **শুধু প্রথমবার** কাজ করে |
| `---` | পরের জিনিস শুরু |

```bash
ceph orch apply -i cluster.yaml --dry-run     # মহড়া ⭐
ceph orch apply -i cluster.yaml
ceph orch ls --export > now.yaml              # বর্তমান অবস্থা file-এ
```

💡 এই file গুলো **Git-এ রাখুন**। কে, কবে, কেন বদলাল জানা যায়, আর নতুন cluster এক command-এ:

```bash
sudo cephadm bootstrap --mon-ip 192.168.50.11 --apply-spec cluster.yaml
```

---

## 09.6 একটা service থামাতে, চালাতে, মুছতে

```bash
ceph orch restart mds.cephfs              # পুরো service
ceph orch daemon restart mds.cephfs.ceph2.xyzabc
ceph orch daemon stop osd.3
ceph orch daemon start osd.3
ceph orch redeploy grafana                # container নতুন করে
ceph orch rm rgw.old                      # service সরানো
ceph orch pause                           # cephadm-কে বলুন "হাত গুটিয়ে বসো" ⭐
ceph orch resume
```

⚠️ `ceph orch rm osd.xyz` শুধু **নিয়মটা** মোছে, OSD থেকে যায়। OSD সরানো আলাদা (Module 27)।

💡 `pause` ভুলে যাবেন না। "নতুন host দিলাম কিছুই হচ্ছে না" এর অর্ধেক কারণ আগের কারো দেওয়া `pause`।

### cephadm-কে একটা service থেকে দূরে রাখা

```bash
ceph orch set-unmanaged osd.hdd-with-nvme-db
ceph orch set-managed osd.hdd-with-nvme-db
```

Disk বদলানোর আগে কাজে লাগে, না হলে নতুন disk লাগানো মাত্র সে OSD বানিয়ে ফেলে।

---

## 09.7 ভেতরে উঁকি: container কোথায়? 🔍

যেকোনো host-এ:

```bash
sudo cephadm ls | jq -r '.[] | [.name, .state] | @tsv'
sudo podman ps
FSID=$(sudo ceph fsid)
systemctl list-units "ceph-$FSID@*"
sudo cat /var/lib/ceph/$FSID/osd.0/unit.run      # ঠিক কোন podman command ⭐
```

| জায়গা | কী |
|---|---|
| `/var/lib/ceph/FSID/osd.0/` | osd.0-এর config, key |
| `/var/log/ceph/cephadm.log` | cephadm-এর নিজের log |
| `journalctl -u ceph-FSID@osd.0` | daemon-এর log |
| `/etc/systemd/system/ceph-FSID@.service` | systemd unit |

মানে MGR মরে গেলেও systemd দিয়ে daemon চালানো যায়:

```bash
sudo systemctl restart "ceph-$FSID@osd.0.service"
```

---

## 09.8 ভুল হলে কোথায় দেখব

```bash
ceph health detail
ceph orch ls --service_name=rgw.main --format yaml      # নিচে "events:" ⭐
ceph orch ps --service-name rgw.main --format yaml
ceph log last 50 info cephadm
ceph cephadm check-host ceph3
```

| Health code | মানে |
|---|---|
| `CEPHADM_HOST_CHECK_FAILED` | SSH, podman বা ঘড়ির সমস্যা |
| `CEPHADM_STRAY_DAEMON` | এমন daemon চলছে যা cephadm চেনে না |
| `CEPHADM_STRAY_HOST` | hostname মেলে না |
| `CEPHADM_FAILED_DAEMON` | daemon `error` অবস্থায় |
| `CEPHADM_APPLY_SPEC_FAIL` | YAML মানা যাচ্ছে না |
| `CEPHADM_PAUSED` | কেউ `orch pause` দিয়েছে |

---

## 🧪 অনুশীলন

1. `ceph orch ls --export` নিয়ে Git-এ রাখুন।
2. `mds` label ceph3 থেকে সরিয়ে ceph4-এ দিন, `ceph orch ps` দিয়ে MDS-এর যাত্রা দেখুন।
3. একটা node-exporter container হাতে `podman stop` করুন। কে ফেরাল, কত সময়ে?

---

[⬅ পূর্ববর্তী: CLI, `ceph -s` পড়া, Config ও Dashboard](08-cli-status-config-dashboard.md) | [Course home](README.md) | [পরবর্তী: OSD ও BlueStore ➡](10-osd-and-bluestore.md)
