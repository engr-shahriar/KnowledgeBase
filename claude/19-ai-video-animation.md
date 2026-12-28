# Module 19: AI দিয়ে Video: Animated Storyline, Explainer আর Technical Tutorial

> **কেন এটা জরুরি:** Module 18-এ Claude দিয়ে আইডিয়া, script, title আর SEO শিখেছেন। কিন্তু video নিজে বানাতে আলাদা AI tool লাগে: ছবি, video clip, কণ্ঠস্বর (voiceover), music। এই module-এ দেখবেন Claude-কে "পরিচালক" (director) বানিয়ে অন্য AI tool দিয়ে কীভাবে ধাপে ধাপে তিন ধরনের video বানানো যায়: গল্পভিত্তিক animated video, faceless explainer, আর screen-recording technical tutorial।

**সময়:** ৩–৪ ঘণ্টা (প্রথম ১ মিনিটের video সহ) · **Level:** Power user → Builder · **লাগবে:** claude.ai account (Pro হলে ভালো), অন্তত একটা AI video tool-এর free account, ElevenLabs free account, CapCut বা DaVinci Resolve; Part B-র জন্য Claude Code আর Node.js 18+ বা Python 3.10+

> **মনে রাখুন:** Claude নিজে video, ছবি বা কণ্ঠস্বর তৈরি করে না। Claude পরিকল্পনা করে, গল্প আর script লেখে, প্রতিটা shot-এর জন্য নিখুঁত prompt লেখে, subtitle বানায়, আর Claude Code দিয়ে code-চালিত animation (Remotion, Manim) বানায়। ছবি, video আর কণ্ঠস্বর আসে অন্য tool থেকে। Tool আর দামের তথ্য December 2026-এ যাচাই করা; এই বাজার খুব দ্রুত বদলায়, তাই ব্যবহারের আগে tool-এর নিজের site দেখে নিন।

---

## ১. বড় ছবি: Claude পরিচালক, অন্য tool গুলো crew

একটা সিনেমার কথা ভাবুন। পরিচালক (Claude) গল্প, চরিত্র, প্রতিটা দৃশ্য কেমন হবে সব ঠিক করেন। ক্যামেরাম্যান (video AI), শিল্পী (image AI), কণ্ঠশিল্পী (voice AI) আর editor (CapCut/DaVinci) সেই নির্দেশ মেনে কাজ করেন।

```
Claude: গল্প → চরিত্রের বর্ণনা → script → shot list → প্রতিটা shot-এর prompt
   ↓
Image AI: চরিত্র আর দৃশ্যের ছবি (reference)
   ↓
Video AI: ছবি থেকে ৫–১০ সেকেন্ডের clip (image-to-video)
   ↓
Voice AI: সংলাপ / narration;  Music AI: background music
   ↓
Editor (আপনি): সব clip জোড়া, subtitle, transition → Export → YouTube
```

### তিন ধরনের video, তিনটা আলাদা পথ

| ধরন | উদাহরণ | মূল tool | কঠিনতা |
|---|---|---|---|
| **A. Animated storyline** | কার্টুন গল্প, নীতিকথা, ইতিহাসের গল্প, ছোটদের গল্প | Image AI + Video AI + Voice AI | মাঝারি (চরিত্র একরকম রাখাই চ্যালেঞ্জ) |
| **B. Code-চালিত animation / explainer** | ডায়াগ্রাম, গণিত, flowchart, text animation, intro/outro | Claude Code + Remotion বা Manim | মাঝারি (কিন্তু খুব নিখুঁত আর সস্তা) |
| **C. Technical tutorial** | software শেখানো, coding, "কীভাবে করবেন" | Screen recorder (OBS) + Claude script + ঐচ্ছিক AI voice | সহজ |

## ২. Tool-এর মানচিত্র (December 2026)

| কাজ | জনপ্রিয় tool | কী দেখে বাছবেন |
|---|---|---|
| গল্প, script, prompt, পরিকল্পনা | **Claude** | |
| ছবি / চরিত্র ডিজাইন | Midjourney, Adobe Firefly, Leonardo, Ideogram, ChatGPT image, Google Gemini image | চরিত্রকে একরকম রাখার feature (character reference) |
| ছবি থেকে video / লেখা থেকে video | **Google Veo 3.1**, **Kling 3.0**, **Runway Gen-4.5**, Seedance 2.0, Higgsfield, Pika, Luma, Hailuo (MiniMax), LTX (open-weights) | প্রতি clip-এর দৈর্ঘ্য (সাধারণত ৫–১৫ সেকেন্ড), character consistency, lip sync, নিজস্ব sound আছে কি না |
| Voiceover / চরিত্রের কণ্ঠ | **ElevenLabs** (Bengali সহ বহু ভাষা), Google/Microsoft-এর TTS | ভাষা আর উচ্চারণের মান, commercial license |
| Talking avatar (মুখে কথা বলা মানুষ) | HeyGen, Synthesia; free কার্টুন avatar: **[Module 22](22-voice-avatar-tutorials.md)** | শুধু নিজের চেহারা বা স্টক avatar ব্যবহার করুন |
| Music আর sound effect | Suno, Udio, ElevenLabs Music/SFX, YouTube Audio Library (free) | commercial use-এর অনুমতি |
| Edit, subtitle | CapCut, DaVinci Resolve (free), Descript, Premiere Pro | Bengali font আর auto-caption |
| Code-চালিত animation | **Remotion** (React), **Manim** (Python), Motion Canvas | Claude Code দিয়ে লেখানো যায় |
| Screen recording | **OBS Studio** (free, Linux/Windows/Mac), Windows Snipping Tool, Xbox Game Bar | 1080p, ৩০fps, mic-এর মান |

> **Sora নিয়ে সতর্কতা:** OpenAI-এর Sora web/app ২০২৬-এর এপ্রিলে বন্ধ হয়েছে আর API সেপ্টেম্বর ২০২৬-এ শেষ হয়েছে। পুরনো tutorial-এ Sora দেখলে এর বদলে Veo, Kling বা Runway ব্যবহার করুন।

**নতুনদের জন্য পরামর্শ:** একটা video tool (যেমন Kling বা Veo, যেটার free credit আছে), ElevenLabs আর CapCut দিয়ে শুরু করুন। সব tool একসাথে শেখার চেষ্টা করবেন না।

---

# Part A: Animated Storyline (গল্পভিত্তিক animated video)

একটা ১–২ মিনিটের animated গল্প বানাতে সাধারণত ১০–২০টা ছোট shot লাগে (প্রতিটা ৫–৮ সেকেন্ড)। নিচের ৯টা ধাপ অনুসরণ করুন।

## ৩. ধাপ ১: একটা "Animation Studio" Project বানান

claude.ai-তে নতুন project (Module 06), নাম **My Animation Studio**। Project instructions-এ লিখুন:

```
You are my animation director and screenwriter.
- Story language for narration/dialogue: Bengali (natural, spoken style, simple words for kids and adults).
- All image/video generation prompts: English, very visual, concrete, one shot per prompt.
- Always keep characters 100% consistent: reuse the exact character descriptions from the "Character Bible" file word for word in every prompt.
- Visual style for this channel: [e.g. "2D storybook illustration, soft watercolor textures, warm colors"].
- Each shot is 5-8 seconds. One action per shot. No text inside the video.
```

পরে Character Bible আর style guide এই project-এর knowledge-এ রাখবেন, যাতে প্রতিটা নতুন chat-এ Claude সেগুলো মনে রাখে।

## ৪. ধাপ ২: গল্পের আইডিয়া আর logline

```
Give me 10 story ideas for a 90-second animated YouTube video for Bengali kids (age 6-12).
Theme: honesty. Setting: a village in Bangladesh.
For each: a one-line logline, the main character, the twist, and the moral.
Then recommend the best one for a first video and explain why in 2 lines.
```

একটা বাছাই করে বলুন: "Idea 3 নিলাম। এটা ৬টা দৃশ্যে (scene) ভাগ করে ৯০ সেকেন্ডের গল্প লেখো।"

## ৫. ধাপ ৩: Character Bible (চরিত্র যেন প্রতিটা shot-এ একরকম থাকে)

AI video-র সবচেয়ে বড় সমস্যা: এক shot-এ চরিত্রের জামা লাল, পরের shot-এ নীল। সমাধান হলো প্রতিটা চরিত্রের একটা স্থির, বিস্তারিত বর্ণনা, যা প্রতিটা prompt-এ **হুবহু** কপি হবে।

```
Create a Character Bible for this story. For each character write ONE fixed English description block
(50-70 words) covering: age, body type, face, hair, skin tone, exact clothing with colors,
one signature accessory, and the art style. Also give each character a short ID like [RIMI].
Then write a 40-word "World Style" block for backgrounds, lighting and color palette.
Format as a table I can save as a file.
```

এটা `character-bible.md` নামে save করে project knowledge-এ যোগ করুন।

## ৬. ধাপ ৪: Script → Shot list

```
Turn the story into a shot list table with these columns:
Shot # | Duration (sec) | Scene | Characters | Camera (wide/medium/close-up, movement) |
Action (one action only) | Narration or dialogue in Bengali | Sound effects | Image prompt (English) | Video motion prompt (English)

Rules:
- 12-16 shots, total 90 seconds.
- Image prompt = Character Bible block(s) + World Style block + this shot's scene and pose.
- Video motion prompt = only what moves (character action, camera move), 1-2 sentences.
```

ফলাফল একটা table, যেটা আপনার পুরো production-এর মানচিত্র। এটাকে spreadsheet হিসেবে চাইলে বলুন "Make this a CSV"।

## ৭. ধাপ ৫: চরিত্রের reference ছবি বানান

1. Image tool খুলুন (যেমন Midjourney, Firefly বা Leonardo)।
2. প্রথমে **প্রতিটা চরিত্রের একটা পরিষ্কার "character sheet"** বানান: সাদা background, সামনে থেকে, পুরো শরীর। Prompt Claude-কে দিয়ে লেখান:
   ```
   Write an image prompt for a character reference sheet of [RIMI]: full body, front view and side view,
   plain white background, same style as the World Style block.
   ```
3. সবচেয়ে ভালো ছবিটা `rimi-ref.png` নামে save করুন। এটাই "reference image"।
4. এরপর প্রতিটা shot-এর ছবি বানানোর সময় tool-এর **character reference / image reference** option-এ এই ছবিটা দিন, আর shot list-এর image prompt paste করুন।
5. প্রতিটা shot-এর ছবি `shot01.png`, `shot02.png` এভাবে নাম দিয়ে রাখুন।

> **টিপ:** আগে সব shot-এর ছবি (storyboard) বানিয়ে দেখে নিন গল্পটা চোখে ঠিক লাগছে কি না। ছবি সস্তা, video দামি। ছবি পর্যায়েই ভুল ঠিক করুন।

## ৮. ধাপ ৬: ছবি থেকে video (image-to-video)

1. Video tool খুলুন (Kling, Veo, Runway...)। **Image-to-video** mode বাছুন।
2. `shot01.png` upload করুন, shot list-এর "Video motion prompt" paste করুন। যেমন: `The girl slowly turns her head toward the river and smiles. Slow camera push-in.`
3. দৈর্ঘ্য ৫ সেকেন্ড, aspect ratio YouTube-এর জন্য 16:9, Shorts-এর জন্য 9:16।
4. প্রথমে কম মানে (draft/low resolution) একবার চালিয়ে দেখুন, ঠিক থাকলে চূড়ান্ত মানে বানান। এতে credit বাঁচে।
5. খারাপ ফল হলে Claude-কে বলুন কী ভুল হয়েছে:
   ```
   Shot 4 video: the boy's hands look distorted and he walks backwards. Rewrite the motion prompt
   to be simpler and avoid hand close-ups. Give me 3 alternatives.
   ```

**ভালো video prompt-এর নিয়ম:** এক shot-এ একটাই কাজ; ক্যামেরার নড়াচড়া স্পষ্ট লিখুন (slow pan left, static, push-in); হাতের খুঁটিনাটি আর লেখা (text) এড়িয়ে চলুন; ছোট আর বাস্তব নড়াচড়া চান।

## ৯. ধাপ ৭: কণ্ঠস্বর (voiceover) আর সংলাপ

1. Claude-কে বলুন narration আর সংলাপ আলাদা করে দিতে:
   ```
   From the shot list, export only the Bengali narration and dialogue as a numbered list,
   one line per shot, with the speaker ID and an emotion tag like (happy), (whispering).
   Keep each line short enough to be spoken within the shot duration.
   ```
2. [elevenlabs.io](https://elevenlabs.io)-এ ঢুকে Text to Speech খুলুন, একটা voice বাছুন (narrator-এর জন্য একটা, প্রতিটা চরিত্রের জন্য আলাদা)। ভাষা Bengali সঠিকভাবে উচ্চারণ হচ্ছে কি না কয়েকটা লাইনে পরীক্ষা করুন।
3. প্রতিটা লাইন আলাদা audio file হিসেবে download করুন (`line01.mp3`...)।
4. কিছু video tool (Veo, Kling) নিজেই কথা আর sound বানাতে পারে, কিন্তু Bengali উচ্চারণ ভালো না-ও হতে পারে। সাধারণত আলাদা voiceover বেশি নিয়ন্ত্রণযোগ্য।

> **কণ্ঠস্বর clone করা:** ধাপে ধাপে [Module 22](22-voice-avatar-tutorials.md)-এ। শুধু নিজের কণ্ঠ, বা লিখিত অনুমতি আছে এমন কারো কণ্ঠ clone করুন। বিখ্যাত মানুষের কণ্ঠ নকল করা নিষিদ্ধ আর আইনত ঝুঁকিপূর্ণ।

## ১০. ধাপ ৮: Music, sound আর edit

1. Background music: YouTube Audio Library (free, নিরাপদ) অথবা Suno/ElevenLabs Music (license দেখে নিন)। Claude-কে mood জিজ্ঞেস করুন: "Suggest music mood and tempo for each scene."
2. CapCut বা DaVinci Resolve খুলুন:
   - সব video clip ক্রমানুসারে timeline-এ রাখুন।
   - প্রতিটা voice line সংশ্লিষ্ট clip-এর নিচে রাখুন।
   - Music সবচেয়ে নিচের track-এ, volume কমিয়ে (−18 থেকে −22 dB) যাতে কথা পরিষ্কার শোনা যায়।
   - Transition: সাধারণ "cross dissolve"-ই যথেষ্ট।
3. **Bengali subtitle:** Claude-কে বলুন:
   ```
   Create an .srt subtitle file in Bengali from this narration list. Shot durations are in the table.
   Start at 00:00:00,000 and keep each subtitle under 42 characters per line.
   ```
   Output `story.srt` নামে save করে editor-এ import করুন (font হিসেবে Noto Sans Bengali বা Hind Siliguri বাছুন)।
4. Export: 1080p, H.264, 30fps।

## ১১. ধাপ ৯: Publish আর পুনর্ব্যবহারযোগ্য skill

- Title, description, thumbnail ধারণা Module 18-এর মতো বানান।
- YouTube Studio-তে upload করার সময় **"Altered or synthetic content"** প্রশ্নে "Yes" দিন, কারণ বাস্তবসম্মত দেখতে AI-তৈরি দৃশ্য আছে (নিয়ম §১৯ দেখুন)।
- পুরো process টা একটা skill বানিয়ে রাখুন (Module 07), নাম `storyboard-director`:

```markdown
---
name: storyboard-director
description: Turns a story idea into a Character Bible, a shot list with English image/video prompts, Bengali narration lines and an SRT file. Use when I ask for an animated story video plan.
---
# Storyboard director
1. Ask for: theme, audience age, length in seconds, visual style.
2. Write a 6-scene story in simple spoken Bengali.
3. Create the Character Bible (fixed 50-70 word English block per character + World Style block).
4. Create the shot list table (5-8 sec per shot, one action per shot).
5. Every image prompt = Character Bible block + World Style block + shot details, copied word for word.
6. Export narration lines with speaker IDs and emotion tags.
7. Create an SRT file from the narration and shot durations.
```

**আনুমানিক খরচ (১.৫ মিনিটের video):** free credit দিয়ে পরীক্ষা সম্ভব; নিয়মিত বানালে একটা video tool-এর মাসিক plan (প্রায় $১০–৩৫) আর ElevenLabs-এর ছোট plan যথেষ্ট। দাম বদলায়, tool-এর pricing page দেখুন।

---

# Part B: Code দিয়ে Animation (Claude Code + Remotion / Manim)

AI video tool সুন্দর, কিন্তু মাঝে মাঝে হাত-পা বিকৃত হয় আর প্রতিবার আলাদা ফল দেয়। Diagram, text animation, chart, গণিত, flowchart, channel intro/outro-র জন্য **code-চালিত animation** অনেক ভালো: প্রতিবার হুবহু একই, নিখুঁত, আর credit লাগে না। আপনাকে code লিখতে হবে না, Claude Code লিখবে; আপনি শুধু বাংলায় বা ইংরেজিতে বলবেন কী চান।

| | Remotion | Manim |
|---|---|---|
| ভাষা | JavaScript/React | Python |
| ভালো যেখানে | Motion graphics, text, social video, intro/outro, data video | গণিত, বিজ্ঞান, diagram, ধাপে ধাপে ব্যাখ্যা |
| লাগবে | Node.js 18+ | Python 3.10+ |
| License | ব্যক্তি আর ছোট দলের জন্য free; বড় company-র জন্য paid license | Free (MIT) |

## ১২. Remotion দিয়ে প্রথম video (ধাপে ধাপে)

**ধাপ ১: Node.js install করুন** (না থাকলে)

| 🐧 Linux (Ubuntu/Debian) | 🪟 Windows (PowerShell) |
|---|---|
| `curl -fsSL https://deb.nodesource.com/setup_22.x \| sudo -E bash -`<br>`sudo apt install -y nodejs` | `winget install OpenJS.NodeJS.LTS` |

যাচাই: `node -v` (v18 বা তার বেশি হওয়া উচিত)।

**ধাপ ২: নতুন Remotion project বানান** (Linux আর Windows-এ একই command)

```bash
npx create-video@latest --yes --blank my-video
cd my-video
npm install
```

**ধাপ ৩: Remotion-এর Claude Code skill install করুন** (যেকোনো একটা পথ)

```bash
# পথ ১: plugin হিসেবে (Claude Code-এর সব project-এ পাওয়া যাবে)
claude plugin marketplace add remotion-dev/claude-code-plugin
claude plugin install remotion@remotion

# পথ ২: শুধু এই project-এ skill হিসেবে
npx remotion skills add
```

Install-এর পর Claude Code বন্ধ করে আবার চালু করুন। (Claude desktop app-এ: Code → Customize → Plugins → Discover-এ "remotion" খুঁজে Add করা যায়।)

**ধাপ ৪: দুটো terminal খুলুন**

```bash
# Terminal 1: live preview (browser-এ Remotion Studio খুলবে)
npm run dev

# Terminal 2: Claude Code
claude
```

**ধাপ ৫: Claude Code-কে বলুন কী বানাতে হবে**

Plugin হিসেবে install করলে command `/remotion:remotion-create`, project skill হলে `/remotion-create`:

```
/remotion-create Make a 20-second 1920x1080 intro for my YouTube channel "Tech Bangla".
Dark blue background, the channel name appears letter by letter, then a subtitle
"সহজ বাংলায় প্রযুক্তি" fades in using the Noto Sans Bengali font from Google Fonts,
then a logo circle pops in. Smooth, modern, 30fps.
```

**ধাপ ৬: একটা একটা করে পরিবর্তন চান** আর Terminal 1-এর preview দেখুন:
- "Make the letters appear faster, 0.05 seconds each."
- "Add a soft whoosh sound when the logo appears; use the file public/whoosh.mp3."

**ধাপ ৭: Render করুন:** Claude Code-কে বলুন `/remotion-render` (plugin হলে `/remotion:remotion-render`)। ফলাফল `out/` folder-এ MP4 হিসেবে পাবেন।

## ১৩. Manim দিয়ে explainer animation

**ধাপ ১: Install** (Manim-এর official guide: https://docs.manim.community)

| 🐧 Linux (Ubuntu/Debian) | 🪟 Windows (PowerShell) |
|---|---|
| `sudo apt install -y build-essential python3-dev libcairo2-dev libpango1.0-dev`<br>`python3 -m venv venv && source venv/bin/activate`<br>`pip install manim` | `py -m venv venv`<br>`venv\Scripts\activate`<br>`pip install manim` |

যাচাই: `manim --version`

**ধাপ ২: Claude Code-কে বলুন scene লিখতে**

```
Write a Manim Community scene in scene.py called HowInternetWorks.
Show a laptop icon on the left and a server icon on the right, draw an arrow labeled "Request",
then an arrow back labeled "Response". Add a Bengali title "ইন্টারনেট কীভাবে কাজ করে"
using Text(..., font="Noto Sans Bengali"). 15 seconds total. Then render it in low quality to test.
```

Claude Code যে ধরনের code লিখবে তার একটা ছোট নমুনা:

```python
from manim import *

class HowInternetWorks(Scene):
    def construct(self):
        title = Text("ইন্টারনেট কীভাবে কাজ করে", font="Noto Sans Bengali").to_edge(UP)
        laptop = RoundedRectangle(width=2, height=1.3, corner_radius=0.1).shift(LEFT * 4)
        server = Rectangle(width=1.3, height=2).shift(RIGHT * 4)
        req = Arrow(laptop.get_right(), server.get_left(), buff=0.2)
        req_label = Text("Request", font_size=28).next_to(req, UP)
        self.play(Write(title))
        self.play(Create(laptop), Create(server))
        self.play(GrowArrow(req), FadeIn(req_label))
        self.wait(1)
```

**ধাপ ৩: Render**

```bash
manim -pql scene.py HowInternetWorks   # দ্রুত, কম মান (পরীক্ষার জন্য)
manim -qh scene.py HowInternetWorks    # চূড়ান্ত, 1080p
```

ফলাফল `media/videos/scene/` folder-এ। Bengali লেখা ভাঙা দেখালে কম্পিউটারে Noto Sans Bengali font install করুন।

> **Community skill:** Claude Code-এর জন্য Manim skill-ও আছে (যেমন skills marketplace-এ "manim-video")। Install করার আগে SKILL.md পড়ে নিন, কারণ যেকোনো community skill আপনার কম্পিউটারে command চালাতে পারে (Module 07, 11)।

---

# Part C: Technical Tutorial Video (screen recording)

Software, coding বা "কীভাবে করবেন" ধরনের video-র জন্য সবচেয়ে কার্যকর আর বিশ্বাসযোগ্য উপায় হলো আসল screen record করা। AI এখানে পরিকল্পনা, script আর editing সহজ করে।

## ১৪. ধাপ ১: Claude দিয়ে tutorial-এর পরিকল্পনা

```
I'm making a 10-minute YouTube tutorial in Bengali: "How to install Git on Windows and make your first commit".
Audience: complete beginners. Give me:
1. A chapter outline with timestamps.
2. The exact demo steps and commands in order (what I click/type on screen).
3. A spoken script in simple Bengali for each step, keeping technical terms in English.
4. Common mistakes viewers will hit and where to mention them.
5. A "pre-recording checklist" (what to install/clean on my screen before recording).
```

**Demo আগে একবার চালিয়ে দেখুন।** Claude-এর দেওয়া command নিজে চালিয়ে নিশ্চিত হোন কাজ করে, কারণ video-তে ভুল command দর্শকের সময় নষ্ট করে।

## ১৫. ধাপ ২: Recording setup (OBS Studio)

1. Install:
   - 🐧 Linux: `sudo apt install obs-studio` (অথবা Flathub থেকে)
   - 🪟 Windows: `winget install OBSProject.OBSStudio`
2. OBS খুলে Settings → Video: Base আর Output resolution **1920x1080**, FPS **30**।
3. Settings → Output: Recording format **mkv** (crash হলেও file নষ্ট হয় না; পরে File → Remux Recordings দিয়ে mp4 করুন)।
4. Sources-এ "+" → **Display Capture** (পুরো screen) বা **Window Capture** (শুধু একটা app)।
5. Audio: Mic/Aux-এ আপনার microphone; Filters-এ **Noise Suppression** যোগ করুন।
6. Screen প্রস্তুতি: notification বন্ধ, desktop পরিষ্কার, terminal/editor-এর font size বড় (১৬–২০), browser-এ ব্যক্তিগত tab আর bookmark লুকান। **Password, API key বা email screen-এ দেখাবেন না।**

## ১৬. ধাপ ৩: Record করার দুটো পদ্ধতি

**পদ্ধতি ১: কথা বলতে বলতে record** (স্বাভাবিক, দ্রুত)। Claude-এর script পাশে বা দ্বিতীয় monitor-এ খোলা রাখুন। ভুল হলে থামুন, ২ সেকেন্ড চুপ থাকুন, আবার ওই বাক্য থেকে বলুন; পরে edit-এ ভুল অংশ কেটে দেবেন।

**পদ্ধতি ২: আগে নীরবে screen record, পরে voiceover।**
1. শুধু screen-এর কাজ record করুন, ধীরে ধীরে।
2. Claude-কে recording-এর ধাপগুলো বলে script-কে সময় অনুযায়ী সাজান।
3. নিজের কণ্ঠে record করুন, অথবা ElevenLabs দিয়ে voiceover বানান (AI voice ব্যবহার করলে description-এ জানিয়ে দিন)।

## ১৭. ধাপ ৪: Edit, zoom, subtitle, chapters

- **Zoom/highlight:** CapCut বা DaVinci-তে গুরুত্বপূর্ণ জায়গায় zoom-in (scale ১৫০%) দিন, যাতে ছোট লেখা মোবাইলেও পড়া যায়।
- **Subtitle:** CapCut-এর auto caption বা Descript দিয়ে transcript নিন; তারপর Claude-কে বলুন বানান ঠিক করতে আর technical term English রাখতে:
  ```
  Here is the auto-generated Bengali subtitle file (SRT). Fix spelling and grammar,
  keep all technical terms and commands in English, do not change the timestamps.
  ```
- **Chapters আর description:** transcript Claude-কে দিয়ে Module 18-এর মতো chapters, description, tags বানান।
- **Intro/outro:** Part B-র Remotion intro ব্যবহার করুন, প্রতিটা video-তে একই brand।
- **Commands ফাইল:** video-তে দেখানো সব command একটা GitHub Gist-এ রেখে description-এ link দিন (Git course-এর Gist module দেখুন)।

---

# Part D: Claude Code দিয়ে পুরো video pipeline-এর automation (Builder)

নিয়মিত video বানালে Claude Code-কে একটা "video factory" folder-এ কাজ করাতে পারেন: script থেকে voice, তারপর Remotion দিয়ে render।

## ১৮. ElevenLabs MCP যুক্ত করে voiceover automation

ElevenLabs-এর hosted MCP server আছে (`https://api.elevenlabs.io/v1/mcp`, OAuth দিয়ে login, API key copy করতে হয় না)।

```bash
# Claude Code-এ যুক্ত করুন (Linux আর Windows-এ একই)
claude mcp add --transport http elevenlabs https://api.elevenlabs.io/v1/mcp
# তারপর Claude Code-এর ভেতরে /mcp চালিয়ে elevenlabs বাছাই করে login করুন
```

claude.ai বা desktop app-এ: Settings → Connectors → Add custom connector → URL হিসেবে ওপরের ঠিকানা দিন (Module 12)।

**Folder গঠন আর CLAUDE.md:**

```
video-factory/
├── CLAUDE.md
├── scripts/      # প্রতিটা video-র script (Bengali)
├── audio/        # ElevenLabs থেকে আসা voice file
├── remotion/     # Remotion project (Part B)
└── out/          # চূড়ান্ত MP4
```

```markdown
# CLAUDE.md
This folder produces explainer videos for my Bengali YouTube channel.
Workflow for "make video <topic>":
1. Write a 60-second Bengali script to scripts/<slug>.md (short sentences, technical terms in English).
2. Split it into scenes of 5-8 seconds; save scenes as scripts/<slug>.json (text + duration).
3. Use the elevenlabs MCP to generate one audio file per scene into audio/<slug>/, voice: "<my voice name>".
4. In remotion/, create a composition that shows each scene's key words as animated text,
   synced to the audio durations. Use Noto Sans Bengali.
5. Render to out/<slug>.mp4 and report the file path and total duration.
Never upload anything to YouTube. Ask me before spending more than 5,000 ElevenLabs characters.
```

এরপর Claude Code-এ শুধু লিখুন: `make video "What is DNS"`। Claude Code ধাপগুলো চালাবে, প্রতিটা ধাপে আপনার অনুমতি চাইবে (Module 10-এর permission)। শেষে আপনি দেখে ঠিক করে নিজে upload করবেন।

---

## ১৯. নিয়ম, সততা আর আইন (অবশ্যই পড়ুন)

1. **YouTube-এর AI disclosure:** বাস্তব মনে হয় এমন AI-তৈরি বা পরিবর্তিত মানুষ, জায়গা বা ঘটনা থাকলে upload-এর সময় "Altered or synthetic content"-এ Yes দিতে হয় (https://support.google.com/youtube/answer/14328491)। স্পষ্টত কার্টুন/কল্পনার animation, বা শুধু script লেখায় AI-এর সাহায্যে সাধারণত দরকার হয় না, তবে সন্দেহ হলে জানিয়ে দিন।
2. **Monetization:** YouTube একই ধাঁচের, কম পরিশ্রমের, বারবার তৈরি করা ("mass-produced", "inauthentic") content-এ monetization বন্ধ করে। প্রতিটা video-তে নিজের গল্প, নিজের ব্যাখ্যা, নিজের মূল্য যোগ করুন।
3. **চেহারা আর কণ্ঠ:** বাস্তব কোনো মানুষের চেহারা বা কণ্ঠ তাদের অনুমতি ছাড়া বানাবেন না। Deepfake আর ভুল তথ্য ছড়ানো নিষিদ্ধ।
4. **Copyright:** অন্যের কার্টুন চরিত্র (যেমন বিখ্যাত cartoon-এর চরিত্র), গান বা ছবি নকল করবেন না। নিজের মৌলিক চরিত্র বানান।
5. **Tool-এর license:** free plan-এ অনেক সময় watermark থাকে বা commercial use নিষেধ। Monetized channel-এ ব্যবহারের আগে tool-এর terms দেখুন।
6. **শিশুদের content:** ছোটদের জন্য video হলে YouTube-এ "Made for kids" ঠিকভাবে চিহ্নিত করুন।

## ২০. সমস্যা আর সমাধান

| সমস্যা | সমাধান |
|---|---|
| চরিত্রের চেহারা প্রতি shot-এ বদলায় | Character Bible হুবহু কপি করুন, reference image দিন, এক tool-এ পুরো video বানান |
| হাত/আঙুল বিকৃত | Close-up এড়ান, হাত পকেটে বা পেছনে রাখার কথা prompt-এ লিখুন |
| Video-তে লেখা ভুল আসে | Video-র ভেতরে text চাইবেন না; লেখা editor-এ বা Remotion দিয়ে যোগ করুন |
| Bengali উচ্চারণ ভুল | কঠিন শব্দ ভেঙে লিখুন, অন্য voice চেষ্টা করুন, দরকার হলে নিজে record করুন |
| Bengali font ভাঙা (Manim/Remotion) | Noto Sans Bengali install/load করুন, font নাম ঠিকভাবে লিখুন |
| Credit দ্রুত শেষ | আগে ছবি দিয়ে storyboard, draft মানে পরীক্ষা, তারপর চূড়ান্ত render |

## 🛠 Hands-on

1. "My Animation Studio" project বানিয়ে ৯০ সেকেন্ডের একটা গল্প, Character Bible আর shot list তৈরি করুন।
2. অন্তত ৩টা shot-এর ছবি আর video clip বানিয়ে CapCut-এ জোড়া দিন, Bengali voice আর SRT subtitle যোগ করুন।
3. Remotion দিয়ে আপনার channel-এর ১০ সেকেন্ডের intro বানিয়ে render করুন।
4. Manim দিয়ে একটা ছোট diagram animation বানান।
5. OBS দিয়ে ৩ মিনিটের একটা technical tutorial record করুন, Claude দিয়ে script আর chapters বানান।
6. (Builder) `video-factory` folder আর CLAUDE.md বানিয়ে একটা ৩০ সেকেন্ডের explainer automation চালান।

## ✅ Checkpoint

- [ ] Claude কোন কাজ করে আর কোন কাজ অন্য AI tool করে, পরিষ্কার বুঝি।
- [ ] Character Bible আর shot list দিয়ে চরিত্র একরকম রাখতে পারি।
- [ ] Image-to-video, voiceover, music আর subtitle জোড়া দিয়ে একটা video বানাতে পারি।
- [ ] Claude Code দিয়ে Remotion বা Manim-এ animation বানাতে পারি।
- [ ] OBS দিয়ে পরিষ্কার technical tutorial record করতে পারি।
- [ ] AI disclosure, কণ্ঠ/চেহারার অনুমতি আর copyright-এর নিয়ম জানি।

**পরবর্তী:** [Module 20: Context management, token optimization আর prompt caching](20-context-and-caching.md)
