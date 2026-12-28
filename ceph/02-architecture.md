# Module 02: Ceph-এর ভেতরের মানুষগুলো: MON, MGR, OSD, MDS, RGW

[⬅ পূর্ববর্তী: Storage ও Ceph পরিচিতি](01-storage-and-ceph-intro.md) | [Course home](README.md) | [পরবর্তী: Data কোথায় যায় ➡](03-objects-pg-crush.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা · **Hands-on:** না, ছবি দেখে বোঝা

---

## 02.1 গুদাম কোম্পানির ছবি ⭐

Ceph একটা বিশাল গুদাম কোম্পানি। প্রতিটা কর্মী একটা program (daemon):

| Daemon | কোম্পানিতে | আসল কাজ | কয়টা |
|---|---|---|---|
| **OSD** | গুদামঘরের কর্মী, প্রতি disk-এ একজন | data রাখা, কপি করা, সারানো | প্রতি disk-এ ১টা |
| **MON** | মুরুব্বিদের পরিষদ | "এই মুহূর্তে কে আছে, কে নেই" সেই মানচিত্র রাখা | ৩ বা ৫ (বিজোড়) |
| **MGR** | ম্যানেজার | পরিসংখ্যান, dashboard, balancer, cephadm | ২ (একজন কাজে, একজন অপেক্ষায়) |
| **MDS** | নামের খাতাওয়ালা | CephFS-এ folder, file-এর নাম ও permission | CephFS থাকলে ২+ |
| **RGW** | S3 counter | HTTP-তে object নেওয়া-দেওয়া | S3 লাগলে ২+ |

**RADOS** = OSD + MON মিলে মূল engine। RBD, CephFS, RGW সবাই তার উপরে দাঁড়ানো।

---

## 02.2 MON: মুরুব্বিদের পরিষদ ⭐⭐

MON আপনার data রাখে না। রাখে **cluster map**: পাঁচটা মানচিত্র।

| Map | কী থাকে | দেখার command |
|---|---|---|
| monmap | কে কে মুরুব্বি, ঠিকানা | `ceph mon dump` |
| osdmap | কোন OSD আছে, up/down, in/out, pool | `ceph osd dump` |
| crushmap | কোন disk কোন server-এ, কোন rack-এ | `ceph osd tree` |
| pgmap | PG-গুলোর অবস্থা | `ceph pg stat` |
| fsmap | CephFS ও MDS | `ceph fs dump` |

### Quorum: কেন ৩ বা ৫?

সিদ্ধান্ত হয় **অর্ধেকের বেশি** ভোটে।

| মোট MON | দরকার | কয়জন মরলেও চলে |
|---|---|---|
| ১ | ১ | ০ ❌ |
| ২ | ২ | ০ (১টার চেয়েও খারাপ!) ❌ |
| **৩** | ২ | **১** ✅ |
| ৪ | ৩ | ১ (৩টার সমান) |
| **৫** | ৩ | **২** ✅ |

Quorum না থাকলে `ceph -s` পর্যন্ত ঝুলে থাকে। আর তখন সব client ধীরে ধীরে থামে। তাই মুরুব্বিদের **আলাদা আলাদা server-এ**, SSD-তে রাখুন।

---

## 02.3 OSD: যারা আসল কাজ করে

- একটা disk = একটা OSD (সাধারণ নিয়ম)। ২৪ disk-এর server-এ ২৪টা `ceph-osd` process।
- প্রতিটার নম্বর: `osd.0`, `osd.1` ...
- একে অন্যের নাড়ি টেপে (**heartbeat**)। ২০ সেকেন্ড সাড়া না পেলে MON-কে নালিশ: "osd.7 বোধহয় মরেছে"।
- দুই জোড়া অবস্থা, দুটো আলাদা কথা:

| অবস্থা | মানে |
|---|---|
| **up** / **down** | process বেঁচে আছে / নেই |
| **in** / **out** | তাকে data রাখতে দেওয়া হচ্ছে / হচ্ছে না |

⭐ OSD down হলে Ceph **সাথে সাথে** data সরায় না। ১০ মিনিট অপেক্ষা (`mon_osd_down_out_interval` = 600)। Server reboot হলে অযথা টেরাবাইট data না ছোটানোর জন্য। ১০ মিনিট পরে `out`, তখন নতুন কপি তৈরি শুরু।

Disk-এর ভেতরে data রাখে **BlueStore** নামের engine (কোনো ext4/xfs লাগে না)। বিস্তারিত Module 10।

---

## 02.4 Client সরাসরি OSD-র সাথে কথা বলে ⭐

সাধারণ storage-এ সব কিছু একটা "মাথা" (controller) দিয়ে যায়, আর সেটাই ভিড়ের জায়গা। Ceph-এ:

```
১. Client → MON:   "মানচিত্রটা দাও"          (একবার, পরে বদলালে নতুনটা)
২. Client নিজে হিসাব করে: এই object কোন OSD-তে (CRUSH সূত্র)
৩. Client → primary OSD: "এটা লেখো"
৪. primary OSD → বাকি দুই OSD: "তোমরাও লেখো"
৫. সবাই লিখলে primary → Client: "হয়েছে ✅"
```

```
            client
              │ ③ write
              ▼
          [osd.0]  primary
          │ ④    │ ④
          ▼      ▼
      [osd.5]  [osd.2]
```

ফল: OSD যত বাড়ে, মোট গতি তত বাড়ে। আর এই কারণেই **client machine থেকে সব OSD-র port খোলা থাকতে হয়**, শুধু MON-এর নয়। নতুনদের সবচেয়ে বেশি আটকানোর জায়গা এটাই।

---

## 02.5 MGR, MDS, RGW

**MGR** মরলে data লেখা-পড়া চলতে থাকে, কিন্তু পরিসংখ্যান থেমে যায়, dashboard বন্ধ, `ceph orch` কাজ করে না। তাই একটা standby রাখুন।

**MDS** শুধু CephFS-এর নাম, folder, permission দেখে। File-এর **ভেতরের data** client সরাসরি OSD থেকে পড়ে। MDS-এর নিজের disk-এ কিছু থাকে না, সব RADOS-এ; তাই এক MDS মরলে আরেকজন সহজে দায়িত্ব নেয়।

**RGW** একটা web server। Client HTTP-তে কথা বলে, RGW ভেতরে RADOS-এ রাখে। এটাও নিজের কাছে কিছু রাখে না, তাই যত খুশি বসিয়ে সামনে load balancer দিন।

---

## 02.6 Network: দুটো রাস্তা

| Network | কে ব্যবহার করে |
|---|---|
| **public network** | client, MON, MGR, MDS, আর OSD |
| **cluster network** (ঐচ্ছিক) | শুধু OSD ↔ OSD: কপি, recovery, heartbeat |

💡 নতুন পরামর্শ: 25GbE বা দ্রুততর হলে **একটাই network, bond করে** রাখুন। আলাদা cluster network মানে আরেকটা ভাঙার জিনিস: শুধু সেটা নষ্ট হলে OSD-রা একে অন্যকে মৃত ভাবে আর cluster টলমল করে (flapping)।

| Port | কার |
|---|---|
| 3300, 6789 | MON (নতুন ও পুরনো protocol) |
| 6800–7568 | OSD, MGR, MDS |
| 8443 | Dashboard |
| 9283 | Prometheus metrics |
| 80 / 443 বা আপনার দেওয়া | RGW |

---

## 02.7 সবচেয়ে ছোট মানানসই নকশা

```
 server1            server2            server3            server4
 MON  MGR           MON  MGR           MON                (শুধু OSD)
 MDS                MDS (standby)      RGW                RGW
 OSD×৪             OSD×৪             OSD×৪             OSD×৪
```

ছোট cluster-এ একই server-এ সব রাখা (**converged**) চলে, শুধু RAM বেশি দিন। বড় হলে MON/MGR আলাদা।

---

## ✅ Checkpoint

1. ৪টা MON কেন ৩টার চেয়ে ভালো নয়?
2. `osd.3` `down` কিন্তু `in`: মানে কী?
3. সব MGR মরে গেলে VM কি থেমে যাবে?

<details><summary>উত্তর</summary>

1. দুটোতেই মাত্র একজন মরলে চলে; চতুর্থজন শুধু ভাঙার সম্ভাবনা বাড়ায়।
2. Process মরেছে, কিন্তু Ceph এখনো তার ফেরার অপেক্ষায় (১০ মিনিট পর্যন্ত)।
3. না। IO চলবে, শুধু পরিসংখ্যান, dashboard, orchestrator থামবে।

</details>

---

[⬅ পূর্ববর্তী: Storage ও Ceph পরিচিতি](01-storage-and-ceph-intro.md) | [Course home](README.md) | [পরবর্তী: Data কোথায় যায় ➡](03-objects-pg-crush.md)
