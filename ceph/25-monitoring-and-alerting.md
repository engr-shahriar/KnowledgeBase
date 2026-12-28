# Module 25: Monitoring: Prometheus, Grafana ও Alert

[⬅ পূর্ববর্তী: Kubernetes](24-kubernetes-rook-csi.md) | [Course home](README.md) | [পরবর্তী: Log ও Debug ➡](26-logs-and-debug-tools.md)

**Level:** Intermediate → Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 25.1 তিনটা প্রশ্ন, তিনটা যন্ত্র ⭐

| প্রশ্ন | যন্ত্র | উপমা |
|---|---|---|
| সংখ্যাগুলো কত? | **Prometheus** | নার্স, ১৫ সেকেন্ড পরপর নাড়ি দেখে লিখে রাখে |
| ছবিতে দেখাও | **Grafana** | দেয়ালের monitor |
| আমাকে জাগাও | **Alertmanager** | ঘণ্টা |

আর তথ্য দেয়: `mgr prometheus` module (cluster-এর খবর, port 9283), `ceph-exporter` (প্রতি host-এর daemon, 9926), `node-exporter` (server-এর CPU/RAM/disk, 9100)।

---

## 25.2 বসানো

`cephadm bootstrap` নিজেই বসায়। না থাকলে `labs/specs/monitoring.yaml`:

```bash
ceph orch apply -i monitoring.yaml
ceph orch ps --daemon-type prometheus
ceph orch ps --daemon-type grafana
ceph dashboard get-grafana-api-url
```

Lab-এ শুধু তথ্যের উৎসটা দেখি:

```bash
ceph mgr module enable prometheus
curl -s http://node1:9283/metrics | grep -E '^ceph_(health_status|osd_up|cluster_total_bytes)' | head
```

`ceph_health_status`: 0 = OK, 1 = WARN, 2 = ERR।

---

## 25.3 প্রতিদিন চোখে রাখার ১০টা সংখ্যা ⭐⭐

| কী | PromQL | চিন্তার সীমা |
|---|---|---|
| স্বাস্থ্য | `ceph_health_status` | > 0, ১৫ মিনিট |
| ভরা (%) | `100 * ceph_cluster_total_used_bytes / ceph_cluster_total_bytes` | > 70 |
| সবচেয়ে ভরা OSD | `100 * max(ceph_osd_stat_bytes_used / ceph_osd_stat_bytes)` | > 80 |
| OSD down | `count(ceph_osd_up == 0)` | > 0 |
| Write latency | `rate(ceph_osd_op_w_latency_sum[5m]) / rate(ceph_osd_op_w_latency_count[5m])` | NVMe > 5 ms, HDD > 50 ms |
| Slow ops | `ceph_healthcheck_slow_ops` | > 0 |
| ভাঙা PG | `sum(ceph_pg_total) - sum(ceph_pg_clean)` | > 0 অনেকক্ষণ |
| Client IOPS | `sum(rate(ceph_osd_op[1m]))` | নিজের স্বাভাবিকের তুলনায় |
| Network drop | `rate(node_network_receive_drop_total[5m])` | > 0 |
| ভরার গতি | `predict_linear(ceph_cluster_total_used_bytes[7d], 86400*30)` | ৩০ দিনে সীমা পেরোবে? ⭐ |

💡 সবচেয়ে মূল্যবান শেষেরটা। Disk কিনতে মাস লাগে, তাই "৩০ দিন পরে কত" আজ জানা চাই।

---

## 25.4 তৈরি alert গুলো

Ceph নিজেই একশোর বেশি alert rule দেয়। গুরুত্বপূর্ণ:

| Alert | মানে | কত তাড়া |
|---|---|---|
| `CephHealthError` | HEALTH_ERR ৫+ মিনিট | 🔥 এখনই |
| `CephMonDownQuorumAtRisk` | আরেকটা MON গেলে সব বন্ধ | 🔥 |
| `CephPGUnavailableBlockingIO` | কারো IO আটকে | 🔥 |
| `CephOSDFull`, `CephPoolFull` | write বন্ধ | 🔥 |
| `CephObjectMissing` | unfound | 🔥 |
| `CephOSDHostDown` | পুরো server নেই | 🔥 |
| `CephFilesystemOffline` | CephFS বন্ধ | 🔥 |
| `CephOSDNearFull` | ভরে আসছে | আজ |
| `CephOSDFlapping` | বারবার up/down, সাধারণত network | আজ |
| `CephNodeInconsistentMTU` | MTU মেলে না ⭐ | আজ |
| `CephDaemonCrash` | কিছু crash করেছে | আজ |
| `CephPGNotScrubbed` | পরীক্ষা পিছিয়ে | এ সপ্তাহে |

### নিজের alert

```yaml
groups:
  - name: my-ceph
    rules:
      - alert: CephFillsIn30Days
        expr: predict_linear(ceph_cluster_total_used_bytes[7d], 86400*30) > 0.8 * ceph_cluster_total_bytes
        for: 6h
        labels: {severity: warning}
        annotations:
          summary: "৩০ দিনের মধ্যে cluster ৮০% ভরবে, disk অর্ডার করুন"
```

```bash
ceph config-key set mgr/cephadm/services/prometheus/alerting/custom_alerts.yml -i custom_alerts.yml
ceph orch reconfig prometheus
```

---

## 25.5 খবর পৌঁছানো

Alertmanager-এর spec-এ webhook:

```yaml
service_type: alertmanager
placement: {count: 1, label: mgr}
spec:
  user_data:
    default_webhook_urls:
      - "http://192.168.50.5:9000/ceph-alert"
```

Email/Slack/Telegram চাইলে নিজের `alertmanager.yml` template দিন (`mgr/cephadm/services/alertmanager/alertmanager.yml`), তারপর `ceph orch reconfig alertmanager`।

খুব ছোট cluster-এ শুধু email:

```bash
ceph mgr module enable alerts
ceph config set mgr mgr/alerts/smtp_host smtp.example.com
ceph config set mgr mgr/alerts/smtp_destination ops@example.com
ceph config set mgr mgr/alerts/smtp_sender ceph@example.com
```

⭐ **যন্ত্রটাকেও নজরে রাখুন।** Alertmanager যদি Ceph-এর ভেতরেই চলে আর Ceph মরে, ঘণ্টা বাজবে কে? বাইরে থেকে একটা ছোট পরীক্ষা (Uptime Kuma, বা অন্য server-এর cron) রাখুন:

```bash
timeout 20 ceph health | grep -q HEALTH_ERR && echo "Ceph ERR" | mail -s "Ceph" ops@example.com
```

`timeout` জরুরি: quorum না থাকলে `ceph health` চিরকাল ঝুলে থাকে।

---

## 25.6 `labs/scripts/ceph-check.sh`: এক command-এ সকালের পরীক্ষা

```bash
./ceph-check.sh
```

শুধু পড়ে, কিছু বদলায় না। Exit code: 0 ঠিক, 1 সতর্ক, 2 বিপদ; তাই cron/Nagios-এ বসানো যায়।

---

## 25.7 Alert দিয়ে ভালো অভ্যাস

1. যে alert-এ কিছু করার নেই, সেটা মুছুন। রোজ বাজলে কেউ শোনে না।
2. প্রতিটা 🔥 alert-এর পাশে লেখা থাকুক: প্রথম তিনটা command (Module 34)।
3. Maintenance-এ `ceph health mute OSD_DOWN 2h`। মেয়াদ দিন, না হলে চিরকাল চুপ। (Mute হয় শুধু তখনই যখন সতর্কতাটা চালু আছে।)

---

## 🧪 অনুশীলন

1. Lab-এ `prometheus` module চালিয়ে `ceph_osd_up` দেখুন, `svc kill osd.3`, আবার দেখুন।
2. নিজের ৫টা 🔥 alert বাছুন ও পাশে প্রথম command লিখুন।

---

[⬅ পূর্ববর্তী: Kubernetes](24-kubernetes-rook-csi.md) | [Course home](README.md) | [পরবর্তী: Log ও Debug ➡](26-logs-and-debug-tools.md)
