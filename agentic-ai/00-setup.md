# Module 00: প্রস্তুতি: Terminal, API Key ও বিনা টাকার Lab

[Course home](README.md) | [পরবর্তী: Agentic AI-র ধারণা ও Model Routing ➡](01-mental-models-and-routing.md)

**Level:** Beginner · **সময়:** ১–২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

এই module-এ রান্নাঘর গোছানো হবে: কোন যন্ত্র লাগবে, API key কী, আর কীভাবে **এক টাকাও খরচ না করে** পুরো course-এর lab চালাবেন।

## 0.1 🍋 গল্পে বুঝি

মনে করুন তিনজন খুব বুদ্ধিমান বন্ধু দূরের শহরে থাকে: ChatGPT, Claude আর DeepSeek। আপনি তাদের **চিঠি** লেখেন, তারা **উত্তর** পাঠায়।

- **API** = ডাকঘরের ঠিকানা, যেখানে চিঠি যায়।
- **API key** = আপনার গোপন সিল। সিল দেখে তারা বোঝে চিঠি আপনার, আর খরচও আপনার নামে লেখে।
- **Token** = চিঠির শব্দের টুকরো। টুকরো গুনে টাকা নেয়।
- **n8n** = আপনার সহকারী, যে নিজে থেকে চিঠি পাঠায়, উত্তর পড়ে, তারপর কাজ করে।

সিল চুরি হলে চোর আপনার টাকায় চিঠি পাঠাবে। তাই সিল কখনো কাউকে দেখাবেন না।

## 0.2 কেন এত গোছানো দরকার (Engineering reasoning)

| সিদ্ধান্ত | না করলে কী ভাঙে | বিনিময়ে কী দিতে হয় |
|---|---|---|
| Key থাকবে environment variable-এ, code-এ নয় | Key git-এ চলে যায়, কয়েক মিনিটে bot চুরি করে | প্রতি terminal-এ একবার load করতে হয় |
| শেখার সময় practice server | একটা ভুল loop হাজার call করে bill বানায় | উত্তরগুলো আসল বুদ্ধির নয়, বানানো |
| Provider-এর console-এ monthly limit | মাসের শেষে চমকে ওঠা bill | Limit ছুঁলে service থামবে |
| Docker দিয়ে n8n | "আমার কম্পিউটারে চলে" সমস্যা | Docker শিখতে হয় ([Docker Basics](../devops/09-docker-basics.md)) |

## 0.3 তিন model: প্রথম পরিচয়

দাম: USD, প্রতি ১০ লাখ (1M) token, ডিসেম্বর ২০২৬-এ official page থেকে নেওয়া। দাম বদলায়, কাজের আগে মিলিয়ে নিন।

| | ChatGPT (OpenAI) | Claude (Anthropic) | DeepSeek |
|---|---|---|---|
| সস্তা ও দ্রুত | `gpt-6-luna` 0.10 / 0.50 | `claude-haiku-5-5` 0.10 / 0.50 ¹ | `deepseek-flash` 0.30 / 1.20 ² |
| মাঝারি | `gpt-6.1-terra` 1 / 5, `gpt-6.2-sol` 2 / 10 | `claude-sonnet-5-6` 2 / 10 | `deepseek-v4-pro` 1.32 / 3.96 ² |
| Frontier (সবচেয়ে শক্তিশালী) | `gpt-6.3-astra` 8 / 40 | `claude-opus-5-6` 4 / 20, `claude-fable-5-2` 8 / 40 | নেই |
| Key পাবেন | platform.openai.com | platform.claude.com | platform.deepseek.com |
| Key-এর header | `Authorization: Bearer ...` | `x-api-key: ...` | `Authorization: Bearer ...` |

(সংখ্যা = input / output) ¹ 100K token পর্যন্ত prompt-এ; তার বেশি হলে 0.50 / 2.50। ² Peak সময়ের দাম; off-peak-এ অর্ধেক। Peak হলো সোম–শুক্র বাংলাদেশ সময় সকাল ৭টা–১০টা ও দুপুর ১২টা–বিকেল ৪টা।

💡 খেয়াল করুন: "DeepSeek সবসময় সবচেয়ে সস্তা" কথাটা এখন আর সত্য নয়। ছোট কাজে `gpt-6-luna` আর `claude-haiku-5-5` তার চেয়েও সস্তা। তাই মুখস্থ নয়, **মেপে** সিদ্ধান্ত নেবেন।

## 0.4 Install ও প্রতিটি command-এর মানে

### Windows ব্যবহারকারী

সবচেয়ে সহজ পথ WSL2 (Windows-এর ভেতরে আসল Linux)। PowerShell (Administrator):

```powershell
wsl --install -d Ubuntu
```

| অংশ | কাজ |
|---|---|
| `wsl` | Windows Subsystem for Linux চালানোর program |
| `--install` | দরকারি সব feature চালু ও install করো |
| `-d Ubuntu` | d = distribution; কোন Linux চাই |

তারপর Docker Desktop install করে Settings → Resources → WSL integration থেকে Ubuntu চালু করুন। এরপর course-এর সব command **Ubuntu terminal**-এ দিন।

### Ubuntu / WSL

```bash
sudo apt update && sudo apt install -y python3 python3-venv curl jq git openssl
```

| অংশ | কাজ |
|---|---|
| `sudo` | admin ক্ষমতায় চালাও |
| `apt update` | দোকানের তালিকা নতুন করো |
| `&&` | আগেরটা সফল হলে তবেই পরেরটা |
| `-y` | সব প্রশ্নে "yes" |
| `curl` | terminal থেকে API-তে চিঠি পাঠায় |
| `jq` | JSON সুন্দর করে দেখায় ও কেটে নেয় |

```bash
git clone https://github.com/engr-shahriar/KnowledgeBase.git
cd KnowledgeBase/agentic-ai/labs
python3 --version      # 3.10 বা বেশি; MCP-র lab-এ 3.11+
docker --version       # Module 03 থেকে লাগবে
```

### `labs/` folder-এ কী আছে

| File | কাজ |
|---|---|
| `mock_llm.py` | বিনা টাকার নকল AI server |
| `llm.py` | তিন provider-এর জন্য একটাই `ask()` function |
| `practice.env` / `real.env.example` | practice ও আসল mode-এর setting |
| `m01_*.py` ... `m10_*.py` | module অনুযায়ী lab |
| `n8n/` | docker-compose ও import করার মতো ৯টা workflow |
| `tools/` | Module 11–18-এর framework উদাহরণ |

## 0.5 🧪 Lab: তিন বন্ধুকে প্রথম চিঠি

### ধাপ ১: Practice server চালু

Terminal ১:

```bash
python3 mock_llm.py
```

```
Practice AI server: http://localhost:8900
```

### ধাপ ২: Setting load

Terminal ২:

```bash
set -a; source practice.env; set +a
```

| অংশ | কাজ |
|---|---|
| `set -a` | এরপর যত variable তৈরি হবে সব child program-ও দেখবে (auto-export) |
| `source practice.env` | file-এর লাইনগুলো এই terminal-এ চালাও |
| `set +a` | auto-export বন্ধ করো |

### ধাপ ৩: প্রথম call

```bash
python3 llm.py
```

Expected output (practice mode, সময় আলাদা হবে):

```
✅ deepseek  deepseek-flash      10 ms  $0.000092  (practice উত্তর) আপনি লিখেছেন: এক বাক্যে বলো: AI agent কী?
✅ openai    gpt-6-luna           1 ms  $0.000044  (practice উত্তর) ...
✅ anthropic claude-opus-5-6      1 ms  $0.000840  (practice উত্তর) ...
```

Practice server-এর `$` হলো "আসল হলে কত লাগত" তার আনুমানিক হিসাব, কোনো টাকা কাটে না।

### ধাপ ৪ (ঐচ্ছিক): আসল AI

⚠️ Practice server বানানো উত্তর দেয়। আসল model-এর আচরণ দেখতে নিজের key লাগবে, আর তাতে সামান্য খরচ হবে।

```bash
cp real.env.example real.env       # copy বানাও
nano real.env                      # key বসাও
chmod 600 real.env                 # শুধু আমি পড়তে পারব (6 = পড়া+লেখা, 0 = কিছুই না)
env -u OPENAI_BASE_URL -u ANTHROPIC_BASE_URL -u DEEPSEEK_BASE_URL bash   # practice ঠিকানা মুছে নতুন shell
set -a; source real.env; set +a
python3 llm.py
```

`env -u NAME` মানে "এই variable বাদ দিয়ে চালাও"। এটা না করলে আসল key নিয়েও চিঠি practice server-এ যাবে।

⚠️ Provider-এ যা পাঠান তা তাদের server-এ যায়। গ্রাহকের গোপন তথ্য দিয়ে test করবেন না। Provider-এর data retention নীতি পড়ে নিন (যেমন `claude-opus-5-6` ব্যবহারে ৩০ দিনের data retention লাগে)।

### 💥 ইচ্ছা করে ভাঙি

**ভাঙা ১: key নেই**

```bash
env -u DEEPSEEK_API_KEY python3 llm.py
```

```
❌ deepseek  DEEPSEEK_API_KEY সেট করা নেই। আগে export করুন (Module 00 দেখুন)।
```

**সমাধান:** `set -a; source practice.env; set +a` আবার দিন। নতুন terminal খুললেই আবার লাগে।

**ভাঙা ২: server বন্ধ**

Terminal ১-এ `Ctrl+C`, তারপর `python3 llm.py`:

```
❌ deepseek  সংযোগ হয়নি http://localhost:8900/chat/completions: [Errno 111] Connection refused
```

কয়েক সেকেন্ড দেরি হবে, কারণ `llm.py` ১, ২, ৪ সেকেন্ড থেমে আবার চেষ্টা করে। **সমাধান:** Terminal ১-এ server আবার চালান।

## 0.6 ✅ Mini-rubric

- [ ] `python3 llm.py`-তে তিনটা ✅ এসেছে।
- [ ] `git status`-এ `real.env` দেখা যায় না (`.gitignore` কাজ করছে)।
- [ ] না দেখে বলতে পারি: token কী, আর key কেন code-এ লেখা যাবে না।

---

[Course home](README.md) | [পরবর্তী: Agentic AI-র ধারণা ও Model Routing ➡](01-mental-models-and-routing.md)
