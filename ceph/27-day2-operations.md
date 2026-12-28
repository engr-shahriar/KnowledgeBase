# Module 27: রোজকার কাজ: Reboot, Disk বদল, Server যোগ-বিয়োগ

[⬅ পূর্ববর্তী: Log ও Debug](26-logs-and-debug-tools.md) | [Course home](README.md) | [পরবর্তী: Recovery, Backfill, Scrub ও mClock ➡](28-recovery-scrub-mclock.md)

**Level:** Intermediate → Advanced ⭐ · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 27.1 আগে তিনটা প্রশ্ন ⭐⭐

যেকোনো কাজের আগে:

```bash
ceph -s                              # HEALTH_OK? সব active+clean?
ceph osd ok-to-stop 3                # এটা থামালে কারো ক্ষতি?
ceph df                              # জায়গা আছে?
```

Lab-এ `ok-to-stop`-এর দুই উত্তর:

```
ceph osd ok-to-stop 3      → {"ok_to_stop":true,...}
ceph osd ok-to-stop 2 3    → Error EBUSY: unsafe to stop osd(s) ... 72 PGs are or would become offline
```

⭐ **একবারে এক host / এক failure domain।** শেষ হয়ে `active+clean` হলে তবে পরেরটা।

---

## 27.2 Server reboot ⭐⭐

**cephadm-এর সহজ পথ:**

```bash
ceph orch host maintenance enter ceph2
# ceph2-তে: sudo reboot
ceph orch host maintenance exit ceph2
```

নিজেই পরীক্ষা করে, daemon থামায়, ওই host-এ `noout` বসায়।

**হাতের পথ (Proxmox, manual):**

```bash
ceph osd set-group noout ceph2       # শুধু এই host; পুরো cluster-এর noout-এর চেয়ে ভালো ⭐
sudo reboot
# ফিরে এলে
ceph osd unset-group noout ceph2
ceph -s
```

`noout` = "down হলেও তাড়িয়ে দিও না, ও ফিরবে"। না দিলে ১০ মিনিট পর হাজার GB কপি শুরু, server ফিরলে আবার উল্টো কপি।

⚠️ `noout` ভুলে রেখে দিলে পরে সত্যি disk মরলেও Ceph সারাবে না। কাজ শেষে `ceph osd dump | grep ^flags`।

সব server একে একে patch করার loop-এর নিয়ম: enter → update + reboot → exit → **HEALTH_OK অপেক্ষা** → পরেরটা।

---

## 27.3 মরা disk বদল ⭐⭐⭐ (সবচেয়ে বেশি করা কাজ)

### ধাপ ১: নিশ্চিত হন

```bash
ceph osd tree down
ceph device ls | grep osd.7
ceph orch device ls ceph3 --wide
```

Host-এ: `sudo dmesg -T | grep -i 'i/o error'`, `sudo smartctl -a /dev/sdd`। Disk সুস্থ হলে শুধু OSD restart করলেই হতে পারে (Module 35)।

### ধাপ ২: cephadm দিয়ে সরানো, নম্বর রেখে

```bash
ceph orch osd rm 7 --replace --zap
ceph orch osd rm status
```

| Option | মানে |
|---|---|
| `--replace` | নম্বর ৭ রেখে দাও, নতুন disk ওটাই পাবে ⭐ (data কম নড়ে) |
| `--zap` | disk মুছে দাও (disk বেঁচে থাকলে) |
| `--force` | নিরাপত্তা পরীক্ষা বাদ 🔴 সাধারণত না |

এটা আগে PG সরায়, **শেষ হলে তবেই** OSD মোছে।

### ধাপ ৩: disk লাগান

আলো জ্বালিয়ে ঠিক disk চিনুন (`ceph device light on DEVID`)। ভুল disk টানা = দুটো OSD down।

### ধাপ ৪: নতুন OSD

Spec managed থাকলে নতুন খালি disk দেখামাত্র cephadm নিজে OSD বানায়, একই নম্বরে। না হলে:

```bash
ceph orch device ls ceph3 --refresh
ceph orch daemon add osd ceph3:/dev/sdd
```

`AVAILABLE No` হলে `ceph orch device zap ceph3 /dev/sdd --force` (⚠️ সব মোছে)।

### হাতের পথ (Proxmox/manual/lab)

```bash
ceph osd out 7
while ! ceph osd safe-to-destroy 7; do sleep 30; done      # নিরাপদ হওয়া পর্যন্ত ⭐
svc stop osd.7                                              # আসল server: systemctl stop ceph-osd@7
ceph osd purge 7 --yes-i-really-mean-it
svc add-osd 10G hdd                                         # আসল: ceph-volume lvm create --data /dev/sdd
```

Lab-এ নতুন OSD আবার নম্বর ৭-ই পেল (সবচেয়ে ছোট খালি নম্বর)।

⚠️ **`safe-to-destroy`-কে কখনো পাশ কাটাবেন না।** সে `EBUSY` বললে তার মানে ওই disk-এ এমন কিছু আছে যার যথেষ্ট কপি অন্য কোথাও নেই।

---

## 27.4 নতুন server যোগ ⭐

```bash
ssh-copy-id -f -i /etc/ceph/ceph.pub root@ceph5
ceph orch host add ceph5 192.168.50.15 --labels osd
ceph orch device ls ceph5
```

OSD spec-এর `label:osd` মিললে নিজে OSD বসবে, balancer data ছড়াবে। বড় cluster-এ একসাথে সব OSD এলে recovery-র ঢেউ ওঠে। নিয়ন্ত্রণ:

```bash
ceph osd set norebalance       # সব OSD আগে বানিয়ে নিন
ceph osd unset norebalance     # তারপর একবারে, এক ঢেউয়ে
```

একবারে ঢালা ভালো, কারণ প্রতিবার OSD যোগে মানচিত্র বদলায়, একই data একাধিকবার নড়ে।

---

## 27.5 Server বিদায় ⭐

```bash
ceph orch host drain ceph2                # সব daemon ও OSD সরাও
ceph orch osd rm status                   # OSD খালি হচ্ছে, ঘণ্টা/দিন
ceph orch ps ceph2                        # খালি হওয়া চাই
ceph orch host rm ceph2 --rm-crush-entry
```

Server হঠাৎ মরে গেছে, আর ফিরবে না:

```bash
ceph orch host rm ceph2 --offline --force
ceph osd purge 4 --yes-i-really-mean-it   # ওর প্রতিটা OSD, recovery শেষ হওয়ার পরে
```

⚠️ Drain-এর আগে হিসাব: বাকি server-এ জায়গা ধরবে? ৩ host, ৩ কপি হলে drain **কখনো শেষ হবে না**, কারণ তৃতীয় কপি রাখার host নেই।

---

## 27.6 MON সরানো ও IP বদল

```bash
ceph orch host label add ceph4 mon       # নতুনটা আগে
ceph quorum_status | jq -r '.quorum_names[]'
ceph orch host label rm ceph1 mon        # তারপর পুরনোটা
```

⭐ MON-এর IP "বদলানো" যায় না। নতুন IP-তে নতুন MON, তারপর পুরনোটা মুছুন, একটা একটা করে। তারপর সব client-এর `ceph.conf`-এ নতুন ঠিকানা।

---

## 27.7 পুরো cluster বন্ধ (বিদ্যুৎ, বাসা বদল) ⭐⭐

**বন্ধের ক্রম:** client → gateway → OSD → MON

```bash
# ১. VM বন্ধ, CephFS umount, RGW traffic বন্ধ
ceph -s                                  # ২. HEALTH_OK হওয়া চাই
ceph fs fail cephfs                      # ৩. CephFS থামাও
for f in noout nobackfill norecover norebalance; do ceph osd set $f; done
ceph osd set pause                       # ৪. আর কোনো IO নয়
# ৫. OSD-only server গুলো poweroff, তারপর MON/MGR server
```

**চালুর ক্রম উল্টো:** switch → MON server (`ceph -s` উত্তর দেয়?) → OSD server → সব OSD up?

```bash
ceph osd unset pause
for f in noout nobackfill norecover norebalance; do ceph osd unset $f; done
ceph fs set cephfs joinable true
ceph -s                                  # HEALTH_OK হলে client
```

⚠️ NTP আগে ঠিক হওয়া চাই। বহুদিন বন্ধ server-এর ঘড়ি পিছিয়ে থাকলে MON quorum পায় না।

🆕 Umbrella-য় এক command: `cephadm cluster-shutdown --fsid ... --dry-run`, আর `cluster-start`।

---

## 27.8 রুটিন

| কখন | কী |
|---|---|
| রোজ | `ceph -s`, `ceph-check.sh`, crash |
| সপ্তাহে | `ceph osd df tree`: অসমতা, `%USE`; disk-এর SMART |
| মাসে | restore পরীক্ষা, `ceph health detail`-এ muted কিছু? flags? |
| ৩ মাসে | point release দেখা, একটা OSD মেরে মহড়া (lab-এ!) |
| বছরে | capacity ও EOL পরিকল্পনা, key বদল |

---

## 🧪 অনুশীলন (mini-ceph)

1. 27.3-এর হাতের পথে osd.5 বদলান, পুরো সময় অন্য জানালায় `rados bench` চালান। IO থামল?
2. `docker restart node3` করুন `noout` সহ ও ছাড়া। `ceph -s`-এর তফাত লিখুন।
3. 27.7-এর ক্রমে পুরো lab বন্ধ ও চালু করুন।

---

[⬅ পূর্ববর্তী: Log ও Debug](26-logs-and-debug-tools.md) | [Course home](README.md) | [পরবর্তী: Recovery, Backfill, Scrub ও mClock ➡](28-recovery-scrub-mclock.md)
