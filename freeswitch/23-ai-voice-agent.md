# Module 23: AI কণ্ঠ agent জোড়া

[⬅ পূর্ববর্তী: WebRTC](22-webrtc.md) | [Course home](README.md) | [পরবর্তী: Security ➡](24-security.md)

**Level:** Expert · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![AI agent-এর চার পথ](images/ai-paths.svg)

## 23.1 AI phone agent-এর ভেতরে কী

```
Caller-এর কণ্ঠ → লেখা (STT) → ভাবা (LLM) → কণ্ঠ (TTS) → Caller
```

অথবা এক model-ই সব করে: **speech-to-speech** (যেমন OpenAI Realtime)।

FreeSWITCH-এর কাজ একটাই: কণ্ঠ AI-কে দেওয়া, AI-এর কণ্ঠ call-এ আনা, আর দরকারে মানুষের কাছে পাঠানো।

## 23.2 চার পথ

| পথ | কীভাবে | সুবিধা | অসুবিধা |
|---|---|---|---|
| ক. **SIP** | AI provider-কে সাধারণ gateway-র মতো call | ⭐ সবচেয়ে সহজ, media code লাগে না | Provider-এর SIP থাকতে হয় |
| খ. **unicast** | FreeSWITCH-এর নিজের, UDP-তে কাঁচা audio | কিছু বসাতে হয় না, পুরো নিয়ন্ত্রণ | সময় মেলানো নিজে লিখতে হয় |
| গ. **mod_audio_stream** | কণ্ঠ WebSocket-এ | WebSocket API-র সাথে মানানসই | তৃতীয় পক্ষের module |
| ঘ. **record + playback** | প্রশ্ন record, উত্তর বাজাও | সহজ | কথোপকথন ধীর, মাঝে কাটা যায় না |

## 23.3 পথ খ: lab-এর AI bridge (পরীক্ষিত)

`labs/esl/ai_bridge.py` (`7700`)। Outbound socket ([Module 19](19-event-socket-outbound-dialer.md)) + `unicast`:

```python
await fs.execute("answer")
await fs.send("sendmsg\ncall-command: unicast\nlocal-ip: 127.0.0.1\n"
              f"local-port: {p}\nremote-ip: 127.0.0.1\nremote-port: {p + 1}\ntransport: udp")
```

এর পর প্রতি ২০ ms-এ একটা UDP packet আসে: কাঁচা **L16** (16-bit) audio। যা ফেরত পাঠাবেন, caller সেটাই শোনে।

```bash
cd labs/esl
python3 ai_bridge.py
```

`7700` ডায়াল করুন, কিছু বলুন, থামুন: নিজের কথা ফিরে আসবে। মাঝে কথা বললে থেমে যাবে। `0` চাপলে 1001-এ যাবে।

ভেতরে AI-এর জায়গায় `PracticeBot`, যা খরচ ছাড়া তিনটা আসল সমস্যা শেখায়:

| ধারণা | Code-এ | কেন |
|---|---|---|
| **VAD** (কথা না চুপ) | `loud = ... > 400` | কখন caller থামল |
| ⭐ **Barge-in** | `self.out.clear()` | AI কথা বলার মাঝে caller বললে AI থামবে |
| **ঘড়ি** | আসা প্রতিটা packet-এর উত্তরে একটা packet | নিজের `sleep(0.02)` আস্তে আস্তে সরে যায়, কণ্ঠ কাটে |

আসল AI বসাতে শুধু `hear()` আর `say()` বদলান: `hear` audio পাঠাবে AI-এর WebSocket-এ, `say` তার buffer থেকে নেবে। Sample rate মেলান: call-এ সাধারণত 8000, অনেক AI চায় 16000 বা 24000, তাই resample লাগে।

Asterisk course-এর [AI agent module](../asterisk/README.md)-এ OpenAI WebSocket-এর পুরো code আছে, একই ভাবনা।

## 23.4 পথ ক: OpenAI-তে সরাসরি SIP

OpenAI-এর নিজের SIP দরজা আছে। তাদের [voice SIP guide](https://developers.openai.com/api/docs/guides/voice-sip) (ডিসেম্বর ২০২৬-এ দেখা) অনুযায়ী ধাপ:

**১.** OpenAI platform-এ project-এ webhook বানান, event `live.transport.incoming` (নতুন GPT-Live) বা `realtime.call.incoming` (আগের Realtime)।

**২.** FreeSWITCH থেকে call:

```xml
<extension name="openai">
  <condition field="destination_number" expression="^7710$">
    <action application="set" data="hangup_after_bridge=true"/>
    <action application="bridge" data="{rtp_secure_media=mandatory,absolute_codec_string=PCMU,origination_caller_id_number=09610000001}sofia/external/proj_আপনার_ID@sip.api.openai.com:5061;transport=tls"/>
  </condition>
</extension>
```

TLS আর SRTP দুটোই লাগে, আর `external_ssl_enable=true` ([Module 21](21-tls-srtp.md))।

**৩.** Webhook এলে আপনার server **accept** করে:

```python
requests.post(f"https://api.openai.com/v1/live/sessions/{session_id}/accept",
              headers={"Authorization": f"Bearer {KEY}"},
              json={"session": {"model": "gpt-live-1.1",
                                "instructions": "আপনি বাংলায় কথা বলা support agent।",
                                "audio": {"output": {"voice": "marin"}}}},
              timeout=5)
```

`session_id` আসে webhook-এর `data`-তে। Webhook-এর signature যাচাই করতে ভুলবেন না। মানুষের কাছে পাঠাতে `/refer`, কাটতে `/hangup`।

এই পথ আসল OpenAI key দিয়ে **চালিয়ে দেখা হয়নি**। Model-এর নাম আর API বদলায়, শুরুর আগে guide-টা আবার খুলুন।

## 23.5 পথ গ: mod_audio_stream

```bash
fs_cli -x 'uuid_audio_stream <uuid> start wss://ai.example.com/ws mono 16k {"call":"x"}'
```

কণ্ঠ আপনার WebSocket server-এ যায় (`mixed`, `stereo`, `8k`-ও হয়)। FreeSWITCH-এর নিজের module নয়, [আলাদা project](https://github.com/amigniter/mod_audio_stream): বসানোর আগে license আর আপনার FreeSWITCH version মিলিয়ে নিন। এটাও চালিয়ে দেখা হয়নি।

## 23.6 ভালো agent, খারাপ agent

![দেরির বাজেট](images/ai-latency.svg)

| নিয়ম | কেন |
|---|---|
| ⭐ ১ সেকেন্ডের কমে উত্তর | ২ সেকেন্ড পেরোলে মানুষ "হ্যালো?" বলে, সব এলোমেলো হয় |
| Streaming সব ধাপে | পুরো উত্তর তৈরির অপেক্ষা নয় |
| শুরুতেই "আমি AI সহকারী" | সততা, আর অনেক জায়গায় আইন |
| সবসময় মানুষের পথ (`0`, "মানুষ দিন") | রাগী customer আটকে রাখবেন না |
| AI নিজে টাকা ফেরত, order বাতিল নয় | আগে মানুষের অনুমতি বা কড়া সীমা |
| Order নম্বর keypad-এ নিন | কথায় শোনা অঙ্ক ভুল হয় |
| AI পড়ে গেলে queue-তে | `socket`-এর পরের line |
| প্রতি call-এর সর্বোচ্চ সময় | `sched_hangup`, না হলে bill |

```xml
<action application="sched_hangup" data="+600 ALLOTTED_TIMEOUT"/>
```

## Practice

1. `PracticeBot` বদলে এমন bot বানান যা প্রতিবার "ivr-hello"-র audio ফেরত দেয়।
2. `hear()`-এ মাপুন: caller থামা থেকে প্রথম উত্তর packet পর্যন্ত কত ms?
3. Bot থেকে মানুষের কাছে গেলে 1001-এর পর্দায় "AI থেকে" দেখান (`effective_caller_id_name`)।

**Checkpoint:** Barge-in কী, আর কেন আসা packet-এর ঘড়িতেই উত্তর পাঠাই।

---

[⬅ পূর্ববর্তী: WebRTC](22-webrtc.md) | [Course home](README.md) | [পরবর্তী: Security ➡](24-security.md)
