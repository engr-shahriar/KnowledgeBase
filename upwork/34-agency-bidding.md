# Module 34: Agency হয়ে Bid: Proposal, Call ও প্রথম Contract

[⬅ পূর্ববর্তী: দল গড়া](33-agency-team.md) | [Course home](README.md) | [পরবর্তী: দল দিয়ে Delivery ➡](35-agency-delivery.md)

**Level:** Agency · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 34.1 কে bid পাঠায়, কার নামে?

![Agency bid-এর পথ](images/agency-bid.svg)

| | Hourly | Fixed-price |
|---|---|---|
| কার profile বাছবেন | **যে সত্যিই কাজ করবে** | Business manager, অথবা মূল কর্মী |
| Contract কার নামে | সেই সদস্য | যে hire হলো |
| কাজ কে করে | শুধু সে-ই সময় log করতে পারে | শুরু হওয়ার পর দলে ভাগ করা যায় |
| ৩ জন লাগলে | প্রত্যেকের আলাদা contract চান | এক contract, milestone-এ ভাগ |
| কার profile-এ ইতিহাস | সেই সদস্যের + agency-র | Hire হওয়া জনের + agency-র |

⚠️ **সবচেয়ে সাধারণ ভুল:** manager নিজের personal profile থেকে hourly bid পাঠালেন, developer কাজ করবে। Contract হয়ে গেল manager-এর নামে, developer সময় log করতে পারছে না। পাঠানোর আগে পরিচয় ও সদস্যের নাম **দুটোই** দেখুন।

**মনে রাখুন:** সব bid **এক ভাণ্ডারের** Connects খায়। সদস্য নিজে bid পাঠাতে পারে, কিন্তু agency-র offer accept করতে পারেন শুধু manager।

---

## 34.2 Bid-এর আগে ১০ নম্বর (agency সংস্করণ)

| প্রশ্ন | নম্বর |
|---|---|
| Post-এ দল বা একাধিক দক্ষতার কথা আছে, আর "No agencies" নেই | ২ |
| Budget আপনার break-even দামের উপরে | ২ |
| এই ধরনের কাজ আগে করেছেন, নমুনা আছে | ২ |
| **যে করবে সে এই সপ্তাহে ফাঁকা** | ২ |
| Client-এর payment verified ও ভালো ইতিহাস | ১ |
| পরের কাজের সম্ভাবনা (retainer) | ১ |

**৭+ হলে bid।** ফাঁকা লোক না থাকলে বাকি ৮ পেলেও নয়। "আগে পাই, পরে লোক খুঁজব" দিয়ে অনেক agency-র JSS শেষ হয়েছে।

---

## 34.3 Agency proposal-এর ছয় টুকরো

একার proposal-এর ৫ টুকরোর সাথে (Module 12) একটা যোগ: **কে করবে।**

```
১. Hook        তার সমস্যা
২. Plan        ৩ ধাপ
৩. কে করবে     নাম ও দায়িত্ব   ← নতুন
৪. প্রমাণ       মিল থাকা একটা কাজ
৫. দাম ও সময়   milestone সহ
৬. সহজ প্রশ্ন
```

কেন? Client-এর agency-ভীতি একটাই: **"বিক্রির সময় একজন, কাজের সময় অচেনা কেউ।"** শুরুতেই নাম বলে ভয়টা কাটান।

### আগে-পরে

**Job:** "Our online shop (3 servers) goes down at weekends. Need a team to stabilise it and watch it. $3,000 start."

❌

```
Hello Sir, we are a leading IT company with 50+ experts in all
technologies. We provide 24/7 support and 100% satisfaction.
Our CEO will contact you. Please check our website.
```

✅

```
Weekend crashes usually mean traffic peaks plus nobody watching the
alerts. So this needs two things: a fix, and someone awake.

Week 1: find the cause from logs and load numbers, short report
Week 2-3: fix it, add monitoring, test with a fake weekend rush
After that: we watch it, with a reply within 30 minutes

Who does it: Sumi (Linux, leads the fix), Rifat (monitoring, weekend
shift), and me, Rahim, your one contact person.

We did this for a ticket shop last spring: from 5 crashes a month to
none in three months. Report attached.

$2,800 in 3 milestones. First one is $600 for the report, and you can
stop after it if you like.

Do the crashes start at the same hour, or at random times?
```

("Ticket shop"-এর লাইন উদাহরণ। আপনারটা **সত্যি** হতে হবে।)

আরও ৫টা: [`templates/agency-proposals.md`](templates/agency-proposals.md)

---

## 34.4 ছোট প্রথম milestone-এর কৌশল

বড় দাম দেখে client থামে। তাই দরজা ছোট রাখুন:

| Milestone | কী | দাম | কখন শেষ |
|---|---|---|---|
| ১. Discovery | কারণ খোঁজা, report | $৬০০ | Report-এ কারণ ও প্রমাণ |
| ২. Fix | সারানো, monitoring | $১,৬০০ | নকল চাপে ২ ঘণ্টা সচল |
| ৩. Handover | কাগজ, শেখানো | $৬০০ | Client নিজে restore করে দেখল |

মোট $২,৮০০। Client-এর ঝুঁকি শুধু $৬০০। আপনারও লাভ: কাজটা আসলে কত বড়, সেটা **টাকা নিয়ে** জানলেন।

---

## 34.5 Client call: দল নিয়ে

**২ জনের বেশি নয়:** আপনি আর যে কাজ করবে।

| মিনিট | কে | কী |
|---|---|---|
| ০-৩ | আপনি | পরিচয়, "আজ আমরা এই ৩টা জিনিস জানতে চাই" |
| ৩-১২ | Client | সমস্যা বলছেন, আপনারা লিখছেন |
| ১২-২০ | Engineer | ২টা গভীর প্রশ্ন, সম্ভাব্য পথ |
| ২০-২৫ | আপনি | ধাপ, দাম, কে করবে |
| ২৫-৩০ | আপনি | পরের পদক্ষেপ ও তারিখ |

**কঠিন প্রশ্ন ও উত্তর:**

| Client | আপনি |
|---|---|
| "Will you outsource this?" | "No. Sumi and Rifat do it. You can see their profiles, and I will ask you first if that ever changes." |
| "Why not hire one freelancer for less?" | "You can, and for a small task I would. Here you need weekend cover, and one person has to sleep." |
| "Your agency has no reviews." | "True, the agency is new. My own profile has 14 reviews, and the first milestone is small so you can test us." |
| "Can I talk to the developer directly?" | "Yes, in our shared Upwork room. I stay in it too, so nothing gets lost." |

---

## 34.6 শূন্য review-র agency: প্রথম ৩ contract

1. **নিজের পুরনো client**-কে নতুন কাজে agency-র কথা জানান। সে রাজি হলে agency-কে invite করবে।
2. **ছোট, নিশ্চিত কাজ** ($১৫০ থেকে $৪০০), যেটা আপনারা ঘুমের মধ্যেও পারেন।
3. Proposal-এ সৎভাবে: "The agency is new, I am not", সাথে নিজের profile-এর কথা।
4. Agency-র Project Catalog-এ package ১টা (শুধু manager বানাতে পারেন)।

JSS আসতে কয়েকটা আলাদা client-এর শেষ হওয়া contract লাগে। তাই প্রথম ৫টা কাজে লাভের চেয়ে **নিখুঁত delivery** আগে।

⚠️ ভুয়া contract, বন্ধুকে client বানিয়ে review: account বন্ধ, এবার পুরো দলেরও।

---

## 34.7 Bid-এর মাসিক হিসাব

```
৪০টা proposal × গড়ে 12 Connects = 480
480 × $0.15                      = $72
+ Agency Plus                    = $19.99
মোট                               = $92 (প্রায়)

৪০টা থেকে ৩টা কাজ (উদাহরণ)  → প্রতি কাজে প্রায় $31
```

প্রতি শুক্রবার [`agency-tracker.csv`](templates/agency-tracker.csv) খুলে দেখুন: কত পাঠালাম → কত খুলল → কত call → কত কাজ। যে ধাপে সবচেয়ে বেশি পড়ছে, শুধু সেটা সারান।

---

## 34.8 AI ও automation

AI দিয়ে job বাছাই ও খসড়া ঠিক আছে, পাঠানো **মানুষের** হাতে। Bot দিয়ে গণহারে proposal পাঠানো নিয়ম ভাঙা (Module 09)। Agency account গেলে সবার রুটি যায়।

---

## ✅ মনে আছে তো?

1. Hourly কাজে সুমি কাজ করবে। Bid কার profile বেছে?
2. Agency proposal-এর বাড়তি টুকরোটা কী?

<details markdown="1"><summary>উত্তর</summary>

1. Agency পরিচয়ে, সুমিকে বেছে।
2. "কে করবে", নাম ও দায়িত্বসহ।

</details>

## 🧪 আজকের কাজ

"Need a team" আছে এমন একটা job নিন। 34.2-তে নম্বর দিন, তারপর ছয় টুকরোয় ১৫০ শব্দের নিচে proposal লিখুন (পাঠাতে হবে না)। কাউকে পড়িয়ে জিজ্ঞেস করুন: "কাজটা কে করবে?" সে বলতে না পারলে আবার।

---

[⬅ পূর্ববর্তী: দল গড়া](33-agency-team.md) | [Course home](README.md) | [পরবর্তী: দল দিয়ে Delivery ➡](35-agency-delivery.md)
