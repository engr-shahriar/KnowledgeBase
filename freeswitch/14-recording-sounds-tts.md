# Module 14: Recording, শব্দের file ও TTS

[⬅ পূর্ববর্তী: Call center](13-call-center.md) | [Course home](README.md) | [পরবর্তী: CDR ➡](15-cdr-reports.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![এক call, দুই channel-এর recording](images/recording.svg)

## 14.1 দুই রকম recording

| | `record` | `record_session` |
|---|---|---|
| কী | Caller-এর কথা file-এ, dialplan **থেমে** থাকে | পুরো call পেছনে record হয়, dialplan চলে |
| উদাহরণ | IVR-এর বার্তা, অভিযোগ রাখা | Call center |

```xml
<action application="set" data="RECORD_STEREO=true"/>
<action application="set" data="RECORD_ANSWER_REQ=true"/>
<action application="set" data="rec=$${recordings_dir}/${strftime(%Y/%m/%d)}/${uuid}.wav"/>
<action application="record_session" data="${rec}"/>
<action application="bridge" data="user/1001@${domain_name}"/>
```

| Variable | মানে |
|---|---|
| ⭐ `RECORD_STEREO=true` | বাম কানে caller, ডান কানে agent। AI দিয়ে লেখা (transcribe) করলে কে কী বলল বোঝা যায় |
| `RECORD_ANSWER_REQ=true` | ধরার আগের রিং record করো না |
| `RECORD_MIN_SEC=3` | ৩ সেকেন্ডের কম হলে file রাখো না |
| `RECORD_BRIDGE_REQ=true` | জোড়া লাগলে তবেই |

`record_session` কোন leg-এ বসে? যে leg-এ dialplan চলছে (caller)। তার শেষ মানে recording শেষ।

## 14.2 চলার মাঝে

```bash
fs_cli -x 'uuid_record <uuid> start /tmp/x.wav'
fs_cli -x 'uuid_record <uuid> mask /tmp/x.wav'
fs_cli -x 'uuid_record <uuid> unmask /tmp/x.wav'
fs_cli -x 'uuid_record <uuid> stop /tmp/x.wav'
```

⭐ `mask` চলমান recording-এর ওই অংশে নীরবতা বসায়। Card নম্বর বলার সময় agent-এর software থেকে এটা ডাকুন।

## 14.3 জায়গা আর format

| Format | ১ ঘণ্টা (mono) | কখন |
|---|---|---|
| WAV 8 kHz 16-bit | প্রায় 58 MB | সবচেয়ে নিরাপদ, CPU প্রায় শূন্য |
| MP3 (`mod_shout`) | প্রায় 7-14 MB | সরাসরি লিখলে CPU লাগে |

⭐ ভালো নিয়ম: WAV-এ record, রাতে convert:

```bash
find /var/lib/freeswitch/recordings -name '*.wav' -mmin +60 | while read -r f; do
  ffmpeg -nostdin -v error -i "$f" -c:a libopus -b:a 24k "${f%.wav}.ogg" && rm "$f"
done
```

প্রথমবার শেষের `&& rm "$f"` বাদ দিয়ে চালান, file শুনে দেখুন, তারপর যোগ করুন।

হিসাব: ২০ জন agent, দিনে ৫ ঘণ্টা কথা, stereo WAV: `20 x 5 x 115 MB` = দিনে প্রায় 11.5 GB। **Disk ভরলে শুধু recording নয়, পুরো server সমস্যায় পড়ে।** আলাদা disk আর alert রাখুন ([Module 29](29-operations.md))।

## 14.4 কণ্ঠের file

```bash
ls /usr/share/freeswitch/sounds/en/us/callie/ivr/
```

ভেতরে `8000/`, `16000/`, `32000/`, `48000/`। লিখবেন `ivr/ivr-hello.wav`, call-এর মান দেখে ঠিক folder FreeSWITCH-ই নেয়।

কী বলা আছে খুঁজতে (source folder-এ):

```bash
grep -i 'agent' /usr/src/fs/freeswitch/docs/phrase/phrase_en.xml | head
```

| Stream | মানে |
|---|---|
| `local_stream://moh` | Hold music (সবাই একই জায়গা শোনে) |
| `silence_stream://1000` | ১ সেকেন্ড নীরবতা |
| `tone_stream://%(200,100,600)` | ২০০ ms টোন, ১০০ ms ফাঁক, 600 Hz |
| `file_string://a.wav!b.wav` | পরপর দুটো |
| `/পথ/x.wav@@16000` | ১৬০০০ নম্বর sample থেকে শুরু |

**নিজের hold music:** 8 kHz mono WAV বানিয়ে `/usr/share/freeswitch/sounds/music/8000/`-এ রাখুন, তারপর `fs_cli -x 'reload mod_local_stream'`। ⚠️ Copyright আছে এমন গান অনুমতি ছাড়া নয়।

## 14.5 সংখ্যা ও সময় বলানো: `say`

```xml
<action application="say" data="en NUMBER PRONOUNCED 1250"/>
<action application="say" data="en NUMBER ITERATED 1250"/>
<action application="say" data="en CURRENT_DATE_TIME PRONOUNCED ${strepoch()}"/>
```

`PRONOUNCED`: "one thousand two hundred fifty"। `ITERATED`: "one two five zero"। Order নম্বরে `ITERATED`।

বাংলা `say` module FreeSWITCH-এ নেই। সমাধান: ০ থেকে ৯৯ নিজের কণ্ঠে record করে phrase macro দিয়ে জোড়া ([Module 10](10-ivr.md)), অথবা TTS।

## 14.6 TTS: লেখা থেকে কণ্ঠ

⭐ সবচেয়ে টেকসই পদ্ধতি: লেখা থেকে WAV বানিয়ে **cache** করুন, তারপর সাধারণ `playback`।

```
লেখা → hash নাম → file আছে? → হ্যাঁ: বাজাও
                        → না: TTS service-এ পাঠাও, file রাখো, বাজাও
```

```python
import hashlib, os, subprocess

def tts(text, folder="/var/lib/freeswitch/tts"):
    name = os.path.join(folder, hashlib.sha256(text.encode()).hexdigest()[:24] + ".wav")
    if not os.path.exists(name):
        raw = make_speech(text)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "pipe:0", "-ac", "1", "-ar", "8000", name],
                       input=raw, check=True)
    return name
```

`make_speech` হলো আপনার পছন্দের TTS provider-এর API call (audio byte ফেরত দেয়)। বাংলা কণ্ঠ Google Cloud, Azure ইত্যাদিতে আছে। একই বাক্য দ্বিতীয়বার টাকা কাটে না, আর provider বন্ধ থাকলেও পুরনো বাক্য বাজে।

পুরো জীবন্ত কথোপকথন (AI যা ভাবছে তা-ই বলছে): [Module 23](23-ai-voice-agent.md)।

## Practice

1. `7300` ডায়াল করে কথা বলুন, file-টা headphone-এ শুনুন: বাম-ডান আলাদা?
2. চলমান call-এ `mask`/`unmask` দিয়ে ৫ সেকেন্ড ঢাকুন।

**Checkpoint:** ৫০ জন agent-এর ৩০ দিনের recording-এ কত GB লাগবে, হিসাব দেখান।

---

[⬅ পূর্ববর্তী: Call center](13-call-center.md) | [Course home](README.md) | [পরবর্তী: CDR ➡](15-cdr-reports.md)
