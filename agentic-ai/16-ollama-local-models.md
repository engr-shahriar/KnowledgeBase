# Module 16: Ollama: নিজের কম্পিউটারে Model

[⬅ পূর্ববর্তী: LiteLLM: সব Model-এর এক দরজা](15-litellm-gateway.md) | [Course home](README.md) | [পরবর্তী: Vector Database: pgvector ও Qdrant ➡](17-vector-databases.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 16.1 🍋 গল্পে বুঝি

দূরের বড় ডাক্তারকে চিঠি না লিখে বাসায় একজন **নার্স** রাখলেন। নার্স বড় ডাক্তারের মতো সব জানেন না, কিন্তু চিঠি লাগে না, ফি লাগে না, আর **গোপন কথা বাড়ির বাইরে যায় না**।

## 16.2 কেন (Engineering reasoning)

| | Local (Ollama) | API |
|---|---|---|
| গোপনীয়তা | ⭐ data বাইরে যায় না | নীতি ও চুক্তির উপর |
| মান | ছোট model, জটিল কাজে দুর্বল | Frontier |
| খরচ | GPU + বিদ্যুৎ, ব্যবহার না করলেও | ব্যবহার অনুযায়ী |
| Internet ছাড়া | চলে | না |

**"Local মানে ফ্রি" ভুল।** ছোট পরিমাণে `gpt-6-luna` বা `claude-haiku-5-5` (০.১০/০.৫০) GPU কেনার চেয়ে অনেক সস্তা। Local নিন **গোপনীয়তা** বা offline-এর জন্য।

**ভালো ব্যবহার:** বাইরে পাঠানোর আগে PII খোঁজা, সহজ ভাগাভাগি, শেখা। **খারাপ:** লম্বা agent loop, কঠিন যুক্তি।

### কতটা memory লাগে

Q4 মানে প্রতি সংখ্যা ৪ bit-এ চেপে রাখা। আন্দাজ: ৮B model ≈ ৫ GB file, চালাতে ৮+ GB। Context বাড়লে memory আরও বাড়ে। GPU-তে না ধরলে CPU-তে যায় এবং **খুব ধীর** হয়।

## 16.3 Model comparison

| Local model | প্রায় মাপ | কাদের জন্য |
|---|---|---|
| `qwen3:8b` | ৫ GB | সাধারণ laptop/ছোট GPU |
| `qwen3:14b` | ৯ GB | ১৬ GB GPU |
| `qwen3.6:27b` | — | ২৪ GB+ GPU |

মাপ আনুমানিক; [ollama.com/library](https://ollama.com/library)-তে মিলিয়ে নিন। ছোট model-এ prompt আলাদা: **ছোট নির্দেশ, একটাই কাজ, ২–৩টা উদাহরণ, আর schema বাধ্যতামূলক**। বাংলায় মান কম, নিজের eval ([Module 10](10-evals-observability-capstone.md)) চালিয়ে তবেই ভরসা। DeepSeek-এর open-weight model-ও আছে, কিন্তু পুরো মাপেরগুলো বাসার কম্পিউটারে ধরে না।

## 16.4 Exact commands ও config

```bash
curl -fsSL https://ollama.com/install.sh | sh     # Linux/WSL। Windows ও Mac: ollama.com/download
ollama pull qwen3:8b
ollama run qwen3:8b "এক বাক্যে বলো: চা কী?"
ollama ps
```

| Command | কাজ |
|---|---|
| `pull` | নামাও |
| `run` | চালাও ও কথা বলো |
| `list` / `rm` | কী আছে / মুছো |
| `ps` | ⭐ এখন কী চলছে, GPU না CPU, context কত |
| `create -f Modelfile` | নিজের মতো করে সাজানো model |

**`ollama ps` পড়া:** `PROCESSOR` = `100% GPU` চাই; `100% CPU` মানে ধীর। `CONTEXT` = কত token মনে রাখতে পারে।

### ⚠️ সবচেয়ে বড় ফাঁদ: Context length

২৪ GB-র কম VRAM-এ default মাত্র **৪ হাজার** token। Agent-এর tool ও ইতিহাসেই তা শেষ! Ollama-র docs agent-এর জন্য অন্তত ৬৪,০০০ বলে:

```bash
OLLAMA_CONTEXT_LENGTH=64000 ollama serve
```

Memory-তে না ধরলে ছোট করুন, বা ছোট model নিন।

### API-র field ([`ollama_local.py`](labs/tools/ollama_local.py))

```json
{"model": "qwen3:8b", "stream": false, "think": false, "format": { "...schema..." },
 "options": {"num_ctx": 8192, "num_predict": 300, "temperature": 0}, "messages": []}
```

| Field | কারণ |
|---|---|
| `think: false` | ছোট কাজে ভাবনা বন্ধ, দ্রুত |
| `format` | JSON schema মানতে বাধ্য ⭐ |
| `num_ctx` | এই request-এর context |
| `num_predict` | সর্বোচ্চ কত token লিখবে |
| `temperature: 0` | local model-এ চলে (নতুন Claude/GPT-তে চলে না) |

OpenAI-ধাঁচের ঠিকানা: `http://localhost:11434/v1`। Docker-এর n8n থেকে: `http://host.docker.internal:11434` (Linux-এ compose-এর n8n-এ `extra_hosts: ["host.docker.internal:host-gateway"]` লাগে)।

⚠️ Ollama-র নিজের password নেই। `OLLAMA_HOST=0.0.0.0` দিয়ে internet-এ খুললে যে কেউ চালাতে পারবে।

## 16.5 🧪 Lab: গোপন তথ্য আছে কি?

```bash
python3 ollama_local.py qwen3:8b "রহিমের ফোন 01712345678, বেতন ৫০ হাজার"
```

**Expected output** (লেখা আলাদা হবে):

```
{'has_personal_data': True, 'why': '...'}
106 token পড়েছে, 29 লিখেছে, 45 token/s, খরচ $0
```

(এই course-এর পরীক্ষা হয়েছে GPU ছাড়া, খুব ছোট Qwen3 0.6B দিয়ে। সে ঠিক ঘর বেছেছে, কিন্তু `why`-তে লিখেছে "Yes, I have personal information": আকৃতি ঠিক, **বুদ্ধি কম**। ছোট model-এর আসল চেহারা এটাই।)

### 💥 ভাঙা ১: Model নামানো নেই

```bash
python3 ollama_local.py nai "x"
```

```
❌ 404: {"error":"model 'nai' not found"}
```

**সমাধান:** `ollama pull <নাম>`। আর `Connection refused` মানে Ollama-ই চলছে না: `ollama serve`।

### 💥 ভাঙা ২: Context-এ ধরে না

`num_ctx`-কে ৫১২ করে লম্বা লেখা (কয়েক পাতা) দিন:

```
request (1216 tokens) exceeds the available context size (512 tokens), try increasing it
```

**সমাধান:** `num_ctx` বাড়ান বা লেখা ভাগ করুন। ⚠️ সব পথে এমন স্পষ্ট error নাও আসতে পারে; model শুরুর নির্দেশ "ভুলে গেলে" আগে context সন্দেহ করুন, `prompt_eval_count` মিলিয়ে দেখুন।

## 16.6 ✅ Mini-rubric

- [ ] `ollama ps`-এ GPU/CPU ও context দেখে কারণ বলতে পারি।
- [ ] ১০টা বাক্যে "গোপন তথ্য আছে/নেই" মেপেছি, কয়টা ঠিক লিখেছি।
- [ ] একই কাজে local ও `gpt-6-luna`-র সময়, মান ও খরচের ছক বানিয়েছি।

---

[⬅ পূর্ববর্তী: LiteLLM: সব Model-এর এক দরজা](15-litellm-gateway.md) | [Course home](README.md) | [পরবর্তী: Vector Database: pgvector ও Qdrant ➡](17-vector-databases.md)
