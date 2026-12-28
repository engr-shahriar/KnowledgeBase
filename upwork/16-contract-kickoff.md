# Module 16: Offer এলো! Contract পড়া ও সুন্দর শুরু

[⬅ পূর্ববর্তী: প্রতারণা চেনা](15-scams.md) | [Course home](README.md) | [পরবর্তী: Hourly কাজ ➡](17-hourly-work.md)

**Level:** Delivery · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 16.1 Accept চাপার আগে এক মিনিট

অভিনন্দন! 🎉 কিন্তু থামুন। আগে মেলান:

- [ ] ধরন ঠিক? (hourly না fixed)
- [ ] দাম ও মুদ্রা যা কথা হয়েছিল?
- [ ] Service fee-র শতাংশ দেখেছি?
- [ ] Fixed হলে milestone-এর পাশে **Funded**?
- [ ] Hourly হলে সপ্তাহের ঘণ্টার সীমা কত?
- [ ] কাজের বর্ণনা কথার সাথে মেলে?
- [ ] সময়সীমা সম্ভব?

মেলেনি? Accept না করে message দিন: "Thanks for the offer! The description says 5 sites, but we agreed on 3. Could you update it, please?"

---

## 16.2 দুই ধরনের contract

![Hourly না fixed](images/contract-types.svg)

| কাজ | কোনটা |
|---|---|
| SSL বসানো | Fixed |
| "Server মাঝে মাঝে বন্ধ হয়, কেন জানি না" | Hourly |
| মাসিক দেখাশোনা | Hourly, সাপ্তাহিক সীমা সহ |
| ৫ পাতার website | Fixed, milestone সহ |

---

## 16.3 প্রথম ২৪ ঘণ্টা

Client-এর মনে এখন ভয়: "ঠিক মানুষ নিলাম তো?" প্রথম দিনেই ভয় কাটান।

```
Hi Sarah, thank you! I accepted the offer and I am starting now.

Today:     I check the old server and take a backup
Tomorrow:  The copy on the new server, with a private link for you
Tuesday:   We switch, 10 PM your time

To start, I need:
1. SSH access (how to do it safely is below)
2. Name of your domain company

I will send you a short update every day at 5 PM your time.
```

---

## 16.4 চাবি নেওয়ার নিরাপদ নিয়ম

Client প্রায়ই chat-এ root password লিখে দেয়। আপনি পেশাদার, তাই ভালো পথটা দেখান:

1. **আলাদা user চান**, root নয়: "Please create a user for me, so you can remove it later."
2. SSH-এর জন্য নিজের **public key** দিন, password নয় ([Linux course](../linux/README.md)-এ SSH key আছে)।
3. Website বা hosting-এ "invite user" থাকলে সেটা।
4. Password দিতেই হলে একবার-দেখা যায় এমন link (password manager-এর share)।
5. শেষ দিনে মনে করান: "Please remove my user now."

⚠️ সবার আগে **backup**, তারপর হাত। Backup ছাড়া production-এ একটা অক্ষরও বদলাবেন না।

---

## 16.5 Milestone ভাগ করা

$৩০০-র কাজ এক milestone-এ নিলে দুজনেরই ঝুঁকি।

| # | Milestone | দাম | কখন শেষ বলা যাবে |
|---|---|---|---|
| ১ | Audit ও backup | $৬০ | Report হাতে, backup restore পরীক্ষিত |
| ২ | নতুন server-এ কপি | $১২০ | Private link-এ site চলছে |
| ৩ | চালু করা ও report | $১২০ | আসল domain-এ ২৪ ঘণ্টা ঠিক |

"কখন শেষ বলা যাবে" (acceptance) না লিখলে পরে তর্ক হয়। ছাঁচ: [`templates/scope-of-work.md`](templates/scope-of-work.md)।

⭐ পরের milestone **Funded** না হলে পরের ধাপ শুরু নয়।

---

## ✅ মনে আছে তো?

1. Accept-এর আগে fixed-price-এ কোন শব্দটা খুঁজবেন?
2. Root password-এর বদলে কী চাইবেন?

<details markdown="1"><summary>উত্তর</summary>

1. Funded।
2. নিজের আলাদা user, SSH key দিয়ে।

</details>

## 🧪 আজকের কাজ

নিজের niche-এর $২০০-র একটা কল্পিত কাজকে ৩ milestone-এ ভাগ করুন, প্রতিটার "কখন শেষ" সহ।

---

[⬅ পূর্ববর্তী: প্রতারণা চেনা](15-scams.md) | [Course home](README.md) | [পরবর্তী: Hourly কাজ ➡](17-hourly-work.md)
