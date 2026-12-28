# Module 09: List, lead load ও hopper

[⬅ পূর্ববর্তী: Carrier ও dialplan](08-carrier-and-dialplan.md) | [Course home](README.md) | [পরবর্তী: প্রথম outbound campaign ➡](10-first-campaign.md)

**Level:** Beginner · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![CSV থেকে hopper](images/list-hopper.svg)

## 9.1 CSV গুছানো: অর্ধেক কাজ এখানেই

খারাপ data দিয়ে ভালো campaign হয় না। Load-এর আগে:

| পরীক্ষা | কেন |
|---|---|
| Phone code আলাদা ঘরে (`880`, `1`, `44`) | VICIdial দুটো জোড়া দিয়ে dial করে |
| Number-এ `0`, `+`, `-`, ফাঁকা নেই | `01712-345678` নয়, `1712345678` |
| Duplicate নেই | একজনকে দুবার call = বিরক্তি |
| অনুমতির প্রমাণ (কবে, কোথা থেকে) | [Module 22](22-dnc-law-drop-rate.md) |
| Encoding UTF-8 | বাংলা নাম ভাঙবে না |

```csv
phone_code,phone_number,first_name,last_name,city,vendor_lead_code
880,1712345678,Rahim,Uddin,Dhaka,C1001
880,1812345679,Karima,Begum,Khulna,C1002
```

⭐ **vendor_lead_code** = আপনার নিজের CRM-এর ID। প্রথম দিন থেকে ভরে রাখুন, পরে CRM-এর সাথে জোড়া লাগাতে এটাই সেতু।

⚠️ Excel-এ CSV খুললে `01712...`-এর সামনের শূন্য উড়ে যায়, আর বড় সংখ্যা `1.71E+09` হয়ে যায়। Column আগে **Text** করুন।

ছোট একটা পরিষ্কারের script:

```python
import csv, re, sys

seen = set()
out = csv.writer(sys.stdout)
out.writerow(["phone_code", "phone_number", "first_name", "last_name", "vendor_lead_code"])
for r in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")):
    n = re.sub(r"\D", "", r["phone"])        # শুধু সংখ্যা
    n = re.sub(r"^(880|0)", "", n)           # সামনের 880 বা 0 বাদ
    if len(n) != 10 or not n.startswith("1") or n in seen:
        print("বাদ:", r["phone"], file=sys.stderr)
        continue
    seen.add(n)
    out.writerow(["880", n, r["first_name"], r["last_name"], r["id"]])
```

চালানো: `python3 clean.py raw.csv > ready.csv`। বাদ পড়া নম্বর পর্দায় দেখাবে।

## 9.2 List বানানো

**Lists → Add A New List**

| ঘর | উদাহরণ | নিয়ম |
|---|---|---|
| List ID | `1001` | শুধু সংখ্যা, ৯৯-এর বেশি, সর্বোচ্চ ৮ সংখ্যা |
| List Name | Jan students | ২ থেকে ২০ অক্ষর |
| Campaign | `EDU01` | কোন অভিযানের |
| Active | Y | ⭐ N থাকলে একটাও call যাবে না |

## 9.3 Lead load

**Lists → Load New Leads**

1. File বাছুন (CSV, tab-delimited, xls, xlsx)।
2. **List ID Override**: `1001`।
3. **Phone Code Override**: file-এ code না থাকলে এখানে।
4. **File layout**: Custom layout (নিজে ঘর মেলাবেন), অথবা বারবার একই file এলে **Template**।
5. **Duplicate Check**: ⭐ **CHECK FOR DUPLICATES BY PHONE IN ALL CAMPAIGN LISTS** ধরনের option।
6. **Lead Time Zone Lookup**: সাধারণত COUNTRY CODE AND AREA CODE ONLY।
7. **Required Phone Number Length**: দেশ জানা থাকলে দিন, ভুল নম্বর আটকে যাবে।
8. Submit → ঘর মেলান (Phone Number ↔ phone_number...) → OK।

শেষে দেখাবে কতগুলো **GOOD**, **BAD**, **DUPLICATE**। BAD অনেক হলে file-এ ফিরুন, জোর করে load নয়।

⚠️ File-এর মাপ বড় (১০ লাখ+) হলে ভাগ করুন, আর কাজের সময়ে load নয়। Database একসাথে load আর dial করতে গিয়ে ধীর হয়।

## 9.4 একটা lead-এর ভেতরে দরকারি ঘর

| ঘর | মানে |
|---|---|
| `lead_id` | VICIdial-এর নিজের নম্বর, কখনো বদলায় না |
| `status` | `NEW`, `NA`, `SALE`... |
| `called_since_last_reset` | এবারের চক্করে call হয়েছে? `N` = হয়নি |
| `called_count` | মোট কতবার |
| `gmt_offset_now` | তার স্থানীয় সময় (ভুল হলে রাতে call যাবে) |
| `owner` | কোন agent-এর গ্রাহক |

## 9.5 Hopper: গুদাম থেকে তাকে

প্রতি মিনিটে `AST_VDhopper.pl` প্রশ্ন করে: "কোন lead এখনই dial করা যায়?" একটা lead-কে **সবগুলো** দরজা পার হতে হয়:

```
List Active?  →  Status campaign-এর Dial Status-এ আছে?  →  called_since_last_reset = N?
   →  তার স্থানীয় সময় ঠিক?  →  DNC-তে নেই?  →  Filter পার?  →  Call limit পেরোয়নি?
        →  ✅ Hopper
```

**Hopper Level** = তাকে সবসময় কত রাখবে। মোটামুটি হিসাব:

```
Hopper Level ≈ agent × dial level × (60 ÷ গড় call-এর সেকেন্ড) × 2
```

১০ agent, level ২, প্রতি call গড়ে ৩০ সেকেন্ড: 10 × 2 × 2 × 2 = **৮০**, নিরাপদে ১০০। **Automatic Hopper Level** চালু রাখলে নিজেই হিসাব করে।

অনেক বড় (যেমন ৫,০০০) রাখবেন না। তাহলে নতুন data বা বদলানো নিয়মের ফল আসতে ঘণ্টা লেগে যাবে।

দেখা:

- Campaign পাতার নিচে: **"View the leads in the hopper"**।
- Campaign পাতায় **dialable leads** কতগুলো।

```sql
SELECT campaign_id, status, COUNT(*) FROM vicidial_hopper GROUP BY campaign_id, status;
SELECT status, called_since_last_reset, COUNT(*) FROM vicidial_list
WHERE list_id='1001' GROUP BY status, called_since_last_reset;
```

## 9.6 Hopper ফাঁকা? এই ছয়টা দেখুন

| # | দেখুন | সমাধান |
|---|---|---|
| ১ | List Active = Y? Campaign ঠিক? | |
| ২ | Campaign-এর Dial Status-এ `NEW` আছে? | যোগ করুন |
| ৩ | সব lead কি `called_since_last_reset = Y`? | List reset ([Module 14](14-list-strategy.md)) |
| ৪ | Local Call Time-এর বাইরে? | সময় দেখুন, `gmt_offset_now` দেখুন |
| ৫ | Filter বেশি কড়া? | Filter `NONE` করে দেখুন |
| ৬ | List-এর Expiration Date পেরিয়েছে? | |

Script নিজে কী বলছে:

```bash
/usr/share/astguiclient/AST_VDhopper.pl --debug --campaign=EDU01
```

## ✅ Checkpoint

- [ ] CSV-র phone code আর number আলাদা রাখা জানি
- [ ] Duplicate check কোথায় জানি
- [ ] Lead কোন সাতটা দরজা পার হয়ে hopper-এ যায় জানি
- [ ] Hopper ফাঁকা হলে ছয়টা জায়গা দেখতে পারি

## 🧪 Practice

২০টা বানানো নম্বরের CSV বানান (ইচ্ছা করে ৩টা duplicate আর ২টা ভুল দিন)। `clean.py` ছাড়া আর সহ, দুবার load করে GOOD/BAD/DUPLICATE-এর পার্থক্য লিখুন।

---

[⬅ পূর্ববর্তী: Carrier ও dialplan](08-carrier-and-dialplan.md) | [Course home](README.md) | [পরবর্তী: প্রথম outbound campaign ➡](10-first-campaign.md)
