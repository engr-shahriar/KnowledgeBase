# Module 08: Carrier ও dialplan: বাইরের দুনিয়ার দরজা

[⬅ পূর্ববর্তী: ফোন](07-phones.md) | [Course home](README.md) | [পরবর্তী: List ➡](09-lists-leads-hopper.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Dial prefix-এর যাত্রা](images/carrier-dialplan.svg)

## 8.1 Carrier কী

**Carrier** (বা SIP trunk provider) হলো যে কোম্পানি আপনার call আসল ফোন network-এ পৌঁছে দেয়। VICIdial-এ দুটো জিনিস বলতে হয়:

1. **Account Entry**: provider কোথায়, কীভাবে চিনবে।
2. **Dialplan Entry**: কোন ধরনের নম্বর এই provider দিয়ে যাবে।

Provider তিন ভাবে আপনাকে চেনে: **register** (username, password), **IP** (শুধু আপনার server-এর IP), অথবা দুটোই।

## 8.2 PJSIP carrier (নতুন server-এ এটাই)

**Admin → Carriers → Add A New Carrier**

| ঘর | মান |
|---|---|
| Carrier ID | `MYTRUNK` |
| Protocol | `PJSIP` |
| Server IP | আপনার dialer |
| Active | Y |

**Account Entry** (IP দিয়ে চেনা provider):

```ini
[MYTRUNK]
type = aor
contact = sip:203.0.113.10
qualify_frequency = 15

[MYTRUNK]
type = identify
endpoint = MYTRUNK
match = 203.0.113.10

[MYTRUNK]
type = endpoint
context = trunkinbound
disallow = all
allow = ulaw
dtmf_mode = rfc4733
rtp_symmetric = yes
rewrite_contact = yes
direct_media = no
trust_id_inbound = yes
send_rpid = yes
aors = MYTRUNK
```

| লাইন | মানে |
|---|---|
| `contact` | Provider-এর ঠিকানা |
| `identify ... match` | এই IP থেকে call এলে বুঝবে MYTRUNK |
| `context = trunkinbound` | ⭐ আসা call VICIdial-এর DID পথে ঢোকে |
| `direct_media = no` | শব্দ server হয়ে যায়। না হলে recording হবে না |
| `qualify_frequency` | ১৫ সেকেন্ড পর পর "আছ?" জিজ্ঞেস |

Password দিয়ে চেনা provider হলে একটা `type = auth` ভাগ (username, password) যোগ করে endpoint-এ `outbound_auth = MYTRUNK_auth` দিন, আর registration লাগলে `type = registration` ([Asterisk Module 09](../asterisk/09-chan-sip-and-migration.md))।

## 8.3 Dialplan Entry, একটা একটা করে

```ini
exten => _91NXXNXXXXXX,1,AGI(agi://127.0.0.1:4577/call_log)
exten => _91NXXNXXXXXX,2,Dial(PJSIP/${EXTEN:1}@MYTRUNK,${CAMPDTO},To)
exten => _91NXXNXXXXXX,3,Hangup()
```

| অংশ | মানে |
|---|---|
| `_` | এটা একটা নমুনা, হুবহু নম্বর নয় |
| `9` | **Dial Prefix**: "এই carrier দিয়ে যাও" চিহ্ন |
| `1` | আমেরিকার country code |
| `N` | ২ থেকে ৯ |
| `X` | ০ থেকে ৯ |
| `${EXTEN:1}` | প্রথম ১টা অক্ষর (`9`) কেটে বাকিটা |
| `${CAMPDTO}` | Campaign-এর Dial Timeout |
| `T`, `o` | Transfer চলে, আসল caller ID থাকে |

⭐ প্রথম লাইনের **call_log** বাদ দিলে call যাবে, কথাও হবে, কিন্তু VICIdial জানবে না call কখন ধরল। Dialer-এর হিসাব আর report দুটোই নষ্ট। কোনোদিন বাদ দেবেন না।

## 8.4 বাংলাদেশি নম্বরের উদাহরণ

Lead-এ আছে: phone code `880`, phone number `1712345678`। Dialer যা টেপে:

```
Dial Prefix + phone_code + phone_number
    9       +    880     +  1712345678   =  98801712345678
```

Provider চায় `8801712345678`:

```ini
exten => _9880XXXXXXXXXX,1,AGI(agi://127.0.0.1:4577/call_log)
exten => _9880XXXXXXXXXX,2,Dial(PJSIP/${EXTEN:1}@MYTRUNK,${CAMPDTO},To)
exten => _9880XXXXXXXXXX,3,Hangup()
```

Provider যদি `01712345678` চায়: `0${EXTEN:4}` (`9880` এই ৪টা কেটে সামনে `0`)। `+` চাইলে: `+${EXTEN:1}`।

⚠️ বাংলাদেশে VoIP দিয়ে call করতে BTRC-র অনুমোদিত IP telephony (IPTSP) provider লাগে। বিদেশি trunk দিয়ে দেশি নম্বরে call নামানো বেআইনি।

## 8.5 তিন carrier, তিন prefix

| Prefix | Carrier | কখন |
|---|---|---|
| `9` | সস্তা, বড় | সাধারণ |
| `8` | দামি, ভালো route | VIP campaign |
| `7` | Backup | প্রথমটা মরলে |

Campaign-এর **Dial Prefix** `9` থেকে `7` করলেই পুরো campaign অন্য carrier-এ। Asterisk ছোঁয়া লাগে না।

**নিজে নিজে failover:**

```ini
exten => _91NXXNXXXXXX,1,AGI(agi://127.0.0.1:4577/call_log)
exten => _91NXXNXXXXXX,2,Dial(PJSIP/${EXTEN:1}@MYTRUNK,${CAMPDTO},To)
exten => _91NXXNXXXXXX,3,GotoIf($["${DIALSTATUS}" = "CHANUNAVAIL"]?4:6)
exten => _91NXXNXXXXXX,4,Dial(PJSIP/${EXTEN:1}@BACKUP,${CAMPDTO},To)
exten => _91NXXNXXXXXX,5,NoOp(backup used)
exten => _91NXXNXXXXXX,6,Hangup()
```

`CHANUNAVAIL` মানে trunk-এ পৌঁছানোই যায়নি। শুধু তখনই backup। গ্রাহক ব্যস্ত (`BUSY`) হলে আবার call করার মানে নেই।

## 8.6 পরীক্ষা, ক্রমে

```bash
asterisk -rx 'pjsip show endpoint MYTRUNK' | grep -E 'Endpoint|Contact'
asterisk -rx 'dialplan show 912025550147@default'
sngrep port 5060
```

| Command | কী দেখবেন |
|---|---|
| `pjsip show endpoint` | Contact-এর পাশে `Avail` |
| `dialplan show` | আপনার লেখা pattern মেলে কিনা, কোন লাইন চলবে |
| `sngrep` | `INVITE` যায় কিনা, কী উত্তর আসে |

| উত্তর | সাধারণ কারণ |
|---|---|
| `401/403` | IP provider-এর তালিকায় নেই, বা password |
| `404` | নম্বরের ধরন ভুল (`+`, country code) |
| `488` | Codec মেলে না |
| `503` | Provider-এর দিকে সমস্যা, বা channel শেষ |
| কোনো উত্তর নেই | Firewall বা ভুল IP |

Call করার পর **Reports → Carrier Log Report**: `ANSWER` ভালো, `CONGESTION` বা `CHANUNAVAIL` মানে trunk মানছে না।

## 8.7 Caller ID নিয়ে সততা

Campaign CallerID-তে শুধু **নিজের কেনা বা অধিকার আছে এমন নম্বর** দিন। অন্যের বা বানানো নম্বর দেখানো (spoofing) অনেক দেশে অপরাধ, আর আমেরিকায় STIR/SHAKEN-এর কারণে call এমনিতেই আটকে যায়।

## ✅ Checkpoint

- [ ] Account Entry আর Dialplan Entry-র কাজ আলাদা করে বলতে পারি
- [ ] `9` prefix কোথায় যোগ হয়, কোথায় কাটা হয় জানি
- [ ] `call_log` লাইন কেন বাধ্যতামূলক জানি
- [ ] `dialplan show` দিয়ে নিজের pattern পরীক্ষা করতে পারি

## 🧪 Practice

কাগজে তিনটা pattern লিখুন: (ক) UK-র `44` + ১০ সংখ্যা, (খ) বাংলাদেশি মোবাইল, provider চায় `01...`, (গ) শুধু আপনার নিজের একটা নম্বর (test-এর জন্য নিরাপদ)। তারপর lab-এ `dialplan show` দিয়ে মিলিয়ে দেখুন।

---

[⬅ পূর্ববর্তী: ফোন](07-phones.md) | [Course home](README.md) | [পরবর্তী: List ➡](09-lists-leads-hopper.md)
