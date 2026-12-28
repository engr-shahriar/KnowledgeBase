# Module 15: তৈরি AI platform: Vapi, Retell, ElevenLabs (Job 81-85)

[⬅ পূর্ববর্তী: Asterisk-এ AI কণ্ঠ](14-ai-on-asterisk.md) | [Course home](README.md) | [পরবর্তী: Cloud ফোন ➡](16-cloud-phone.md)

**Level:** Intermediate · **সময়:** ৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![SIP trunk দিয়ে hosted AI](images/hosted-ai.svg)

## 15.0 নিজে বানাব, না তৈরি platform?

| | Vapi / Retell / ElevenLabs | নিজের Asterisk + AI ([Asterisk Module 40](../asterisk/40-ari-ai-agent-step-by-step.md)) |
|---|---|---|
| চালু হতে | ১ দিন | ১-২ সপ্তাহ |
| মাসিক খরচ | প্রতি মিনিটে platform-এর ভাগ যোগ হয় | Server + AI |
| নিয়ন্ত্রণ | ওদের যতটুকু | সব |
| পরামর্শ | ⭐ শুরু, কম call | বেশি call, বিশেষ নিয়ম |

এই module-এর তথ্য official document থেকে নেওয়া ([Vapi + Telnyx](https://docs.vapi.ai/advanced/sip/telnyx), [Retell telephony](https://docs.retellai.com/deploy/custom-telephony))। আসল account-এ চালাইনি। Dashboard বদলায়, তাই পাশে document খুলে কাজ করুন।

---

<a id="job-81"></a>

## 💼 Job 81: Telnyx নম্বর Vapi-তে জোড়া

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freeswitch/) | $50 | 🔵 তালিকায় ছিল | ⭐ | Server লাগে না |

**দুই দিক, আলাদা করে ভাবুন:** (ক) বাইরের মানুষ → Telnyx → Vapi, (খ) Vapi → Telnyx → বাইরের মানুষ।

**ধাপ ১: Telnyx-এ SIP Trunk** (SIP Connection), ধরন **FQDN**:

| ঘর | মান |
|---|---|
| FQDN | `sip.vapi.ai`, port `5060`, record A |
| Inbound → Number format | `+E.164` |
| Inbound → Transport | UDP |
| Authentication | Outbound-এর জন্য **Credentials** (username, password) |
| Outbound Voice Profile | বানিয়ে জুড়ুন, দেশ টিক দিন ⭐ |

**ধাপ ২: Vapi-তে credential**

```bash
curl -s -X POST https://api.vapi.ai/credential \
  -H "Authorization: Bearer $VAPI_KEY" -H "Content-Type: application/json" -d '{
  "provider": "byo-sip-trunk", "name": "telnyx",
  "gateways": [{"ip": "sip.telnyx.com", "inboundEnabled": false, "outboundEnabled": true}],
  "outboundAuthenticationPlan": {"authUsername": "USER", "authPassword": "PASS",
     "sipRegisterPlan": {"realm": "sip.telnyx.com"}}}'
```

| অংশ | মানে |
|---|---|
| `byo-sip-trunk` | Bring your own: নিজের trunk |
| ⭐ `inboundEnabled: false` | Inbound gateway-তে নাম চলে না, IP চাই। নাম দিয়ে `true` রাখলে 400 error |
| উত্তরের `id` | পরের ধাপে লাগবে |

**ধাপ ৩: নম্বর জোড়া**

```bash
curl -s -X POST https://api.vapi.ai/phone-number \
  -H "Authorization: Bearer $VAPI_KEY" -H "Content-Type: application/json" -d '{
  "provider": "byo-phone-number", "name": "Main", "number": "+12025550100",
  "numberE164CheckEnabled": true, "credentialId": "CREDENTIAL_ID"}'
```

**ধাপ ৪: Telnyx-এ inbound-এর ঠিকানা:** নম্বর → Voice → **Translated Number**-এ Vapi-র SIP ঠিকানা (`+12025550100@<credential_id>.sip.vapi.ai`), document-এ যেভাবে লেখা।

**ধাপ ৫: পরীক্ষা, outbound:**

```bash
curl -s -X POST https://api.vapi.ai/call/phone -H "Authorization: Bearer $VAPI_KEY" \
  -H "Content-Type: application/json" -d '{"assistantId":"A","phoneNumberId":"P","customer":{"number":"+1..."}}'
```

| সমস্যা | কারণ |
|---|---|
| `Couldn't validate SIP trunk credential` | Inbound gateway-তে hostname |
| Outbound `403` | Outbound Voice Profile নেই, বা ওই দেশ বন্ধ |
| Inbound আসে না | Translated Number বা FQDN |

⭐ $৫০-এর কাজ, ২ ঘণ্টা। এক পাতার "How it works" দিলে 5-star।

---

<a id="job-82"></a>

## 💼 Job 82: Vapi agent, শেষে email

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freeswitch/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐⭐ | Server লাগে না, বা ছোট webhook server |

**ধাপ ১: assistant:** Vapi Dashboard → Assistants → নির্দেশ লিখুন। ভালো নির্দেশের কঙ্কাল:

```
Who: You are the receptionist for Green Dental in Austin.
Goal: get name, phone, reason, and preferred day.
Style: one short question at a time. Never give medical advice.
End: repeat the details back, then say goodbye.
```

**ধাপ ২: call শেষে তথ্য বের করা:** Assistant → Analysis → **Structured data**: `name`, `phone`, `reason`, `day`।

**ধাপ ৩: Server URL**-এ `end-of-call-report` message আসে:

```python
async def hook(request):
    if not hmac.compare_digest(request.headers.get("X-Vapi-Secret", ""), SECRET):
        raise web.HTTPUnauthorized()
    msg = (await request.json())["message"]
    if msg["type"] == "end-of-call-report":
        await send_email(msg["analysis"].get("summary", ""), msg["artifact"].get("transcript", ""))
    return web.json_response({})
```

| অংশ | মানে |
|---|---|
| `X-Vapi-Secret` | ⭐ এটা না মেলালে যে কেউ নকল lead পাঠাতে পারে |
| `type` | অনেক রকম message আসে, শুধু শেষেরটা চাই |

**Server ছাড়া:** Make বা n8n-এর webhook → Gmail।

⚠️ `send_email`-এ transcript-কে HTML-এ বসালে `html.escape` দিন: caller যা বলেছে তা অবিশ্বস্ত লেখা।

**প্রমাণ:** এক call → ১ মিনিটে email, সব ঘর ভরা।

---

<a id="job-83"></a>

## 💼 Job 83: Yeastar PBX থেকে Vapi

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/vapi-yeastar-calling-integration) | গড় bid $139 | ⚪ শেষ | ⭐⭐ | অফিসের Yeastar P550 |

**ছবি:** গ্রাহক → Yeastar → (কেউ না ধরলে) → Vapi → দরকারে ফেরত extension-এ।

**ধাপ ১: Yeastar P-series:** Extension and Trunk → Trunk → Add → **SIP Peer Trunk**

| ঘর | মান |
|---|---|
| Hostname/IP | Vapi-র দেওয়া SIP domain |
| Port, Transport | 5060, UDP |
| Codec | ulaw, alaw |

**ধাপ ২: Vapi-তে `byo-sip-trunk`:** এবার inbound চাই, তাই gateway-তে অফিসের **static public IPv4** (`"ip": "203.0.113.5", "netmask": 32, "inboundEnabled": true`)। Static IP না থাকলে মাঝে ছোট VPS-এ Asterisk।

**ধাপ ৩: Outbound Route:** Yeastar-এ একটা বিশেষ নম্বর (`8800`) → Vapi trunk, DID rewrite করে `+E.164`।

**ধাপ ৪: Inbound Route:** "No answer ২০ সেকেন্ড" → External Number `8800`।

**ধাপ ৫: firewall:** Vapi US-এর signalling IP `44.229.228.186` ও `44.238.177.138`, RTP UDP `40000-60000`। EU হলে `sip.eu.vapi.ai`। তালিকা document থেকে মেলান।

**প্রমাণ:** extension না ধরলে AI ধরে, AI "agent" শুনলে extension-এ ফেরে।

---

<a id="job-84"></a>

## 💼 Job 84: AI agent থেকে Bitrix24-এ lead

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/contest/ai-voice-agent-bitrix-crm-integration-mdash-mvp-2794055) | $120 (contest) | ⚪ শেষ | ⭐⭐ | ছোট webhook server |

```
Vapi / Retell ─ webhook ─► ছোট service ─► Bitrix24 REST ─► Lead + কাজ (task)
```

**ধাপ ১: Bitrix24:** Developer resources → Other → **Inbound webhook**, অনুমতি শুধু **CRM**। একটা URL দেয়: ওটাই password, git-এ বা browser-এ নয়।

**ধাপ ২: পুরনো গ্রাহক আছে?**

```bash
curl -s "$BITRIX/crm.duplicate.findbycomm.json" -H 'Content-Type: application/json' \
  -d '{"entity_type":"CONTACT","type":"PHONE","values":["+12025550111"]}'
```

⭐ না দেখলে একই মানুষের ১০টা lead হয়, client রাগে।

**ধাপ ৩: lead**

```bash
curl -s "$BITRIX/crm.lead.add.json" -H 'Content-Type: application/json' -d '{"fields":{
  "TITLE":"AI call: Rahim","NAME":"Rahim","SOURCE_ID":"CALL",
  "PHONE":[{"VALUE":"+12025550111","VALUE_TYPE":"WORK"}],
  "COMMENTS":"Wants a quote for 5 rooms. Call after 3 pm."}}'
```

উত্তর `{"result":123}` = lead-এর নম্বর।

**ধাপ ৪: একই webhook দুবার এলে?** Platform উত্তর না পেলে আবার পাঠায়। `call.id` মনে রাখুন, দেখা হলে বাদ।

💡 এটা contest ছিল: জিতলে তবেই টাকা। নতুনদের শুধু শেখার জন্য।

---

<a id="job-85"></a>

## 💼 Job 85: FreeSWITCH-এ ElevenLabs agent

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/freeswitch-voice-agent-integration) | গড় bid $288 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB, Debian 12 |

**সহজ পথ আগে:** ElevenLabs Agents সরাসরি SIP trunk নেয়। FreeSWITCH-এ শুধু একটা gateway আর dialplan। Module লাগে না।

```xml
<extension name="ai">
  <condition field="destination_number" expression="^(8800)$">
    <action application="set" data="absolute_codec_string=PCMU"/>
    <action application="bridge" data="sofia/gateway/elevenlabs/+12025550100"/>
  </condition>
</extension>
```

`absolute_codec_string` = শুধু এই codec, আর কিছু নয়। Gateway-এর ঠিকানা ও authentication ElevenLabs-এর SIP trunk page থেকে নিন।

**Client media stream চাইলে** (কথার মাঝে নিজের code বসাতে): FreeSWITCH-এর `mod_audio_stream` কণ্ঠ WebSocket-এ পাঠায়।

| | |
|---|---|
| Package | FreeSWITCH-এর official package-এ SignalWire token লাগে (বিনা মূল্যে account) |
| ⚠️ দুই দিকের কণ্ঠ | `mod_audio_stream`-এর open source সংস্করণ একদিকে পাঠায়। ফেরত বাজাতে commercial বা অন্য সংস্করণ লাগে। **bid-এর আগে জেনে নিন** |

```bash
fs_cli -x 'uuid_audio_stream <uuid> start wss://bridge.example.com/ws mono 16k'
```

| অংশ | মানে |
|---|---|
| `<uuid>` | চলমান call-এর id (`show calls`) |
| `mono` | শুধু caller-এর কণ্ঠ |
| `16k` | 16 kHz |

**প্রমাণ:** ৫ মিনিটের কথা, মাঝখানে থামানো, আর 8800 থেকে আসল extension-এ transfer।

---

## ✅ Checkpoint

- [ ] Inbound gateway-তে IP, নাম নয়, কেন জানি
- [ ] Webhook-এর গোপন key কেন মেলাই জানি
- [ ] একই webhook দুবার এলে কী করি জানি
- [ ] কখন Vapi, কখন নিজের Asterisk বলতে পারি

## 🧪 Practice

Vapi বা Retell-এর trial account-এ dental receptionist বানিয়ে call-এর তথ্য একটা Google Sheet-এ লিখুন। ২ মিনিটের screen recording রাখুন।

---

[⬅ পূর্ববর্তী: Asterisk-এ AI কণ্ঠ](14-ai-on-asterisk.md) | [Course home](README.md) | [পরবর্তী: Cloud ফোন ➡](16-cloud-phone.md)
