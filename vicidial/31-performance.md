# Module 31: Performance: "সব ধীর" থেকে মসৃণ

[⬅ পূর্ববর্তী: Cluster](30-cluster.md) | [Course home](README.md) | [পরবর্তী: SSL আর ViciPhone ➡](32-ssl-and-webphone.md)

**Level:** Expert · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![কোথায় আটকায়: চারটা জায়গা](images/performance.svg)

## 31.1 আগে মাপুন, তারপর বদলান

"ধীর" মানে চারটা আলাদা জিনিস হতে পারে:

| Agent কী বলেন | সম্ভবত |
|---|---|
| "পাতা জমে যায়, LAGGED হই" | Database বা net |
| "শব্দ কাটে, robot-এর মতো" | Dialer-এর CPU, বা net |
| "Call আসতে দেরি" | List, hopper, dial level ([Module 13](13-dial-methods-predictive.md)) |
| "Hello বলার পর দুই সেকেন্ড চুপ" | AMD ([Module 23](23-amd-survey-remote-agents.md)) বা database |

পাঁচ মিনিটের মাপ:

```bash
uptime                         # load average ÷ core সংখ্যা: ০.৭-এর বেশি হলে নজর
free -h                        # available, আর swap ব্যবহার ০ চাই
iostat -x 2 3                  # %util ৮০-র বেশি বা await ১০ ms-এর বেশি: disk
mysqladmin processlist | grep -v Sleep
asterisk -rx "core show channels count"
```

## 31.2 Database: দশে আটবার দোষী

**এই মুহূর্তে কে আটকাচ্ছে**:

```sql
SELECT id, user, time, state, LEFT(info,100) q FROM information_schema.processlist
WHERE command<>'Sleep' ORDER BY time DESC LIMIT 10;
```

`Waiting for table level lock` অনেকগুলো মানে একটা ভারী query (সাধারণত report) পুরো MyISAM table আটকে রেখেছে, বাকি সবাই লাইনে। সবচেয়ে উপরেরটা দায়ী। খুব দরকারে `KILL id;` (report হলে ক্ষতি নেই, UPDATE হলে ভাবুন)।

**বারবার যারা ধীর**, slow log:

```sql
SET GLOBAL slow_query_log=1; SET GLOBAL long_query_time=2;
```

```bash
mysqldumpslow -s t "$(mysql -N -e 'SELECT @@slow_query_log_file')" | head -30
```

**কী বদলাবেন**, লাভের ক্রমে:

| কাজ | লাভ |
|---|---|
| Log archive ([Module 25](25-database-and-sql.md)) | ⭐⭐⭐ Table ছোট হলে সব দ্রুত |
| Report replica-তে | ⭐⭐⭐ |
| মৃত list সরানো: ৫০ লাখ lead থেকে ৫ লাখ | ⭐⭐ Hopper হালকা |
| `key_buffer_size`: MyISAM index যেন RAM-এ ধরে (RAM-এর ~২৫%) | ⭐⭐ |
| NVMe | ⭐⭐ |
| `query_cache` বড় করা | ⛔ উল্টো ধীর হয় বেশি core-এ |

Index কত, আর buffer-এ ধরছে কিনা:

```sql
SELECT ROUND(SUM(index_length)/1048576) AS index_mb, @@key_buffer_size/1048576 AS buffer_mb
FROM information_schema.tables WHERE engine='MyISAM' AND table_schema='asterisk';
```

⚠️ `my.cnf`-এর একটা করে মান বদলান, এক দিন দেখুন। Internet থেকে পুরো file বসাবেন না।

নিজের বানানো report বা integration থাকলে প্রথমেই সেটার `EXPLAIN` ([Module 25](25-database-and-sql.md), quote-এর গল্প)।

## 31.3 Dialer: Asterisk-এর CPU

| খরচ | কমানোর উপায় |
|---|---|
| **Transcoding** ⭐ | সব দিকে একই codec (ulaw)। G.729 শুধু bandwidth না থাকলে |
| Recording mix আর MP3 | Archive server-এ বা রাতে |
| AMD | দরকার না হলে `8368` |
| AGI Output `FILE` চালু রয়ে গেছে | `NONE` |
| Console-এ `asterisk -rvvvvv` খোলা | বন্ধ করুন |

```bash
asterisk -rx "core show channels verbose" | head
asterisk -rx "pjsip show channelstats"      # Lost %, jitter
```

**CPS**: Server → **Max Calls per Second** default `5`। Provider যা দিয়েছে তার বেশি দিলে `503` খাবেন।

VM-এ চালালে CPU **steal** (`top`-এ `st`) ১%-এর বেশি হলে শব্দ কাটবেই, কোনো setting-এ সারবে না। আলাদা (dedicated) core নিন।

## 31.4 Agent-এর দিক

- **Chrome-এর ঘুমপাড়ানি** ⭐: Tab ৫ মিনিট পেছনে থাকলে Chrome তার JavaScript মিনিটে একবার চালায়। VICIdial-এর পাতা প্রতি সেকেন্ডে server-কে "আছি" বলে, তাই agent **LAGGED** হয়ে যান। সমাধান, যেকোনো একটা:
  1. ViciPhone (WebRTC চললে Chrome ঘুম পাড়ায় না)
  2. System Settings → **Agent Hidden Browser Sound** = `click_quiet`, volume `25`, **Seconds** `20`
  3. VICIdial-এর পাতা আলাদা window-তে, সামনে
- WiFi নয়, তার।
- প্রতি agent ~১০০ kbps দুই দিকে, কিন্তু **latency ও jitter** আসল: ১৫০ ms-এর নিচে, loss ১%-এর নিচে।

Reports → **Agent Latency Report** আর **LAGGED Report**: একজনেরই বারবার হলে তাঁর net, একসাথে সবার হলে server।

## 31.5 Load test

নতুন cluster-এ ৫০ agent বসার আগে VICIdial নিজেকে নিজে call করিয়ে দেখা যায় (`docs/PERFORMANCE_TESTING.txt`): Remote Agent দিয়ে নকল agent, নিজের আরেকটা Asterisk-এ call। SIPp-ও চলে ([Asterisk Module 31](../asterisk/31-sipp-load-testing.md))।

⚠️ শুধু **নিজের** test server-এর দিকে। আসল provider দিয়ে load test মানে আসল মানুষের ফোন বাজানো।

## 31.6 একটা সত্যিকারের তদন্ত, ধাপে ধাপে

"রোজ ১১টায় ৫ মিনিট সব জমে":

1. ১১টায় কী চলে? `crontab -l`, Automated Reports-এর সময়।
2. ১১:০১-এ processlist: `SELECT ... FROM vicidial_log ... GROUP BY`, ৪০ সেকেন্ড ধরে।
3. কার? Manager-এর রোজকার email report, গত ৯০ দিনের।
4. সমাধান: report সকাল ৬টায়, আর ৭ দিনের; log archive ১৮০ দিনে।
5. পরদিন ১১টায় আবার মাপা, আগের সাথে তুলনা।

(গল্পটা কাল্পনিক, কিন্তু ধাপগুলো আসল।)

## ✅ Checkpoint

- [ ] চার রকম "ধীর" আলাদা করতে পারি
- [ ] Table lock কে করছে ধরতে পারি
- [ ] Transcoding কেন খারাপ জানি
- [ ] Chrome-এর জন্য LAGGED হওয়া সারাতে পারি

## 🧪 Practice

Lab-এ 31.2-এর index query চালান। তারপর `docker stats` খুলে দুজন agent চালিয়ে দেখুন, call চলার সময় `vici` container-এর CPU কত।

---

[⬅ পূর্ববর্তী: Cluster](30-cluster.md) | [Course home](README.md) | [পরবর্তী: SSL আর ViciPhone ➡](32-ssl-and-webphone.md)
