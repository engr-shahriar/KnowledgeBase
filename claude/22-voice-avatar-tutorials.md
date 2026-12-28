# Module 22: নিজের কণ্ঠ আর নিজের মতো Animated Avatar দিয়ে Technical Tutorial

> **কেন এটা জরুরি:** Module 19-এ screen recording আর animation শিখেছেন। এখানে যোগ হবে দুটো জিনিস: **আপনার নিজের AI কণ্ঠ** (একবার শিখিয়ে দিলে script থেকেই কথা তৈরি হয়) আর **আপনার চেহারার মতো কার্টুন avatar**, যেটা video-র কোণায় দাঁড়িয়ে কথা বলে। আগে free আর দ্রুত পথ, তারপর paid পথ।

**সময়:** প্রথমবার ২–৩ ঘণ্টা, পরের video থেকে অনেক কম · **Level:** Beginner → Power user · **লাগবে:** browser (Chrome/Edge), mic বা ফোন, OBS Studio, CapCut বা DaVinci Resolve। GPU লাগবে না।

> দাম, license আর free সীমা ২৮ December ২০২৬-এ official page থেকে দেখা। এগুলো দ্রুত বদলায়; ব্যবহারের আগে আবার দেখে নিন।

---

## ১. বড় ছবি

```
Claude: script (Bengali) + কোন লাইনে screen-এ কী দেখাবে
   ├─► কণ্ঠ:   নিজে record  অথবা  নিজের AI কণ্ঠ   → voice.wav
   ├─► avatar: voice.wav + কার্টুন মুখ (Avatar Studio) → avatar.mp4 (সবুজ background)
   ├─► screen: OBS দিয়ে software-এর কাজ record       → screen.mp4
   └─► animation: Remotion / Manim (Module 19 Part B) → diagram.mp4
                         ↓
        CapCut / DaVinci: সব জোড়া + subtitle → YouTube
```

**আমার সুপারিশ (free আর দ্রুত):** প্রথম ৩টা video-তে নিজের কণ্ঠ **নিজেই record** করুন, আর avatar বানান এই course-এর **Avatar Studio** দিয়ে। এতে টাকা, watermark, credit কিছুই লাগে না। AI কণ্ঠ পরে যোগ করুন, যখন বারবার record করা সময় খাচ্ছে।

## ২. কোন tool নেবেন

### কণ্ঠ

| পথ | খরচ | Bengali | Monetized video-তে? | কার জন্য |
|---|---|---|---|---|
| **নিজে record করা** | Free | সবচেয়ে স্বাভাবিক | হ্যাঁ | সবার শুরু |
| **Maya 2 Native** (open model) | Free; browser demo-তে সীমিত quota | আছে | হ্যাঁ, Apache 2.0 license | Free AI কণ্ঠের প্রথম পছন্দ |
| **OmniVoice** (open model) | Free; browser demo আর Colab | আছে | **না**: model-এর license CC-BY-NC (non-commercial) | শুধু শেখা/পরীক্ষা |
| **ElevenLabs Starter** | $6/মাস | Eleven v3 model-এ আছে | হ্যাঁ, commercial license সহ | নিয়মিত creator, সহজ আর দ্রুত |

⚠️ ElevenLabs-এর **free** plan-এ নিজের কণ্ঠ clone করা যায় না, commercial license-ও নেই।

### Avatar

| পথ | খরচ | কেমন | সীমা |
|---|---|---|---|
| **Avatar Studio** (এই course-এর tool) | Free, watermark নেই | কার্টুন মুখ, কণ্ঠের সাথে মুখ নড়ে | মুখ নড়ে শব্দের জোর অনুযায়ী, প্রতিটা অক্ষর অনুযায়ী নয় |
| **Adobe Express → Animate characters** | Free plan-এ আছে | তৈরি কার্টুন চরিত্র, হাত-মাথাও নড়ে | একবারে ২ মিনিট পর্যন্ত; চরিত্র Adobe-এর, আপনার চেহারা নয় |
| **HeyGen** | Free: মাসে সর্বোচ্চ ৩টা video, প্রতিটা ১ মিনিট, watermark সহ। Creator: $29/মাস | আপনার আসল চেহারার মতো বাস্তবসম্মত avatar | Free দিয়ে শুধু পরীক্ষা চলে |
| **SadTalker / MuseTalk** (open source) | Free | ছবি বা video-র মুখ কথা বলে | NVIDIA GPU আর command line লাগে; পরীক্ষার দিন এদের official browser demo দুটোই বন্ধ ছিল |

> **GPU নেই বা পুরনো GPU (২ GB)?** তাহলে SadTalker, MuseTalk আর local voice model বাদ দিন। Avatar Studio সাধারণ laptop-এই চলে।

---

# Part A: নিজের কণ্ঠ

## ৩. পরিষ্কার নমুনা record করুন (১৫ মিনিট)

AI কণ্ঠ কতটা আপনার মতো শোনাবে, তা সবচেয়ে বেশি নির্ভর করে এই নমুনার ওপর।

1. ছোট, পর্দা-তোশক আছে এমন ঘর নিন। ফ্যান আর AC বন্ধ করুন।
2. ফোন বা mic মুখ থেকে এক বিঘত দূরে, একটু পাশে রাখুন।
3. Record করুন: 🪟 Windows-এ **Sound Recorder**, 🐧 Linux-এ **GNOME Sound Recorder** বা Audacity, অথবা ফোনের recorder।
4. **যে সুরে tutorial-এ কথা বলবেন ঠিক সেই সুরে** নিচের লেখাটা পড়ুন:

```text
আসসালামু আলাইকুম। আজকে আমরা দেখব কীভাবে একটা server-এ নতুন user তৈরি করতে হয়।
প্রথমে terminal খুলুন, তারপর command টা লিখুন। ভুল হলে ভয় নেই, আমরা একসাথে ঠিক করব।
```

5. দুটো file রাখুন:
   - `ref-short.wav`: ৫–১০ সেকেন্ড, এক-দুই বাক্য (Maya আর OmniVoice-এর জন্য)
   - `ref-long.mp3`: ১–২ মিনিট একটানা পরিষ্কার কথা (ElevenLabs-এর জন্য; ৩ মিনিটের বেশি নয়)
6. `ref-short.wav`-এ **হুবহু** কী বলেছেন তা লিখে রাখুন (`ref-short.txt`)। এটা লাগবে।

## ৪. পথ ১: নিজে record (free, সবচেয়ে ভালো)

Claude-কে দিয়ে "মুখে বলার মতো" script বানান:

```text
Write a 3-minute Bengali tutorial script on "Linux-এ নতুন user তৈরি".
Rules: spoken Bengali, max 12 words per sentence, technical terms in English.
Output a table: Line # | Narration (Bengali) | What to show on screen | Seconds.
Start with the result the viewer will get. End with one practice task.
```

প্রতিটা লাইন আলাদা করে পড়ুন, ভুল হলে শুধু ওই লাইন আবার। শেষে এক file-এ জোড়া দিয়ে `voice.wav` বা `voice.mp3` নামে export করুন।

## ৫. পথ ২: নিজের AI কণ্ঠ, free (Maya 2 Native)

1. খুলুন: https://huggingface.co/spaces/maya-research/maya2-native-studio । Free Hugging Face account-এ login করলে সাধারণত বেশি quota পাবেন।
2. **Voice clone** অংশে যান।
3. `ref-short.wav` upload করুন, `ref-short.txt`-এর লেখা transcript ঘরে দিন, reference language **Bengali**।
4. Text ঘরে script-এর **এক-দুই বাক্য** দিন, output language Bengali, তারপর generate।
5. শুনুন। ঠিক থাকলে download করে `line01.wav` নামে রাখুন, পরের লাইনে যান।
6. সব লাইন CapCut-এ পরপর বসিয়ে `voice.mp3` export করুন।

**বাস্তব কথা:** model টা ভারতীয় ভাষার data-য় শেখানো, তাই বাংলাদেশি উচ্চারণ কিছু শব্দে আলাদা লাগতে পারে। প্রথমে ৩টা বাক্যে পরীক্ষা করুন। পছন্দ না হলে পথ ১ বা ৩।

> 🔒 **গোপনীয়তা:** online demo-তে upload মানে আপনার কণ্ঠ অন্যের server-এ যাওয়া। এটা না চাইলে নিজের computer-এ চালাতে হবে; তার জন্য Linux আর ১২ GB বা বেশি VRAM-এর NVIDIA GPU লাগে।

## ৬. পথ ৩: ElevenLabs ($6/মাস, সবচেয়ে সহজ)

1. https://elevenlabs.io → **Starter** plan নিন।
2. **Voices** → **+** → **Instant Voice Clone**।
3. `ref-long.mp3` upload করুন, নাম দিন, "এটা আমার কণ্ঠ/অনুমতি আছে" নিশ্চিত করে **Save voice**।
4. **Text to Speech** → নিজের voice বাছুন → model **Eleven v3** (Multilingual v2-তে Bengali নেই)।
5. Script-এর এক-একটা অংশ দিয়ে তৈরি আর download করুন।

**হিসাব:** Starter-এ মাসে ৩০,০০০ credit, ১ অক্ষর = ১ credit। মানে মোটামুটি ৩০ মিনিট কথা।

## ৭. উচ্চারণ ঠিক করার কৌশল

| সমস্যা | সমাধান |
|---|---|
| `SSH`, `sudo` ভুল পড়ে | কণ্ঠের script-এ লিখুন "এস এস এইচ", "সুডু"; subtitle-এ আসল বানান রাখুন |
| সংখ্যা ভুল পড়ে | "২২" নয়, "বাইশ" লিখুন |
| একটানা, দম নেই | ছোট বাক্য, দাঁড়ি আর কমা দিন |
| রোবটের মতো | প্রাণবন্ত সুরে নমুনা আবার record করুন |

Claude-কে দিয়ে দুটো version একসাথে নিন:

```text
From this script make two versions: (A) subtitle version with correct technical spelling,
(B) voice version where every English term, command and number is written as it is
pronounced in Bengali script. Keep line numbers identical.
```

---

# Part B: নিজের মতো কার্টুন Avatar

## ৮. Avatar Studio: ৫ মিনিটে প্রথম avatar

1. File টা নিন: [labs/avatar-studio.html](labs/avatar-studio.html)। Repo clone করা থাকলে `claude/labs/avatar-studio.html`-এ double-click করুন। Chrome বা Edge-এ খুলুন।
2. **Audio**-তে `voice.wav` বা `voice.mp3` দিন।
3. ত্বক, চুল, জামার রং আর চশমা/দাড়ি/লম্বা চুল নিজের মতো করুন।
4. **Preview** চাপুন। মুখ কম খুললে "মুখ খোলার মাত্রা" বাড়ান।
5. **Record** চাপুন আর শেষ না হওয়া পর্যন্ত **ওই tab সামনে খোলা রাখুন**। ৩ মিনিটের কণ্ঠে ৩ মিনিট লাগে।
6. `avatar.mp4` (কিছু browser-এ `avatar.webm`) Downloads folder-এ আসবে।

সবকিছু আপনার browser-এর ভেতরে হয়; ছবি বা কণ্ঠ কোথাও upload হয় না।

## ৯. Avatar-কে সত্যিই নিজের মতো বানান (৩০ মিনিট)

Avatar Studio-তে নিজের ৩টা ছবি দেওয়া যায়: মুখ বন্ধ, অল্প খোলা, পুরো খোলা।

1. নিজের একটা পরিষ্কার ছবি তুলুন: সামনে থেকে, সমান আলো, মুখ বন্ধ।
2. যে image AI ছবি edit করতে পারে (যেমন Google Gemini বা ChatGPT) সেখানে নিজের ছবিটা দিয়ে লিখুন:

```text
Turn this photo of me into a friendly 2D cartoon avatar. Keep my face shape, hairstyle,
glasses and skin tone recognizable. Head and shoulders, facing the camera, mouth closed,
plain solid green background (#00FF00), clean flat colors, no text. Square image.
```

3. **একই chat-এ**, এক এক করে:

```text
Same image, change only the mouth: slightly open, as if saying "e". Nothing else moves.
```
```text
Same image, change only the mouth: wide open, as if saying "aa". Nothing else moves.
```

4. তিনটা ছবি `closed.png`, `half.png`, `open.png` নামে save করে Avatar Studio-র ৩টা ঘরে দিন, তারপর Preview।

**মাথা লাফাচ্ছে?** মানে তিন ছবিতে মাথার জায়গা এক নয়। সমাধান: Canva বা Photopea-তে `closed.png` নিচে রেখে ওপরের ছবি থেকে **শুধু মুখের অংশ** কেটে বসান। তাহলে মুখ ছাড়া কিছুই নড়বে না।

**সবুজ জামা পরবেন না**; background মোছার সময় জামাও মুছে যাবে।

## ১০. আরও বাস্তব avatar চাইলে: HeyGen

1. [heygen.com](https://www.heygen.com)-এ free account দিয়ে আগে পরীক্ষা করুন।
2. **Avatar** তৈরির অংশে নিজের ছবি (Photo Avatar) বা ছোট video দিন, আর সম্মতির ধাপ শেষ করুন।
3. Script লিখুন বা নিজের `voice.mp3` দিন, ১ মিনিটের মধ্যে রেখে তৈরি করুন।
4. Bengali উচ্চারণ আর ঠোঁটের মিল ভালো লাগলে তবেই Creator plan ভাবুন (watermark ছাড়া, 1080p)।

---

# Part C: পুরো Tutorial জোড়া দেওয়া

## ১১. ৩ মিনিটের tutorial, ধাপে ধাপে

| ধাপ | কী করবেন | ফল |
|---|---|---|
| ১ | Claude দিয়ে script table (§৪) | `script.md` |
| ২ | Command গুলো নিজে চালিয়ে যাচাই | ভুল নেই |
| ৩ | কণ্ঠ (§৪, ৫ বা ৬) | `voice.mp3` |
| ৪ | Avatar Studio | `avatar.mp4` |
| ৫ | কণ্ঠ শুনতে শুনতে OBS-এ screen record (Module 19 Part C) | `screen.mp4` |
| ৬ | দরকার হলে diagram: Remotion/Manim (Module 19 Part B) | `diagram.mp4` |
| ৭ | Editor-এ জোড়া | `final.mp4` |

**CapCut-এ জোড়া:**
1. Project 1920×1080। নিচের track-এ `screen.mp4`।
2. ওপরের track-এ `avatar.mp4`। ছোট করে ডান-নিচের কোণায় রাখুন (পর্দার প্রায় ২০–২৫%)।
3. Avatar clip বাছুন → **Remove background / Chroma key** → সবুজ রং বাছুন।
4. `avatar.mp4`-এর ভেতরেই কণ্ঠ আছে, তাই আলাদা করে `voice.mp3` বসাবেন না (নইলে দুবার শোনাবে)।
5. বড় command বা diagram দেখানোর সময় avatar লুকান; শুরু, শেষ আর ব্যাখ্যার জায়গায় দেখান।
6. Subtitle: §৭-এর version A।

DaVinci Resolve-এ একই কাজ: avatar clip-এ **3D Keyer** বা **Delta Keyer** effect দিয়ে সবুজ মুছুন।

## ১২. পরের video দ্রুত করার কৌশল

- একটা **template project** রাখুন: intro, avatar-এর জায়গা, font, outro সাজানো। প্রতিবার শুধু file বদলান।
- এই কাজটা skill বানান (Module 07):

```markdown
---
name: avatar-tutorial
description: Plans a Bengali technical tutorial with my AI voice and cartoon avatar. Use when I ask for a tutorial script or say "avatar tutorial".
---
# Avatar tutorial
1. Ask for topic, viewer level and length if missing.
2. Write the script table: Line | Narration | On screen | Avatar (show/hide) | Seconds.
3. Make version A (subtitle spelling) and version B (voice spelling, terms as pronounced).
4. List every command to test before recording, for Linux and Windows.
5. Mark lines that need a diagram and write a Remotion or Manim request for each.
6. Give title, description, chapters and 3 thumbnail ideas.
```

## ১৩. নিয়ম আর সততা

| কী ব্যবহার করলেন | YouTube-এ "AI use" জানাতে হবে? |
|---|---|
| নিজের কণ্ঠ clone করে voiceover | YouTube-এর তালিকায় এটা জানানো **বাধ্যতামূলক নয়** |
| স্পষ্ট কার্টুন avatar | সাধারণত না (অবাস্তব animation) |
| বাস্তবের মতো দেখতে AI avatar (HeyGen) | **হ্যাঁ, জানিয়ে দিন** |

উৎস: https://support.google.com/youtube/answer/14328491

- **শুধু নিজের** কণ্ঠ আর চেহারা, বা লিখিত অনুমতি আছে এমন মানুষের।
- `ref-short.wav`, `ref-long.mp3` আর clone করা voice কাউকে দেবেন না; এগুলো দিয়ে আপনার নামে প্রতারণা সম্ভব। Public GitHub repo-তেও রাখবেন না।
- পরিবার আর অফিসকে জানিয়ে রাখুন: ফোনে আপনার কণ্ঠে টাকা চাইলে আগে call back করে যাচাই করবে।

## ১৪. সমস্যা আর সমাধান

| সমস্যা | সমাধান |
|---|---|
| Preview আর Record চাপা যায় না | আগে audio file দিন |
| Recording আটকে আটকে যায় | Tab সামনে রাখুন, অন্য ভারী app বন্ধ করুন |
| মুখ সবসময় খোলা | নমুনায় শব্দ বা music আছে; পরিষ্কার কণ্ঠ দিন, music পরে editor-এ যোগ করুন |
| `.webm` file editor নেয় না | Chrome/Edge update করে আবার record করুন, অথবা HandBrake (free) দিয়ে MP4 করুন |
| Avatar-এর চারপাশে সবুজ দাগ | Chroma key-র intensity/shadow অল্প বাড়ান |
| Clone আমার মতো শোনায় না | শব্দহীন ঘরে নমুনা আবার নিন, transcript হুবহু মেলান |

## 🛠 Hands-on

1. `ref-short.wav` আর `ref-short.txt` তৈরি করুন।
2. একই ৩টা বাক্য নিজে record করে আর Maya দিয়ে বানিয়ে পাশাপাশি শুনুন; কোনটা রাখবেন ঠিক করুন।
3. তৈরি কার্টুন দিয়ে ২০ সেকেন্ডের `avatar.mp4` বানান।
4. নিজের ছবি থেকে ৩টা মুখের ছবি বানিয়ে আবার করুন।
5. ৩ মিনিটের একটা tutorial §১১ মেনে শেষ করুন।

## ✅ Checkpoint

- [ ] আমার কাজের জন্য কোন কণ্ঠের পথ ঠিক, আর কোনটার license monetized video-তে চলে, জানি।
- [ ] নিজের কণ্ঠের পরিষ্কার নমুনা আছে, নিরাপদ জায়গায়।
- [ ] Avatar Studio দিয়ে নিজের মতো avatar বানাতে পারি।
- [ ] Screen, avatar, কণ্ঠ আর subtitle জোড়া দিয়ে একটা tutorial বানিয়েছি।
- [ ] কখন AI ব্যবহার জানাতে হবে বুঝি।

**পরবর্তী:** [Module 23: AI দল দিয়ে অফিস চালানো](23-ai-office-team.md)
