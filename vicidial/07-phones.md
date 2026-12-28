# Module 07: ফোন: softphone, PJSIP ও webphone

[⬅ পূর্ববর্তী: User](06-users-and-groups.md) | [Course home](README.md) | [পরবর্তী: Carrier ও dialplan ➡](08-carrier-and-dialplan.md)

**Level:** Beginner · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![একটা phone entry-র তিন পরিচয়](images/phone-entry.svg)

## 7.1 Agent কোন ফোনে কথা বলবেন?

| ধরন | উদাহরণ | ভালো | খারাপ |
|---|---|---|---|
| **Softphone** | MicroSIP, Zoiper, Linphone | বিনা মূল্যে, শেখা সহজ | প্রতি PC-তে install |
| **Webphone** | ViciPhone (browser-এর ভেতরে) | কিছু install নেই, দূরের agent-এর জন্য সেরা | SSL লাগবে ([Module 32](32-ssl-and-webphone.md)) |
| **Desk phone** | Yealink, Grandstream | শব্দ ভালো | দাম |

শেখার জন্য softphone দিয়ে শুরু করুন। শব্দের মান আসলে নির্ভর করে **তারওয়ালা internet আর ভালো headset**-এর উপর, Wi-Fi আর laptop-এর mic-এর উপর নয়।

## 7.2 একটা phone-এ তিনটা password? না, দুটো

**Admin → Phones → Add A New Phone**

| ঘর | উদাহরণ | কে ব্যবহার করে |
|---|---|---|
| **Phone Extension** | `cc101` | Asterisk, softphone-এর username |
| **Dial Plan Number** | `101` | এই নম্বর টিপলে ফোনটা বাজে |
| **Voicemail Box** | `101` | |
| **Outbound CallerID** | আপনার নম্বর | |
| **Server IP** | তালিকা থেকে | কোন server-এর ফোন |
| **Agent Screen Login** | `cc101` | Agent পাতায় "Phone Login" |
| **Login Password** | `Web7kPass2026` | Agent পাতায় "Phone Password" |
| **Registration Password** | `Sip9xReg2026Qz` | ⭐ **Softphone-এ বসে এটা** |
| **Client Protocol** | `PJSIP` | ViciBox 13-তে এটাই |
| **Active** | Y | |

⭐ সবচেয়ে সাধারণ ভুল: softphone-এ **Login Password** দেওয়া। ফল: `401 Unauthorized` বা registration failed। Softphone চায় **Registration Password** (সর্বোচ্চ ২০ অক্ষর)।

⚠️ Dial Plan Number-এ কিছু সংখ্যা নিষেধ (`8159` থেকে `8169`, `8300`-এর ঘর ইত্যাদি VICIdial নিজে ব্যবহার করে)। তিন সংখ্যার `101`, `102` নিরাপদ।

## 7.3 Softphone বসানো (MicroSIP বা Linphone)

Phone entry-র পর **এক মিনিট** অপেক্ষা করুন, তারপর:

| ঘর | মান |
|---|---|
| SIP server / Domain | VICIdial server-এর IP |
| Username, Login | `cc101` |
| Password | Registration Password |
| Transport | UDP |
| Codec | PCMU (`ulaw`) বা PCMA (`alaw`) |
| Auto answer | ⭐ চালু রাখলে সকালে login-এর call নিজে ধরবে |

Asterisk-এর দিক থেকে দেখা:

```bash
asterisk -rx 'pjsip show endpoints'
asterisk -rx 'pjsip show contacts'
```

| দেখলেন | মানে |
|---|---|
| `Not in use`, contact আছে | ✅ Register হয়েছে |
| `Unavailable` | Phone entry আছে, softphone পৌঁছায়নি |
| নামই নেই | config এখনো লেখা হয়নি, বা Protocol ভুল, বা Active: N |

chan_sip ব্যবহার করা পুরনো server-এ command `sip show peers`।

## 7.4 তবু register হচ্ছে না?

ক্রমে ক্রমে:

1. এক মিনিট হয়েছে? `ls -l /etc/asterisk/pjsip-vicidial.conf`-এর সময় দেখুন।
2. `grep -A6 cc101 /etc/asterisk/pjsip_wizard-vicidial.conf` দিয়ে দেখুন password যা ভাবছেন তাই কিনা।
3. Firewall: `VB-firewall` আপনার IP আটকায়নি তো?
4. দেখুন packet আদৌ আসে কিনা:

```bash
sngrep port 5060
```

কোনো `REGISTER` না দেখলে সমস্যা network বা firewall-এ। `REGISTER` আর `401` বারবার দেখলে password ভুল (একবার `401` স্বাভাবিক)।

5. Asterisk-এর ভেতরে: `asterisk -rx 'pjsip set logger on'`, শেষে `off`।

## 7.5 একসাথে অনেক ফোন

- **Copy an Existing Phone**।
- `/vicidial/admin_phones_bulk_insert.php` দিয়ে একবারে অনেক।
- API-র `add_phone` ([Module 26](26-non-agent-api.md))।

⚠️ Bulk-এ "password = extension" দেওয়ার লোভ সামলান। Internet-এর robot প্রতি মিনিটে `101/101`, `102/102` চেষ্টা করে, আর ঢুকতে পারলে রাতারাতি বিদেশি নম্বরে হাজার ডলারের call করে।

## 7.6 Template আর Conf Override

সব ফোনে একই বাড়তি setting চাইলে **Admin → Templates**-এ একবার লিখে phone-এর **Template ID**-তে বেছে দিন। এক ফোনের জন্য আলাদা কিছু চাইলে **Conf Override**। তবে override দিলে VICIdial ওই ফোনের পুরো account আপনার লেখা থেকেই নেয়, তাই ভুল লিখলে ফোন আর উঠবে না। সাধারণত template-ই ভালো।

## 7.7 দূরের agent

| পথ | কেমন |
|---|---|
| Webphone (HTTPS + WSS) | ⭐ সবচেয়ে সহজ ও নিরাপদ |
| Softphone + VPN | ভালো, তবে প্রতি PC-তে VPN |
| Softphone সরাসরি internet-এ | Firewall-এ শুধু ওই IP খোলা, না হলে নয় |
| Agent-এর মোবাইল (Remote Agent) | Internet খারাপ হলে, প্রতি call-এ খরচ দ্বিগুণ |

## ✅ Checkpoint

- [ ] Login Password আর Registration Password-এর পার্থক্য জানি
- [ ] দুটো command দিয়ে ফোন register হয়েছে কিনা দেখতে পারি
- [ ] `sngrep`-এ `REGISTER` না দেখলে কোথায় খুঁজব জানি

## 🧪 Practice

`cc101` আর `cc102` বানান, দুটো softphone (PC আর মোবাইল) register করুন। একটা থেকে `102` টিপে অন্যটায় কথা বলুন। তারপর ইচ্ছা করে `cc102`-এর password ভুল দিয়ে `sngrep`-এ `401` দেখুন।

---

[⬅ পূর্ববর্তী: User](06-users-and-groups.md) | [Course home](README.md) | [পরবর্তী: Carrier ও dialplan ➡](08-carrier-and-dialplan.md)
