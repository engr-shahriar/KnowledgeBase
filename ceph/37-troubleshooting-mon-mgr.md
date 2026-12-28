# Module 37: Troubleshooting: MON, MGR ও পুরো Cluster উদ্ধার

[⬅ পূর্ববর্তী: Troubleshooting](36-troubleshooting-pg.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](38-troubleshooting-clients-services.md)

**Level:** Expert ⭐⭐⭐ · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph; সব lab-এ করা)

---

## 37.1 `ceph -s` ঝুলে আছে 😱 ⭐⭐

```bash
timeout 15 ceph -s; echo "exit=$?"
```

`exit=124` মানে MON-দের **quorum নেই**। OSD-রা বেঁচে আছে, data আছে; শুধু মাথা নেই। শান্ত থাকুন।

যে দরজা এখনো খোলা (MON host-এ, socket দিয়ে):

```bash
sudo ceph daemon mon.node1 mon_status | jq '{state, quorum, mons: [.monmap.mons[].name]}'
# cephadm: sudo cephadm enter --name mon.ceph1  তারপর উপরেরটা
```

| `state` | মানে |
|---|---|
| `leader` / `peon` | ঠিক আছে, আপনার client-এর সমস্যা (conf, key, firewall) |
| `probing` ⭐ | অন্য MON-দের খুঁজছে, পাচ্ছে না |
| `electing` | ভোট হচ্ছে, বারবার হলে ঘড়ি/network |
| `synchronizing` | পিছিয়ে ছিল, তুলে নিচ্ছে; অপেক্ষা |

---

## 37.2 পরীক্ষার ক্রম

1. প্রতিটা MON host চলছে? `systemctl list-units 'ceph*mon*'`
2. Port: `nc -zv 192.168.50.12 3300`
3. **ঘড়ি**: `chronyc tracking` (০.০৫ সেকেন্ডের বেশি নয়)
4. **Disk ভরা**: `df -h /var/lib/ceph` ⭐ MON ৫% খালি না থাকলে নিজে **বন্ধ হয়ে যায়**
5. Log: `sudo cephadm logs --name mon.ceph2 -- -n 50`

৩টার ২টা উঠলেই quorum ফেরে। তাই আগে **সহজটা** জাগান।

---

## 37.3 তিনটার দুটো চিরতরে গেছে: monmap অপারেশন ⭐⭐⭐

একটা MON বেঁচে, কিন্তু সে একা: ৩ জনের ভোটে ১ জন সংখ্যাগরিষ্ঠ নয়। সমাধান: তাকে বোঝানো "তুমি একাই পুরো পরিবার"।

Lab-এ হুবহু যা করেছি (node2, node3 মৃত, node1 জীবিত):

```bash
svc stop mon.node1
cp -a /var/lib/ceph/mon/ceph-node1 /root/mon-backup          # ১. আগে backup ⚠️
ceph-mon -i node1 --extract-monmap /tmp/monmap               # ২. ভোটার তালিকা বের করা
monmaptool --print /tmp/monmap
monmaptool /tmp/monmap --rm node2 --rm node3                 # ৩. মৃতদের নাম কাটা
ceph-mon -i node1 --inject-monmap /tmp/monmap                # ৪. ফেরত বসানো
chown -R ceph:ceph /var/lib/ceph/mon/ceph-node1
svc start mon.node1
ceph -s                                                      # quorum node1 ✅
```

তারপর **তাড়াতাড়ি** নতুন MON যোগ করে ৩টা করুন (`svc add-mon`, বা `ceph orch apply mon 3`)।

cephadm-এ একই কাজ:

```bash
sudo cephadm unit --name mon.ceph1 stop
sudo cephadm shell --name mon.ceph1          # ভেতরে উপরের ২–৪, -i ceph1 দিয়ে
sudo cephadm unit --name mon.ceph1 start
```

🔥 মৃত দুটো MON পরে যেন হঠাৎ জেগে না ওঠে। ওরা দুজন মিলে নিজেদের quorum বানালে দুই মাথার cluster! ওদের disk আগে মুছুন।

---

## 37.4 সব MON গেছে 🔥🔥 (OSD ভালো)

MON-এর বেশির ভাগ তথ্যের কপি **প্রতিটা OSD-তেও** আছে। সব OSD থেকে কুড়িয়ে নতুন database বানানো যায়। Lab-এ ৩টা MON-এর data মুছে এটা করেছি, আর cluster ফিরেছে।

⭐ **MON backup থাকলে (Module 32) আগে সেটাই**। নিচেরটা শেষ উপায়।

**১. সব OSD থামান। প্রতিটা OSD থেকে সংগ্রহ** (একই folder host থেকে host-এ বয়ে নিয়ে):

```bash
ms=/root/mon-store; mkdir -p $ms
for osd in /var/lib/ceph/osd/ceph-*; do
  ceph-objectstore-tool --data-path $osd --no-mon-config --op update-mon-db --mon-store-path $ms
done
# তারপর: rsync -a $ms/ পরের-host:$ms/ ; সেখানে আবার loop ; শেষ host পর্যন্ত
```

**২. Keyring বানান**: `mon.` ও `client.admin`:

```bash
ceph-authtool /root/new.keyring --create-keyring --gen-key -n mon. --cap mon 'allow *'
ceph-authtool /root/new.keyring --gen-key -n client.admin --cap mon 'allow *' --cap osd 'allow *' --cap mds 'allow *' --cap mgr 'allow *'
```

**৩. Database গড়া** (শেষ host-এ, যেখানে সব জমেছে):

```bash
ceph-monstore-tool $ms rebuild -- --keyring /root/new.keyring --mon-ids node1 node2 node3
```

⭐ `--mon-ids`-এর ক্রম আর `mon_host`-এর IP-র ক্রম এক হতে হবে।

**৪. প্রতিটা MON-এ বসান:**

```bash
mkdir -p /var/lib/ceph/mon/ceph-node1
cp -a $ms/store.db /var/lib/ceph/mon/ceph-node1/
cp /root/new.keyring /var/lib/ceph/mon/ceph-node1/keyring
chown -R ceph:ceph /var/lib/ceph/mon/ceph-node1
```

MON চালু, admin keyring `/etc/ceph/`-এ, `ceph -s`।

### কী ফেরে, কী ফেরে না (lab-এর ফল) ⭐

| ফিরেছে ✅ | হারিয়েছে ❌ | কী করেছি |
|---|---|---|
| Pool, CRUSH, OSD তালিকা, PG | MGR, MDS, RGW, client-এর key | `ceph auth get-or-create` আবার |
| OSD-দের key | `ceph config dump` (সব সেটিং) | backup থেকে |
| **সব data** | CephFS-এর মানচিত্র | নিচে |
| S3 user, bucket | cephadm-এর তথ্য, LUKS key | backup থেকে ⚠️ |

CephFS ফেরানো (pool দুটো অক্ষত থাকলে):

```bash
ceph fs new labfs cephfs.labfs.meta cephfs.labfs.data --force --recover
ceph fs set labfs joinable true
```

`--recover` না দিলে নতুন **খালি** filesystem বানিয়ে পুরনোটা মুছে ফেলবে 🔥।

⚠️ Encrypted OSD-র LUKS key MON-এ ছিল। Backup না থাকলে ওই OSD খোলাই যাবে না। তাই Module 32-এর `config-key dump`।

---

## 37.5 MON disk ভরা

```bash
sudo du -sh /var/lib/ceph/*/mon.*/store.db
ceph tell mon.ceph1 compact
ceph config set mon mon_compact_on_start true
```

`store.db` ফুলে ওঠার কারণ প্রায়ই PG অনেকদিন unclean: MON পুরনো মানচিত্র ফেলতে পারে না। Cluster সারলে নিজে ছোট হয়।

তাড়াতাড়ি জায়গা: `sudo journalctl --vacuum-size=500M`, পুরনো container image `sudo podman image prune -a`।

---

## 37.6 Admin key হারানো

Module 15.5: `ceph -n mon. -k .../keyring auth get client.admin`।

---

## 37.7 MGR সমস্যা ⭐

IO চলে, কিন্তু `ceph -s`-এর PG সংখ্যা জমে আছে, `ceph orch` ঝুলে, dashboard নেই: MGR।

```bash
ceph mgr stat
ceph mgr fail                                  # বদলি বসাও; ৮০% ক্ষেত্রে সারে ⭐
ceph mgr module ls | head -30
ceph health detail | grep -A3 MGR_MODULE
```

একটা module পুরো MGR-কে ফেলে দিলে:

```bash
ceph mgr module disable dashboard
```

**কোনো MGR-ই নেই, আর cephadm চালাতে MGR লাগে (ডিম-মুরগি)!** হাতে একটা চালান:

```bash
sudo cephadm ls | jq -r '.[] | select(.name|startswith("mgr")) | .name'     # আছে? তাহলে:
sudo cephadm unit --name mgr.ceph1.abcdef restart
```

একদমই না থাকলে `cephadm deploy` দিয়ে হাতে বানানোর ধাপ: https://docs.ceph.com/en/latest/cephadm/troubleshooting/ ("Manually Deploying a Manager Daemon")।

---

## 37.8 শেষ কথা

তিনটা অভ্যাস থাকলে এই module জীবনে লাগবে না:

1. MON ৩ বা ৫টা, **আলাদা** server, SSD-তে।
2. `/var` ভরার alert।
3. রোজকার backup (Module 32.2)।

---

## 🧪 অনুশীলন (mini-ceph)

1. 37.3 পুরোটা করুন: `docker stop node2 node3`, অপারেশন, তারপর দুই node মুছে নতুন MON।
2. সাহসীদের জন্য: 37.4। ভুল হলে `./mini-ceph.sh fresh`।

---

[⬅ পূর্ববর্তী: Troubleshooting](36-troubleshooting-pg.md) | [Course home](README.md) | [পরবর্তী: Troubleshooting ➡](38-troubleshooting-clients-services.md)
