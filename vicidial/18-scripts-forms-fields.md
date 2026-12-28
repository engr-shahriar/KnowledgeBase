# Module 18: Script, web form ও custom field

[⬅ পূর্ববর্তী: Transfer](17-transfer-3way-park.md) | [Course home](README.md) | [পরবর্তী: Recording ➡](19-recording.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Lead-এর তথ্য চার জায়গায় যায়](images/script-form.svg)

## 18.1 Script: agent-এর পর্দায় লেখা

**Scripts → Add A New Script**। ভেতরে গ্রাহকের তথ্য নিজে বসে:

```html
<b>আসসালামু আলাইকুম, --A--first_name--B-- বলছেন?</b><br>
আমি --A--fullname--B--, ABC কোচিং থেকে।<br><br>
আপনার শহর: --A--city--B--<br>
<i>যদি বলেন "পরে": CALLBK দিন, সময় জিজ্ঞেস করুন।</i>
```

| লেখা | বসবে |
|---|---|
| `--A--first_name--B--` | গ্রাহকের নাম |
| `--A--fullname--B--` | Agent-এর নাম |
| `--A--phone_number--B--` | নম্বর |
| `--A--vendor_lead_code--B--` | আপনার CRM-এর ID |

Campaign → **Campaign Script**-এ বাছুন, আর **Get Call Launch = SCRIPT** দিলে call এলেই এই tab নিজে খোলে। Inbound-এ in-group-এর নিজস্ব script দেওয়া যায়, তাই এক agent আলাদা কোম্পানির call-এ আলাদা লেখা দেখেন।

## 18.2 Web Form: নিজের CRM খোলা

Campaign → **Web Form**:

```
VARhttps://crm.example.com/lead?id=--A--vendor_lead_code--B--&phone=--A--phone_number--B--&agent=--A--user--B--
```

শুরুতে `VAR` ⭐ না দিলে VICIdial নিজের মতো অনেক তথ্য URL-এ জুড়ে দেয়। `VAR` মানে "আমি যা লিখেছি শুধু তাই"।

| Target | মানে |
|---|---|
| `vdcwebform` | সব call একই tab-এ ⭐ |
| `_blank` | প্রতি call-এ নতুন tab (৫০টা tab জমবে) |

⚠️ URL-এ দরকারের বেশি ব্যক্তিগত তথ্য দেবেন না। URL অনেক log-এ জমা থাকে। CRM-এর ID দিন, বাকিটা CRM নিজে খুঁজুক।

**Script tab-এর ভেতরে CRM**: script-এ iframe দিলে আলাদা window লাগে না:

```html
<iframe src="https://crm.example.com/mini?id=--A--vendor_lead_code--B--" width="100%" height="450"></iframe>
```

CRM-কে `Content-Security-Policy: frame-ancestors`-এ VICIdial-এর ঠিকানা অনুমতি দিতে হবে, না হলে ফাঁকা দেখাবে।

## 18.3 Custom Field: বাড়তি ঘর

VICIdial-এর lead-এ আগে থেকে ~২৫টা ঘর আছে। "কোন class-এ পড়ে", "রক্তের group" দরকার হলে:

1. **System Settings → Enable Custom List Fields = 1**
2. নিজের user-এ **Custom Fields Modify = 1**
3. **Lists → List Custom Fields** → list `1001`

| ঘর | উদাহরণ |
|---|---|
| Field Label | `class_level` (ছোট হাতের, ফাঁকা নেই) |
| Field Name | কোন class |
| Field Type | `SELECT` |
| Field Options | প্রতি লাইনে একটা: `ssc, SSC` / `hsc, HSC` |
| Field Rank | 1 |
| Field Required | Y (campaign-এও চালু লাগবে) |

Agent এটা **FORM** tab-এ দেখেন। প্রতি list-এর আলাদা field। একই field অনেক list-এ চাইলে **Copy Custom Fields**।

Database-এ এগুলো আলাদা table-এ থাকে, নাম `custom_` + list ID:

```sql
SELECT l.lead_id, l.first_name, c.class_level
FROM vicidial_list l JOIN custom_1001 c ON c.lead_id = l.lead_id
WHERE l.status = 'SALE' LIMIT 10;
```

⚠️ Lead এক list থেকে অন্য list-এ সরালে custom field-ও সাথে যায় না যদি নতুন list-এ একই field না থাকে। সরানোর আগে copy করুন।

Script বা web form-এ ব্যবহার: `--A--class_level--B--`, আর URL-এর শেষে `&CF_uses_custom_fields=Y` যোগ করতে হয়।

## 18.4 ঘর লুকানো

**Admin → Screen Labels** দিয়ে agent-এর পর্দার ঘরের নাম বাংলা করা যায়, আর অদরকারি ঘরে `---HIDE---` লিখলে সেটা দেখায় না। ২৫টা ঘরের জায়গায় ৮টা দেখলে agent দ্রুত কাজ করেন।

| Label | মান |
|---|---|
| Address3 | `---HIDE---` |
| Vendor ID | ছাত্র ID |
| Comments | নোট |

## 18.5 কোনটা কোথায়

| দরকার | ব্যবহার করুন |
|---|---|
| Agent কী বলবেন | Script |
| ২ থেকে ১০টা বাড়তি তথ্য | Custom field |
| পুরো order form, stock | Web form → CRM |
| Call শেষে CRM-কে ফল জানানো | Dispo Call URL ([Module 27](27-agent-api-and-crm.md)) |

## ✅ Checkpoint

- [ ] `--A--field--B--` লিখতে পারি
- [ ] `VAR` কেন লাগে জানি
- [ ] Custom field কোন table-এ থাকে জানি
- [ ] Screen Labels দিয়ে ঘর লুকাতে পারি

## 🧪 Practice

৩টা custom field (একটা SELECT, একটা DATE, একটা CHECKBOX), বাংলা script, আর ৫টা ঘর লুকিয়ে একটা পরিষ্কার agent screen বানান। আগে-পরের ছবি রাখুন।

---

[⬅ পূর্ববর্তী: Transfer](17-transfer-3way-park.md) | [Course home](README.md) | [পরবর্তী: Recording ➡](19-recording.md)
