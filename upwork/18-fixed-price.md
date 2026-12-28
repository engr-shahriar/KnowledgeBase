# Module 18: Fixed-price কাজ: Escrow, Submit ও বাড়তি আবদার

[⬅ পূর্ববর্তী: Hourly কাজ](17-hourly-work.md) | [Course home](README.md) | [পরবর্তী: একটা কাজের শুরু থেকে শেষ ➡](19-delivery-full-example.md)

**Level:** Delivery · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 18.1 Escrow মানে বিশ্বস্ত মামা

অচেনা দুজন একটা সাইকেল কেনাবেচা করছে। টাকাটা থাকে বিশ্বস্ত মামার হাতে, সাইকেল বুঝে পেলে মামা বিক্রেতাকে দেন। কেউ ঠকে না। Fixed-price-এ client টাকা আগে Upwork-এর কাছে রাখে, এর নাম **escrow**। "Funded" মানে মামার হাতে টাকা এসেছে।

![Fixed-price-এর সময়রেখা](images/fixed-timeline.svg)

---

## 18.2 Protection-এর তিন শর্ত

1. কাজ শুরুর **আগে** milestone পুরো Funded।
2. কাজ জমা **Submit Work for Payment** বোতাম দিয়ে।
3. জমা দেওয়া জিনিস milestone-এর বর্ণনার সাথে মেলে।

একটাও বাদ গেলে Upwork টাকা উদ্ধার করে দিতে পারবে না।

---

## 18.3 জমা দেওয়া

Contract → milestone → **Submit Work for Payment** → file ও message → জমা।

```
Hi Sarah, milestone 2 is ready.

What is done:
- Your shop is on the new server: [private link]
- Checkout tested with 3 test orders
- Page load: 8.2 s before, 1.9 s now

How to check (5 minutes):
1. Open the link   2. Add a product   3. Try the checkout page

If something looks wrong, please press "Request changes" and tell me.
If all is good, please approve. Then I will prepare the switch.
```

Submit করলেই **১৪ দিনের** ঘড়ি চালু। Client চুপ থাকলে ১৪ দিন পর নিজে থেকে approve। তারপর ৫ দিনের security period, তারপর balance।

Client ব্যস্ত? ৩ দিন পর একবার, ৭ দিন পর আরেকবার মনে করান:

> Hi Sarah, just checking that you saw milestone 2. Is there anything you want me to change?

---

## 18.4 "আরেকটা ছোট কাজ" (scope creep)

Migration শেষ। Sarah বলল: "এই ফাঁকে logo টাও বদলে দেন, আর contact form-ও..."

একটা দুটো ছোট জিনিস ভালোবাসা। দশটা হলো বিনা মজুরি।

| আবদার | কী করবেন |
|---|---|
| ১০ মিনিটের কম, প্রথমবার | করে দিন, আর **বলুন**: "Done, no charge this time." |
| ৩০ মিনিটের বেশি | নতুন milestone |
| কাজের ধরনই আলাদা | নতুন contract |

> Good idea! The contact form is outside this milestone. I can do it for $25, ready tomorrow. Shall I send it as a new milestone?

দেখুন, "না" বলেননি। দাম বলেছেন। ছাঁচ: [`templates/messages.md`](templates/messages.md)।

---

## 18.5 সংশোধন (revision)

শুরুতেই লিখুন: "Two rounds of changes are included." আর তফাতটা জানুন:

- **Revision:** যা কথা ছিল তা ঠিকমতো হয়নি, বা সামান্য বদল। ফ্রি।
- **নতুন চাওয়া:** কথা ছিল নীল, এখন পুরো পাতা নতুন design। আলাদা দাম।

---

## 18.6 দেরি হবে বুঝলে

⭐ খারাপ খবর **আগে** দিলে সেটা পরিকল্পনা, পরে দিলে অজুহাত।

> Hi Sarah, I want to tell you early: the database is bigger than we thought (40 GB, not 4). I need one more day, so Wednesday 6 PM your time. The shop stays online the whole time. Is that OK?

কারণ + নতুন তারিখ + client-এর কী ক্ষতি নেই + অনুমতি।

---

## ✅ মনে আছে তো?

1. শুধু message-এ file দিয়ে "done" লিখলে কী ক্ষতি?
2. "আরেকটা ছোট কাজ"-এর উত্তর কী?

<details markdown="1"><summary>উত্তর</summary>

1. ১৪ দিনের ঘড়ি চালু হয় না, protection-ও থাকে না।
2. "Good idea!" + দাম + নতুন milestone-এর প্রস্তাব।

</details>

## 🧪 আজকের কাজ

নিজের একটা portfolio project-কে ধরে নিন client-এর কাজ। তার জন্য 18.3-এর মতো একটা submit message লিখুন।

---

[⬅ পূর্ববর্তী: Hourly কাজ](17-hourly-work.md) | [Course home](README.md) | [পরবর্তী: একটা কাজের শুরু থেকে শেষ ➡](19-delivery-full-example.md)
