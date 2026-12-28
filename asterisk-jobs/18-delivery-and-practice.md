# Module 18: জমা দেওয়া, দাম, আর ১২ সপ্তাহের পরিকল্পনা

[⬅ পূর্ববর্তী: SBC](17-sbc-freeswitch-webrtc.md) | [Course home](README.md)

**Level:** Beginner · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![১২ সপ্তাহের পথ](images/practice-plan.svg)

## 18.1 কাজ জমা দেওয়ার প্যাকেট ⭐

একই কাজ, দুইভাবে জমা:

| ❌ "Done sir, please check" | ✅ ১ পাতার handover |
|---|---|
| Client জানে না কী হলো | কী বদলেছে, কীভাবে ফেরাবে জানে |
| পরের কাজ অন্য কেউ পায় | পরের কাজ আপনার |

**`HANDOVER.md` নমুনা, copy করুন:**

```text
PROJECT: Fix inbound calls, pbx.example.com          DATE: 2027-01-10

1. PROBLEM
   Inbound calls returned 404 because the provider sends +1 numbers.

2. WHAT I CHANGED
   File: /etc/asterisk/extensions.conf, lines 40 to 46 (added pattern _+1NXXNXXXXXX)
   Backup: /root/backup-2027-01-10/   Restore: cp -a /root/backup-2027-01-10/extensions.conf /etc/asterisk/ && asterisk -rx 'dialplan reload'

3. TESTS (all passed)
   Inbound from mobile .......... rings 1001 .... 10:42
   Nobody answers ............... voicemail ..... 10:45
   Outbound ..................... OK ............ 10:47

4. NOT INCLUDED
   Port 5038 is open to the internet. I recommend closing it (30 minutes).

5. ACCESS
   Please remove my SSH key: line ending with "freelancer-2027" in /root/.ssh/authorized_keys
```

| অংশ | কেন আছে |
|---|---|
| Restore command | Client নিশ্চিন্ত হয়, আপনিও |
| Tests, সময় সহ | পরে "কাজ করেনি" বললে প্রমাণ |
| **Not included** | ⭐ এটাই পরের কাজের দরজা, আর সততা |
| Access সরানো | পেশাদার চেনার চিহ্ন |

## 18.2 দাম ঠিক করা

**সূত্র:** (কাজের ঘণ্টা + ৩০% অজানা) × আপনার ঘণ্টার দাম।

| কাজ | ঘণ্টা | $১২/ঘণ্টায় |
|---|---|---|
| Softphone জোড়া (Job 11) | ১ + ৩০% | $১৬ |
| Trunk ঠিক করা (Job 6) | ৩ + ৩০% | $৪৭ |
| ছোট অফিস PBX (Job 21) | ১০ + ৩০% | $১৫৬ |
| AI receptionist (Job 76) | ৩০ + ৩০% | $৪৬৮ |

এগুলো হিসাবের উদাহরণ, বাজারদর নয়। বাজারের ছবি [Module 01](01-voice-freelance-market.md)-এ।

**কখন ঘণ্টা, কখন fixed?**

- "কেন ভাঙা জানি না" → **ঘণ্টা**, প্রথমে ২ ঘণ্টার diagnosis।
- "এটা বানাও, তালিকা আছে" → **fixed**, milestone ভাগ করে।

## 18.3 Bid-এর নমুনা (নিজের কথায় বদলান)

> *Hi, your inbound calls fail with 404 while outbound works. In most cases the provider sends the number in a format the dialplan does not expect (for example +1 at the front).*
>
> *My plan: 1) capture one failed call with sngrep, 2) fix the pattern after taking a backup, 3) test 5 call types with you on the line.*
>
> *One question: does the provider log show a call reaching your server?*

তিনটা জিনিস: তার সমস্যা নিজের কথায়, ৩ ধাপ, **একটা** প্রশ্ন। মিথ্যা অভিজ্ঞতা লিখবেন না। Lab-এর কাজকে "my lab project" বলুন, সেটাও মূল্যবান।

Proposal, contract, টাকা তোলা: [Upwork course](../upwork/)।

## 18.4 ১২ সপ্তাহে কোন job, কোন ক্রমে

| সপ্তাহ | Lab-এ করুন | শেষে হাতে থাকবে |
|---|---|---|
| ১ | Job 11, 17, 19 | নিজের PBX, ২ ফোন |
| ২ | Job 2, 6, 7: নিজে ভেঙে নিজে সারান | Rescue-এর গতি |
| ৩ | Job 16, 18, 20 | Audit report, **portfolio ১** |
| ৪ | Job 27, 28 | IVR, **portfolio ২** |
| ৫ | Job 30, 33, 34 | CDR report |
| ৬ | Job 67, 68, 70 | Telegram alert, **portfolio ৩** |
| ৭ | Job 21, 25, 26 | Cloud PBX, migration |
| ৮ | Job 43, 44, 51 | VICIdial VM |
| ৯ | Job 81, 82, 87 | Hosted AI, A2P |
| ১০ | [Asterisk Module 40](../asterisk/40-ari-ai-agent-step-by-step.md), Job 76 | নিজের AI agent, **portfolio ৪** |
| ১১ | Job 69, 94 | Browser phone |
| ১২ | Job 91, 93, 100 | SBC, load test, **portfolio ৫** |

⭐ সপ্তাহ ৪ থেকে bid শুরু করুন, ১২ সপ্তাহ অপেক্ষা নয়। প্রথম ৩ মাসে ⭐ (সহজ) ও ⭐⭐ কাজ।

## 18.5 Portfolio কীভাবে বানাবেন

প্রতিটার জন্য ৪টা জিনিস:

1. **২ মিনিটের video:** সমস্যা → সমাধান → call লাগছে।
2. **এক ছবি:** কোথা থেকে কোথায় call যায়।
3. **HANDOVER.md** (উপরের নমুনা)।
4. **GitHub repo:** config, password ছাড়া। Push-এর আগে:

```bash
grep -rniE 'password|secret|token|api[_-]?key' . --exclude-dir=.git | grep -v example
```

যা পাওয়া যায় সব `CHANGE_ME` করুন। একবার push হয়ে গেলে মুছলেও history-তে থাকে, তাই password বদলে ফেলুন।

## 18.6 কাজের পরে

| কখন | কী লিখবেন |
|---|---|
| ৩ দিন পর | *"Is everything still working well? Any call problems?"* |
| ৩০ দিন পর | *"Your disk is at 71%. At this speed it fills in about 6 weeks. Want me to set up recording cleanup?"* |

দ্বিতীয়টার জন্য client-এর অনুমতি নিয়ে alert (Job 68) রেখে আসুন। এভাবেই এক কাজ মাসিক আয় হয় (Job 56)।

## ✅ শেষ Checkpoint

- [ ] ১ পাতার handover লিখতে পারি
- [ ] দাম সূত্র দিয়ে বের করি
- [ ] ৫টা portfolio-র কমপক্ষে ২টা তৈরি
- [ ] কোন কাজ নেব না, মুখস্থ ([Module 02](02-before-you-start.md))

## 🧪 শেষ Practice

[`jobs-100.md`](jobs-100.md) থেকে চোখ বন্ধ করে ৩টা job বাছুন। প্রতিটার জন্য ১০ মিনিটে লিখুন: ৩ ধাপের পরিকল্পনা, দাম, একটা প্রশ্ন। তারপর module-এর সমাধানের সাথে মেলান।

---

[⬅ পূর্ববর্তী: SBC](17-sbc-freeswitch-webrtc.md) | [Course home](README.md)
