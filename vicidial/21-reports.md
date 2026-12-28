# Module 21: Report: সংখ্যা দিয়ে দল চালানো

[⬅ পূর্ববর্তী: Real-time](20-realtime-and-monitoring.md) | [Course home](README.md) | [পরবর্তী: DNC ➡](22-dnc-law-drop-rate.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![কোন প্রশ্নে কোন report](images/reports.svg)

## 21.1 প্রশ্ন আগে, report পরে

**Reports** menu-তে শ'খানেক link। মুখস্থ করবেন না। প্রশ্ন ধরে খুঁজুন:

| Manager-এর প্রশ্ন | Report |
|---|---|
| এই মুহূর্তে কে কী করছেন? | Real-Time Main Report ([Module 20](20-realtime-and-monitoring.md)) |
| গতকাল campaign কেমন গেল? | **Outbound Calling Report** |
| Inbound-এ কতজন অপেক্ষা করে কেটে দিলেন? | **Inbound Report**, Inbound Service Level Report |
| কোন বিজ্ঞাপনের নম্বরে বেশি call? | Inbound DID Report |
| IVR-এ মানুষ কোথায় আটকায়? | Inbound IVR Report |
| কে কতক্ষণ কাজ করলেন, কতক্ষণ বসে? | **Agent Time Detail** |
| কার বিক্রি বেশি? | Agent Performance Detail, Performance Comparison |
| List পুরনো হয়ে গেছে? | **Lists Campaign Statuses Report**, Lists Pass Report, Called Counts List IDs Report |
| Call লাগছে না কেন? | **Carrier Log Report**, Hangup Cause Report |
| Agent-এর net বা ফোন খারাপ? | Agent LAGGED Report, Agent Latency Report |
| AMD ঠিক বাছছে? | AMD Log Report |
| CRM-এ তথ্য গেল না কেন? | API Log Report, URL Log Report |
| সব data Excel-এ চাই | **Export Calls Report**, Export Leads Report |
| কে setting বদলেছে? | Admin Change Log |

⭐ গাঢ় ছয়টা চিনলে রোজের কাজ চলে।

## 21.2 Outbound Calling Report পড়া

তারিখ আর campaign বাছুন → **SUBMIT**। এই ক্রমে পড়ুন:

![Lab-এর আসল Outbound Calling Report](images/shot-outbound-report.png)

1. **Total Calls placed from this Campaign**: মোট dial (ছবিতে ৮)।
2. **Total Human Answered calls**: মানুষ ধরেছে (৪)। এটা ÷ মোট = contact rate।
3. **Percent of DROP Calls taken out of Answers**: ⭐ আসল drop % (১ ÷ ৪ = ২৫%)। ঠিক উপরের লাইনের ১২.৫% হলো মোট dial-এর উপর, ওটা দেখে নিশ্চিন্ত হবেন না।
4. **Total NA calls**: ধরেনি, ব্যস্ত, নম্বর নেই।
5. আরও নিচে **status-এর table** আর hangup reason-এর ছবি।

(ছবির lab-এ মাত্র ৮টা call, তাই একটা drop-এই ২৫%। ছোট সংখ্যায় % বিশ্বাস করবেন না।)

একটা উদাহরণ (কাল্পনিক দিন):

| জিনিস | সংখ্যা | কীভাবে ভাববেন |
|---|---|---|
| Dial | ৪,০০০ | |
| মানুষ ধরেছে | ৬০০ | ১৫%: চলনসই |
| Drop | ২৪ | ২৪ ÷ ৬০০ = **৪%**, বেশি! Drop মাপা হয় *ধরা* call-এর উপর, dial-এর উপর নয় |
| SALE | ৩০ | ৩০ ÷ ৫৭৬ কথা = ৫.২% |
| ADC (নম্বর নেই) | ৯০০ | ২২%: list খারাপ, বিক্রেতাকে বলুন |

## 21.3 Agent-এর সময়

Agent Time Detail-এ চারটা ভাগ, আর এই চারটাই `vicidial_agent_log`-এর চারটা ঘর:

| ভাগ | কী | ভালো লক্ষণ |
|---|---|---|
| **WAIT** | Call-এর অপেক্ষা | কম (dial level ঠিক) |
| **TALK** | কথা | বেশি |
| **DISPO** | Status দেওয়া | ১০ সেকেন্ডের কম |
| **PAUSE** | বিরতি | Pause code-সহ, যুক্তিসঙ্গত |

**DEAD** সময়: গ্রাহক কেটে দিয়েছেন, agent বোতাম চাপেননি। বারবার ৩০ সেকেন্ডের বেশি হলে training দরকার।

Lab-এ API দিয়ে একই জিনিস ([Module 26](26-non-agent-api.md)), দুজন agent-এর কয়েক মিনিট, আসল output:

```
user|full_name|user_group|calls|login_time|total_talk_time|avg_talk_time|avg_wait_time|pct_of_queue|pause_time|...
1001|Rahim|AGENTS|6|0:02:13|0:00:30|0:00:05|0:00:09|66.7%|40|...
1002|Karima|AGENTS|3|0:02:16|0:00:19|0:00:06|0:00:27|33.3%|29|...
```

⚠️ শুধু "কত call" দিয়ে agent বিচার করবেন না। ছোট call বেশি নেওয়া সহজ। **বিক্রি ÷ login ঘণ্টা (SPH)** দেখুন।

## 21.4 Service level (inbound)

"৮০/২০" মানে ৮০% call ২০ সেকেন্ডের মধ্যে ধরা। Inbound Service Level Report দেখায় ০, ৫, ১০, ২০, ৩০... সেকেন্ডে কত ভাগ ধরা হয়েছে। হাতে গোনা:

```sql
SELECT COUNT(*) AS total,
       SUM(user<>'VDCL' AND queue_seconds<=20) AS in20,
       ROUND(100*SUM(user<>'VDCL' AND queue_seconds<=20)/COUNT(*),1) AS sl
FROM vicidial_closer_log
WHERE campaign_id='SUPPORT' AND call_date>=CURDATE();
```

`campaign_id` ঘরে এখানে **in-group**-এর নাম থাকে, campaign-এর নয়। নতুনদের এক নম্বর ভুল।

## 21.5 নিজে থেকে email হয়ে আসা

Reports → **Automated Reports** (Admin-এর অনুমতি লাগে)। নতুন একটা বানিয়ে: Report Name, Email To, Report URL (যেকোনো report খুলে browser-এর ঠিকানা copy), কোন দিন, কটায়। তারিখের জায়গায় `--A--today--B--` বা `--A--yesterday--B--` দিলে রোজ নিজে বদলায়।

⚠️ URL-এর user আর password কেবল report দেখার অনুমতিওয়ালা আলাদা user-এর হোক, `6666`-এর নয়। Server থেকে email যেতে postfix বা SMTP relay লাগে; না হলে Spam-এ যায়।

## 21.6 ভারী report থেকে system বাঁচানো

এক মাসের Export Calls চাপলে database ঘেমে যায়, আর তখন **agent-দের পাতাও ধীর** হয়।

- বড় report দুপুরের খাবার বা রাতে।
- একবারে এক দিন বা এক সপ্তাহ।
- ৪০+ agent হলে replication করা দ্বিতীয় database ([Module 30](30-cluster.md)) আর System Settings → **Secondary Database Server** দিয়ে report সেদিকে পাঠান।

## 21.7 "Report মিলছে না"

| কারণ | কী করবেন |
|---|---|
| Timezone: server এক সময়ে, client আরেক সময়ে | Server-এর সময়েই তুলনা, `date` দেখুন |
| Outbound report-এ inbound নেই | দুটো আলাদা table; blended হলে দুটো report যোগ |
| CDR বনাম VICIdial | Provider dial গোনে, VICIdial lead গোনে; 3-way আর transfer আলাদা call |
| পুরনো data নেই | Archive হয়ে গেছে: **Search Archived Data** ঘরে টিক |
| Agent-এর সময় ১০ ঘণ্টা বেশি | Logout না করে browser বন্ধ; `AST_cleanup_agent_log.pl` cron চলছে? |

## ✅ Checkpoint

- [ ] পাঁচটা প্রশ্নের জন্য কোন report জানি
- [ ] Drop % কিসের উপর মাপা হয় জানি
- [ ] WAIT, TALK, DISPO, PAUSE, DEAD বোঝাতে পারি
- [ ] `vicidial_log` আর `vicidial_closer_log`-এর পার্থক্য জানি

## 🧪 Practice

Lab-এ দুজন agent ৫ মিনিট চালান। Outbound Calling Report-এর drop % আর নিজের SQL-এর drop % মেলান:

```sql
SELECT status, COUNT(*) FROM vicidial_log WHERE call_date>=CURDATE() GROUP BY status;
```

---

[⬅ পূর্ববর্তী: Real-time](20-realtime-and-monitoring.md) | [Course home](README.md) | [পরবর্তী: DNC ➡](22-dnc-law-drop-rate.md)
