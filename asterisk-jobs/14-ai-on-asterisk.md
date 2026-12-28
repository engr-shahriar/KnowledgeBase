# Module 14: Asterisk-এ AI কণ্ঠ (Job 75-80)

[⬅ পূর্ববর্তী: Software জোড়া](13-crm-and-software.md) | [Course home](README.md) | [পরবর্তী: তৈরি AI platform ➡](15-hosted-ai.md)

**Level:** Expert · **সময়:** ৮ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![ফোন থেকে AI পর্যন্ত](images/ai-path.svg)

## 14.0 ভিত্তি একটাই: Module 40 ⭐

এই module-এর সব job এক জিনিসের উপর দাঁড়িয়ে: Asterisk ফোন ধরে, ARI দিয়ে কণ্ঠ আপনার program-এ আসে, সেখান থেকে AI-তে যায়। পুরোটা, পরীক্ষা করা code সহ: [Asterisk Module 40](../asterisk/40-ari-ai-agent-step-by-step.md) আর তার [`ai-agent` lab](../asterisk/labs/ai-agent/)।

| শব্দ | সহজ মানে |
|---|---|
| **Realtime / Live model** | কণ্ঠ ঢোকে, কণ্ঠ বের হয়, এক model-এ |
| **Pipeline** | STT (শোনা) → LLM (ভাবা) → TTS (বলা), তিনটা আলাদা |
| **Barge-in** | AI বলার মাঝে মানুষ কথা বললে AI থামে |
| **VAD** | "মানুষ কি এখন কথা বলছে?" ধরা |

| | Realtime | Pipeline |
|---|---|---|
| দেরি | কম | বেশি, তবে সামলানো যায় |
| দাম | সাধারণত বেশি | কম |
| কণ্ঠ বাছাই | Model-এর নিজেরগুলো | যেকোনো |
| ভুল খোঁজা | কঠিন | সহজ, প্রতি ধাপ দেখা যায় |

---

<a id="job-75"></a>

## 💼 Job 75: Asterisk থেকে Gemini-র সাথে কথা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/build-asterisk-gemini-call-bridge) | গড় bid $430 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB |

Module 40-এর agent-এ AI-এর দিকটা শুধু বদলাতে হবে। পার্থক্য:

| | ফোন (Asterisk) | Gemini Live চায় | Gemini Live দেয় |
|---|---|---|---|
| ধরন | ulaw বা slin | PCM 16-bit | PCM 16-bit |
| গতি | 8 kHz | **16 kHz** | **24 kHz** |

⭐ সহজ পথ: Asterisk-কেই বলুন গতি বদলাতে। External media-তে `format=slin16` দিলে Asterisk ফোনের কণ্ঠ 16 kHz করে দেয়। শুধু ফেরার পথে 24 → 16 আপনাকে করতে হবে (৩টা sample থেকে ২টা)।

**Google-এর official SDK দিয়ে মূল অংশ:**

```python
from google import genai
from google.genai import types

client = genai.Client()   # GOOGLE_API_KEY environment থেকে
config = types.LiveConnectConfig(
    response_modalities=["AUDIO"],
    system_instruction="তুমি একটা ক্লিনিকের receptionist। ছোট বাক্যে বাংলায় কথা বলো।")

async with client.aio.live.connect(model=MODEL, config=config) as ai:
    async def from_phone():
        async for chunk in phone_audio():          # 16 kHz, 20 ms
            await ai.send_realtime_input(audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000"))
    async def to_phone():
        while True:
            async for msg in ai.receive():
                c = msg.server_content
                if c and c.interrupted:
                    clear_speaker()                # মানুষ কথা বলছে, থামো
                if msg.data:
                    play(resample_24_to_16(msg.data))
    await asyncio.gather(from_phone(), to_phone())
```

| অংশ | মানে |
|---|---|
| `send_realtime_input` | কণ্ঠ পাঠাও, টুকরো টুকরো |
| `interrupted` | ⭐ জমে থাকা audio ফেলে দাও, না হলে AI মানুষের উপর কথা বলে যায় |
| `MODEL` | আজকের Live model-এর নাম Google-এর document থেকে |

`phone_audio`, `play`, `clear_speaker` হলো Module 40-এর agent-এর অংশ। আমি এই Gemini অংশ আসল key দিয়ে চালাইনি, তাই আগে microphone দিয়ে, পরে ফোন দিয়ে মেলান।

**প্রমাণ:** ৫ মিনিটের বাংলা কথা, মাঝখানে ৩ বার থামিয়ে।

---

<a id="job-76"></a>

## 💼 Job 76: AI receptionist: ধরা, লেখা, report

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/ai-chatbot/call-reception-service) | গড় bid $473 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB |

| অংশ | কোথা থেকে |
|---|---|
| ধরা, কথা বলা, মানুষের কাছে দেওয়া | [Asterisk Module 40](../asterisk/40-ari-ai-agent-step-by-step.md) |
| লেখা (transcript) | একই agent event থেকে জমায় |
| Report | Call শেষে LLM সারাংশ, email |

**ধাপ ১: কী কী লিখে রাখবে, আগে ঠিক করুন:** নাম, নম্বর, কেন call, জরুরি কি না, কবে ফেরত call।

**ধাপ ২: AI-কে tool দিন**, যাতে শুধু কথা না বলে কাজও করে:

```json
{"type": "function", "name": "take_message",
 "description": "Caller-এর নাম, কারণ ও ফেরত call-এর সময় জানা গেলে ডাকো",
 "parameters": {"type": "object",
  "properties": {"name": {"type": "string"}, "reason": {"type": "string"},
                 "callback": {"type": "string"}, "urgent": {"type": "boolean"}},
  "required": ["name", "reason", "urgent"]}}
```

**ধাপ ৩: নিরাপত্তার জাল:** AI connect না হলে ৩ সেকেন্ডে সাধারণ `Voicemail`। AI মরলে call যেন কাটে না।

**ধাপ ৪: সকালের report,** ৫ লাইন: কয়টা call, কয়টা জরুরি, কার কার ফেরত call বাকি।

⚠️ শুরুতেই বলুন: "আমি AI সহকারী, এই কথা record হচ্ছে।"

**প্রমাণ:** ১০টা কঠিন call-এর তালিকা: রাগী, চুপ, ভুল ভাষা, দ্রুত কথা, শব্দের মাঝে। প্রতিটার ফল।

---

<a id="job-77"></a>

## 💼 Job 77: সৌদি নম্বর AI voice agent-এ জোড়া

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freeswitch/) | $100 | 🔵 তালিকায় ছিল | ⭐⭐⭐ | সৌদি আরবে বা কাছের region-এ VPS |

**ধাপ ১: আগে নম্বর, পরে AI।** সৌদি নম্বর (`+966`) সাধারণত শুধু স্থানীয় নিবন্ধিত ব্যবসা পায়, CST-র নিয়মে। Client-এর কাগজ আছে কি না প্রথম প্রশ্ন।

**ধাপ ২: provider কী দেয়?** SIP trunk হলে [Module 05](05-trunks-and-phones.md)। শুধু মোবাইল SIM হলে সেটা থেকে **call forward** করে SIP নম্বরে আনা সবচেয়ে সোজা।

```
+966 নম্বর → provider SIP → আপনার Asterisk (কাছের region) → AI agent
                                   └ AI ব্যর্থ → মানুষের মোবাইল
```

**ধাপ ৩: server কোথায়?** দেরি মাপুন:

```bash
for h in provider-sip.example.sa api.openai.com; do echo "$h $(ping -c5 -q $h | tail -1)"; done
```

`rtt min/avg/max`-এর মাঝেরটা দেখুন। দুটোর যোগফল কম হয় এমন region নিন। কিছু host ping-এর উত্তর দেয় না, তখন `curl -o /dev/null -s -w '%{time_connect}\n' https://...`।

**ধাপ ৪: আরবি:** সৌদি টান ("Najdi", "Hijazi") দিয়ে পরীক্ষা করান, একজন স্থানীয় মানুষ দিয়ে। তারিখ, নাম, নম্বর পড়া আলাদা করে মেলান।

⚠️ সৌদির PDPL আইনে ব্যক্তিগত তথ্য দেশের বাইরে পাঠানোর শর্ত আছে। Client-এর আইনজীবীর কাজ, কিন্তু আপনি প্রশ্নটা তুলুন।

---

<a id="job-78"></a>

## 💼 Job 78: কয়েক ভাষার AI agent, শেষে মানুষ

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/natural-language-processing/multilingual-voice-agent-conversational) | গড় bid $429 | ⚪ শেষ | ⭐⭐⭐ | 2 vCPU, 4 GB |

**ধাপ ১: ভাষা কীভাবে চিনব?**

| উপায় | কেমন |
|---|---|
| ⭐ শুরুতে IVR: "বাংলা ১, English 2" | সবচেয়ে নিশ্চিত |
| DID অনুযায়ী | প্রতি দেশের আলাদা নম্বর |
| AI নিজে শুনে | আধুনিক model পারে, ছোট কথায় ভুল হয় |

```ini
 same => n,Read(L,custom/choose-language,1,,2,5)
 same => n,Set(AILANG=${IF($["${L}" = "2"]?en:bn)})
 same => n,Stasis(ai,${AILANG})
```

`Stasis(ai,en)` = program `ai`-কে call দাও, সাথে ভাষা। Program সেটা `args`-এ পায়।

**ধাপ ২: ভাষা প্রতি আলাদা নির্দেশ file:** `prompt.bn.txt`, `prompt.en.txt`। এক file-এ সব ভাষা মেশালে model মাঝপথে ভাষা বদলে ফেলে।

**ধাপ ৩: মানুষে দেওয়া, warm transfer:** AI আগে মানুষকে ৫ সেকেন্ডের সারাংশ বলে, তারপর গ্রাহক যুক্ত হয়। ভাষা অনুযায়ী queue: `support-bn`, `support-en`।

**ধাপ ৪:** কেউ না ধরলে? "২ মিনিটে ফেরত call" বলে নম্বর নিন। চুপচাপ line-এ ঝুলিয়ে রাখবেন না।

**প্রমাণ:** প্রতি ভাষায় ৫টা call, আর ভাষা মাঝপথে বদলানোর একটা।

---

<a id="job-79"></a>

## 💼 Job 79: মাসে ১ লাখ call-এর AI system review

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freeswitch/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐⭐⭐ | শুধু পড়া ও মাপা |

এটা code-এর নয়, **মাপা ও লেখার** কাজ। আগে হিসাব:

> মাসে ১,০০,০০০ call, গড় ৩ মিনিট = ৩,০০,০০০ মিনিট।
> ২২ কর্মদিন × ১০ ঘণ্টা = ১৩,২০০ মিনিট। গড়ে ৩,০০,০০০ ÷ ১৩,২০০ = **২৩** কথা একসাথে।
> ব্যস্ত সময়ে ৩ গুণ ধরুন: **৭০**। নিরাপদে ১০০-র জন্য বানান।

**কী কী চাইবেন:** architecture ছবি, এক সপ্তাহের log (নাম-নম্বর মুছে), AI provider-এর সীমা (concurrent session), খরচের bill।

**Review-এর খাতা**

| বিষয় | প্রশ্ন | 🔴 হলে |
|---|---|---|
| Capacity | AI provider-এর concurrency সীমা ৭০-এর উপরে? | ব্যস্ত সময়ে call পড়ে যাচ্ছে |
| দেরি | p50 আর **p95** কত? | p95 > ২ সেকেন্ড |
| ব্যর্থতা | AI না এলে call কোথায় যায়? | নীরবতা |
| Deploy | চলমান call কাটে? | হ্যাঁ |
| খরচ | প্রতি সফল call কত? | জানে না |
| আইন | AI কণ্ঠ জানানো, অনুমতি, recording | নেই |
| মান | কে call শোনে? সপ্তাহে কয়টা? | কেউ না |

`p95` = ১০০ জনের মধ্যে সবচেয়ে খারাপ ৫ জনের শুরু কোথায়। গড় ভালো দেখালেও ৫ জন বিরক্ত হতে পারে।

**Delivery:** ৫ পাতা: ১ পাতা সারাংশ (৩টা 🔴), ছবি, খাতা, খরচের হিসাব, ৩০-৬০-৯০ দিনের পরিকল্পনা।

---

<a id="job-80"></a>

## 💼 Job 80: AI voice server-এর দেরি কমানো

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/ai-hw-sw/voice-system-configuration-fine-tuning) | গড় bid $302 | ⚪ শেষ | ⭐⭐⭐ | 4 vCPU, 8 GB, AI-এর কাছের region |

⭐ **না মেপে কিছু বদলাবেন না।** এক কথার ভেতরে সময় কোথায় যায়:

```
মানুষ থামল → [VAD অপেক্ষা] → [STT] → [LLM-এর প্রথম শব্দ] → [TTS-এর প্রথম শব্দ] → [network + buffer] → মানুষ শোনে
```

**ধাপ ১: প্রতি ধাপে ঘড়ি**

```python
import time
marks = {}
def mark(name):
    marks[name] = time.monotonic()
    if name == "first_audio_out":
        base = marks["speech_end"]
        log.info(" ".join(f"{k}={1000*(v-base):.0f}ms" for k, v in marks.items()))
        marks.clear()
```

`monotonic` = এমন ঘড়ি যা কেউ পেছাতে পারে না। সময় মাপতে সবসময় এটা।

**ধাপ ২: কোথায় কী কমে**

| ধাপ | সাধারণ অপচয় | সমাধান |
|---|---|---|
| VAD | ১ সেকেন্ড চুপ হলে তবে শেষ ধরে | ৩০০-৫০০ ms। খুব কম হলে মানুষ শ্বাস নিলেই AI কথা বলে |
| STT | পুরো কথা শেষে পাঠায় | Streaming STT |
| LLM | লম্বা নির্দেশ, বড় model | ছোট model, ছোট নির্দেশ, প্রথম বাক্য এলেই TTS-এ দাও |
| TTS | পুরো অনুচ্ছেদ বানিয়ে তবে বাজায় | বাক্য ধরে streaming |
| Network | Server এক মহাদেশে, AI আরেকটায় | একই region |
| Buffer | ৫০০ ms জমিয়ে বাজায় | ৪০-৬০ ms |
| প্রতি call-এ নতুন connection | TLS ২০০+ ms | আগে থেকে খুলে রাখুন |

**ধাপ ৩: মনে হওয়ার দেরি কমান:** Tool ডাকার সময় ছোট কথা: "একটু দেখছি..."। আসল সময় একই, কিন্তু মানুষ বিরক্ত হয় না।

**লক্ষ্য:** speech_end থেকে প্রথম শব্দ, p50 ৮০০ ms-এর নিচে, p95 ১.৫ সেকেন্ডের নিচে।

**প্রমাণ:** আগে ও পরে ৫০টা কথার p50, p95 table।

---

## ✅ Checkpoint

- [ ] Gemini-র 16 kHz / 24 kHz ব্যাপারটা বুঝি
- [ ] AI না এলে call কোথায় যাবে ঠিক করা আছে
- [ ] মাসের call সংখ্যা থেকে একসাথে কয়টা, হিসাব করতে পারি
- [ ] p95 মানে বলতে পারি

## 🧪 Practice

Module 40-এর agent-এ Job 80-এর `mark()` বসিয়ে ২০টা কথার সময় মাপুন। তারপর VAD-এর সময় বদলে আবার মাপুন।

---

[⬅ পূর্ববর্তী: Software জোড়া](13-crm-and-software.md) | [Course home](README.md) | [পরবর্তী: তৈরি AI platform ➡](15-hosted-ai.md)
