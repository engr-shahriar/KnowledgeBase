# Module 16: Cloud ফোন: Twilio, A2P, RingCentral, Teams (Job 86-90)

[⬅ পূর্ববর্তী: তৈরি AI platform](15-hosted-ai.md) | [Course home](README.md) | [পরবর্তী: SBC ➡](17-sbc-freeswitch-webrtc.md)

**Level:** Beginner · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![SMS campaign পাস হওয়ার পথ](images/a2p-flow.svg)

## 16.0 কেন এগুলো নতুনদের জন্য ভালো

Server লাগে না, দাম ছোট, কাজ ১-২ দিনের। কিন্তু দুটো জিনিস মনে রাখুন:

1. **Account client-এর নামে, card-ও client-এর।** আপনি শুধু Developer হিসেবে invited user। কখনো নিজের account-এ client-এর ব্যবসা চালাবেন না।
2. Client-এর password চাইবেন না। Twilio-তে Admin → Manage users → আপনার email invite।

---

<a id="job-86"></a>

## 💼 Job 86: ছোট ব্যবসার Twilio: নম্বর, flow, নিয়ম

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/voip/) | $100 | 🔵 তালিকায় ছিল | ⭐ | Server লাগে না |

**ধাপ ১: account:** Client নিজে খুলবে, 2FA চালু করবে, আপনাকে invite করবে। Trial account শুধু যাচাই করা নম্বরে call করে, তাই upgrade লাগবে।

**ধাপ ২: নম্বর:** Phone Numbers → Buy: Voice ও SMS দুটোই টিক।

**ধাপ ৩: Studio Flow** (টেনে টেনে বানানো):

```
Trigger (Incoming Call)
  → Gather "Sales-এর জন্য 1, support-এর জন্য 2"
      → Split: 1 → Connect Call To (sales মোবাইল)
               2 → Connect Call To (support মোবাইল)
               না চাপলে → Voicemail (Record → email)
```

Publish → নম্বরের "A call comes in" = এই Flow।

**ধাপ ৪: নিয়ম**

| কাজ | না করলে |
|---|---|
| **A2P 10DLC** নিবন্ধন (আমেরিকার SMS) | SMS পৌঁছায় না, Job 87 |
| Business profile (Trust Hub), SHAKEN/STIR | Call "Spam Likely", Job 88 |
| Emergency address | নম্বর থেকে ৯১১ করলে জরিমানা |
| Voice Geographic Permissions: শুধু দরকারি দেশ ⭐ | হ্যাক হলে রাতে হাজার ডলারের বিল |
| Usage trigger: দিনে $20 হলে email | একই |

**প্রমাণ:** ৩টা call-এর video: ১, ২, কিছু না চাপা।

---

<a id="job-87"></a>

## 💼 Job 87: Twilio A2P SMS campaign পাস করানো

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freepbx/) | $65 | 🔵 তালিকায় ছিল | ⭐ | Server লাগে না |

**A2P 10DLC** = আমেরিকায় software থেকে SMS পাঠাতে ব্যবসা ও কাজের ধরন নিবন্ধন। দুই ভাগ: **Brand** (কে), **Campaign** (কী পাঠাবে)।

**ধাপ ১: ব্যর্থতার code পড়ুন:** Console → Messaging → Regulatory Compliance → Campaigns → Error।

| Code | মানে | কী ঠিক করবেন |
|---|---|---|
| 30886 | বর্ণনা অস্পষ্ট | কে, কাকে, কেন, এক প্যারায় |
| 30892 | `bit.ly`-র মতো link | নিজের domain-এর link |
| 30893 | নমুনা message মেলে না | আসল message দিন, ব্যবসার নাম ও `Reply STOP` সহ |
| 30909 | মানুষ কীভাবে রাজি হলো বোঝা যায় না | Form-এর link ও screenshot |
| 30924, 30925 | Form-এ সম্মতির লেখা নেই, বা টিক আগে থেকে দেওয়া | নিচের ধাপ ২ |
| 30883, 30884, 30885 | বিষয়বস্তুই নিষিদ্ধ | ঠিক হয় না, client-কে সোজা বলুন |

**ধাপ ২: website-এর form, ৯০% সমস্যার সমাধান**

```html
<label><input type="checkbox" name="sms_ok">
I agree to receive appointment reminders by SMS from Green Dental.
Message frequency varies. Message and data rates may apply.
Reply STOP to opt out, HELP for help. <a href="/privacy">Privacy</a> <a href="/terms">Terms</a></label>
```

| নিয়ম | |
|---|---|
| Checkbox **খালি** থাকবে (`checked` নয়) | |
| `required` নয় | SMS-এ রাজি না হলেও form জমা হবে |
| Privacy page-এ লেখা থাকবে | "Mobile numbers are not shared with third parties for marketing" |

**ধাপ ৩: Message flow-তে লিখুন** (উদাহরণ):

> *Customers opt in on https://example.com/book by ticking an unchecked box next to the phone field. The text next to the box names the business, explains the message type, and includes STOP and HELP instructions. Screenshot: https://example.com/optin.png*

**ধাপ ৪: Resubmit।** আবার জমা দেওয়ার সীমা নেই, vetting-এর ফি একবারই। ফল আসতে কয়েক দিন লাগে, তাই milestone রাখুন "submit" আর "approved" আলাদা।

⚠️ "১০০% approval" কথা দেবেন না। সিদ্ধান্ত carrier-এর। মিথ্যা website বা মিথ্যা ব্যবসা বানিয়ে পাস করাবেন না।

---

<a id="job-88"></a>

## 💼 Job 88: Sales নম্বর "Spam Likely" দেখায়

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freepbx/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐⭐ | Client-এর 3CX + Twilio |

**কেন "Spam Likely" দেখায়?** AT&T, T-Mobile আর Verizon তিনটা আলাদা কোম্পানির হিসাব দেখে: নতুন নম্বর, একদিনে অনেক call, ছোট ছোট কথা, মানুষের report।

**ধাপ ১: কোথায় দেখাচ্ছে মাপুন:** তিন network-এর একটা করে আসল মোবাইলে call, screenshot।

**ধাপ ২: নিবন্ধন**

| কোথায় | কী হয় |
|---|---|
| [freecallerregistry.com](https://freecallerregistry.com) | এক form-এ তিনটা analytics কোম্পানিতে যায়, বিনা মূল্যে |
| Twilio Trust Hub → Business Profile → **SHAKEN/STIR** | Call-এ "A" সই |
| CNAM | নামের জায়গায় কোম্পানির নাম |
| Voice Integrity / Branded Calling | Twilio-র বাড়তি সেবা |

**ধাপ ৩: ব্যবহার বদলানো** ⭐ নিবন্ধন একা কাজ করে না:

- প্রতি নম্বরে দিনে ১০০-র কম call।
- না ধরলে voicemail রাখুন, চুপচাপ কেটে দেওয়া নয়।
- Callback করলে সত্যি কেউ ধরে।
- একই মানুষকে দিনে ৫ বার নয়।

**ধাপ ৪: 3CX-এ:** SIP Trunk → Caller ID: নিজের কেনা নম্বর, `+1...` format। CDR → Reports থেকে প্রতি নম্বরে দিনে কত call দেখুন।

**ধাপ ৫:** ৭ থেকে ১৪ দিন পর আবার তিন ফোনে মাপুন। কতদিনে উঠবে কেউ নিশ্চিত বলতে পারে না, এটা আগেই লিখুন।

🚩 নম্বর জ্বলে গেলে ফেলে নতুন নম্বর কেনা, বারবার: এটা সমাধান নয়, ধরন ধরা পড়ে।

---

<a id="job-89"></a>

## 💼 Job 89: RingCentral IVR ও auto-receptionist

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freepbx/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐ | Server লাগে না |

**ধাপ ১: কাগজে আঁকুন, client-এর সই নিন।** তারপর click:

| RingCentral Admin Portal | কী |
|---|---|
| Users → Add | প্রতিজনের extension |
| Phone System → Groups → **Call Queues** | Sales: ৩ জন, একসাথে বাজবে |
| Phone System → Auto-Receptionist → **IVR Menus** | Prompt, key 1 → Sales queue, key 2 → Support, 0 → Operator |
| Company Hours, Holidays | কখন খোলা |
| After hours → | Voicemail, email সহ |
| Phone Numbers → Main | এই IVR |

**ধাপ ২: prompt:** লেখা থেকে কণ্ঠ, বা client নিজে record। ১৫ সেকেন্ডের কম রাখুন।

**ধাপ ৩: ঝামেলার জায়গা**

| সমস্যা | কারণ |
|---|---|
| Queue-তে call যায়, কেউ শোনে না | User-এর "Accept queue calls" বন্ধ |
| রাতেও ফোন বাজে | IVR নয়, user-এর নিজের hours আলাদা |
| SMS যায় না | TCR/A2P নিবন্ধন বাকি (Job 87) |

**প্রমাণ:** ৬টা পথের test table: পথ, ফল, ✅।

---

<a id="job-90"></a>

## 💼 Job 90: Microsoft Teams-এ নিজের SIP line

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/voip/provide-microsoft-tenant-with-microsoft) | $20/ঘণ্টা | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB, public IP, domain, TLS |

Microsoft Teams-এ নিজের SIP line = **Direct Routing**। মাঝে লাগে SBC।

```
Provider ─ SIP ─► Asterisk/SBC (sbc.example.com) ─ TLS 5061 + SRTP ─► Microsoft Teams
```

⭐ Microsoft শুধু **certified SBC**-কে support দেয় (AudioCodes, Ribbon, Oracle…)। Asterisk দিয়ে চলে, কিন্তু সমস্যা হলে Microsoft সাহায্য করবে না। এটা লিখে client-কে জানান।

**যা যা লাগে**

| জিনিস | কেন |
|---|---|
| Domain, Microsoft 365-এ যাচাই করা (`.onmicrosoft.com` নয়) | SBC-র নাম |
| Public CA certificate, CN/SAN = `sbc.example.com` | Self-signed চলে না |
| **Teams Phone** licence প্রতি user-এ | না হলে dialpad নেই |

**ধাপ ১: Microsoft দিক** (PowerShell):

```powershell
Connect-MicrosoftTeams
New-CsOnlinePSTNGateway -Fqdn sbc.example.com -SipSignalingPort 5061 -MaxConcurrentSessions 20 -Enabled $true
Set-CsOnlinePstnUsage -Identity Global -Usage @{Add="Main"}
New-CsOnlineVoiceRoute -Identity "Main" -NumberPattern ".*" -OnlinePstnGatewayList sbc.example.com -OnlinePstnUsages "Main"
New-CsOnlineVoiceRoutingPolicy "Main" -OnlinePstnUsages "Main"
Set-CsPhoneNumberAssignment -Identity rahim@example.com -PhoneNumber +12025550100 -PhoneNumberType DirectRouting
Grant-CsOnlineVoiceRoutingPolicy -Identity rahim@example.com -PolicyName "Main"
```

| Command | সহজ কথা |
|---|---|
| `New-CsOnlinePSTNGateway` | "এই আমার SBC" |
| `VoiceRoute` | "এই ধরনের নম্বর ওদিকে পাঠাও" |
| `Set-CsPhoneNumberAssignment` | "Rahim-এর নম্বর এটা" |

**ধাপ ২: Asterisk দিক** (`pjsip.conf`):

```ini
[teams-tls]
type=transport
protocol=tls
bind=0.0.0.0:5061
cert_file=/etc/asterisk/keys/fullchain.pem
priv_key_file=/etc/asterisk/keys/privkey.pem
method=tlsv1_2
external_signaling_address=sbc.example.com
external_media_address=203.0.113.5
ms_signaling_address=sbc.example.com

[teams](!)
type=endpoint
transport=teams-tls
context=from-teams
disallow=all
allow=ulaw,alaw
media_encryption=sdes
direct_media=no
rtp_symmetric=yes

[teams1](teams)
aors=teams1
[teams1]
type=aor
contact=sip:sip.pstnhub.microsoft.com:5061;transport=tls
qualify_frequency=60
[teams1]
type=identify
endpoint=teams1
match=52.112.0.0/14
match=52.120.0.0/14
```

⭐ `ms_signaling_address`: Microsoft চায় Contact-এ IP নয়, **নাম**। না দিলে `403`। একইভাবে `sip2` ও `sip3.pstnhub.microsoft.com`-এর আরও দুটো AOR দিন।

**ধাপ ৩: firewall:** 5061 TCP শুধু ওই দুই range, media UDP `3478-3481` ও `49152-53247`।

**ধাপ ৪: দেখুন:** Teams admin center → Voice → Direct Routing: SBC **Active**, OPTIONS status সবুজ। ১৫ মিনিট লাগতে পারে।

| সমস্যা | কারণ |
|---|---|
| OPTIONS আসে, আমাদেরটার উত্তর নেই | Contact বা certificate-এর নাম |
| `403` | FQDN tenant-এ নেই |
| শব্দ নেই | SRTP বা media port |

আসল Teams tenant-এ এটা চালিয়ে দেখিনি; নিজের trial tenant-এ আগে করুন।

---

## ✅ Checkpoint

- [ ] A2P-এর Brand ও Campaign-এর পার্থক্য জানি
- [ ] Opt-in checkbox-এর ৩ নিয়ম জানি
- [ ] "Spam Likely" কেন হয়, কী কথা দেওয়া যায় না জানি
- [ ] Teams-এ Contact-এ নাম কেন লাগে জানি

## 🧪 Practice

Twilio trial-এ Studio Flow বানান। তারপর নকল দোকানের জন্য একটা opt-in form আর ৩টা নমুনা SMS লিখুন, Job 87-এর table দিয়ে নিজেই যাচাই করুন।

---

[⬅ পূর্ববর্তী: তৈরি AI platform](15-hosted-ai.md) | [Course home](README.md) | [পরবর্তী: SBC ➡](17-sbc-freeswitch-webrtc.md)
