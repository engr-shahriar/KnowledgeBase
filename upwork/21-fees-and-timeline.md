# Module 21: আয়ের অঙ্ক: কে কত কাটে, টাকা কবে আসে

[⬅ পূর্ববর্তী: ঝামেলা, Feedback ও Job Success Score](20-problems-feedback-jss.md) | [Course home](README.md) | [পরবর্তী: বাংলাদেশে টাকা আনা ➡](22-withdraw-bangladesh.md)

**Level:** Money · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ, হিসাব

---

## 21.1 ৫০০ ডলারের যাত্রা

![$500 থেকে কত হাতে](images/fee-waterfall.svg)

---

## 21.2 প্রতিটা কাটাকাটি

| কাটে | কত | কখন |
|---|---|---|
| **Service fee** | ০% থেকে ১৫%, প্রতি contract-এ আলাদা | টাকা পাওয়ার সময় |
| **Connects** | $০.১৫ করে | Proposal-এর সময় |
| **Withdraw fee** | পথ অনুযায়ী, $০.৯৯ থেকে $৫০ | তোলার সময় |
| **মুদ্রা বদল** | বাজারের চেয়ে সামান্য কম দর | তোলার সময় |
| **Bank-এর charge** | Bank অনুযায়ী, শূন্যও হতে পারে | জমার সময় |

🆕 **পুরনো video ভুলে যান:** একসময় ছিল ২০%/১০%/৫%, পরে সবার জন্য ১০%। এখন প্রতি contract-এ **০ থেকে ১৫%**। Proposal পাঠানো বা offer পাওয়ার সময় যে হার, contract শেষ পর্যন্ত সেটাই থাকে। কেন কোনটায় কত, Upwork প্রকাশ করে না।

### হাতে X চাইলে কত চাইব?

```
চাইব = হাতে চাই ÷ (১ − fee)

হাতে $100, fee 10%  →  100 ÷ 0.90 = $111.11
হাতে $100, fee 15%  →  100 ÷ 0.85 = $117.65
```

---

## 21.3 টাকা কবে?

| ধরন | হিসাব | মোটামুটি |
|---|---|---|
| Hourly | সোম-রবি কাজ → পরের সোম bill → তার পরের বুধ | সপ্তাহ শেষের ১০ দিন পর |
| Fixed, client দ্রুত approve | Approve + ৫ দিন | ৫ থেকে ৬ দিন |
| Fixed, client চুপ | Submit + ১৪ দিন + ৫ দিন | ১৯ দিন |
| Bonus | Client-এর payment হওয়ার ৫ দিন পর | ৫ দিন |

তারপর bank-এ যেতে আরও প্রায় ৪ কর্মদিবস। বাংলাদেশে **শুক্র-শনি** bank বন্ধ, আর আমেরিকা-ইউরোপে **শনি-রবি**। তাই এক সপ্তাহ ধরে রাখুন।

**উদাহরণ:** ১ মার্চ কাজ জমা, client চুপ → ১৫ মার্চ auto approve → ২০ মার্চ balance-এ → ২৬ মার্চের দিকে bank-এ। বাড়ি ভাড়ার টাকা এই হিসাব ধরে রাখুন, আশা ধরে নয়।

---

## 21.4 Upwork-এ টাকা দেখা

**Reports / Financial overview**-তে তিন ভাগ:

| লেখা | মানে |
|---|---|
| Work in progress | এখনো কাজ চলছে |
| In review / Pending | Client দেখছে, বা security period |
| Available | এখন তোলা যায় ✅ |

**Transaction history** থেকে প্রতি মাসে statement (PDF/CSV) নামিয়ে রাখুন। Bank, প্রণোদনা, freelancer ID, আয়কর, সব জায়গায় এটাই আপনার আয়ের প্রমাণ।

---

## 21.5 নিজের খাতা

[`templates/income-tracker.csv`](templates/income-tracker.csv) খুলুন। প্রতি payment-এ এক সারি: তারিখ, client, contract, মোট, fee, হাতে USD, withdraw তারিখ, দর, টাকা, bank reference।

মাসে ১০ মিনিট। বছর শেষে আয়কর return-এর সময় এই খাতা সোনা।

---

## ✅ মনে আছে তো?

1. হাতে $২০০ চাইলে, ১০% fee-তে দাম কত?
2. Client চুপ থাকলে submit থেকে balance পর্যন্ত কত দিন?

<details markdown="1"><summary>উত্তর</summary>

1. ২০০ ÷ ০.৯০ = $২২২.২২।
2. ১৪ + ৫ = ১৯ দিন।

</details>

## 🧪 আজকের কাজ

[Calculator](tools/calculator.html)-এ $১৫০-র একটা কাজ বসান। Fee ১০% আর ১৫%-এ হাতে কত তফাত?

---

[⬅ পূর্ববর্তী: ঝামেলা, Feedback ও Job Success Score](20-problems-feedback-jss.md) | [Course home](README.md) | [পরবর্তী: বাংলাদেশে টাকা আনা ➡](22-withdraw-bangladesh.md)
