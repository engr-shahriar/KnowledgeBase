# Module 27: Performance: কত call নিতে পারে, মেপে দেখা

[⬅ পূর্ববর্তী: High Availability](26-ha.md) | [Course home](README.md) | [পরবর্তী: গভীর debug ➡](28-debug-memory.md)

**Level:** Expert · **সময়:** ৪ ঘণ্টা

---

## 27.1 তিনটা সংখ্যা গুলিয়ে ফেলবেন না

| সংখ্যা | মানে | কাকে চাপ দেয় |
|---|---|---|
| **CPS** | সেকেন্ডে কয়টা নতুন call | Kamailio |
| **Concurrent calls** | একসাথে কয়টা চলছে | rtpengine, PBX |
| **Registrations** | কয়টা ফোন online | Memory, DB |

১০,০০০ লোক একসাথে কথা বলছে, গড়ে ৩ মিনিট: ১০০০০ ÷ ১৮০ = মাত্র ৫৬ CPS।

---

## 27.2 Memory: সবচেয়ে সাধারণ সীমা

| ধরন | কীসের | Option |
|---|---|---|
| **shm** | সবার জন্য একটা: call, register, htable | `-m 1024` (MB) |
| **pkg** | প্রতি process-এর নিজের: message পড়া, config | `-M 16` (MB) |

Debian ও Ubuntu-তে `/etc/default/kamailio`: `SHM_MEMORY=1024`, `PKG_MEMORY=16`। ⚠️ না বদলালে মাত্র 64 আর 8 MB, আসল কাজের জন্য কম।

### আমরা যা মেপেছি

৪ CPU-র একটা container, একই machine-এ SIPp-ও। প্রতিটা call ধরেই সাথে সাথে কাটা, কোনো password বা DB নেই, `children=8`।

![CPS বাড়লে memory কতটা লাগে](images/perf.svg)

| CPS | `-m 128` | `-m 1024`-এ সর্বোচ্চ shm |
|---|---|---|
| 300 | ✅ ৫০ MB | ৪৮ MB |
| 1000 | ❌ memory শেষ, ৮০০০-এ ১০০১ ব্যর্থ | ১৫৩ MB |
| 2000 | ❌ ১৬০০০-এ ৭৮৭২ ব্যর্থ | ৩১৯ MB |
| 3000 | পরীক্ষা হয়নি | ৪৫৫-৪৮১ MB, CPU প্রায় ১৮০% |

⭐ শিক্ষা: CPU-র আগে **memory** শেষ হয়েছিল। একটা transaction শেষ হওয়ার পরেও কয়েক সেকেন্ড memory ধরে রাখে, তাই CPS বাড়লে memory প্রায় সমান হারে বাড়ে।

⚠️ এগুলো ছোট পরীক্ষাগারের সংখ্যা, আপনার server-এর প্রতিশ্রুতি নয়। Password, database, topos, TLS যোগ হলে অনেক কমবে।

### ২% ব্যর্থ কেন? একটা ভালো গোয়েন্দা গল্প

`-m 1024`-এও প্রতি ১০০ call-এ প্রায় ২টা "ব্যর্থ"। SIPp-এর error file খুলে দেখা গেল:

```text
Aborting call on unexpected message: while pausing, received 'SIP/2.0 180 Ringing'
```

SIPp-এর ওপাশ 180 আর 200 একদম একসাথে পাঠায়। দুই worker দুটো ধরে, মাঝে মাঝে 200 আগে পৌঁছে যায়, 180 পরে। SIPp কড়া, তাই ফেলে দেয়। আসল ফোন দেরিতে আসা 180 উপেক্ষা করে। মানে এটা Kamailio-র ব্যর্থতা নয়, পরীক্ষার ধরনের। `route_locks_size` দিয়েও এটা কমেনি।

**শিক্ষা:** Load test-এর "failed" দেখে সিদ্ধান্ত নয়, কারণ দেখুন।

---

## 27.3 নিজে মাপা

```bash
SHM=1024 ./lab.sh use 27
./lab.sh load 300
./lab.sh load 1000
```

```text
সফল 7853, ব্যর্থ 147
	total: 1024
	max_used: 153
```

```cfg
#!KAMAILIO
# Load test: SIPp → Kamailio → SIPp। শুধু পথ দেখানোর গতি মাপা
#!define CHILDREN 8
include_file "common/base.cfg"
request_route {
    route(REQINIT);
    route(WITHINDLG);
    if (is_method("INVITE")) record_route();
    $du = "sip:172.30.0.200:5080";
    route(RELAY);
}
include_file "common/routes.cfg"
```

নিজের আসল config মাপতে SIPp-এর scenario-তে password (`[authentication]`) যোগ করুন।

⚠️ আসল server বা অন্যের server-এ load test নয়। সবসময় আলাদা network-এ।

---

## 27.4 Worker কত

| Setting | শুরু | কখন বাড়াব |
|---|---|---|
| `children` | CPU core × ১-২, কমপক্ষে ৪ | Worker DB বা HTTP-র অপেক্ষায় থাকলে |
| `tcp_children` | ৪-৮ | অনেক TLS/WSS ফোন |
| `tcp_max_connections` | ফোন সংখ্যা × ১.২ | |
| `tls_max_connections` | একই | |

Worker কম কি না: `ss -lunp | grep 5060`, `Recv-Q` বারবার শূন্যের ওপরে মানে packet লাইনে দাঁড়িয়ে।

⚠️ `children=200` সমাধান নয়। Worker আটকায় **কেন** সেটা ধরুন: ধীর DB, DNS, বা blocking HTTP।

### কোন অংশ ধীর?

```cfg
latency_limit_action=100000     # microsecond। config-এর কোনো line ১০০ ms-এর বেশি নিলে log-এ আসবে
latency_limit_db=50000          # কোনো SQL ৫০ ms-এর বেশি নিলে
```

⭐ এই দুই line সব আসল server-এ রাখুন। "Kamailio ধীর" অভিযোগের বেশিরভাগ উত্তর এখানেই। আরও সূক্ষ্ম মাপের জন্য `benchmark` module।

---

## 27.5 Linux-এর দিক

`/etc/sysctl.d/99-kamailio.conf`:

```ini
net.core.rmem_max = 16777216
net.core.rmem_default = 4194304
net.core.netdev_max_backlog = 10000
net.ipv4.ip_local_port_range = 10240 65000
```

```bash
sudo sysctl --system
sudo systemctl edit kamailio        # [Service] এর নিচে LimitNOFILE=200000
```

| জিনিস | কেন |
|---|---|
| `rmem` | হঠাৎ অনেক packet এলে রাখার জায়গা |
| `LimitNOFILE` | প্রতি TCP ফোন = একটা file |
| conntrack | ⚠️ ভরে গেলে packet নীরবে ফেলে: `nf_conntrack_max`, বা SIP/RTP-তে `notrack` |

---

## 27.6 সবচেয়ে বেশি গতি বাড়ায় যা

| ক্রম | কাজ |
|---|---|
| ১ | Retransmission আগে ধরা: `t_precheck_trans()` |
| ২ | খারাপ packet সবার আগে ফেলা |
| ৩ | DB-র বদলে memory: `htable`, `auth_db`-র আগে `auth_xkeys` বা cache |
| ৪ | HTTP async |
| ৫ | ভেতরে IP, নাম নয়। DNS ধীর হলে সব ধীর |
| ৬ | Log কমানো |
| ৭ | যেখানে দরকার নেই সেখানে `dialog`, `topos` নয় |

---

## ✅ Checkpoint

- [ ] CPS আর concurrent-এর পার্থক্য অঙ্ক করে বলতে পারি
- [ ] নিজে load test চালিয়েছি
- [ ] shm শেষ হলে log-এ কী আসে দেখেছি
- [ ] `latency_limit_action` ব্যবহার করতে পারি

## 🧪 Practice

1. `SHM=64` দিয়ে `load 1000` চালান, log পড়ুন।
2. `children=1` আর `8`-এ ৩০০০ CPS তুলনা করুন।
3. আপনার 2,000 ফোন, প্রতি ঘণ্টায় একবার register, দিনে ২০,০০০ call, ৮ ঘণ্টায়। CPS ও register/s বের করুন।

---

[⬅ পূর্ববর্তী: High Availability](26-ha.md) | [Course home](README.md) | [পরবর্তী: গভীর debug ➡](28-debug-memory.md)
