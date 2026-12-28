# Module 03: অভিজ্ঞতা শূন্য? Portfolio বানান নিজেই

[⬅ পূর্ববর্তী: কোন কাজ বেচবেন](02-skill-and-niche.md) | [Course home](README.md) | [পরবর্তী: ইংরেজি, সময় ও কাজের জায়গা ➡](04-english-time-workspace.md)

**Level:** Beginner · **সময়:** ১ থেকে ২ সপ্তাহ · **Hands-on:** হ্যাঁ, ৩টা নমুনা

---

## 03.1 ডিম আগে না মুরগি আগে?

"কাজ পেতে অভিজ্ঞতা লাগে, অভিজ্ঞতা পেতে কাজ লাগে।" এই গোলকধাঁধা থেকে বের হওয়ার রাস্তা: **নিজের জন্য কাজ করুন, তারপর দেখান।**

মিষ্টির দোকানদার প্রথম দিন কী করে? বিক্রি হওয়ার আগেই মিষ্টি বানিয়ে কাচের বাক্সে সাজায়। Portfolio হলো আপনার সেই কাচের বাক্স।

---

## 03.2 ভালো নমুনার ৪ অংশ

| অংশ | প্রশ্ন | উদাহরণ |
|---|---|---|
| **সমস্যা** | কী ভুল ছিল? | "একটা WordPress site ৮ সেকেন্ডে খুলছিল" |
| **কাজ** | কী করলেন? | "Nginx cache, ছবি ছোট করা, PHP version বাড়ানো" |
| **ফল** | কী বদলাল, সংখ্যায়? | "এখন ১.৯ সেকেন্ড" |
| **প্রমাণ** | দেখান | আগে-পরে screenshot, GitHub link |

⭐ Client code পড়ে না, **ফল** পড়ে।

---

## 03.3 তৈরি project ধারণা (নিজের VPS বা laptop-এ)

| Niche | Project ১ | Project ২ | Project ৩ |
|---|---|---|---|
| Linux admin | WordPress এক server থেকে আরেকটায় সরানো | প্রতিদিন backup + email খবর | নতুন VPS শক্ত করা, আগে-পরে port তালিকা |
| DevOps | একটা app-এর Dockerfile + Compose | GitHub Actions দিয়ে auto deploy | Grafana dashboard |
| VoIP | IVR সহ Asterisk demo | Call recording ও CDR report | SIP attack ঠেকানো (fail2ban) |
| Automation | n8n দিয়ে email থেকে Sheet | Telegram খবর bot | Invoice পড়া agent |
| Data entry | ৫০০ সারি অগোছালো data পরিষ্কার | PDF থেকে Excel | Pivot table report |

Linux নমুনার কঙ্কাল, যা এক পাতায় PDF বানাবেন:

```
Title:   WordPress migration with 5 minutes of downtime
Problem: Old shared hosting, 8.2 s load time, no backup
What I did:
  1. New Ubuntu server, firewall, SSH key only
  2. Copied files and database, tested on a temporary URL
  3. Switched DNS, added free SSL and daily backup
Result:  1.9 s load time, 5 minutes downtime, backup every night
Note:    Demo project on my own server
```

শেষ লাইনটা খেয়াল করুন। আর সংখ্যাগুলো উদাহরণ, আপনারটা নিজে মেপে বসাবেন।

---

## 03.4 সততার নিয়ম

✅ "Demo project" বা "Practice project" লিখুন। এতে লজ্জা নেই, client বোঝে।

- ❌ অন্যের কাজ নিজের বলে দেবেন না।
- ❌ নকল client-এর নাম বা নকল review বানাবেন না।
- ❌ পুরনো অফিসের কাজ দেখাতে হলে নাম, IP, গ্রাহকের তথ্য মুছুন এবং অনুমতি নিন।

Google-এ ছবি উল্টো খুঁজে (reverse image search) চুরি ধরা এক মিনিটের কাজ।

---

## 03.5 চেনা মানুষের জন্য আসল কাজ

পাড়ার দোকান, আত্মীয়ের স্কুল, বন্ধুর page: একটা ছোট কাজ কম দামে করে দিন। বদলে চান দুইটা জিনিস: (১) দুই লাইনের লিখিত মন্তব্য, (২) portfolio-তে দেখানোর অনুমতি।

⚠️ এটা Upwork-এর **বাইরের** চেনা মানুষের জন্য। Upwork-এর ভেতরে বিনা পয়সায় কাজ চাওয়া বা করা নিয়মের বাইরে।

---

## ✅ মনে আছে তো?

1. নমুনার ৪ অংশ কী কী?
2. নিজের বানানো project হলে কী লিখবেন?

<details markdown="1"><summary>উত্তর</summary>

1. সমস্যা, কাজ, ফল, প্রমাণ।
2. "Demo project" বা "Practice project", স্পষ্ট করে।

</details>

## 🧪 আজকের কাজ

নিজের niche থেকে একটা project বাছুন, এই সপ্তাহে শেষ করুন। শুরুর আগেই "আগের" screenshot নিন, নইলে তুলনা দেখানো যাবে না। খসড়ার ছাঁচ: [`templates/portfolio-case.md`](templates/portfolio-case.md)।

---

[⬅ পূর্ববর্তী: কোন কাজ বেচবেন](02-skill-and-niche.md) | [Course home](README.md) | [পরবর্তী: ইংরেজি, সময় ও কাজের জায়গা ➡](04-english-time-workspace.md)
