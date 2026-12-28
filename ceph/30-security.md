# Module 30: Security: Ceph-কে তালা দেওয়া

[⬅ পূর্ববর্তী: Performance](29-performance.md) | [Course home](README.md) | [পরবর্তী: Upgrade ➡](31-upgrade.md)

**Level:** Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** আংশিক

---

## 30.1 কাকে ঠেকাচ্ছি? ⭐

| বিপদ | তালা |
|---|---|
| Internet থেকে MON/OSD port ছোঁয়া | Firewall, আলাদা network |
| একটা web server hack → পুরো storage | ছোট CephX অনুমতি (Module 15) |
| Network-এ আড়ি পাতা | msgr2 `secure` |
| ফেলে দেওয়া disk থেকে data | OSD encryption |
| Ransomware: backup সহ মুছে দেওয়া | Object Lock, আলাদা cluster, আলাদা admin |
| Dashboard-এ `admin/admin` | শক্ত password, SSO |
| পুরনো version-এর ফুটো | Upgrade |

---

## 30.2 Firewall ⭐⭐

⚠️ **Ceph-এর public network মানে "internet" নয়।** এটা client-দের network। MON, OSD কখনো internet-এ খুলবেন না। বাইরে যাবে শুধু RGW, HTTPS দিয়ে।

| Port | কী | কাকে |
|---|---|---|
| 3300, 6789 | MON | client + সব node |
| 6800–7568 | OSD, MGR, MDS | client + সব node |
| 8443 | Dashboard | শুধু admin |
| 443/8000 | RGW | S3 user |
| 9283, 9926, 9100, 9095, 9093, 3000 | Monitoring | শুধু admin/monitoring |
| 22 | SSH | admin + active MGR host |

cephadm host-এ `firewalld` চালু থাকলে নিজেই port খোলে, তবে **সবার জন্য**। সীমা দিন:

```bash
sudo firewall-cmd --permanent --new-zone=ceph
sudo firewall-cmd --permanent --zone=ceph --add-source=192.168.50.0/24
sudo firewall-cmd --permanent --zone=ceph --add-port=3300/tcp --add-port=6789/tcp --add-port=6800-7568/tcp
sudo firewall-cmd --reload
```

Firewall-এর গভীরে যেতে: [Server Hardening course](../hardening/README.md)।

---

## 30.3 Network encryption ⭐

Default-এ msgr2 `crc` mode: পরিচয় যাচাই হয়, কিন্তু data খোলা চিঠি। সব বন্ধ খামে:

```bash
ceph config set global ms_cluster_mode secure
ceph config set global ms_service_mode secure
ceph config set global ms_client_mode secure
```

তারপর daemon গুলো একে একে restart। দাম: CPU, কিছু latency। আগে lab-এ মাপুন।

⚠️ `ms_service_mode secure` মানে পুরনো client যারা msgr2 জানে না তারা ঢুকতেই পারবে না। Kernel mount-এ `ms_mode=secure` লাগবে (kernel 5.11+)।

পুরনো port বন্ধ (সব client msgr2 হলে): `ceph config set mon ms_bind_msgr1 false`।

---

## 30.4 Disk encryption

```yaml
service_type: osd
service_id: encrypted
placement: {label: osd}
spec:
  data_devices: {all: true}
  encrypted: true
```

LUKS key থাকে MON-এর ভেতরে। মানে:
- একটা disk চুরি → নিরাপদ ✅
- পুরো server চুরি যেখানে MON-ও আছে → নিরাপদ **নয়** ⚠️

Encrypted OSD-তে নষ্ট cluster উদ্ধার কঠিন: MON হারালে LUKS key-ও যায়। তাই MON backup (Module 32) এখানে দ্বিগুণ জরুরি:

```bash
ceph config-key dump | grep -c dm-crypt      # কয়টা key আছে
```

---

## 30.5 Dashboard

```bash
ceph dashboard ac-user-show
ceph dashboard ac-user-create viewer -i /root/viewer-pass.txt read-only
ceph dashboard set-ssl-certificate -i dashboard.crt
ceph dashboard set-ssl-certificate-key -i dashboard.key
ceph config set mgr mgr/dashboard/server_addr 192.168.50.11       # সব interface-এ নয়
```

⭐ Tentacle থেকে **mgmt-gateway** + **oauth2-proxy**: dashboard, Grafana, Prometheus সব এক দরজায়, Keycloak/Entra ID login সহ:

```bash
ceph orch apply mgmt-gateway --virtual_ip 192.168.50.102 --enable-auth=true --placement="label:mgmt"
```

---

## 30.6 বাসি key খোঁজা

```bash
ceph auth ls | grep -E '^client'
ceph auth ls --format json | jq -r '.auth_dump[] | select(.caps.osd == "allow *" and (.entity|startswith("client."))) | .entity'    # সর্বশক্তিমান client ⭐
radosgw-admin user list
```

তালিকায় `client.admin` ছাড়া কেউ এলে প্রশ্ন করুন কেন।

Admin keyring কোথায় কোথায় আছে? `_admin` label শুধু ১–২ host-এ রাখুন:

```bash
ceph orch host ls | grep _admin
```

⭐ cephadm-এর SSH key মানে **সব host-এ root**। সে key থাকে MON-এ; তাই যার কাছে `client.admin` আছে, সে সব server-এর root। এই সত্যটা ধরে পরিকল্পনা করুন।

---

## 30.7 CVE ও aes256k

নতুন ফুটোর খবর: https://docs.ceph.com/en/latest/security/ ও `ceph-announce` mailing list।

২০২৬-এর বড় ঘটনা CephX (CVE-2025-30156 ও সঙ্গীরা): Squid 19.2.6+, Tentacle 20.2.4+ বা Umbrella-য় upgrade, তারপর `aes256k`-তে key বদল (Module 15.6)।

RGW-র সামনে HTTPS বাধ্যতামূলক, আর `rgw_enable_apis`-এ শুধু যা লাগে:

```bash
ceph config set client.rgw rgw_enable_apis "s3, s3website, sts, iam"
```

⚠️ `admin` API বাদ দিলে dashboard-এর object gateway অংশ কাজ করবে না।

---

## 30.8 Checklist ⭐

- [ ] MON/OSD internet থেকে অদৃশ্য (`nmap -p 3300,6789,6800-6900 PUBLIC_IP` বাইরে থেকে)
- [ ] প্রতি application-এর নিজের user, নিজের pool
- [ ] `client.admin` শুধু admin host-এ
- [ ] `mon_allow_pool_delete false`, গুরুত্বপূর্ণ pool-এ `nodelete`
- [ ] Supported version, শেষ point release
- [ ] Dashboard-এ আলাদা user, HTTPS
- [ ] Backup অন্য cluster-এ, অন্য key দিয়ে, অন্তত একটা **মোছা যায় না** এমন
- [ ] Audit log দেখা হয়: `ceph log last 100 info audit`

---

## 🧪 অনুশীলন

1. 30.6-এর `jq` lab-এ চালান।
2. একটা user বানান যে শুধু একটা pool-এ পারে, তারপর তার key দিয়ে `ceph auth ls` চেষ্টা করুন।

---

[⬅ পূর্ববর্তী: Performance](29-performance.md) | [Course home](README.md) | [পরবর্তী: Upgrade ➡](31-upgrade.md)
