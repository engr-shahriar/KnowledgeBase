# Module 19: CDR: কে কাকে কতক্ষণ, বিলের হিসাব

[⬅ পূর্ববর্তী: Dialog](18-dialog.md) | [Course home](README.md) | [পরবর্তী: Presence ও BLF ➡](20-presence-blf.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা

---

## 19.1 দুই ধরনের লেখা

| Table | একটা row মানে | কাজ |
|---|---|---|
| `acc` | একটা SIP ঘটনা: INVITE 200, BYE 200 | তদন্ত, প্রমাণ |
| `missed_calls` | কেউ ধরেনি | "মিসড কল" তালিকা |
| `acc_cdrs` | একটা **পুরো** call: শুরু, শেষ, সময় | ⭐ বিল |

`acc_cdrs` বানাতে `dialog` module লাগে, কারণ শুরু আর শেষ জোড়া লাগাতে কাউকে মনে রাখতে হয়।

![একটা call থেকে তিন table](images/cdr.svg)

---

## 19.2 Config: `cfg/18-dialog.cfg`-এর acc অংশ

```cfg
modparam("acc", "db_flag", FLT_ACC)
modparam("acc", "db_missed_flag", FLT_MISSED)
modparam("acc", "failed_transaction_flag", FLT_FAILED)
modparam("acc", "db_extra", "src_user=$fU;src_ip=$si;dst_user=$tU")
modparam("acc", "cdr_enable", 1)
modparam("acc", "cdr_expired_dlg_enable", 1)
modparam("acc", "cdr_start_on_confirmed", 1)
modparam("acc", "cdrs_table", "acc_cdrs")
modparam("acc", "cdr_extra", "src_user=$dlg_var(src);dst_user=$dlg_var(dst);callid=$dlg(callid)")
```

`acc` নিজে থেকে কিছু লেখে না। যে message-এ flag বসাবেন, শুধু সেটাই লেখে:

| Flag | কোথায় বসালাম |
|---|---|
| `FLT_ACC` | INVITE ও BYE-তে |
| `FLT_MISSED` | INVITE-এ |
| `FLT_FAILED` | ব্যর্থ হলেও লেখো |

| Setting | কেন |
|---|---|
| `cdr_start_on_confirmed 1` | সময় শুরু **ধরার পর** থেকে, বাজা থেকে নয় ⭐ |
| `cdr_expired_dlg_enable 1` | Timeout-এ কাটা call-ও লেখা হবে |
| `cdr_extra`-তে `$dlg_var` | CDR লেখা হয় BYE-র সময়। তখন `$fU` হতে পারে যে কেটেছে সে, caller নয়! তাই শুরুতেই `$dlg_var`-এ রেখে দেওয়া ⭐ |

বাড়তি column নিজে বানাতে হয়:

```sql
ALTER TABLE acc_cdrs
  ADD COLUMN src_user VARCHAR(64) NOT NULL DEFAULT '',
  ADD COLUMN dst_user VARCHAR(64) NOT NULL DEFAULT '',
  ADD COLUMN callid VARCHAR(255) NOT NULL DEFAULT '';
```

---

## 19.3 দেখা

```bash
./lab.sh use 18 && ./lab.sh test 18
./lab.sh sql
```

```sql
SELECT start_time, end_time, duration, src_user, dst_user FROM acc_cdrs ORDER BY id DESC LIMIT 5;
SELECT time, method, sip_code, sip_reason, src_user, dst_user FROM acc ORDER BY id DESC LIMIT 5;
SELECT time, src_user, dst_user, sip_code FROM missed_calls ORDER BY id DESC LIMIT 5;
```

### কাজের কয়েকটা report

```sql
-- আজ কে কত মিনিট
SELECT src_user, COUNT(*) AS calls, ROUND(SUM(duration)/60, 1) AS minutes
FROM acc_cdrs WHERE start_time >= CURDATE() GROUP BY src_user ORDER BY minutes DESC;

-- ASR: ১০০ call-এ কয়টা ধরল
SELECT ROUND(100 * SUM(sip_code = '200') / COUNT(*), 1) AS asr
FROM acc WHERE method = 'INVITE' AND time >= CURDATE();

-- ACD: গড় কথা (সেকেন্ড)
SELECT ROUND(AVG(duration), 1) AS acd FROM acc_cdrs WHERE start_time >= CURDATE();
```

| মাপ | স্বাভাবিক কি না বোঝা |
|---|---|
| ASR | হঠাৎ অর্ধেক হলে trunk-এ সমস্যা |
| ACD | হঠাৎ ১০ সেকেন্ডের নিচে: কথা শোনা যাচ্ছে না, তাই লোকে রেখে দিচ্ছে |

---

## 19.4 বিলের সত্য ⭐

| প্রশ্ন | উত্তর |
|---|---|
| Kamailio-র CDR আর provider-এর CDR মেলে না কেন? | Provider rounding করে (৬০/৬০, ৬/৬), শুরু ধরে নিজের জায়গা থেকে |
| BYE হারালে? | CDR শেষ হয় timeout-এ, সময় বেশি দেখায়। `ka_interval` দিয়ে মরা call ধরুন |
| Kamailio crash করলে? | আমাদের lab-এ ২ সেকেন্ডের একটা call-এর **দুটো** CDR হয়েছে: একটা ২ s, আরেকটা ১২,৮৮৪ s। কারণ ভূত call ([Module 18](18-dialog.md))। বিল বানানোর আগে একই `callid`-এর একাধিক CDR খুঁজুন |

তাই মাসে একবার provider-এর CDR-এর সাথে মেলান। ২%-এর বেশি ফারাক হলে খুঁজুন।

---

## 19.5 Database ধীর হলে

প্রতি call-এ লেখা মানে worker database-এর অপেক্ষায়। উপায়:

| উপায় | কীভাবে |
|---|---|
| Async লেখা | `modparam("acc", "db_insert_mode", 2)` আর global `async_workers=2` |
| আলাদা server | `db_url` অন্য MySQL-এ |
| File বা queue | `acc_json` দিয়ে JSON, `mqueue` বা syslog-এ |

পুরনো row সরান:

```sql
DELETE FROM acc WHERE time < NOW() - INTERVAL 90 DAY LIMIT 50000;
```

---

## ✅ Checkpoint

- [ ] তিন table-এর কোনটা কীসের জানি
- [ ] কেন `$dlg_var`, কেন সরাসরি `$fU` নয়, বলতে পারি
- [ ] ASR ও ACD বের করতে পারি

## 🧪 Practice

1. CDR-এ `src_ip` যোগ করুন (`$dlg_var` দিয়ে)।
2. `cdr_start_on_confirmed` 0 করে ৫ সেকেন্ড বাজিয়ে তারপর ধরুন। সময় কত দেখায়?
3. প্রতি user-এর আজকের খরচ বের করুন, মিনিটে ০.৫০ টাকা ধরে, ৬০ সেকেন্ড rounding।

---

[⬅ পূর্ববর্তী: Dialog](18-dialog.md) | [Course home](README.md) | [পরবর্তী: Presence ও BLF ➡](20-presence-blf.md)
