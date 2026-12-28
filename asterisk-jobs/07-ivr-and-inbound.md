# Module 07: IVR ও inbound call (Job 27-34)

[⬅ পূর্ববর্তী: PBX বানানো ও দেখাশোনা](06-pbx-build.md) | [Course home](README.md) | [পরবর্তী: Dialer ও voice broadcast ➡](08-dialers.md)

**Level:** Intermediate · **সময়:** ৬ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![IVR-এর গাছ](images/ivr-tree.svg)

## 7.0 ভালো IVR-এর ৫ নিয়ম

1. একবারে সর্বোচ্চ **৪টা** পছন্দ।
2. আগে কাজ, পরে সংখ্যা: "Sales-এর জন্য ১", "১ চাপুন Sales-এর জন্য" নয়।
3. ভুল বা চুপ থাকলে ৩ বারের পর **মানুষ**।
4. `0` সবসময় মানুষ।
5. প্রতিটা চাপ log হবে, না হলে কোথায় মানুষ হারায় জানা যায় না।

এই module-এর dialplan: [`labs/jobs-dialplan.conf`](labs/jobs-dialplan.conf), Asterisk 22-এ call করে পরীক্ষা করা। বসাতে:

```bash
cp jobs-dialplan.conf /etc/asterisk/
echo '#include jobs-dialplan.conf' >> /etc/asterisk/extensions.conf
asterisk -rx 'dialplan reload'
```

---

<a id="job-27"></a>

## 💼 Job 27: অফিস সময়ের পরে call অন্য দেশের দলে

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/telecommunications-engineering/voip-system-setup) | গড় bid $340 | ⚪ শেষ | ⭐⭐ | 1 vCPU, 2 GB VPS |

**Client চায়:** দিনে নিজের অফিস, রাতে ও ছুটিতে বিদেশের দল। ২৪ ঘণ্টা কেউ না কেউ ধরবে।

```ini
[in-office]
exten => _[+0-9].,1,NoOp(DID ${EXTEN} from ${CALLERID(num)})
 same => n,GotoIf($["${DB(office/holiday-${STRFTIME(${EPOCH},Asia/Dhaka,%Y%m%d)})}" = "1"]?night)
 same => n,GotoIfTime(9:00-18:00,sun-thu,*,*,Asia/Dhaka?day:night)
 same => n(day),Dial(PJSIP/1001&PJSIP/1002,25)
 same => n,GotoIf($["${DIALSTATUS}" = "ANSWER"]?end)
 same => n(night),Dial(PJSIP/${NIGHT_NUMBER}@trunk,30,U(human-check))
 same => n,GotoIf($["${DIALSTATUS}" = "ANSWER"]?end)
 same => n,VoiceMail(1001@default,u)
 same => n(end),Hangup()
```

| অংশ | মানে |
|---|---|
| `_[+0-9].` | `+` বা সংখ্যা দিয়ে শুরু যেকোনো নম্বর |
| `STRFTIME(...,%Y%m%d)` | আজকের তারিখ, `20261216` |
| `DB(office/holiday-...)` | আজ ছুটি লেখা আছে? |
| `GotoIfTime(সময়,বার,তারিখ,মাস,timezone?হ্যাঁ:না)` | ⭐ Timezone লিখুন। না হলে server-এর ঘড়ি ধরে, আর সেটা প্রায়ই UTC |
| `sun-thu` | রবি থেকে বৃহস্পতি |

ছুটির দিন যোগ, এক command:

```bash
asterisk -rx 'database put office holiday-20261216 1'
```

`NIGHT_NUMBER` বসে `[globals]`-এ। দল বদলালে শুধু ওটা বদলান।

**একটা ফাঁদ, পরীক্ষায় ধরা পড়া:** রাতের মোবাইল voicemail-এ গেলে Asterisk ভাবে "ধরেছে" (`DIALSTATUS=ANSWER`), গ্রাহক মোবাইলের voicemail শোনে। `human-check` তাই "১ চাপুন" বলে। না চাপলে call আপনার নিজের voicemail-এ (`no-human`) যায়।

**প্রমাণ:** সময় বদলে পরীক্ষা করতে হবে না। `day` ও `night` দুটোই দেখাতে holiday বসিয়ে call, তুলে call।

---

<a id="job-28"></a>

## 💼 Job 28: তিন ধাপের IVR, recording ও dashboard

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/twilio/ivr-software-development-needed) | গড় bid $15 | ⚪ শেষ | ⭐⭐ | 2 vCPU, 4 GB |

⭐ Budget ছোট (গড় $১৫), তাই আগে কাজ ভাগ করুন: "IVR ও recording এই দামে। Dashboard আর outbound dialer আলাদা milestone।"

**ধাপ ১: IVR:** `[ivr-main]` ও `[ivr-sales]`। মূল অংশ:

```ini
 same => n(again),Set(TRY=$[${TRY} + 1])
 same => n,GotoIf($[${TRY} > 3]?to-human,s,1)
 same => n,Background(custom/main-menu)
 same => n,WaitExten(6)
exten => i,1,Playback(invalid)
 same => n,Goto(s,again)
```

| অংশ | মানে |
|---|---|
| `Background` | বাজাও, কিন্তু মাঝপথে চাপলে সাথে সাথে শোনো |
| `WaitExten(6)` | আরও ৬ সেকেন্ড অপেক্ষা |
| `i` | ভুল চাপলে (invalid) |
| `t` | কিছু না চাপলে (timeout) |

`to-human` হলো মানুষের কাছে পাঠানোর context (একই file-এ)। সেখানে নিজের extension বা `Queue()` বসান।

**ধাপ ২: কে কী চাপল:** `Set(CDR(userfield)=ivr:sales:new)`। এটাই dashboard-এর তথ্য।

**ধাপ ৩: recording:** `MixMonitor(${UNIQUEID}.wav,b)`, `b` = শুধু কথা শুরু হলে। নামকরণ ও retention: [Asterisk Module 13](../asterisk/13-call-recording-rotation-retention.md)।

**ধাপ ৪: সস্তা dashboard:** CDR database-এ ([Asterisk Module 15](../asterisk/15-external-database-odbc-realtime.md)), তারপর Grafana:

```sql
SELECT DATE(calldate) d, userfield, COUNT(*) calls, ROUND(AVG(billsec)) avg_sec
FROM cdr WHERE calldate >= CURDATE() - INTERVAL 7 DAY GROUP BY d, userfield;
```

**প্রমাণ:** IVR-এর গাছের ছবি, আর প্রতিটা পথে একটা করে call।

---

<a id="job-29"></a>

## 💼 Job 29: ফোনে audio বই, chapter বেছে শোনা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/twilio/dial-ebook-audio-playback) | গড় bid $125 | ⚪ শেষ | ⭐⭐ | 1 vCPU, 2 GB, disk বেশি |

**ধাপ ১: বই থেকে chapter:** লম্বা mp3 chapter-এ ভাগ করে ফোনের format-এ:

```bash
ffmpeg -i chapter1.mp3 -ar 8000 -ac 1 -c:a pcm_s16le /var/lib/asterisk/sounds/en/custom/book-01.wav
```

**ধাপ ২: `[phone-book]` context।** আসল জাদু:

```ini
 same => n,Set(KEY=book/${CALLERID(num)}-${CH})
 same => n,Set(POS=${IF($["${DB(${KEY})}" = ""]?0:${DB(${KEY})})})
 same => n,Set(CHANNEL(hangup_handler_push)=book-save,s,1)
 same => n,ControlPlayback(custom/book-${CH},10000,6,4,#,5,1,o(${POS}))
```

| অংশ | মানে |
|---|---|
| `KEY` | এই caller + এই chapter |
| `POS` | আগেরবার কোথায় থেমেছিল (মিলিসেকেন্ড), না থাকলে 0 |
| `hangup_handler_push` | ⭐ ফোন রাখলেও চলবে এমন কাজ: জায়গাটা মনে রাখা |
| `10000` | এগোনো/পেছানো ১০ সেকেন্ড করে |
| `6,4,#,5,1` | 6 = এগোও, 4 = পেছাও, # = থামো, 5 = pause, 1 = শুরু থেকে |
| `o(${POS})` | এই জায়গা থেকে শুরু |

পরীক্ষায় প্রথম call ১৮.৭ সেকেন্ডে রেখে আবার call করলে ঠিক সেখান থেকেই শুরু হয়েছে।

⚠️ বই বা audio-র স্বত্ব client-এর আছে তো? জিজ্ঞেস করুন।

**খরচ:** ১ ঘণ্টা শোনা মানে ১ ঘণ্টা phone minute। Toll-free নম্বরে খরচ client-এর, আগে হিসাব দিন।

---

<a id="job-30"></a>

## 💼 Job 30: IVR-এ নম্বর ও PIN যাচাই, তারপর সেবা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/asterisk-pbx/efficient-ivr-verification-developer) | গড় bid $567 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB |

**ধাপ ১: PIN কখনো সোজা লিখে রাখবেন না।** [`verify_agi.py`](labs/verify_agi.py) PIN-কে hash করে রাখে, ৩ বার ভুল হলে ১৫ মিনিট বন্ধ রাখে।

```bash
install -m 755 verify_agi.py /var/lib/asterisk/agi-bin/
sudo -u asterisk python3 /var/lib/asterisk/agi-bin/verify_agi.py --add 1001 4321
```

| অংশ | মানে |
|---|---|
| `install -m 755` | Copy + চালানোর অনুমতি |
| `sudo -u asterisk` | ⭐ Asterisk-এর user হিসেবে। না হলে database-এর মালিক root হবে, আর Asterisk লিখতে পারবে না |

**ধাপ ২: dialplan** (`[verify]`):

```ini
 same => n,AGI(verify_agi.py)
 same => n,GotoIf($["${VERIFIED}" = "YES"]?ok)
 same => n,GotoIf($["${VERIFIED}" = "LOCKED"]?bye)
```

AGI নম্বর ও PIN নেয়, মিলিয়ে `VERIFIED` variable-এ `YES`, `NO` বা `LOCKED` লেখে।

**ধাপ ৩: টাকা কাটা শুধু যাচাইয়ের পরে**, আর `CHANNEL(accountcode)=${CUSTOMER}` দিয়ে CDR-এ কোন গ্রাহক তা লেখা।

⚠️ `core set verbose` বেশি থাকলে log-এ PIN দেখা যেতে পারে। `dtmf` logging production-এ বন্ধ রাখুন।

**প্রমাণ:** ঠিক PIN, ভুল PIN, ৩ বার ভুলের পরে ঠিক PIN (তবু LOCKED)। তিনটার log।

---

<a id="job-31"></a>

## 💼 Job 31: ফোনে card payment IVR (PCI)

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/o/jobs/browse/skill/vicidial/) | $150 থেকে $250 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB, শুধু এই কাজে |

⚠️ **ঝুঁকির কাজ।** Card নম্বর আপনার server ছুঁলেই পুরো server PCI DSS-এর আওতায় পড়ে। $১৫০-তে সেটা সামলানো অসম্ভব।

⭐ **সঠিক উত্তর: card নম্বর যেন Asterisk-এ না আসে।**

| উপায় | কীভাবে | Card আপনার server-এ আসে? |
|---|---|---|
| ⭐ Payment link | IVR order নম্বর নেয়, SMS-এ Stripe-এর link পাঠায় | না |
| ⭐ Payment provider-এর IVR | Call তাদের নম্বরে পাঠান (যেমন Twilio `<Pay>`), ফল API-তে ফেরে | না |
| Asterisk-এ DTMF নেওয়া | নিজে card নেওয়া | **হ্যাঁ**, নেবেন না |

**Payment link:** order যাচাই Job 30-এর মতো, তারপর:

```bash
curl -s https://api.stripe.com/v1/checkout/sessions -u "$STRIPE_KEY:" \
  -d mode=payment -d "line_items[0][price_data][currency]=usd" \
  -d "line_items[0][price_data][unit_amount]=4500" \
  -d "line_items[0][price_data][product_data][name]=Order 1234" \
  -d "line_items[0][quantity]=1" -d success_url=https://shop.example.com/ok
```

| অংশ | মানে |
|---|---|
| `-u "$STRIPE_KEY:"` | Key username হিসেবে, password খালি (শেষের `:`) |
| `unit_amount=4500` | Cent-এ, মানে $45.00 |

উত্তরের `url`-টা SMS-এ পাঠান। আগে test key দিয়ে।

**Client-কে লিখুন:** *"To keep your business safe, card numbers should never touch the phone server. I suggest a payment link by SMS. It is faster to build and much easier for PCI."*

---

<a id="job-32"></a>

## 💼 Job 32: ফোন করে email শোনা ও উত্তর দেওয়া

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/technology-programming/programming-coding/access-email-over-phone-call-3883465) | $1.5K | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB |

**ছবি:** Call → PIN → নতুন email গোনা → TTS-এ পড়া → "উত্তর দিতে ২" → কণ্ঠ record → STT → email পাঠানো।

```python
import email, imaplib
from email.policy import default

box = imaplib.IMAP4_SSL("imap.example.com")
box.login(USER, APP_PASSWORD)
box.select("INBOX", readonly=True)
_, found = box.search(None, "UNSEEN")
for n in found[0].split()[-5:]:
    _, data = box.fetch(n, "(BODY.PEEK[])")
    msg = email.message_from_bytes(data[0][1], policy=default)
    body = msg.get_body(preferencelist=("plain",))
    print(msg["from"], msg["subject"], (body.get_content() if body else "")[:500])
```

| অংশ | মানে |
|---|---|
| `IMAP4_SSL` | Email পড়ার নিরাপদ পথ |
| `UNSEEN` | না পড়া |
| `[-5:]` | শেষ ৫টা |
| `BODY.PEEK` | পড়ো, কিন্তু "read" চিহ্ন দিও না |
| `[:500]` | ফোনে ৫০০ অক্ষরের বেশি কেউ শোনে না |

**TTS/STT:** open source চাইলে Piper (TTS), Whisper (STT); সহজ চাইলে cloud। `Record(/tmp/r-${UNIQUEID}.wav,3,60,k)`: ৩ সেকেন্ড চুপ বা ৬০ সেকেন্ডে থামে, `k` = ফোন রাখলেও file রাখো।

⭐ **নিরাপত্তা:** Caller ID দিয়ে চেনা যথেষ্ট নয়, নকল করা যায়। PIN লাগবেই (Job 30)। Gmail-এ App Password বা OAuth।

**প্রমাণ:** ৩টা পরীক্ষামূলক email পড়া, ১টার উত্তর পাঠানো।

---

<a id="job-33"></a>

## 💼 Job 33: কোন বিজ্ঞাপন থেকে call এলো (DNI)

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freepbx/) | $500 | 🔵 তালিকায় ছিল | ⭐⭐ | 1 vCPU, 2 GB + client-এর website |

**DNI (Dynamic Number Insertion):** Google Ads থেকে এলে website-এ এক নম্বর, Facebook থেকে এলে আরেক। কোন নম্বরে call এলো দেখলেই বোঝা যায় কোন বিজ্ঞাপন কাজ করছে।

**ধাপ ১: নম্বর কিনে উৎসের সাথে বাঁধা**

```bash
asterisk -rx 'database put track +12025550111 google-ads'
asterisk -rx 'database put track +12025550122 facebook'
asterisk -rx 'database put track +12025550133 organic'
```

**ধাপ ২: website-এ** (WordPress footer):

```html
<a class="dni" href="tel:+12025550133">(202) 555-0133</a>
<script>
const nums = {google: ["+12025550111", "(202) 555-0111"], facebook: ["+12025550122", "(202) 555-0122"]};
const src = new URLSearchParams(location.search).get("utm_source") || localStorage.getItem("src");
if (src) localStorage.setItem("src", src);
if (Object.hasOwn(nums, src)) document.querySelectorAll(".dni").forEach(a => {
  a.href = "tel:" + nums[src][0];
  a.textContent = nums[src][1];
});
</script>
```

| অংশ | মানে |
|---|---|
| `utm_source` | বিজ্ঞাপনের link-এ লেখা উৎস: `?utm_source=google` |
| `localStorage` | পরের পাতায় গেলেও মনে রাখো |
| `Object.hasOwn` | অচেনা কিছু এলে আসল নম্বরই থাক |

**ধাপ ৩: call এলে** (`[in-tracking]`): agent-এর ফোনে `google-ads: +1202...` দেখায়, আর CDR-এর `userfield`-এ উৎস লেখা থাকে।

**ধাপ ৪: report**

```sql
SELECT userfield source, COUNT(*) calls, SUM(disposition='ANSWERED') answered
FROM cdr WHERE dcontext='in-tracking' GROUP BY userfield ORDER BY calls DESC;
```

**প্রমাণ:** `?utm_source=google` দিয়ে পাতা খুলে নম্বর বদলানো দেখান, call করুন, report-এ ১ বাড়ে।

---

<a id="job-34"></a>

## 💼 Job 34: বিভাগ আলাদা, CDR ও নিয়ম আলাদা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/multi-department-voip-sip-configuration) | গড় bid $221 | ⚪ শেষ | ⭐⭐ | 2 vCPU, 4 GB |

প্রতি বিভাগ = নিজের context, নিজের বাইরে যাওয়ার নিয়ম, নিজের হিসাব।

```ini
[dept](!)
include => internal-only

[sales](dept)
exten => _01[3-9]XXXXXXXX,1,Set(CHANNEL(accountcode)=sales)
 same => n,Set(CALLERID(num)=09611000001)
 same => n,Dial(PJSIP/${EXTEN}@trunk,45)
 same => n,Hangup()

[support](dept)
exten => _09XXXXXXXXX,1,Set(CHANNEL(accountcode)=support)
 same => n,Set(CALLERID(num)=09611000002)
 same => n,Dial(PJSIP/${EXTEN}@trunk,45)
 same => n,Hangup()
```

| অংশ | মানে |
|---|---|
| `[sales](dept)` | `dept`-এর সব নাও |
| Sales | শুধু মোবাইলে call করতে পারে |
| Support | শুধু IP নম্বরে (০৯...) |
| `accountcode` | CDR-এ কার খরচ |

`internal-only` হলো শুধু নিজেদের extension-এর context (`_1XXX`), সেটা আগে বানিয়ে নিন। Endpoint-এ `context=sales` দিলেই ওই ফোন Sales-এর নিয়মে চলে।

**মাস শেষের হিসাব**

```sql
SELECT accountcode dept, COUNT(*) calls, ROUND(SUM(billsec)/60) minutes
FROM cdr WHERE calldate >= DATE_FORMAT(CURDATE(),'%Y-%m-01') GROUP BY accountcode;
```

**প্রমাণ:** Support-এর ফোন থেকে মোবাইলে call → যায় না। Sales থেকে → যায়, আর CDR-এ `sales`।

---

## ✅ Checkpoint

- [ ] `GotoIfTime`-এ timezone কেন লিখি জানি
- [ ] `human-check` কেন লাগে নিজের কথায় বলতে পারি
- [ ] Card নম্বর কেন Asterisk-এ নেব না, client-কে বোঝাতে পারি
- [ ] CDR থেকে তিন ধরনের report বানাতে পারি

## 🧪 Practice

একটা ডাক্তারের চেম্বারের IVR: ১ serial, ২ সময়সূচি, ০ মানুষ; রাতে voicemail; শুক্রবার ছুটি। প্রতিটা চাপ CDR-এ।

---

[⬅ পূর্ববর্তী: PBX বানানো ও দেখাশোনা](06-pbx-build.md) | [Course home](README.md) | [পরবর্তী: Dialer ও voice broadcast ➡](08-dialers.md)
