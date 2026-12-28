# Module 35: দল দিয়ে Delivery: System, Quality ও পুরো উদাহরণ

[⬅ পূর্ববর্তী: Agency হয়ে Bid](34-agency-bidding.md) | [Course home](README.md) | [পরবর্তী: বাংলাদেশে Agency-র কাগজ, Bank ও Tax ➡](36-agency-money-law-bangladesh.md)

**Level:** Agency · **সময়:** ২.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 35.1 কারখানা নয়, রান্নাঘর

ভালো restaurant-এ প্লেট টেবিলে যাওয়ার আগে একজন **শেষবার দেখে**। Agency-তেও তাই: যে বানায়, সে একা জমা দেয় না।

![দলের কাজের ধাপ](images/agency-delivery.svg)

| ধাপ | কে | কী বের হয় |
|---|---|---|
| ১. Brief | Manager | এক পাতার নির্দেশ |
| ২. কাজ | Developer | কাজ + নিজের checklist |
| ৩. QA | **অন্য একজন** | পাস, বা ভুলের তালিকা |
| ৪. Submit | Manager | "Submit Work for Payment" + message |
| ৫. শেখা | সবাই | ১০ মিনিট: কী ভালো, কী বদলাব |

⭐ যে কাজ করেছে সে নিজের কাজের QA করবে না। নিজের বানান ভুল নিজের চোখে পড়ে না।

---

## 35.2 এক পাতার brief

```
PROJECT:     Tom, ticket shop, milestone 2
GOAL:        Shop stays up during a weekend rush
DONE WHEN:   2 hours at 500 fake visitors, no errors
NOT INCLUDED: Redesign, new features
OWNER:       Sumi      QA: Rifat
DEADLINE:    Thu 18:00 Dhaka (client expects Fri)
ACCESS:      Vault > Tom > staging (production only with Rahim)
IF STUCK:    30 minutes alone, then ask in the channel
```

**দলের deadline সবসময় client-এর এক দিন আগে।** এই এক দিনই QA আর ঘুম।

---

## 35.3 SOP: "আমার মাথা" থেকে কাগজে

**SOP** = Standard Operating Procedure, মানে রান্নার recipe। একই কাজ দ্বিতীয়বার করার সময় লিখে ফেলুন।

```
SOP: WordPress server migration
1. Backup নিন, খুলে দেখুন খোলে কি না
2. নতুন server: update, firewall, SSH key
3. File ও database copy
4. hosts file দিয়ে পরীক্ষা: home, login, order, email
5. QA-কে দিন
6. Client-এর চুপচাপ সময়ে DNS বদল
7. ২৪ ঘণ্টা দেখা, পুরনো server ৭ দিন চালু
থামুন যদি: backup না খোলে, বা client উত্তর না দেয়
```

প্রথমে ৫টা SOP: নতুন client শুরু, মূল কাজটা, QA, handover, জরুরি অবস্থা। তৈরি ছাঁচ: [`templates/agency-sop.md`](templates/agency-sop.md)

---

## 35.4 Client-এর চাবি নিরাপদে

| নিয়ম | কীভাবে |
|---|---|
| Password chat-এ নয় | Team password manager, client প্রতি আলাদা ভাগ |
| যার যতটুকু দরকার | Developer staging, production শুধু একজন |
| প্রত্যেকের আলাদা SSH key | কে ঢুকল বোঝা যায়, একজন গেলে একটাই মুছবেন |
| 2FA সবার | Upwork, email, password manager |
| কাজ শেষে | চাবি ফেরত, client-কে লিখে জানানো |

Client-এর data নিজের laptop-এ রাখা বা AI tool-এ দেওয়ার আগে **অনুমতি**। Server security শিখতে: [Server Hardening course](../hardening/README.md)।

---

## 35.5 Hourly contract-এ দল

- সময় log করবে **শুধু contract-এ নাম থাকা মানুষ**। অন্যের app চালিয়ে দেওয়া জালিয়াতি।
- Memo-তে কাজ: "Read Nginx logs, found 3 slow queries", "work" নয়।
- Manager প্রতি রবিবার work diary দেখেন, সোমবারের আগে ভুল ঠিক।
- আপনার manage করার সময়? দামের ভেতরে ধরুন, অথবা client-এর সাথে আলাদা contract-এ খোলাখুলি।

## 35.6 Fixed-price contract-এ দল

- Milestone **Funded** না দেখে কেউ শুরু করবে না, দলকে এই অভ্যাস করান।
- Hire হওয়া সদস্য ও manager, দুজনই milestone submit করতে পারেন। আগে ঠিক করুন কে করবে।
- অন্য কেউ কাজ করলে client যেন জানে (proposal-এ নাম)।

---

## 35.7 🎬 পুরো উদাহরণ: Tom-এর ticket shop

দল: Rahim (manager), Sumi (Linux), Rifat (monitoring, QA)। Fixed $২,৮০০, ৩ milestone। (কল্পিত)

| দিন | ঘটনা | শিক্ষা |
|---|---|---|
| ১ | Milestone ১ funded। Kickoff call, scope লেখা | Funded, তারপর শুরু |
| ২-৪ | Sumi log পড়ে: শনিবার backup আর ভিড় একসাথে | আগে দেখা, পরে হাত |
| ৫ | Rifat report পড়ে: "graph-এর একক কী?" ঠিক করা হলো | QA report-এও লাগে |
| ৬ | Submit। Tom ৩ ঘণ্টায় approve | ছোট milestone, দ্রুত বিশ্বাস |
| ৮-১৪ | Backup-এর সময় বদল, cache, monitoring | |
| ১১ | Sumi-র জ্বর। Rifat SOP ও brief দেখে ধরে, Rahim সেদিনই Tom-কে জানায় | লেখা না থাকলে ৩ দিন যেত |
| ১৩ | Tom: "Can you also change the checkout?" | নিচের উত্তর |
| ১৫ | নকল ভিড়ে পরীক্ষা, ২ ঘণ্টা সচল, Submit | "Done when" মিলেছে |
| ১৮ | Handover: ৪ পাতা + ২০ মিনিটের call | |
| ২০ | Tom মাসিক Care নিল, $৩৫০ | আসল পুরস্কার |

Rahim-এর উত্তর:

> Good idea, and it would help sales. It is outside this milestone, so I do not want to rush it in. I can send you a small plan and a price by Thursday, and we start after the weekend test. OK?

### টাকার হিসাব

```
Client দিল                 $2,800
− Fee 10%                     280
− Sumi                      1,000
− Rifat                       420
− Rahim-এর সময় (30h × $8)     240
− Connects                     30
− Rework (5%)                 140
= লাভ                         690   (24.6%)
```

---

## 35.8 মান মাপার ৪ সংখ্যা

| সংখ্যা | ভালো | খারাপ হলে |
|---|---|---|
| সময়মতো জমা | ৯৫%+ | Deadline-এ বেশি ফাঁক |
| QA-তে প্রথমবারে পাস | ৭০%+ | Brief বা SOP ঠিক করুন |
| Rework-এর ঘণ্টা | মোটের ১০%-এর কম | কোন ধরনের ভুল, গুনুন |
| Client-এর প্রথম উত্তর | ৪ কর্মঘণ্টা | কে দেখছে, ঠিক করুন |

(এগুলো আমার নিশানা, Upwork-এর নিয়ম নয়।)

---

## 35.9 দলের কেউ বড় ভুল করলে

1. ক্ষতি থামান, backup ফেরান।
2. **আপনি** client-কে জানান, ৩০ মিনিটের মধ্যে। "আমার developer করেছে" নয়, **"we made a mistake"**।
3. কারণ, সমাধান, আর আবার না হওয়ার ব্যবস্থা লিখে দিন।
4. ভেতরে: মানুষ নয়, **ধাপ** খুঁজুন। কোন checklist থাকলে ধরা পড়ত? সেটা যোগ করুন।

---

## ✅ মনে আছে তো?

1. QA কে করবে?
2. Client-এর deadline শুক্রবার হলে দলেরটা কবে?

<details markdown="1"><summary>উত্তর</summary>

1. যে কাজটা করেনি, এমন কেউ।
2. বৃহস্পতিবার।

</details>

## 🧪 আজকের কাজ

যে কাজটা সবচেয়ে বেশি করেন তার SOP লিখুন, ১০ ধাপের মধ্যে। তারপর এমন একজনকে দিন যে কাজটা জানে না। কোথায় সে থামল? সেখানেই আপনার SOP-এ ফাঁক।

---

[⬅ পূর্ববর্তী: Agency হয়ে Bid](34-agency-bidding.md) | [Course home](README.md) | [পরবর্তী: বাংলাদেশে Agency-র কাগজ, Bank ও Tax ➡](36-agency-money-law-bangladesh.md)
