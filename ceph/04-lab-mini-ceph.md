# Module 04: Lab: ৫ মিনিটে নিজের laptop-এ আসল Ceph

[⬅ পূর্ববর্তী: Data কোথায় যায়](03-objects-pg-crush.md) | [Course home](README.md) | [পরবর্তী: Hardware, Network ও Capacity ➡](05-hardware-and-capacity.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ ⭐

---

## 04.1 তিন রকম lab

| Lab | কী লাগে | কীসের জন্য |
|---|---|---|
| **A. mini-ceph** (এই module) ⭐ | Docker, ৬ GB খালি RAM, ১০ GB disk | Ceph-এর সব command, ভাঙা ও সারানো |
| **B. ৩–৪টা VM** (Module 07) | ১৬ GB+ RAM | cephadm দিয়ে আসল installation শেখা |
| **C. পুরনো ৩টা machine** | ৩টা PC, প্রতিটায় ২টা disk | আসল disk বদলানো, performance |

A দিয়ে শুরু করুন। ভাঙলে এক command-এ নতুন।

⚠️ Lab A শুধু শেখার জন্য: "disk" আসলে file, আর cephadm-এর জায়গায় ছোট একটা `svc` script। তবে ভেতরের `ceph-mon`, `ceph-osd` সব **আসল**, তাই command ও output-ও আসল।

---

## 04.2 চালু করা

🟠 Ubuntu/Debian-এ (Windows হলে WSL2-র Ubuntu, Mac হলে Docker Desktop):

```bash
sudo apt install -y docker.io git
git clone https://github.com/engr-shahriar/KnowledgeBase.git
cd KnowledgeBase/ceph/labs
sudo ./mini-ceph.sh up
```

প্রথমবার image বানাতে ২–৫ মিনিট, এরপর cluster দাঁড়ায় প্রায় ১ মিনিটে।

```
[1/5] node চালু
[2/5] প্রথম mon ও mgr
mon.node1 started
mgr.node1 started
[3/5] বাকি mon, mgr
...
osd.7 started
[5/5] CephFS ও RGW
```

যা পেলেন:

```
 node1            node2            node3            node4
 172.30.77.11     172.30.77.12     172.30.77.13     172.30.77.14
 mon  mgr         mon  mgr         mon
 mds              mds              mds
 rgw
 osd.0  osd.4     osd.1  osd.5     osd.2  osd.6     osd.3  osd.7
```

| Command | কাজ |
|---|---|
| `sudo ./mini-ceph.sh sh node1` | node1-এর ভেতরে ঢোকা |
| `sudo ./mini-ceph.sh fresh` | সব মুছে একদম নতুন |
| `sudo ./mini-ceph.sh down` | সব মুছে ফেলা |
| `sudo docker stop node4` | পুরো একটা server "বন্ধ" করা 🔥 |
| `sudo docker start node4` | আবার চালু |

---

## 04.3 প্রথম ভ্রমণ: ১০টা command ⭐

`sudo ./mini-ceph.sh sh node1` দিয়ে ঢুকে একটা একটা করে টাইপ করুন।

```bash
ceph -s
```

```
  cluster:
    id:     dfa52501-9cd0-460f-8af9-36dbf2e8feb5
    health: HEALTH_OK

  services:
    mon: 3 daemons, quorum node1,node2,node3 (age 37s) [leader: node1]
    mgr: node1(active, since 42s), standbys: node2
    mds: 1/1 daemons up, 2 standby
    osd: 8 osds: 8 up (since 22s), 8 in (since 27s)
    rgw: 1 daemon active (1 hosts, 1 zones)

  data:
    volumes: 1/1 healthy
    pools:   7 pools, 7 pgs
    objects: 249 objects, 461 KiB
    usage:   214 MiB used, 80 GiB / 80 GiB avail
    pgs:     7 active+clean
```

এই এক পর্দাই আপনার জীবনের সবচেয়ে বেশি দেখা পর্দা হবে। লাইন ধরে মানে Module 08-এ।

```bash
ceph health detail        # অসুখ থাকলে বিস্তারিত
ceph osd tree             # কোন OSD কোন server-এ
ceph df                   # জায়গা কত
ceph osd pool ls          # pool-এর তালিকা
ceph mon stat             # মুরুব্বিরা
ceph fs status            # CephFS
ceph pg stat              # সব PG এক লাইনে
ceph versions             # কে কোন version-এ
ceph osd df tree          # প্রতিটা OSD কতটা ভরা ⭐
```

---

## 04.4 প্রথম data রাখা

```bash
ceph osd pool create test 32
ceph osd pool application enable test rbd
echo "amar prothom object" > /tmp/a.txt
rados -p test put prothom /tmp/a.txt
rados -p test ls
rados -p test stat prothom
rados -p test get prothom /tmp/b.txt
cat /tmp/b.txt
```

| অংশ | মানে |
|---|---|
| `rados` | সবচেয়ে নিচের স্তরের tool, সরাসরি object নিয়ে কাজ |
| `-p test` | কোন pool |
| `put নাম file` | file-টা এই নামে রাখো |
| `application enable test rbd` | "এই pool RBD-র জন্য"। না বললে `POOL_APP_NOT_ENABLED` সতর্কতা আসে |

---

## 04.5 প্রথম দুর্ঘটনা: একটা server মেরে ফেলি 🔥⭐

**Terminal ১** (host machine-এ, বাইরে):

```bash
sudo docker stop node4
```

**Terminal ২** (node1-এর ভেতরে):

```bash
watch -n1 ceph -s
```

যা দেখবেন, ধাপে ধাপে:

1. প্রায় ২০–৩০ সেকেন্ড: কিছুই না। Heartbeat-এর ধৈর্য চলছে।
2. `HEALTH_WARN`, `2 osds down`, `1 host (2 osds) down`।
3. PG গুলো `active+undersized+degraded`। **`active` আছে, মানে কাজ চলছে।** প্রমাণ:

```bash
rados -p test get prothom -      # server মৃত, তবু data আসছে ✅
```

4. ১০ মিনিট অপেক্ষা করলে (বা `ceph osd out 3 7` দিলে) `out` হয়ে নতুন কপি তৈরি শুরু।

ফিরিয়ে আনুন:

```bash
sudo docker start node4
```

এক মিনিটের মধ্যে আবার `HEALTH_OK`। অভিনন্দন, আপনি জীবনের প্রথম server-ধস সামলালেন! 🎉

---

## 04.6 `svc`: lab-এর daemon চালানো-থামানো

| Lab-এ | আসল cephadm cluster-এ |
|---|---|
| `svc ls` | `ceph orch ps` |
| `svc stop osd.3` | `ceph orch daemon stop osd.3` |
| `svc start osd.3` | `ceph orch daemon start osd.3` |
| `svc restart mgr.node1` | `ceph orch daemon restart mgr.node1` |
| `svc kill osd.3` | (হঠাৎ মৃত্যুর নকল, `kill -9`) |
| `svc add-osd 10G` | `ceph orch daemon add osd host:/dev/sdb` |

⚠️ `svc stop osd.3` চলবে সেই node-এ যেখানে osd.3 আছে (`ceph osd find 3`)।

যেখানে course-এ `ceph orch ...` আছে, সেটা এই lab-এ চলবে না; ওগুলো Module 07-এর VM cluster-এ।

---

## 04.7 আটকে গেলে

| লক্ষণ | কারণ ও ওষুধ |
|---|---|
| `permission denied ... docker.sock` | `sudo` দিন |
| `node1 আছে` | আগেরটা চলছে: `./mini-ceph.sh fresh` |
| `MON_DISK_LOW` | Laptop-এর disk প্রায় ভরা (৫%-এর কম খালি) |
| OSD নিজে নিজে মরে | RAM কম: `docker stats` দেখুন |
| Pool subnet overlap | `mini-ceph.sh`-এর `SUB=172.30.77` বদলান |

---

## 🧪 অনুশীলন

1. ৫টা object রাখুন, প্রতিটার জন্য `ceph osd map test নাম` চালিয়ে দেখুন সব আলাদা OSD-তে যায় কি না।
2. `docker stop node3 node4` দিন (দুটো একসাথে)। এবার `rados put` ঝুলে থাকে কেন? (উত্তর: কিছু PG-তে কপি `min_size`-এর নিচে।)
3. ফিরিয়ে আনুন, `HEALTH_OK` পর্যন্ত দেখুন।

---

[⬅ পূর্ববর্তী: Data কোথায় যায়](03-objects-pg-crush.md) | [Course home](README.md) | [পরবর্তী: Hardware, Network ও Capacity ➡](05-hardware-and-capacity.md)
