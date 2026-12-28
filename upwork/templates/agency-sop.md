# ৫টা SOP: agency-র recipe

[ছাঁচের তালিকা](README.md) · সূত্র: [Module 35](../35-agency-delivery.md)

## ১. নতুন client শুরু

```
[ ] Offer scope-এর সাথে মেলে, সঠিক সদস্যের নামে
[ ] Manager accept করেছে
[ ] Milestone Funded (fixed) / সাপ্তাহিক সীমা দেখা (hourly)
[ ] Welcome message: কে কে আছে, কবে খবর পাবে
[ ] Password manager-এ client-এর ভাগ খোলা
[ ] Brief লেখা, owner ও QA-র নাম বসানো
[ ] দলের deadline = client-এর deadline − ১ দিন
```

Welcome message:

```
Hi Tom, thank you for choosing us. Here is how the first week works:
- Sumi starts today. Rifat tests everything before you see it.
- I send you a short update every second day.
- For anything urgent, write here with the word URGENT.
Please send the server access through [password tool link], not in chat.
```

## ২. এক পাতার brief

```
PROJECT:
GOAL (one sentence):
DONE WHEN (something we can see):
NOT INCLUDED:
OWNER:                 QA:
DEADLINE (Dhaka time):
ACCESS (where, who):
IF STUCK: 30 minutes alone, then ask
```

## ৩. QA (যে বানায়নি সে করবে)

```
[ ] Brief-এর "DONE WHEN" নিজে করে দেখলাম
[ ] Client-এর মতো করে খুললাম: মোবাইল, অন্য browser
[ ] ভুল জিনিস দিলাম (খালি ঘর, ভুল password): ভাঙে?
[ ] Backup আছে, আর খোলে
[ ] কোনো password বা অন্য client-এর নাম পড়ে নেই
[ ] Report-এর বানান, সংখ্যা ও একক ঠিক
ফল: পাস / ফেরত (কারণ ও screenshot সহ)
```

## ৪. Handover

```
[ ] Report: কী ছিল, কী করলাম, আগে-পরে সংখ্যা
[ ] Client নিজে একবার করে দেখল
[ ] "Submit Work for Payment" চাপা
[ ] Client-কে password বদলাতে বলা
[ ] আমাদের SSH key ও access মুছা, লিখে জানানো
[ ] ১৪ দিন পর খবর নেওয়ার reminder
[ ] সদস্যদের টাকা দেওয়ার তারিখ বসানো
```

## ৫. জরুরি অবস্থা

```
১. থামুন। নতুন কিছু বদলাবেন না।
২. Manager-কে ফোন (chat নয়)।
৩. Client-কে ৩০ মিনিটের মধ্যে:
   "We have a problem with [X]. We are restoring it now.
    Next update at [time]."
৪. Backup বা rollback।
৫. বলা সময়ে খবর, ঠিক না হলেও।
৬. পরদিন: কারণ, সমাধান, নতুন checklist-এর লাইন।
```
