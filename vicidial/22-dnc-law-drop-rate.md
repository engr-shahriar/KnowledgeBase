# Module 22: DNC, আইন, আর drop rate

[⬅ পূর্ববর্তী: Report](21-reports.md) | [Course home](README.md) | [পরবর্তী: AMD ➡](23-amd-survey-remote-agents.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Call করার আগে পাঁচটা দরজা](images/compliance.svg)

> ⚠️ এটা কারিগরি পাঠ, **আইনি পরামর্শ নয়**। নিয়ম দেশে দেশে আলাদা আর প্রায়ই বদলায়। আসল campaign-এর আগে client-এর আইনজীবীকে জিজ্ঞেস করান, আর উত্তর লিখিত রাখুন।

VICIdial-এর এক click-এ হাজার মানুষের ফোন বাজে। আমেরিকায় TCPA মামলায় ক্ষতিপূরণ **প্রতি call** $৫০০ থেকে $১,৫০০ পর্যন্ত হতে পারে। তাই এই module বাদ দেওয়া যাবে না।

## 22.1 পাঁচটা দরজা

প্রতিটা নম্বর call-এর আগে এই পাঁচটা পার হবে:

| দরজা | VICIdial-এ কোথায় |
|---|---|
| ১. অনুমতি আছে? | Load-এর আগেই। কবে, কোন form-এ, lead-এর `comments` বা custom field-এ রাখুন |
| ২. DNC-তে নেই? | Campaign → **Use Internal DNC List**, **Use Campaign DNC List** |
| ৩. এখন call করার সময়? | Campaign → **Local Call Time** |
| ৪. বেশিবার হয়ে যায়নি? | **Call Count Limit**, **24-Hour Called Count Limit** |
| ৫. ধরলে মানুষ পাবেন? | Drop rate, 22.4 |

## 22.2 DNC-র তিন স্তর

**১. System internal DNC**: সব campaign-এর জন্য। Campaign-এ মান `Y`।
**২. Campaign DNC**: শুধু এই campaign-এর জন্য।
**৩. In-group / filter phone group**: inbound-এ বিরক্তিকর নম্বর আটকাতে (DID → Filter)।

মানগুলো:

| মান | মানে |
|---|---|
| `N` | দেখবে না |
| `Y` | দেখবে |
| `AREACODE` | পুরো area code আটকানো নম্বরও মানবে (যেমন `201XXXXXXX`) |

নম্বর যোগ: Lists → **Add-Delete DNC Number**, লাইনে একটা করে। API: `add_dnc_phone` ([Module 26](26-non-agent-api.md))। Agent `DNC` disposition দিলে নিজে যোগ হয়, যদি campaign-এ DNC চালু থাকে।

**প্রমাণ করুন** (lab-এ চালানো):

```bash
curl -s "http://localhost:8080/vicidial/non_agent_api.php?source=lab&user=apiuser&pass=LabApi2026&function=add_dnc_phone&phone_number=2025550149&campaign_id=SYSTEM_INTERNAL"
```

```
SUCCESS: add_dnc_phone DNC NUMBER HAS BEEN ADDED - apiuser|2025550149|SYSTEM_INTERNAL
```

Hopper ভরার সময় DNC-তে পেলে lead-এর status নিজে বদলে যায়: internal হলে `DNCL`, campaign-এরটা হলে `DNCC`। Lead মোছা হয় না, তাই পরে প্রমাণও থাকে।

⚠️ **সরকারি DNC list আলাদা জিনিস।** আমেরিকার National DNC, UK-র TPS ইত্যাদি VICIdial-এ নিজে থেকে নেই। Client-কে registration করে list কিনতে বা scrub service নিতে হয়, load-এর **আগে**, আর নিয়মিত (আমেরিকায় কমপক্ষে ৩১ দিনে একবার)।

## 22.3 সময়ের দেয়াল

আমেরিকায় সাধারণ সীমা গ্রাহকের **স্থানীয় সময়** সকাল ৮টা থেকে রাত ৯টা। অনেক state আরও কঠোর, রবিবার বা ছুটিতে নিষেধও আছে।

- VICIdial area code (বা postal code) থেকে `gmt_offset_now` বের করে, তারপর **Local Call Time** দেখে।
- Admin → **Call Times** → যেমন `9am-8pm`। তার ভেতরে **State Call Times** যোগ করে state ধরে আলাদা নিয়ম।
- ⚠️ Mobile নম্বরের area code দিয়ে মানুষ কোথায় আছেন বোঝা যায় না। ঠিকানা থাকলে lead load-এ **postal code** দিয়ে timezone নিন, আর দুই দিকে এক ঘণ্টা করে কমিয়ে রাখুন।
- বছরে দুবার ঘড়ি বদলায়, `ADMIN_adjust_GMTnow_on_leads.pl` cron সেটা ঠিক রাখে। বন্ধ থাকলে এক ঘণ্টা ভুলে call যাবে।

## 22.4 Drop rate, আর বাঁচার উপায়

**Drop** = গ্রাহক ধরেছেন, কিন্তু কোনো agent ফাঁকা নেই। গ্রাহকের কানে নীরবতা।

আমেরিকার telemarketing নিয়মে safe harbor মোটামুটি এই:

1. ধরা call-এর **৩%-এর বেশি drop নয়**, campaign ধরে, ৩০ দিনের হিসাবে
2. গ্রাহকের কথা শেষের **২ সেকেন্ডের মধ্যে** agent, না হলে নাম আর নম্বরসহ রেকর্ড করা বার্তা
3. অন্তত ১৫ সেকেন্ড বা ৪ ring বাজতে দেওয়া (Dial Timeout)
4. প্রমাণের record রাখা

VICIdial-এ:

| Setting | মান | কেন |
|---|---|---|
| Dial Method | `ADAPT_AVERAGE` বা `ADAPT_HARD_LIMIT` | নিজে থামে |
| Drop Percentage Limit | `2` থেকে `3` | |
| Drop Call Seconds | `3` থেকে `5` | তার পর drop action |
| Drop Action | `MESSAGE` বা `AUDIO` | নীরবতা নয় |
| Safe Harbor Audio / Exten | নিজের কোম্পানির নাম আর নম্বরসহ আওয়াজ | |
| Dial Timeout | `22`+ | |

UK-তে নিয়ম আরও কড়া: drop হওয়া নম্বরে **৭২ ঘণ্টা** live agent ছাড়া call নয়। তার জন্য আলাদা **Drop Lockout Time** আছে।

**এক মাসের drop নিজে মাপুন**:

```sql
SELECT campaign_id, COUNT(*) AS answered,
       SUM(status='DROP') AS drops,
       ROUND(100*SUM(status='DROP')/COUNT(*),2) AS drop_pct
FROM vicidial_log
WHERE call_date >= NOW() - INTERVAL 30 DAY
  AND status NOT IN ('NA','B','AB','ADC','DC','AA','AM','AL')
GROUP BY campaign_id;
```

(Status-এর তালিকা নিজের campaign-এর সাথে মিলিয়ে নিন।) Lab-এ ৫ মিনিটের `RATIO 1`-এও আমরা DROP পেয়েছি: agent কথা বলার সময় আরেকজন ধরেছিলেন। তাই "ratio ১ মানে শূন্য drop" ভুল ধারণা।

## 22.5 Mobile নম্বর আর TCPA

আমেরিকায় mobile-এ auto dialer দিয়ে marketing call-এর জন্য **আগে থেকে লিখিত অনুমতি** লাগে। অনুমতি না থাকলে বাঁচার রাস্তা: একজন মানুষ প্রতিটা call নিজে dial করবেন।

- Campaign → Dial Method `MANUAL`, Dial Level `0`।
- VICIdial-এ system-জুড়ে auto-dial বন্ধ করার আলাদা option-ও আছে (`docs/CELLPHONE_USA_TCPA_FCC_COMPLIANCE.txt`)। চালু করলে কোনো campaign-এই আর auto-dial হবে না।
- "Manual mode দিলেই নিরাপদ" এমন নিশ্চয়তা কেউ দিতে পারে না। আইনজীবীর লিখিত মত নিন।
- রেকর্ড করা বা **AI কণ্ঠের** call-ও আমেরিকায় artificial voice ধরা হয়, তার জন্যও আগে অনুমতি।

## 22.6 Caller ID

শুধু **নিজের বা client-এর কেনা** নম্বর দেখান, যেটায় ফোন করলে কেউ ধরে। অন্যের নম্বর দেখানো (spoofing) অপরাধ, এই course-এ শেখানো হবে না। আমেরিকায় STIR/SHAKEN আছে: provider call-এ সই দেয় (A, B, C), নম্বর আপনার না হলে সই দুর্বল, "Spam Likely" লেখা ওঠে।

"Spam Likely" কমাতে: এক নম্বরে দিনে মাত্রাতিরিক্ত call নয়, নম্বর নামসহ register করা (Free Caller Registry), ছোট ৩ সেকেন্ডের call কমানো, আর DNC মানা।

## 22.7 গোপনীয়তা (GDPR)

ইউরোপের মানুষ তাঁর data দেখতে বা মুছতে বলতে পারেন। System Settings → **Enable GDPR-compliant Data Download Deletion** চালু করলে (আর user-এর **GDPR-Compliant Export Delete Leads**) lead-এর পাতায় সব data নামানো আর মোছার link আসে। Default বন্ধ।

## 22.8 মালিকের জন্য এক পাতার checklist

- [ ] প্রতিটা list-এর অনুমতির প্রমাণ আছে, তারিখসহ
- [ ] সরকারি DNC scrub-এর তারিখ লেখা
- [ ] Internal DNC চালু, agent-রা `DNC` দিতে জানেন
- [ ] Call Time campaign ধরে ঠিক
- [ ] Safe harbor বার্তা নিজে শুনে দেখা
- [ ] ৩০ দিনের drop % প্রতি সপ্তাহে লেখা
- [ ] Recording-এর ঘোষণা আছে

## ✅ Checkpoint

- [ ] তিন স্তরের DNC জানি
- [ ] Drop % হিসাব করতে পারি
- [ ] Safe harbor-এর চারটা শর্ত বলতে পারি
- [ ] কোন caller ID দেখানো যায় জানি

## 🧪 Practice

Lab-এ `2025550130` DNC-তে দিন। `LABOUT`-এ **Use Internal DNC List** = `Y` করে এক মিনিট পর hopper দেখুন। নম্বরটা উধাও? `vicidial_list`-এ তার status কী হলো?

---

[⬅ পূর্ববর্তী: Report](21-reports.md) | [Course home](README.md) | [পরবর্তী: AMD ➡](23-amd-survey-remote-agents.md)
