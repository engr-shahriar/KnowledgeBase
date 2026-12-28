# Module 12: GSM gateway: SIM দিয়ে call (Job 64-66)

[⬅ পূর্ববর্তী: VICIdial-এর উপর software](11-vicidial-integration.md) | [Course home](README.md) | [পরবর্তী: Software জোড়া ➡](13-crm-and-software.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![GSM gateway কীভাবে জোড়ে](images/gsm-gateway.svg)

## 12.0 ⚠️ আগে এটা পড়ুন, বাদ দেবেন না

GSM gateway একটা বাক্স, ভেতরে ৮, ১৬ বা ৩২টা SIM। একদিকে মোবাইল network, অন্যদিকে SIP।

| ব্যবহার | বৈধ? |
|---|---|
| নিজের অফিসের কয়েকটা SIM, নিজের কর্মীর call, operator-এর নিয়ম মেনে | দেশ ও operator ভেদে সম্ভব, **লিখিত অনুমতি নিন** |
| বিদেশ থেকে internet-এ আসা call SIM দিয়ে দেশে নামানো (**SIM box**, bypass) | ❌ **অপরাধ** |

বাংলাদেশে লাইসেন্স ছাড়া VoIP নামানো টেলিযোগাযোগ আইনে শাস্তিযোগ্য। অবৈধ VoIP-এ ব্যবহার হওয়া SIM-এর জন্য BTRC চার মোবাইল operator-কে [৮.৬৮ কোটি টাকা জরিমানা](https://www.thedailystar.net/business/news/btrc-fines-four-mobile-operators-tk-868cr-over-illegal-voip-sims-4232781) করেছিল। Gateway আমদানিতেও অনুমতি লাগে।

**Client-কে যা জিজ্ঞেস করবেন:** *"Which country are the SIMs in, who do you call, and do you have written permission from the operator to use a GSM gateway?"*

🚩 এই কথা শুনলে না বলুন: "international route", "termination", "SIM rotation", "IMEI change", "SIM swap"।

আমি এই module-এর যন্ত্র হাতে পরীক্ষা করিনি। Menu-র নাম model ভেদে বদলায়।

---

<a id="job-64"></a>

## 💼 Job 64: VICIdial + ৩২ port Dinstar gateway

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/site-vicidial-dinstar-gsm-gateway) | গড় bid $95 | ⚪ শেষ | ⭐⭐ | VICIdial + অফিসে gateway |

**ধাপ ১: জোড়ার ধরন:** gateway অফিসে, VICIdial cloud-এ। মাঝখানে **VPN** (WireGuard) দিন। Gateway-র web page কখনো internet-এ খুলবেন না, default `admin/admin` সবাই জানে।

**ধাপ ২: Dinstar (UC2000 সিরিজ) web page-এ**

| কোথায় | মান |
|---|---|
| SIP Configuration → SIP Server | VICIdial-এর VPN IP, port 5060 |
| SIP Trunk / IP trunk | VICIdial-এর IP অনুমতি, register নেই |
| Port Group | কয়টা SIM এক দলে, Select mode: Ascending বা Cyclic |
| Routing → IP to Tel | Source: VICIdial → Destination: Port Group 1 |
| Service parameter | প্রতি SIM-এ দিনে সর্বোচ্চ মিনিট, operator-এর প্যাকেজ মেনে |

**ধাপ ৩: VICIdial Carrier:**

```ini
[dinstar]
type=peer
host=10.9.0.2
context=trunkinbound
disallow=all
allow=alaw
dtmfmode=rfc2833
qualify=yes
```

Dialplan: `exten => _901XXXXXXXXX,2,Dial(SIP/dinstar/${EXTEN:1},60,To)`, আর Job 44-এর মতো সামনে `call_log` line।

**ধাপ ৪: ৩২ port মানে ৩২ call।** VICIdial server-এ Max Trunks আর campaign level-এ এর বেশি চাইবেন না।

| সমস্যা | কারণ |
|---|---|
| `503` | সব SIM ব্যস্ত, বা signal নেই |
| ধরার আগেই কেটে যায় | SIM-এ টাকা বা মিনিট নেই |
| কণ্ঠ ধাতব | Signal দুর্বল: antenna সরান, −৮৫ dBm-এর চেয়ে ভালো চাই |

---

<a id="job-65"></a>

## 💼 Job 65: MagnusBilling সাথে Dinstar

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/firewall/configure-dinstar-gateway-magnus) | গড় bid $26 | ⚪ শেষ | ⭐⭐ | 2 vCPU, 4 GB, Debian |

MagnusBilling = prepaid billing panel, Asterisk-এর উপর।

⚠️ MagnusBilling 7-এর দেখাশোনা ২০২৬-এর শেষে বন্ধ। নতুন কাজে **MagnusBilling 8** নিন ([github.com/magnussolution/magnusbilling8](https://github.com/magnussolution/magnusbilling8)), ফাঁকা Debian VM-এ।

**ধাপ ১: Gateway → MagnusBilling:** Providers → Add → `office-gsm`; Trunks → Add:

| ঘর | মান |
|---|---|
| Host | Dinstar-এর VPN IP |
| Prefix / Remove prefix | gateway যেভাবে নম্বর চায় (`01...`) |
| Codec | alaw, ulaw |
| Max simultaneous | SIM-এর সংখ্যা |

**ধাপ ২: দাম:** Tariff → Plan → Rates: prefix `8801`, প্রতি মিনিট, trunk group।

**ধাপ ৩: user ও SIP account** বানান, সামান্য credit দিন, call করুন।

| পরীক্ষা | ঠিক হলে |
|---|---|
| ৬৫ সেকেন্ডের call | CDR-এ হিসাব ঠিক |
| Credit শূন্য | Call যায় না ⭐ |

⚠️ **অন্যের call বিক্রি** করতে লাইসেন্স লাগে। এই setup শুধু নিজের অফিসের খরচ মাপার জন্য বানান।

---

<a id="job-66"></a>

## 💼 Job 66: Dinstar + FreePBX + Retell AI

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/dinstar-freepbx-asterisk-retell-voice) | গড় bid $70 | ⚪ শেষ | ⭐⭐⭐ | FreePBX 2 vCPU + অফিসে gateway |

```
মোবাইল ──► Dinstar (SIM) ──► FreePBX ──► Retell AI (কথা বলে)
                                 ▲              │ "মানুষ চাই"
                                 └── extension 1001 ◄──┘
```

**ধাপ ১: Dinstar → FreePBX trunk:** Trunks → Add PJSIP: Authentication None, Registration None, SIP Server = gateway-র IP, Match (Permit) = gateway-র IP।

**ধাপ ২: FreePBX → Retell trunk:** Retell Dashboard → Phone Numbers → **Connect via SIP trunking**: নম্বর, termination URI। Retell-এর সুপারিশ TCP:

| ঘর | মান |
|---|---|
| SIP Server | `sip.retellai.com` |
| Transport | TCP (আগে Asterisk SIP Settings-এ TCP চালু করুন) |
| Codec | ulaw |

**ধাপ ৩:** Inbound Route (gateway-র DID) → Retell trunk-এর Misc Destination, নম্বরটা `+E.164`-এ, যেমন Retell-এ লিখেছেন হুবহু তেমন।

**ধাপ ৪: ফেরত:** Retell agent-এ **Transfer Call** tool: FreePBX-এর DID বা SIP address।

⭐ GSM-এর কণ্ঠ আগেই চাপা (GSM/AMR), তারপর SIP, তারপর AI। তাই বোঝায় ভুল বাড়ে। Bengali হলে ছোট ছোট প্রশ্ন দিন ("হ্যাঁ, নাকি না?")।

**প্রমাণ:** ১০টা call-এর recording ও transcript, কয়টা ঠিক।

---

## ✅ Checkpoint

- [ ] SIM box কেন অপরাধ বলতে পারি
- [ ] না বলার কথাগুলো চিনি
- [ ] VPN ছাড়া gateway internet-এ খুলব না
- [ ] `503`-এর কারণ জানি

## 🧪 Practice

যন্ত্র নেই? দ্বিতীয় Asterisk VM-কে "gateway" সাজান: IP trunk, `Dial`-এর বদলে `Playback`। VICIdial বা FreePBX থেকে call পাঠান।

---

[⬅ পূর্ববর্তী: VICIdial-এর উপর software](11-vicidial-integration.md) | [Course home](README.md) | [পরবর্তী: Software জোড়া ➡](13-crm-and-software.md)
