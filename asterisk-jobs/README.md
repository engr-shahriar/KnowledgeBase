# Asterisk ও Voice Freelance Jobs: ১০০টা আসল কাজ, হাতে-কলমে

> Upwork, Freelancer, PeoplePerHour আর Guru-তে মানুষ সত্যি যা চেয়েছে, এমন ১০০টা কাজ।
> প্রতিটার জন্য: client কী চায়, কোন server লাগে, কোন command, প্রতিটা অংশের মানে, আর কীভাবে প্রমাণ করে জমা দেবেন।

![১০০ job কোন ধরনের](images/market.svg)

---

## কীভাবে ব্যবহার করবেন

1. আগে **Module 01-03**: বাজার, সাবধানতা, আর নিজের lab।
2. তারপর **[১০০ job-এর তালিকা](jobs-100.md)** থেকে ⭐ (সহজ) কাজগুলো।
3. প্রতিটা job **নিজের lab-এ** একবার বানান, ভাঙুন, আবার ঠিক করুন।
4. **[Module 18](18-delivery-and-practice.md)**-এর ১২ সপ্তাহের পরিকল্পনা ধরে এগোন। সপ্তাহ ৪ থেকে bid।

![শেখার সিঁড়ি](images/ladder.svg)

### আগে কী জানা লাগবে

| আপনি | শুরু করুন |
|---|---|
| Linux-ই নতুন | [Linux course](../linux/README.md)-এর Beginner অংশ |
| Asterisk নতুন | [Asterisk course](../asterisk/README.md)-এর Module 01-06 |
| Freelancing নতুন | [Upwork course](../upwork/README.md) |

## Module-গুলো

| # | Module | Level |
|---|---|---|
| 01 | [বাজারের ছবি: ১০০টা আসল job কী বলে](01-voice-freelance-market.md) | Beginner |
| 02 | [কাজ নেওয়ার আগে: প্রশ্ন, access, backup, আর যে কাজ নেবেন না](02-before-you-start.md) | Beginner |
| 03 | [যে server-এ শিখবেন ও কাজ করবেন](03-servers-and-lab.md) | Beginner |
| 04 | [উদ্ধার ও মেরামত (Job 1-10)](04-rescue-and-repair.md) | Intermediate |
| 05 | [SIP trunk, নম্বর ও ফোন জোড়া (Job 11-18)](05-trunks-and-phones.md) | Beginner |
| 06 | [PBX বানানো ও দেখাশোনা (Job 19-26)](06-pbx-build.md) | Intermediate |
| 07 | [IVR ও inbound call (Job 27-34)](07-ivr-and-inbound.md) | Intermediate |
| 08 | [Dialer ও voice broadcast (Job 35-42)](08-dialers.md) | Advanced |
| 09 | [VICIdial বসানো (Job 43-48)](09-vicidial-setup.md) | Advanced |
| 10 | [VICIdial-এর সমস্যা সারানো (Job 49-57)](10-vicidial-repair.md) | Advanced |
| 11 | [VICIdial-এর উপর software (Job 58-63)](11-vicidial-integration.md) | Expert |
| 12 | [GSM gateway: SIM দিয়ে call (Job 64-66)](12-gsm-gateway.md) | Advanced |
| 13 | [Software জোড়া: CRM, webhook, app (Job 67-74)](13-crm-and-software.md) | Expert |
| 14 | [Asterisk-এ AI কণ্ঠ (Job 75-80)](14-ai-on-asterisk.md) | Expert |
| 15 | [তৈরি AI platform: Vapi, Retell, ElevenLabs (Job 81-85)](15-hosted-ai.md) | Intermediate |
| 16 | [Cloud ফোন: Twilio, A2P, RingCentral, Teams (Job 86-90)](16-cloud-phone.md) | Beginner |
| 17 | [SBC, Kamailio, FreeSWITCH, WebRTC (Job 91-100)](17-sbc-freeswitch-webrtc.md) | Expert |
| 18 | [জমা দেওয়া, দাম, আর ১২ সপ্তাহের পরিকল্পনা](18-delivery-and-practice.md) | Beginner |

## চিহ্ন

| চিহ্ন | মানে |
|---|---|
| 💼 | একটা আসল job |
| ⭐ / ⭐⭐ / ⭐⭐⭐ | সহজ / মাঝারি / কঠিন (job-এর পাশে)। অন্য জায়গায় ⭐ = খুব জরুরি |
| 🟢 / 🔵 / ⚪ | খোলা ছিল / তালিকায় ছিল, তারিখ অজানা / শেষ |
| 🚩 / ⚠️ | বিপদের চিহ্ন / সাবধান |

উদাহরণের `203.0.113.x`, `10.0.0.x`, `example.com`, নম্বর ও password সব কাল্পনিক।

## Labs: তৈরি config ও script

[`labs/`](labs/) folder-এ dialer, click-to-call, Telegram alert, PIN যাচাই, IVR, তিনটা Kamailio setup। কোন file কোন job-এর জন্য: [Module 03](03-servers-and-lab.md)।

## সত্যি কথা: কী পরীক্ষা করা, কী নয়

| | |
|---|---|
| ✅ আসল call দিয়ে পরীক্ষা | `labs/`-এর Asterisk 22 ও Kamailio 5.7-এর config ও script, browser phone সহ |
| ✅ Asterisk-এ load করে দেখা | সব module-এর dialplan |
| ⚠️ Document ও forum থেকে, নিজে চালানো হয়নি | VICIdial, FreePBX, FusionPBX, FreeSWITCH, Vapi, Retell, ElevenLabs, Gemini, Twilio, Teams, WhatsApp, RingCentral, GSM gateway, PRI |
| ⚠️ Job-এর অবস্থা | ২৮ ডিসেম্বর ২০২৬-এর। **মাত্র ২টা খোলা দেখা গেছে**, বেশিরভাগই শেষ। শেখার জন্য, bid-এর তালিকা হিসেবে নয় |

তাই client-এর server-এ যাওয়ার আগে নিজের VM-এ একবার করুন, আর vendor-এর document পাশে খুলে রাখুন।

## যে কাজ এই course-এ নেই, ইচ্ছা করেই

অনুমতি ছাড়া robocall, নকল caller ID, SIM box। এগুলো অপরাধ, আর account ও লাইসেন্স দুটোই যায়। বিস্তারিত: [Module 02](02-before-you-start.md)।
