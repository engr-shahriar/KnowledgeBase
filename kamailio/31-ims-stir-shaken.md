# Module 31: IMS, VoLTE ও STIR/SHAKEN: operator-এর দুনিয়া

[⬅ পূর্ববর্তী: Multi-tenant](30-multitenant.md) | [Course home](README.md) | [পরবর্তী: আসল server-এ বসানো ➡](32-deploy-upgrade.md)

**Level:** Expert · **সময়:** ৪ ঘণ্টা

---

⚠️ আগে সত্যি কথা: এই module **পরিচিতি**। IMS বা STIR/SHAKEN আমাদের lab-এ চালানো হয়নি। Kamailio-র document ও source-এর উদাহরণ থেকে লেখা।

## 31.1 IMS কী

Mobile operator-এর core network, যেখান থেকে VoLTE ও VoWiFi call চলে। ভেতরে SIP-ই, তবে নিয়ম 3GPP-র।

![IMS-এর তিন CSCF](images/ims.svg)

| নাম | উপমা | কাজ | Kamailio module |
|---|---|---|---|
| **P-CSCF** | বাড়ির গেট | ফোনের প্রথম দরজা, IPsec | `ims_registrar_pcscf`, `ims_usrloc_pcscf`, `ims_ipsec_pcscf` |
| **I-CSCF** | Reception | কোন S-CSCF-এ যাবে, HSS-কে জিজ্ঞেস | `ims_icscf` |
| **S-CSCF** | আসল অফিসার | Login, service, routing | `ims_registrar_scscf`, `ims_auth`, `ims_isc` |
| **HSS** | কর্মচারীর খাতা | SIM-এর তথ্য | বাইরের: Open5GS, PyHSS |
| **PCRF / PCF** | ট্রাফিক পুলিশ | কণ্ঠের জন্য ভালো রাস্তা (QoS) | `ims_qos`, 6.0 থেকে 5G-র জন্য `ims_qos_npn` |

CSCF আর HSS কথা বলে **Diameter**-এ, SIP-এ নয়। Kamailio-তে সেটা `cdp` module।

---

## 31.2 সাধারণ SIP থেকে কী আলাদা

| সাধারণ | IMS |
|---|---|
| Username ও password | SIM-এর ভেতরের চাবি (AKA) |
| `sip:1001@lab.test` | IMPI (গোপন পরিচয়) আর IMPU (নম্বর) |
| DNS ইচ্ছামতো | `ims.mnc001.mcc001.3gppnetwork.org` |
| TLS | IPsec |
| G.711 | AMR, AMR-WB, EVS |

---

## 31.3 নিজে শিখতে চাইলে

| ধাপ | কী |
|---|---|
| ১ | Open5GS দিয়ে 4G core (docker) |
| ২ | Kamailio source-এর `misc/examples/ims/` folder: `pcscf`, `icscf`, `scscf`, DNS zone |
| ৩ | `docker_open5gs` project: পুরোটা একসাথে |
| ৪ | Programmable SIM ও SDR, বা srsRAN-এর simulator |

⚠️ নিজের SIM ও radio দিয়ে হাওয়ায় signal পাঠাতে লাইসেন্স লাগে। ঘরে shield box বা তার দিয়ে করুন।

কখন শিখবেন: Telecom operator বা private 5G কোম্পানিতে কাজ করতে চাইলে। সাধারণ VoIP-এ লাগে না।

---

## 31.4 STIR/SHAKEN: caller ID-র স্বাক্ষর

সমস্যা: যে কেউ যে কোনো নম্বর দেখিয়ে call করতে পারে। সমাধান: operator call-এ **digital স্বাক্ষর** বসায়: "এই নম্বর সত্যিই এই customer-এর।"

![STIR/SHAKEN-এর স্বাক্ষর](images/stir.svg)

| Attestation | মানে |
|---|---|
| **A** | Customer-কে চিনি, নম্বরটাও তার |
| **B** | Customer-কে চিনি, নম্বর নিশ্চিত নই |
| **C** | শুধু জানি কোথা থেকে ঢুকেছে |

স্বাক্ষর থাকে SIP-এর `Identity` header-এ, JWT আকারে। প্রধানত আমেরিকা ও কানাডায় বাধ্যতামূলক, ফ্রান্সেও একই ধরনের ব্যবস্থা আছে।

`secsipid` module দিয়ে:

```cfg
loadmodule "secsipid.so"
```

```cfg
# বাইরে যাওয়ার সময় স্বাক্ষর
secsipid_add_identity("$fU", "$rU", "A", "", "https://certs.example.com/sti.pem", "/etc/kamailio/sti/key.pem");
```

```cfg
# ভেতরে আসার সময় যাচাই
if (is_present_hf("Identity")) {
    if (secsipid_check_identity("")) append_hf("X-Verstat: TN-Validation-Passed\r\n");
    else append_hf("X-Verstat: TN-Validation-Failed\r\n");
}
```

| আগে লাগবে | |
|---|---|
| নম্বর E.164-এ | `+` ছাড়া, শুধু অঙ্ক |
| Server-এর ঘড়ি ঠিক | স্বাক্ষরের বয়স দেখা হয়: `chrony` |
| Certificate | আমেরিকায় STI-PA অনুমোদিত CA থেকে, কোম্পানির নিবন্ধন লাগে |
| MTU | `Identity` header বড়, UDP ভেঙে যেতে পারে: TCP বা TLS |

⚠️ যে নম্বর যাচাই করেননি তাতে "A" দেওয়া মিথ্যা সাক্ষ্য। ধরা পড়লে certificate বাতিল।

ছোট VoIP কোম্পানির জন্য: বেশিরভাগ সময় upstream provider স্বাক্ষর করে দেয়। তাদের জিজ্ঞেস করুন।

---

## ✅ Checkpoint

- [ ] P, I, S-CSCF-এর কাজ বলতে পারি
- [ ] A, B, C attestation-এর পার্থক্য জানি

## 🧪 Practice

1. `misc/examples/ims/pcscf/kamailio.cfg` খুলুন। চেনা কোন কোন module দেখলেন?
2. নিজে বানানো key দিয়ে lab-এ `secsipid_add_identity` চালান, `Identity` header-এর মাঝের অংশ base64 খুলে পড়ুন।

---

[⬅ পূর্ববর্তী: Multi-tenant](30-multitenant.md) | [Course home](README.md) | [পরবর্তী: আসল server-এ বসানো ➡](32-deploy-upgrade.md)
