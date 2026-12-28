# Module 14: List-এর কৌশল: recycle, filter, mix, reset

[⬅ পূর্ববর্তী: Dial method ও predictive-এর অংক](13-dial-methods-predictive.md) | [Course home](README.md) | [পরবর্তী: Inbound ➡](15-inbound.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Lead আবার কখন call হয়](images/lead-cycle.svg)

## 14.1 একটা ভালো list-ও ফুরায়

৫,০০০ নম্বরে প্রথম দিনে হয়তো ১,২০০ জন ধরলেন। বাকি ৩,৮০০ কি নষ্ট? না, তারা শুধু তখন ধরেননি। কখন, কতবার আবার চেষ্টা করবেন, সেটাই এই module।

## 14.2 তিনটা আলাদা উপায়, গুলিয়ে ফেলবেন না

| উপায় | কী করে | উদাহরণ |
|---|---|---|
| **Lead Recycle** | নির্দিষ্ট status, নির্দিষ্ট সময় পরে, নির্দিষ্ট কতবার | `AB` → ১৫ মিনিট পর, ৩ বার |
| **List Reset** | পুরো list-এর "call হয়েছে" চিহ্ন মোছে | প্রতিদিন সকালে |
| **Callback** | গ্রাহকের দেওয়া সময়ে | কাল ৪টায় |

### Lead Recycle

**Campaigns → Lead Recycle**

| Status | Attempt Delay | Attempt Maximum | কেন |
|---|---|---|---|
| `AB` (ব্যস্ত) | 900 (১৫ মিনিট) | 3 | এখনই হয়তো কথা শেষ করবেন |
| `NA` (ধরেননি) | 7200 (২ ঘণ্টা) | 2 | অন্য সময়ে |
| `A` (machine) | 14400 (৪ ঘণ্টা) | 2 | |

Delay কমপক্ষে ১২০ সেকেন্ড, maximum ১ থেকে ১০। Dial Status-এ না থাকলেও recycle কাজ করে।

⚠️ মানুষকে দিনে ৮ বার ফোন করা কাজের নয়, আর অনেক দেশে বেআইনি। দিনে মোট ৩ বারের সীমা (**Daily Call Count Limit**) বসান।

### List Reset

Lists → আপনার list → **Reset Lead-Called-Status: Y**। অথবা নিজে নিজে: **Reset Times** ঘরে `0900-1600` লিখলে সকাল ৯টা আর বিকাল ৪টায়।

⭐ Reset শুধু চিহ্ন মোছে, status বদলায় না। তাই `SALE` আবার call হবে না, যদি না কেউ `SALE`-কে Dial Status-এ রাখে। রাখবেন না।

## 14.3 একজনকে কতবার: পাঁচটা brake

| ঘর | মানে |
|---|---|
| Call Count Limit | সারা জীবনে মোট |
| Daily Call Count Limit | এক দিনে |
| 24-Hour Called Count Limit | চলমান ২৪ ঘণ্টায় (আরও কড়া) |
| Drop Lockout Time | Drop হলে এত ঘণ্টা আর নয় (UK: ৭২) |
| Lead Recycle maximum | Status ধরে |

⚠️ Daily আর 24-Hour সীমা আগে **System Settings**-এ চালু করতে হয়।

## 14.4 Filter: SQL-এর এক টুকরো

**Filters → Add A New Filter**। যা লিখবেন, hopper-এর query-র শেষে জুড়ে যাবে।

```sql
called_count < 6
```

```sql
city IN('Dhaka','Gazipur') AND last_local_call_time < DATE_SUB(NOW(), INTERVAL 3 DAY)
```

```sql
entry_date > '2026-10-01 00:00:00'
```

নিয়ম:

- শুরুতে বা শেষে `AND` নয়, শেষে `;` নয়।
- শুধু `vicidial_list` table-এর ঘর।
- আগে নিজে গুনে দেখুন:

```sql
SELECT COUNT(*) FROM vicidial_list
WHERE list_id='1001' AND status IN('NEW','NA') AND (called_count < 6);
```

⚠️ Filter-এ একটা ভুল মানে hopper ফাঁকা, পুরো floor বসে। দিনের মাঝে নতুন filter বসিয়ে চলে যাবেন না, ২ মিনিট hopper দেখুন।

## 14.5 List Order: কে আগে

| Order | কখন |
|---|---|
| `DOWN` | পুরনো আগে, সমান বিচার |
| `UP` | ⭐ নতুন lead আগে। Website থেকে আসা গরম lead-এ দারুণ |
| `DOWN COUNT` | কম call হওয়া আগে |
| `RANDOM` | নতুন list-এর নমুনা যাচাই |
| `... 2nd NEW`, `3rd NEW` | প্রতি ২য় বা ৩য়টা `NEW`, বাকি পুরনো। ⚠️ তখন Dial Status-এ `NEW` রাখা **যাবে না** |

## 14.6 List Mix: রান্নার অনুপাত

তিনটা উৎসের lead, কিন্তু সব নতুনটা আগে শেষ করতে চান না:

| List | ভাগ | Status |
|---|---|---|
| `1001` Website | ৫০% | `NEW` |
| `1002` পুরনো ছাত্র | ৩০% | `NEW`, `NA` |
| `1003` মেলার তালিকা | ২০% | `NEW` |

যোগফল **ঠিক ১০০** হতে হবে, আর সব list active ও এই campaign-এর। Method: `EVEN_MIX` (একটা একটা করে মিশিয়ে), `IN_ORDER`, `RANDOM`। তারপর campaign-এর **List Order Mix**-এ বেছে দিন। এটা চালু থাকলে Dial Status আর List Order-এর জায়গায় mix-এর নিয়ম চলে।

## 14.7 এক গ্রাহকের দুই নম্বর

**Auto Alt-Number Dialing**: প্রথম নম্বরে না পেলে `alt_phone`, তারপর `address3` ঘরের নম্বর। কোন status-এ alt যাবে তা **Auto Alt Dial** অংশে (`NA`, `B`, `AB`, `DC`, `ADC`)। RATIO আর ADAPT-এ চলে, MANUAL-এ নয়।

## 14.8 সময় অঞ্চল: রাতে ঘুম না ভাঙানো

VICIdial phone code আর area code থেকে lead-এর `gmt_offset_now` বের করে, তারপর **Local Call Time** মেলায়।

```sql
SELECT gmt_offset_now, COUNT(*) FROM vicidial_list WHERE list_id='1001' GROUP BY gmt_offset_now;
```

বাংলাদেশি list-এ সব `6.00` হওয়ার কথা। `0.00` দেখলে phone code ভুল বা ফাঁকা।

নিজের সময় দরকার হলে **Admin → Call Times → Add**: `bd10to7`, Default Start `1000`, Stop `1900`, শুক্রবার start আর stop `2400` (মানে বন্ধ)। **Holidays**-এ ঈদ, ১৬ ডিসেম্বর।

## 14.9 List কখন বাদ দেবেন

Reports → **Lists Campaign Statuses Report**। Contact rate (মানুষের সাথে কথা ÷ মোট dial) আগের সপ্তাহের অর্ধেকের নিচে নামলে list-টা বিশ্রামে দিন, ৬০ দিন পর আবার। মরা list-এ জোরে dial করলে শুধু টাকা খরচ আর আপনার নম্বর "Spam Likely" হয়।

## ✅ Checkpoint

- [ ] Recycle, reset, callback-এর পার্থক্য জানি
- [ ] Filter বসানোর আগে নিজে গুনে দেখি
- [ ] List mix-এর যোগফল কেন ১০০ জানি
- [ ] `gmt_offset_now` ভুল হলে কী হয় জানি

## 🧪 Practice

তিন দিনের পরিকল্পনা লিখুন: কোন status কখন recycle, কখন reset, দিনে সর্বোচ্চ কতবার, কখন list বাদ। তারপর সেটাই campaign-এ বসান।

---

[⬅ পূর্ববর্তী: Dial method ও predictive-এর অংক](13-dial-methods-predictive.md) | [Course home](README.md) | [পরবর্তী: Inbound ➡](15-inbound.md)
