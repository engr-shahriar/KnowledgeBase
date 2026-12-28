# Module 05: SIP trunk, নম্বর ও ফোন জোড়া (Job 11-18)

[⬅ পূর্ববর্তী: উদ্ধার ও মেরামত](04-rescue-and-repair.md) | [Course home](README.md) | [পরবর্তী: PBX বানানো ও দেখাশোনা ➡](06-pbx-build.md)

**Level:** Beginner · **সময়:** ৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Trunk-এর তিন ধরন](images/trunk-types.svg)

## 5.0 আগে জানুন: তিন ধরনের trunk ⭐

| ধরন | কীভাবে চেনে | কখন |
|---|---|---|
| **Register** | আপনি username/password দিয়ে নিজে হাজিরা দেন | বাসা, অফিস, IP বদলায় |
| **IP trunk** | আপনার public IP চেনে, password নেই | Airtel, Jio, wholesale |
| **Credential + IP** | প্রতি call-এ password চায়, আর নিজের IP থেকে পাঠায় | Twilio, Telnyx |

তিনটারই পরীক্ষা করা config: [`labs/pjsip-trunks.conf`](labs/pjsip-trunks.conf)।

⭐ **নম্বরের format:** বেশিরভাগ provider চায় **E.164**: `+` তারপর দেশের code, তারপর নম্বর। যেমন `+8801711000000`।

---

<a id="job-11"></a>

## 💼 Job 11: SignalWire SIP account softphone-এ বসানো

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/asterisk/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐ | Server লাগে না |

**এটা server ছাড়াই ৩০ মিনিটের কাজ।** SignalWire-এর Dashboard → SIP → Endpoints থেকে চারটা জিনিস নিন:

| Softphone-এর ঘর | কী বসাবেন |
|---|---|
| Username / Authorization user | SIP endpoint-এর নাম |
| Password | Endpoint-এর password |
| Domain / Server | `yourspace-xxxx.sip.signalwire.com` (dashboard-এ যেমন লেখা) |
| Transport | TLS, না হলে TCP |

**ধাপ ১:** Linphone → Use SIP account → উপরের চারটা → "Registered" সবুজ।

**ধাপ ২: inbound:** Phone Numbers → নম্বর → **Accept Incoming: Voice Calls** → Handle using: **SIP Endpoint** → আপনার endpoint।

**ধাপ ৩: fax।** ⚠️ Client fax-ও চেয়েছে। **Softphone fax নিতে পারে না।** সত্যি কথাটা আগেই বলুন: নম্বরটা একই সময়ে হয় voice, নয় fax হিসেবে ধরে। সহজ সমাধান দুটো নম্বর: একটা voice, একটা fax যেটা PDF হয়ে email-এ যাবে।

**Register না হলে:** domain-এ ভুল (সবচেয়ে বেশি), তারপর password, তারপর transport।

**প্রমাণ:** inbound ও outbound call-এর screenshot, আর একটা পরীক্ষামূলক fax।

---

<a id="job-12"></a>

## 💼 Job 12: Australian নম্বর দিয়ে মোবাইলে call ও SMS

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/sip/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐ | Server লাগে না, বা 1 vCPU VPS |

**ধাপ ১: পরিষ্কার করে জিজ্ঞেস করুন:** নিজের **চালু** মোবাইল নম্বর রাখতে চান, নাকি নতুন VoIP নম্বর?

| চাওয়া | কী সম্ভব |
|---|---|
| নতুন Australian নম্বর | VoIP provider থেকে কিনুন। "Mobile" (`+614`) নম্বরে SMS হয়, landline নম্বরে প্রায়ই হয় না |
| নিজের SIM-এর নম্বর | ওই নম্বর **port** করতে হয়, বা মোবাইলে call forward |

**ধাপ ২: provider বাছুন** যেখানে একই নম্বরে voice **আর** SMS দুটোই আছে। কেনার আগে নম্বরের পাশে Voice, SMS দুটো চিহ্ন দেখুন। Australia-তে নম্বর কিনতে পরিচয়পত্র ও ঠিকানা লাগে, আগে জানান।

**ধাপ ৩: মোবাইলে:** provider-এর নিজের app থাকলে সেটা (SMS সহ চলে), না হলে Linphone (voice) + SMS email-এ।

**ধাপ ৪:** E.164: Australia-র ভেতরের `0412 345 678` হয় `+61412345678` (প্রথম `0` বাদ)।

**প্রমাণ:** Australia-র একটা আসল মোবাইলে call ও SMS, দুই দিকেই।

---

<a id="job-13"></a>

## 💼 Job 13: ২০+ channel outbound trunk, বাইরে transfer সহ

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/sip/) | $2,000 | 🔵 তালিকায় ছিল | ⭐⭐⭐ | 2 vCPU, 4 GB VPS |

⚠️ **আগে আইন:** এই ধরনের post-এ cold calling থাকে। [Module 02](02-before-you-start.md)-এর প্রশ্ন করুন: অনুমতি আছে? নম্বরগুলো নিজের? না হলে নেবেন না।

**"External SIP transfer" কী?** Agent কথা বলার মাঝে গ্রাহককে বাইরের আরেকটা নম্বরে পাঠায়। তখন এক কথায় **২টা channel** লাগে (একটা আসা, একটা যাওয়া)। তাই ২০ জনের কথা + ১০টা transfer = ৩০ channel কিনতে হবে।

**ধাপ ১: trunk** (credential ধরন), `pjsip-trunks.conf`-এর ৩ নম্বর।

**ধাপ ২: channel সীমা নিজের দিকেও দিন**, যাতে বিল হাতের বাইরে না যায়:

```ini
[outbound]
exten => _+X.,1,Set(GROUP()=out)
 same => n,GotoIf($[${GROUP_COUNT(out)} > 20]?full)
 same => n,Set(CALLERID(num)=+12025550100)
 same => n,Dial(PJSIP/${EXTEN}@twilio,45,T)
 same => n,Hangup()
 same => n(full),Playback(all-circuits-busy-now)
 same => n,Hangup(34)
```

| অংশ | মানে |
|---|---|
| `GROUP()=out` | এই call-এর গায়ে "out" লেবেল |
| `GROUP_COUNT(out)` | এখন কয়টা call-এ এই লেবেল |
| `T` | যে call করেছে (agent) সে `#` চেপে transfer করতে পারবে |
| `34` | "সব line ব্যস্ত" |

**ধাপ ৩: transfer**, `features.conf`:

```ini
[featuremap]
blindxfer => #1
atxfer => *2
```

`blindxfer` = সোজা পাঠিয়ে দাও, `atxfer` = আগে কথা বলে নাও। Dialplan-এ `TRANSFER_CONTEXT` দিয়ে কোথায় কোথায় transfer করা যাবে সীমা দিন:

```ini
 same => n,Set(__TRANSFER_CONTEXT=allowed-transfer)
[allowed-transfer]
exten => _+1NXXNXXXXXX,1,Dial(PJSIP/${EXTEN}@twilio,45)
```

⭐ এতে কেউ দামি বিদেশি নম্বরে পাঠাতে পারবে না।

**ধাপ ৪: ২০ channel সত্যি চলে?** SIPp দিয়ে নিজের দুই server-এর মাঝে ([Asterisk Module 31](../asterisk/31-sipp-load-testing.md)), provider-এর উপর নয়।

**প্রমাণ:** ৫টা একসাথে আসল call, transfer সহ, আর `core show channels count`।

---

<a id="job-14"></a>

## 💼 Job 14: জাপানে router-এর পেছনে Fritzbox-এ SIP

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/voip/) | $55 | 🔵 তালিকায় ছিল | ⭐ | Server লাগে না |

**বাধা:** জাপানের KDDI router (BL1000HW) সামনে, Fritzbox পেছনে। অর্থাৎ **double NAT**।

**ধাপ ১:** Fritzbox-এ Internet access → "Existing connection via LAN" (IP client নয়, নিজের network রাখতে চাইলে router হিসেবে)।

**ধাপ ২:** Telephony → Telephone Numbers → New number → **Other provider**:

| ঘর | মান |
|---|---|
| Telephone number / username | SIP account |
| Registrar | Provider-এর domain |
| Proxy | থাকলে |

**ধাপ ৩: NAT খোলা রাখা:** একই জায়গায় **Keep port forwarding of the internet router active for telephony** চালু করুন, ৩০ সেকেন্ড। মানে প্রতি ৩০ সেকেন্ডে একটা টোকা।

**ধাপ ৪:** তবুও one-way audio হলে KDDI router-এ SIP ALG বন্ধ করুন, বা Fritzbox-কে DMZ-তে দিন।

Menu-র নাম FRITZ!OS version-এ একটু আলাদা হতে পারে।

**প্রমাণ:** Telephony page-এ সবুজ বাতি, দুই দিকের call, আর ১ ঘণ্টা পরেও inbound আসে।

---

<a id="job-15"></a>

## 💼 Job 15: Voipline থেকে IVR ও মোবাইলে call

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freeswitch/) | $120 | 🔵 তালিকায় ছিল | ⭐⭐ | 1 vCPU, 2 GB VPS |

**Client চায়:** Voipline.net.au-তে আসা call আগে ছোট AI কণ্ঠের intro ও music শুনবে, তারপর Australian মোবাইলে যাবে।

**ধাপ ১: intro বানানো।** যেকোনো TTS থেকে wav নিন, music মেশান:

```bash
ffmpeg -i voice.wav -i music.mp3 -filter_complex "[1:a]volume=0.15[m];[0:a][m]amix=inputs=2:duration=first" -ar 8000 -ac 1 -c:a pcm_s16le intro.wav
cp intro.wav /var/lib/asterisk/sounds/en/custom/
```

| অংশ | মানে |
|---|---|
| `volume=0.15` | Music ১৫%-এ, যাতে কথা ঢেকে না যায় |
| `amix` | দুটো একসাথে মেশাও |
| `duration=first` | কথা শেষ হলেই শেষ |
| `-ar 8000 -ac 1` | ফোনের মান: 8 kHz, mono |

⚠️ Music-এর licence আছে কি না client-কে জিজ্ঞেস করুন।

**ধাপ ২: dialplan**

```ini
[from-voipline]
exten => _X.,1,Answer(500)
 same => n,Playback(custom/intro)
 same => n,Dial(PJSIP/+61412345678@trunk&PJSIP/+61498765432@trunk,30,mU(human-check))
 same => n,VoiceMail(1001@default,u)
 same => n,Hangup()
```

| অংশ | মানে |
|---|---|
| `&` | দুটো মোবাইল একসাথে বাজবে, যে আগে ধরে |
| `m` | Ring-এর বদলে music শোনাও |
| `U(human-check)` | ⭐ মোবাইল ধরলে "১ চাপুন" বলে। না হলে মোবাইলের voicemail call গিলে ফেলে |

`human-check` তৈরি আছে [`jobs-dialplan.conf`](labs/jobs-dialplan.conf)-এ।

**প্রমাণ:** (ক) ধরলে কথা হয়, (খ) কেউ না ধরলে voicemail email-এ আসে।

---

<a id="job-16"></a>

## 💼 Job 16: SIP trunk-এ call forward ঠিক করা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/technology-programming/mobile-app-development/sip-trunk-configure-help-for-call-forward-4377225) | $100 | ⚪ শেষ | ⭐⭐ | Client-এর Asterisk |

**ধাপ ১: audit, আগে শুধু পড়া**

```bash
asterisk -rx 'dialplan show from-trunk'
asterisk -rx 'pjsip show endpoint mytrunk' | grep -iE 'context|callerid|from_user|send_pai|trust'
```

**ধাপ ২: forward ব্যর্থ হওয়ার কারণ**

| `NoOp(${DIALSTATUS} ${HANGUPCAUSE})`-এ যা দেখায় | কারণ | সমাধান |
|---|---|---|
| `CHANUNAVAIL 21` | Provider অচেনা caller ID মানে না | নিজের কেনা নম্বর caller ID হিসেবে দিন |
| `CONGESTION 34` | Channel শেষ (forward-এ ২টা লাগে!) | Channel বাড়ান |
| ধরে কিন্তু শব্দ নেই | `direct_media=yes` | `no` |
| ঘুরে ঘুরে নিজের কাছেই আসে | Loop | নিচের `FORWARDED` চিহ্ন |

**ধাপ ৩: ব্যবহারকারী নিজে forward চালু/বন্ধ করবে**

```ini
exten => _*72X.,1,Set(FWD=${FILTER(0-9+,${EXTEN:3})})
 same => n,GotoIf($[${REGEX("^01[3-9][0-9]{8}$" ${FWD})}]?ok)
 same => n,Playback(invalid)
 same => n,Hangup()
 same => n(ok),Set(DB(cfw/${CALLERID(num)})=${FWD})
```

| অংশ | মানে |
|---|---|
| `*7201711000000` | `*72` = forward চালু, বাকিটা নম্বর |
| `${EXTEN:3}` | প্রথম ৩ অক্ষর (`*72`) বাদ দাও |
| `FILTER(0-9+,...)` | সংখ্যা ছাড়া সব ফেলে দাও |
| `REGEX(...)` | ⭐ শুধু বাংলাদেশি মোবাইল। নইলে কেউ দামি বিদেশি নম্বরে forward করে রাখবে |
| `DB(cfw/...)` | AstDB-তে লেখা, restart-এও থাকে |

পুরোটা (`*73` দিয়ে বন্ধ, loop আটকানো সহ) [`jobs-dialplan.conf`](labs/jobs-dialplan.conf)-এর `[forward-codes]` ও `[with-forward]`-এ।

**প্রমাণ:** `*72` চালু → call মোবাইলে যায়; `*73` → আবার desk-এ বাজে।

---

<a id="job-17"></a>

## 💼 Job 17: VirtualBox-এ FreePBX, Voipfone trunk সহ

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/business/consulting/setup-asterisk-or-freepbx-on-virtualbox-and-configure-with-v-1097987) | লেখা নেই | ⚪ শেষ | ⭐ | Client-এর PC-তে VM |

**ধাপ ১: VM:** VirtualBox → New → Debian 12 (64-bit), 2 CPU, 4 GB RAM, 40 GB disk, Network: **Bridged Adapter**।

**ধাপ ২: FreePBX 17** (Debian 12-এর উপর official script):

```bash
wget https://github.com/FreePBX/sng_freepbx_debian_install/raw/master/sng_freepbx_debian_install.sh -O /tmp/sng.sh
less /tmp/sng.sh
bash /tmp/sng.sh
```

`less` দিয়ে আগে চোখ বুলান: root হিসেবে অচেনা script চালানোর আগে এটা অভ্যাস করুন। Log: `/var/log/pbx/freepbx17-install.log`।

**ধাপ ৩: Voipfone trunk** (register ধরন): Connectivity → Trunks → Add → **PJSIP**

| ঘর | মান |
|---|---|
| Outbound CallerID | আপনার Voipfone নম্বর |
| Username / Secret | Voipfone account |
| SIP Server | Voipfone-এর control panel-এ লেখা server |
| Authentication: Outbound, Registration: Send | |

**ধাপ ৪:** Inbound Route: DID → Extension 1001। Outbound Route: pattern `0XXXXXXXXXX` → এই trunk।

**ধাপ ৫: VM নিজে চালু হোক:** VirtualBox-এ VM-এর উপর right click → Create Autostart। PC sleep হলে ফোনও বন্ধ, client-কে এটা জানান।

**প্রমাণ:** Reports → Asterisk Info → Registries-এ `Registered`।

---

<a id="job-18"></a>

## 💼 Job 18: Airtel trunk-এ ভারতের নম্বরে call যায় না

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/fix-freeswitch-airtel-outbound-calls) | $2/ঘণ্টা | ⚪ শেষ | ⭐⭐⭐ | Airtel-এর দেওয়া IP-তে server |

Airtel, Jio-র মতো provider **IP trunk** দেয়: আলাদা তার বা VPN, register নেই, আর format-এ খুব কড়া।

**ধাপ ১: provider-এর চিঠিটা চান।** সেখানে থাকে: ওদের SBC IP, আপনার IP, pilot number, channel সংখ্যা, codec।

**ধাপ ২: পথ আছে?**

```bash
ip route get 10.5.6.7
ping -c3 10.5.6.7
```

`ip route get` বলে দেয় ওই IP-তে যেতে কোন network card ব্যবহার হবে। ভুল card দেখালে route যোগ করুন।

**ধাপ ৩: একটা ব্যর্থ call ধরুন** (`sngrep`), আর উত্তরের code দেখুন:

| Code | সাধারণ কারণ |
|---|---|
| `403` | From-এ pilot number নেই, বা অন্য IP থেকে গেছে |
| `404`, `484` | নম্বরের format: `0` লাগবে, না `+91`, না শুধু ১০ সংখ্যা? |
| `488` | Codec: শুধু `alaw` দিন |
| কিছুই না | Route বা ওদের firewall |

**ধাপ ৪: FreeSWITCH gateway** (`conf/sip_profiles/external/airtel.xml`):

```xml
<gateway name="airtel">
  <param name="proxy" value="10.5.6.7"/>
  <param name="register" value="false"/>
  <param name="from-user" value="8045XXXXXX"/>
  <param name="from-domain" value="10.5.6.7"/>
  <param name="caller-id-in-from" value="false"/>
</gateway>
```

| Param | মানে |
|---|---|
| `register=false` | IP trunk, হাজিরা নেই |
| `from-user` | Pilot number |
| `caller-id-in-from=false` | From-এ সবসময় pilot, extension-এর নম্বর নয় ⭐ |

```bash
fs_cli -x 'sofia profile external rescan'
fs_cli -x 'sofia status gateway airtel'
fs_cli -x 'originate sofia/gateway/airtel/9876543210 &echo'
```

**Asterisk বা VICIdial হলে:** `pjsip-trunks.conf`-এর ২ নম্বর ধরন, সাথে `from_user=<pilot>`। VICIdial-এ Admin → Carriers (Job 44-এর মতো)।

⚠️ ভারতে বাণিজ্যিক call-এ TRAI-এর নিয়ম (DLT নিবন্ধন, 140/160 সিরিজ) আছে। নিবন্ধন client-এর কাজ।

**প্রমাণ:** এক Airtel, এক Jio, এক landline নম্বরে সফল call।

---

## ✅ Checkpoint

- [ ] তিন ধরনের trunk চিনি, কোনটা কখন জানি
- [ ] নম্বর E.164-এ লিখতে পারি
- [ ] SIP code দেখে কারণ বলতে পারি
- [ ] Forward-এ কেন ২টা channel লাগে বুঝি

## 🧪 Practice

দুটো VM নিন। একটাকে "provider" বানিয়ে অন্যটার সাথে (ক) register trunk, (খ) IP trunk করুন। তারপর `*72` দিয়ে forward পরীক্ষা করুন।

---

[⬅ পূর্ববর্তী: উদ্ধার ও মেরামত](04-rescue-and-repair.md) | [Course home](README.md) | [পরবর্তী: PBX বানানো ও দেখাশোনা ➡](06-pbx-build.md)
