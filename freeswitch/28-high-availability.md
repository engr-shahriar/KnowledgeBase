# Module 28: High Availability: একটা পড়লেও call চলুক

[⬅ পূর্ববর্তী: Performance ও load test](27-performance-load-test.md) | [Course home](README.md) | [পরবর্তী: Monitoring ➡](29-operations.md)

**Level:** Expert · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![দুই FreeSWITCH, এক VIP](images/ha.svg)

## 28.1 কতটুকু HA দরকার?

| স্তর | কী হয় | খরচ |
|---|---|---|
| ০. Backup + দ্রুত restore | ৩০-৬০ মিনিট বন্ধ | প্রায় শূন্য |
| ১. Standby server, হাতে বদল | ৫ মিনিট | একটা server |
| ⭐ ২. **VIP + keepalived** | ১০ সেকেন্ডে নতুন call | + সেটআপ |
| ৩. উপরেরটা + **চলমান call বাঁচানো** | কয়েক শত ms-এর ফাঁক | + PostgreSQL |
| ৪. Kamailio + অনেক FreeSWITCH | একজন পড়লে ভাগ কমে | + জটিলতা |

⚠️ HA নিজেই জটিল, আর জটিলতা নিজেই ভাঙে। ২০ জনের অফিসে স্তর ০ বা ১ প্রায়ই সেরা উত্তর।

## 28.2 স্তর ৩-এর ভাবনা

- দুই server (`n1`, `n2`), একই config
- একটা ভাসমান IP, **VIP**: `192.168.1.50`। ফোন আর provider শুধু এটা চেনে
- চলমান call-এর তথ্য PostgreSQL-এ, দুজনেই দেখে
- `n1` মরলে keepalived VIP `n2`-কে দেয়, `n2` বলে `fsctl recover`: database থেকে call পড়ে ফোনগুলোকে আবার `INVITE` পাঠায়, কণ্ঠ ফিরে আসে

⭐ PostgreSQL-ও যেন একা না হয় (replication বা managed), না হলে শুধু একা-পড়ার জায়গা বদলালেন।

## 28.3 Config (দুই server-এ একই)

**ক.** `switch.conf.xml`:

```xml
<param name="switchname" value="fs-ha"/>
<param name="core-db-dsn" value="pgsql://hostaddr=192.168.1.60 dbname=freeswitch user=freeswitch password=লম্বা-random options='-c client_min_messages=NOTICE'"/>
```

🔴 `switchname` দুই server-এ **একই**। Default হলো hostname, আলাদা থাকলে `n2` ভাববে "এই call আমার নয়", আর recover শূন্য পাবে।

**খ.** `sip_profiles/internal.xml` (external-এও):

```xml
<param name="track-calls" value="true"/>
<param name="odbc-dsn" value="pgsql://hostaddr=192.168.1.60 dbname=freeswitch user=freeswitch password=লম্বা-random"/>
<param name="sip-ip" value="192.168.1.50"/>
<param name="rtp-ip" value="192.168.1.50"/>
<param name="ext-sip-ip" value="192.168.1.50"/>
<param name="ext-rtp-ip" value="192.168.1.50"/>
```

**গ.** `vars.xml`-এ `domain=192.168.1.50`, আর `pre_load_modules.conf.xml`-এ `mod_pgsql`।

**ঘ.** VIP না থাকলেও সেই IP-তে শুনতে পারা:

```bash
echo 'net.ipv4.ip_nonlocal_bind=1' > /etc/sysctl.d/90-fs-ha.conf
sysctl --system
```

দুই FreeSWITCH-ই **চালু** থাকে। Packet যায় শুধু যার কাছে VIP।

## 28.4 keepalived

`labs/ops/keepalived.conf`:

```
vrrp_script fs_alive {
    script "/usr/local/sbin/fs-alive.sh"
    interval 2
    fall 3
    rise 2
}
vrrp_instance FS {
    state BACKUP
    nopreempt
    interface eth0
    virtual_router_id 51
    priority 100
    unicast_src_ip 192.168.1.11
    unicast_peer { 192.168.1.12 }
    virtual_ipaddress { 192.168.1.50/24 }
    track_script { fs_alive }
    notify_master "/usr/bin/fs_cli -x 'fsctl recover'"
}
```

| Line | কেন |
|---|---|
| `fs-alive.sh` | শুধু process নয়, `status` উত্তর দেয় কি না। ঝুলে থাকা FreeSWITCH-ও "মৃত" |
| ⭐ `nopreempt` | পুরনো master ফিরলে VIP ফেরত টানবে না। না হলে call দুবার নড়ে |
| `unicast_*` | Cloud ও অনেক switch multicast আটকায় |
| `notify_master` | VIP পেলেই call উদ্ধার |

AWS/GCP-তে VIP এভাবে সরে না: সেখানে cloud-এর API দিয়ে Elastic IP সরানোর script লাগে।

## 28.5 পরীক্ষা: কথা বলার মাঝে master মেরে

```bash
ps -C freeswitch -o pid,etime
kill -9 "$(pidof freeswitch)"
```

`n2`-তে:

```bash
ip -br addr | grep 192.168.1.50
fs_cli -x 'show calls'
```

Course-এর পরীক্ষায় কী দেখা গেছে: চলমান call-এর মাঝে master `kill -9`, VIP সরানো, `fsctl recover` চালানো:

```
2 session(s) recovered in total
```

একই call চলেছে, কণ্ঠে প্রায় **আধা সেকেন্ডের** ফাঁক। VIP সরানো হাতে করা হয়েছিল। keepalived-এর config-এর লেখা যাচাই করা হয়েছে, কিন্তু keepalived দিয়ে সত্যিকার বদল চালানো হয়নি। তার সাথে ধরুন `interval 2 x fall 3` = আরও প্রায় ৬ সেকেন্ড।

## 28.6 যা উদ্ধার হয় না

| জিনিস | কী হয় |
|---|---|
| জোড়া লাগা সাধারণ call | ✅ ফেরে |
| IVR বা voicemail-এ থাকা, রিং হতে থাকা | হারায় বা শুরু থেকে |
| Conference | সবাই বের হয়ে যায়, আবার ঢুকতে হয় |
| Queue-তে অপেক্ষমাণ | হারায় |
| TLS/WSS ফোন | সংযোগ নতুন করে করতে হয় |
| চলমান recording | প্রথম অংশ `n1`-এ থেকে যায় |
| Voicemail, recording file | দুই server-এ না থাকলে দেখা যাবে না: shared storage বা sync |

⭐ Config দুই জায়গায় এক রাখতে git + Ansible ([DevOps course](../devops/README.md))। হাতে বদলালে একদিন failover-এর সময়ই ধরা পড়বে যে `n2`-তে পুরনো password।

**মাসে একবার ইচ্ছা করে failover করুন।** পরীক্ষা না করা HA মানে HA নেই।

## Practice

1. `fs-alive.sh` হাতে চালান, `echo $?` দেখুন। FreeSWITCH থামিয়ে আবার।
2. দুই VM-এ পুরো স্তর ৩ বানান। Call-এর মাঝে master মেরে কত সেকেন্ড শব্দ ছিল না মাপুন।

**Checkpoint:** `switchname` আলাদা হলে `fsctl recover` কী দেয়, আর কেন?

---

[⬅ পূর্ববর্তী: Performance ও load test](27-performance-load-test.md) | [Course home](README.md) | [পরবর্তী: Monitoring ➡](29-operations.md)
