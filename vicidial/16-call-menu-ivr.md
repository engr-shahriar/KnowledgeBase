# Module 16: Call Menu (IVR), আওয়াজ ও after hours

[⬅ পূর্ববর্তী: Inbound](15-inbound.md) | [Course home](README.md) | [পরবর্তী: Transfer ➡](17-transfer-3way-park.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Call Menu-র গাছ](images/callmenu.svg)

## 16.1 "বাংলার জন্য ১ চাপুন"

VICIdial-এ IVR-এর নাম **Call Menu**। এক একটা menu একটা প্রশ্ন। কয়েকটা menu একে অন্যের সাথে জোড়া দিলে পুরো গাছ।

⭐ নিয়ম: এক menu-তে ৪টার বেশি পছন্দ নয়, আর **মানুষের সাথে কথা বলার পথ সবসময় থাকবে**।

## 16.2 আগে আওয়াজ: Audio Store

VICIdial শুধু দুই ধরনের file নেয়:

| ধরন | শর্ত |
|---|---|
| `.wav` | PCM, Mono, 16 bit, **8000 Hz** |
| `.gsm` | 8 kHz |

মোবাইলে রেকর্ড করা `m4a` বা `mp3` সরাসরি চলবে না। বদলানো:

```bash
sox welcome.mp3 -r 8000 -c 1 -b 16 -e signed-integer main_bn.wav norm -3
soxi main_bn.wav
```

| অংশ | মানে |
|---|---|
| `-r 8000` | সেকেন্ডে ৮০০০ নমুনা, টেলিফোনের মাপ |
| `-c 1` | Mono |
| `-b 16 -e signed-integer` | 16 bit PCM |
| `norm -3` | আওয়াজ সমান জোরে, ফেটে যাবে না |
| `soxi` | হয়েছে কিনা দেখা |

`mp3` না খুললে আগে `ffmpeg -i welcome.mp3 -ar 8000 -ac 1 -c:a pcm_s16le main_bn.wav`।

**Admin → Audio Store → Upload**। Cluster-এ এক মিনিটের মতো পরে সব dialer-এ পৌঁছায় (আগে **System Settings → Central Sound Control Active = 1**)। File-এর নামে ফাঁকা জায়গা বা বাংলা অক্ষর দেবেন না।

## 16.3 Menu বানানো

**Inbound → Add A New Call Menu**

| ঘর | মান |
|---|---|
| Menu ID | `main_bn` (`default`, `general`, `trunkinbound` ধরনের নাম নিষেধ) |
| Menu Prompt | `main_bn` (একাধিক হলে `welcome\|main_bn`) |
| Menu Timeout | 7 সেকেন্ড |
| Menu Timeout Prompt | `kichu_chapenni` |
| Menu Invalid Prompt | `vul_chap` |
| Menu Repeat | 2 |
| Menu Time Check | 1 |
| Call Time | `9am-9pm` |
| Track Calls in Real-Time Report | 1 |

তারপর option গুলো:

| Option | Description | Route | মান |
|---|---|---|---|
| `1` | ভর্তি | INGROUP | `SALES` |
| `2` | পুরনো ছাত্র | INGROUP | `SUPPORT` |
| `3` | ঠিকানা শোনা | CALLMENU | `address_bn` |
| `0` | মানুষ | INGROUP | `SUPPORT` |
| `TIMEOUT` | কিছু না চাপলে | INGROUP | `SUPPORT` |
| `INVALID` | ভুল চাপ | CALLMENU | `main_bn` |
| `TIMECHECK` | বন্ধ সময়ে | CALLMENU | `closed_bn` |

⭐ `NOINT` লিখলে (যেমন `NOINTmain_bn`) বার্তা শেষ না হওয়া পর্যন্ত চাপ মানবে না। শুধু আইনি ঘোষণায় ব্যবহার করুন, menu-তে নয়, মানুষ বিরক্ত হয়।

## 16.4 ভালো বার্তা লেখা

| খারাপ | ভালো |
|---|---|
| "১ চাপুন ভর্তির জন্য" | "ভর্তির জন্য, ১" (কাজ আগে, সংখ্যা পরে) |
| "আমাদের কোম্পানিতে স্বাগতম, আমরা ২০০৫ থেকে..." (৩০ সেকেন্ড) | নাম + পছন্দ, ১২ সেকেন্ড |
| ৭টা পছন্দ | ৩টা + ০ |

## 16.5 রাত, শুক্রবার ও ছুটি

তিন জায়গা, এই ক্রমে:

1. **Call Time**: সপ্তাহের কোন দিন কখন।
2. **Holidays** (Call Times-এর ভেতরে): ঈদ, জাতীয় দিবস। Holiday Status = `ACTIVE` না করলে কাজ করে না।
3. **In-group-এর After Hours Action** অথবা menu-র `TIMECHECK`।

`closed_bn` menu: *"এখন আমাদের office বন্ধ। message রাখতে ১, WhatsApp নম্বর শুনতে ২।"* → `1` = VOICEMAIL।

Voicemail email-এ আসবে: **Admin → Voicemail** → mailbox → Email, Delete After Email = Y।

⚠️ Call Time হয় **server-এর সময়ে**, গ্রাহকের নয়। বিদেশি office-এর server হলে হিসাব করুন।

## 16.6 পরীক্ষা

বাইরে থেকে call না করে softphone দিয়েই দেখা যায়। Phone Extension-এর পাশে আলাদা একটা DID বানান, route CALLMENU, তারপর dialplan-এ:

```bash
asterisk -rx 'dialplan show main_bn'
```

পুরো menu dialplan হিসেবে ছাপবে। Menu ID-ই context-এর নাম।

কে কী চাপল: Reports → **Inbound IVR Report**। যদি ৬০% মানুষ `0` চাপেন, আপনার menu বোঝা যাচ্ছে না।

## 16.7 গ্রাহককে চিনে পথ বদলানো

[Module 26](26-non-agent-api.md)-এর API বা AGI দিয়ে:

- **Filter Phone Group** (DID-তে): বিরক্তিকর নম্বর block, অথবা VIP নম্বর সরাসরি `VIP` in-group-এ।
- **`cm_dnc.agi`**: "আর ফোন না পেতে ৯ চাপুন" → নিজে DNC-তে।
- **`cm_date.agi`**, **`cm_phonesearch.agi`**: জন্মতারিখ বা নম্বর নিয়ে lead খোঁজা।

AGI option: Route `AGI`, মান `cm_dnc.agi,...`। প্রতিটা script-এর মাথায় কী কী বিকল্প লেখা আছে, `/var/lib/asterisk/agi-bin/` খুলে পড়ুন।

## ✅ Checkpoint

- [ ] Audio-র মাপ মুখস্থ (8000 Hz, mono, 16 bit)
- [ ] TIMEOUT, INVALID, TIMECHECK-এর কাজ জানি
- [ ] ছুটির দিন কোথায় বসাতে হয় জানি
- [ ] `dialplan show` দিয়ে menu দেখতে পারি

## 🧪 Practice

নিজের গলায় তিনটা বার্তা রেকর্ড করুন (main, closed, ভুল চাপ), `sox` দিয়ে বদলে upload করুন। দুই ধাপের menu বানান। একজন বয়স্ক মানুষকে শুনতে দিন, তিনি প্রথমবারে ঠিক জায়গায় পৌঁছান কিনা দেখুন।

---

[⬅ পূর্ববর্তী: Inbound](15-inbound.md) | [Course home](README.md) | [পরবর্তী: Transfer ➡](17-transfer-3way-park.md)
