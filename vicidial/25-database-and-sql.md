# Module 25: Database ও দরকারি SQL

[⬅ পূর্ববর্তী: ভেতরের যন্ত্রপাতি](24-processes-cron-logs.md) | [Course home](README.md) | [পরবর্তী: Non-Agent API ➡](26-non-agent-api.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![কোন table-এ কী থাকে](images/database.svg)

VICIdial-এর সব কথা database-এ। আমাদের lab-এ **৩৪৬টা table**, কিন্তু রোজ লাগে গোটা পনেরো।

## 25.1 ঢোকা, আর প্রথম নিয়ম

```bash
mysql asterisk          # ViciBox-এ root হয়ে
```

> ⛔ **প্রথম নিয়ম**: `UPDATE` বা `DELETE`-এর আগে একই `WHERE` দিয়ে `SELECT COUNT(*)`। আর আগে ওই table-এর backup।
> VICIdial-এর বেশিরভাগ table **MyISAM**, তাই `ROLLBACK` **কাজ করে না**। ভুল UPDATE ফেরানো যায় না।

```bash
mysqldump asterisk vicidial_list > /root/vicidial_list-$(date +%F).sql
```

## 25.2 পনেরোটা table

| Table | এক লাইনে |
|---|---|
| `vicidial_list` | ⭐ সব lead |
| `vicidial_hopper` | এখন call-এর লাইনে থাকা lead |
| `vicidial_auto_calls` | এই মুহূর্তের চলা call |
| `vicidial_live_agents` | এই মুহূর্তের login করা agent |
| `vicidial_log` | ⭐ Outbound call |
| `vicidial_closer_log` | ⭐ Inbound call (`campaign_id` = in-group) |
| `vicidial_agent_log` | Agent-এর প্রতি call-এর সময় |
| `vicidial_carrier_log` | Provider কী উত্তর দিল |
| `recording_log` | Recording |
| `vicidial_did_log` | কোন DID-তে call এলো |
| `vicidial_callbacks` | কথা দেওয়া call |
| `vicidial_dnc`, `vicidial_campaign_dnc` | DNC |
| `vicidial_campaigns`, `vicidial_users`, `phones` | Setting |
| `vicidial_manager` | Asterisk-কে দেওয়া হুকুম |
| `vicidial_admin_log` | কে কী বদলেছে |

"Live" table তিনটা (`hopper`, `auto_calls`, `live_agents`) শুধু এই মুহূর্তের। ইতিহাস `_log`-এ।

## 25.3 Lead-এর পুরো ইতিহাস

```sql
SET @p='2025550120';
SELECT 'OUT' AS way, call_date, status, user, length_in_sec, campaign_id
  FROM vicidial_log WHERE lead_id IN (SELECT lead_id FROM vicidial_list WHERE phone_number=@p)
UNION ALL
SELECT 'IN', call_date, status, user, length_in_sec, campaign_id
  FROM vicidial_closer_log WHERE lead_id IN (SELECT lead_id FROM vicidial_list WHERE phone_number=@p)
ORDER BY call_date;
```

## 25.4 রোজকার দশটা প্রশ্ন

```sql
-- ১. আজ status ধরে কত call
SELECT status, COUNT(*) FROM vicidial_log WHERE call_date>=CURDATE() GROUP BY status ORDER BY 2 DESC;

-- ২. Agent ধরে আজকের সময় (ঘণ্টায়)
SELECT user, COUNT(lead_id) calls, ROUND(SUM(talk_sec)/3600,2) talk, ROUND(SUM(wait_sec)/3600,2) wait,
       ROUND(SUM(pause_sec)/3600,2) pause, ROUND(SUM(dispo_sec)/3600,2) dispo
FROM vicidial_agent_log WHERE event_time>=CURDATE() GROUP BY user;

-- ৩. Provider-এর উত্তর
SELECT dialstatus, hangup_cause, COUNT(*) FROM vicidial_carrier_log
WHERE call_date>=CURDATE() GROUP BY 1,2 ORDER BY 3 DESC;

-- ৪. List-এ আর কত নতুন lead বাকি
SELECT list_id, SUM(status='NEW') AS new_left, COUNT(*) total FROM vicidial_list GROUP BY list_id;

-- ৫. কোন ঘণ্টায় মানুষ বেশি ধরেন
SELECT HOUR(call_date) h, COUNT(*) dials, SUM(user<>'VDAD') to_agent
FROM vicidial_log WHERE call_date>=CURDATE()-INTERVAL 7 DAY GROUP BY h;

-- ৬. একই নম্বর কতবার list-এ
SELECT phone_number, COUNT(*) c FROM vicidial_list GROUP BY phone_number HAVING c>1 ORDER BY c DESC LIMIT 20;

-- ৭. আজ pause code-এ কত মিনিট
SELECT user, sub_status, ROUND(SUM(pause_sec)/60) mins FROM vicidial_agent_log
WHERE event_time>=CURDATE() GROUP BY 1,2 ORDER BY 3 DESC;

-- ৮. দেরি হওয়া callback
SELECT callback_id, lead_id, callback_time, user, status FROM vicidial_callbacks
WHERE status IN ('ACTIVE','LIVE') AND callback_time<NOW();

-- ৯. File ছাড়া recording
SELECT COUNT(*) FROM recording_log WHERE location IS NULL AND start_time<NOW()-INTERVAL 1 HOUR;

-- ১০. সবচেয়ে বড় table
SELECT table_name, table_rows, ROUND((data_length+index_length)/1048576) mb
FROM information_schema.tables WHERE table_schema='asterisk' ORDER BY 3 DESC LIMIT 10;
```

## 25.5 একটা quote, আকাশ-পাতাল তফাত

`phone_number` হলো **লেখা** (VARCHAR), সংখ্যা নয়। Lab-এ দুটো query-র `EXPLAIN`:

```sql
EXPLAIN SELECT * FROM vicidial_list WHERE phone_number=2025550110;
EXPLAIN SELECT * FROM vicidial_list WHERE phone_number='2025550110';
```

```
type  key           rows
ALL   NULL          59      ← quote নেই: সব row পড়ল
ref   phone_number  1       ← quote আছে: সোজা একটায় গেল
```

৫৯টা lead-এ তফাত টের পাবেন না। ৫০ লাখ lead-এ প্রথমটা table-টা কয়েক সেকেন্ড আটকে রাখে, আর সেই সময় **সব agent-এর পাতা জমে যায়**।

আসল server-এ SELECT-এর নিয়ম: index-ওয়ালা ঘর (`lead_id`, `phone_number`, `list_id`, `call_date`) দিয়ে খুঁজুন, তারিখ দিন, `LIMIT` দিন, ভারীগুলো রাতে।

## 25.6 নিরাপদ UPDATE-এর ছক

"List 1001-এর যাদের একবারও ধরা যায়নি, আবার call-যোগ্য করো":

```sql
-- ১. আগে গোনা
SELECT COUNT(*) FROM vicidial_list WHERE list_id=1001 AND status='NA' AND called_count<3;
-- ২. সংখ্যা ঠিক মনে হলে, একই WHERE
UPDATE vicidial_list SET called_since_last_reset='N' WHERE list_id=1001 AND status='NA' AND called_count<3;
-- ৩. মেলানো: "Rows matched" কি ১-এর সমান?
```

`vicidial_live_agents`, `auto_calls`, `hopper`-এ হাতে লিখবেন না। Setting বদলাতে admin পাতা ব্যবহার করুন, তাতে `vicidial_admin_log`-এ নাম থাকে।

## 25.7 Archive: log হালকা রাখা

`vicidial_log` কোটি row হলে সব ধীর। `ADMIN_archive_log_tables.pl` পুরনো row `..._archive` table-এ সরায়:

```bash
/usr/share/astguiclient/ADMIN_archive_log_tables.pl --days=180 --test   # আগে test
```

```
20 1 * * 6 /usr/share/astguiclient/ADMIN_archive_log_tables.pl --days=180
```

- Default ২৪ মাস। `--daily` দিলে শুধু ভারী চারটা (`call_log`, `vicidial_log_extended`, `vicidial_dial_log`, `vicidial_drop_log`) রোজ সরে।
- কয়েক ঘণ্টা লাগতে পারে, তাই agent থাকা অবস্থায় কখনো নয়, আর শুধু এক server-এ।
- Report-এ পুরনো data দেখতে **Search archived data**-য় টিক।
- আরও পুরনো হলে `ADMIN_cold_storage_log_tables.pl` দিয়ে আলাদা server-এ। দুটো script একসাথে চালাবেন না।

## 25.8 "Table is marked as crashed"

বিদ্যুৎ গেলে বা disk ভরলে MyISAM table ভাঙে:

```bash
df -h /var                                   # আগে জায়গা
mysqlcheck asterisk vicidial_list            # পরীক্ষা
mysqlcheck -r asterisk vicidial_list         # মেরামত, agent-রা logout থাকুক
```

## ✅ Checkpoint

- [ ] Live table আর log table আলাদা করতে পারি
- [ ] Inbound call কোন table-এ জানি
- [ ] Quote কেন জরুরি দেখাতে পারি
- [ ] নিরাপদ UPDATE-এর তিন ধাপ জানি
- [ ] MyISAM-এ ROLLBACK নেই, মনে আছে

## 🧪 Practice

Lab-এ 25.4-এর দশটা query চালান। তারপর নিজে লিখুন: "আজ সবচেয়ে কম সময়ে SALE করেছেন কে?"

---

[⬅ পূর্ববর্তী: ভেতরের যন্ত্রপাতি](24-processes-cron-logs.md) | [Course home](README.md) | [পরবর্তী: Non-Agent API ➡](26-non-agent-api.md)
