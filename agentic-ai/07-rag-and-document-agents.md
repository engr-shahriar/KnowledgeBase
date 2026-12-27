# Module 07: RAG ও Document Agent

[⬅ পূর্ববর্তী: Reasoning Model ও যাচাইয়ের Loop](06-reasoning-and-verification.md) | [Course home](README.md) | [পরবর্তী: n8n-এ Multi-Agent Orchestration ➡](08-multi-agent-orchestration.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 7.1 🍋 গল্পে বুঝি

Open-book পরীক্ষা। ভালো ছাত্র কী করে?

1. বইয়ের **ঠিক পাতাটা** খোঁজে (retrieval)।
2. উত্তর লিখে পাশে লেখে "পৃষ্ঠা ৪২, ৩ নম্বর লাইন" (citation)।
3. বইয়ে না থাকলে লেখে **"বইয়ে নেই"** (abstention)।

খারাপ ছাত্র না পেয়ে বানিয়ে লেখে। আমরা এমন নিয়ম করব যে শিক্ষক (আমাদের code) **বই খুলে মিলিয়ে দেখবেন** লাইনটা সত্যিই আছে কি না।

RAG = Retrieval-Augmented Generation = খুঁজে এনে, সেটা দেখে লেখা।

## 7.2 কেন (Engineering reasoning)

### পুরো বই prompt-এ দিলেই তো হয়?

হয়, যদি দলিল ছোট হয় (ধরুন ৫০ পাতার কম)। তখন caching সহ পুরোটা দিন, RAG লাগবে না। দলিল বড়, অনেক, ঘন ঘন বদলায় বা একেকজনের দেখার অধিকার আলাদা হলে RAG।

### RAG-এর ব্যর্থতা বেশিরভাগই **খোঁজার** ব্যর্থতা

ঠিক পাতা না এলে সেরা model-ও পারবে না। তাই আগে মাপুন: "ঠিক chunk প্রথম ৩টায় এসেছে কি?" তারপর উত্তর।

### Chunking: কীভাবে টুকরো করব

| কৌশল | ভালো | খারাপ |
|---|---|---|
| প্রতি ৫০০ অক্ষরে কাটা | সহজ | বাক্যের মাঝখানে কাটে |
| ⭐ শিরোনাম ধরে | প্রতিটা টুকরো একটা পূর্ণ ভাব | দলিল গোছানো হতে হয় |
| Overlap (১০–১৫%) | সীমানার তথ্য হারায় না | একই জিনিস দুবার |

আর প্রতিটা টুকরোর গায়ে **শিরোনামের পথ** লাগান: "ছুটির নীতি > অসুস্থতার ছুটি"। শুধু "বছরে ১৪ দিন" দেখে কেউ বুঝবে না কীসের ১৪ দিন।

### Hybrid retrieval: দুই রকম চোখ

| | Keyword (BM25) | অর্থ (vector) |
|---|---|---|
| "EXP-77" খুঁজলে | ✅ হুবহু পায় | ❌ অর্থহীন কোড |
| "অসুখ হলে কত দিন?" | ❌ "অসুস্থতা" শব্দ মেলে না | ✅ অর্থ মেলে |

দুটো তালিকা মেলাতে **RRF** (Reciprocal Rank Fusion): প্রতি তালিকায় `1/(60 + স্থান)` নম্বর, যোগ করে সাজানো। নম্বরের একক আলাদা হলেও চলে, কারণ শুধু **স্থান** দেখে। পরের ধাপ (দলিল হাজার হাজার হলে): **reranker** দিয়ে ৫০টা থেকে সেরা ৫টা।

💡 **বাংলার ফাঁদ (নিজে পরীক্ষা করা):** SQLite FTS5-এর default tokenizer "ছুটির নীতি"-কে ভেঙে `ছ`, `ট`, `র`, `ন`, `ত` বানায়, কারণ কার-চিহ্ন (ি, ী, ু) কে অক্ষর ধরে না। সমাধান: `categories 'L* N* Co Mn Mc'`। আর "ড়" দুভাবে লেখা যায় (এক অক্ষর বা দুটো মিলে), তাই তুলনার আগে `NFC` normalize।

### "জানি না" বলানোর তিন স্তর

1. **Prompt:** "source-এ না থাকলে answerable=false"।
2. **Schema:** `answerable` নামে আলাদা field; না বলার একটা **বৈধ ঘর** দেওয়া।
3. **⭐ Code:** quote অক্ষরে অক্ষরে source-এ আছে কি? না থাকলে উত্তর বাতিল।

**বিনিময়:** নিয়ম কড়া হলে কখনো জানা প্রশ্নেও "জানি না" বলবে। HR, আইন, চিকিৎসায় এটাই ভালো ভুল। Quote থাকা মানে লাইনটা **সত্যি আছে**; উত্তরটা লাইনের অর্থ ঠিক ধরেছে কি না, তা মাপবে Module 10-এর eval।

## 7.3 Model comparison

| | ChatGPT | Claude | DeepSeek |
|---|---|---|---|
| Citation | নিজে schema দিয়ে (file search tool ছাড়া) | ⭐ built-in `citations: {enabled: true}`, অক্ষরের অবস্থানসহ | নিজে schema দিয়ে |
| ফাঁদ | — | built-in citation ও JSON schema **একসাথে চলে না** (400) | strict schema নেই, retry রাখুন |
| "জানি না" | ভূমিকা ও schema দিলে ভালো | ভালো | নমুনা (একটা "জানি না"-র উদাহরণ) দিন |
| Embedding model | `text-embedding-3-small` / `-large` | নিজেদের নেই, অন্যের নিন | API-র model তালিকায় নেই |
| কোথায় দেবেন | — | লম্বা দলিল উপরে, প্রশ্ন **শেষে** | দলিল আগে, প্রশ্ন শেষে (cache) |

⚠️ দলিল ও প্রশ্ন **একই** embedding model দিয়ে করতে হবে। Model বদলালে সব দলিল আবার embed করুন।

## 7.4 Exact commands ও config

### Embedding: লেখা → সংখ্যার তালিকা

```bash
curl -sS "${OPENAI_BASE_URL:-https://api.openai.com/v1}/embeddings" \
  -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" \
  -d '{"model":"text-embedding-3-small","input":["ছুটির নীতি","রান্নার বই"]}' \
  | jq '.data[] | {index, মাপ: (.embedding | length)}'
```

`input` = অনেকগুলো লেখা একসাথে (সস্তা ও দ্রুত)। `index` = কোন লেখার উত্তর। Practice server ২৫৬ সংখ্যার নকল vector দেয়।

### Keyword খোঁজা (SQLite FTS5)

```sql
CREATE VIRTUAL TABLE fts USING fts5(body,
  tokenize="unicode61 remove_diacritics 0 categories 'L* N* Co Mn Mc'");
SELECT rowid FROM fts WHERE fts MATCH '"ছুটি"* OR "সনদ"*' ORDER BY bm25(fts) LIMIT 10;
```

`"ছুটি"*` = এই অক্ষর দিয়ে শুরু যেকোনো শব্দ (ছুটির, ছুটিতে): বাংলা বিভক্তির সহজ সমাধান। `bm25` ছোট সংখ্যা = বেশি মিল।

### উত্তরের schema

```json
{"answerable": true, "answer": "...", "citations": [{"source_id": "leave#অসুস্থতার ছুটি", "quote": "হুবহু লাইন"}]}
```

### Claude-এর built-in citation

```json
{"role": "user", "content": [
  {"type": "document",
   "source": {"type": "text", "media_type": "text/plain", "data": "দলিলের লেখা"},
   "title": "leave.md", "citations": {"enabled": true}},
  {"type": "text", "text": "ডাক্তারের সনদ কখন লাগবে?"}
]}
```

উত্তরের প্রতিটি text block-এ `citations[].cited_text`, `start_char_index`, `end_char_index` আসে। আমরা lab-এ নিজের পদ্ধতি নিয়েছি, কারণ তা তিন model-এই চলে।

## 7.5 🧪 Lab: নীতিমালার প্রশ্নোত্তর, হুবহু উৎসসহ

**Sample input:** `data/policy/leave.md`, `expense.md`, `laptop.md`।

### অংশ ক: Python

```bash
python3 m07_rag.py ask "বার্ষিক ছুটি কত দিন?"
python3 m07_rag.py ask "অফিসে বিড়াল আনা যাবে?"
```

**Expected output:**

```json
{
  "status": "ok",
  "answer": "প্রত্যেক স্থায়ী কর্মী বছরে ১৮ দিন বার্ষিক ছুটি পান।",
  "spans": [{"file": "leave.md", "start": 30, "end": 82, "quote": "প্রত্যেক স্থায়ী কর্মী বছরে ১৮ দিন বার্ষিক ছুটি পান।"}]
}
{ "status": "abstained", "answer": "আমি জানি না। ...", "spans": [] }
```

`start`–`end` দিয়ে মূল file-এ মিলিয়ে দেখুন:

```bash
python3 -c "import unicodedata as u; t=u.normalize('NFC', open('data/policy/leave.md', encoding='utf-8').read()); print(t[30:82])"
```

### অংশ খ: n8n workflow

```bash
cd n8n && docker compose --profile rag up -d && cd ..
curl -s -X POST http://localhost:5678/webhook/policy \
  -H "X-Webhook-Token: practice-token" -H "Content-Type: application/json" \
  -d '{"question":"অসুস্থতার ছুটি নিতে কখন ডাক্তারের সনদ লাগবে?"}' | jq
```

```json
{"status":"ok","answer":"টানা ৩ দিনের বেশি অসুস্থতার ছুটিতে ডাক্তারের সনদ লাগবে।",
 "spans":[{"file":"leave.md","start":190,"end":245,"quote":"টানা ৩ দিনের বেশি ..."}]}
```

Node গুলো: `Search (hybrid)` → `Build prompt` → `Answer (Claude)` → **`Verify quotes`** (Code, AI নয়) → `Reply`।

`verify()`-এর হৃদয়:

```python
at = s["text"].find(quote) if s and quote else -1
if at < 0:
    return {"status": "rejected", "answer": IDK, ...}
```

### 💥 ভাঙা ১: বানানো quote

```python
from m07_rag import verify
src = [{"id": "a", "file": "a.md", "start": 0, "text": "বছরে ১৮ দিন ছুটি।"}]
verify({"answerable": True, "answer": "২৮ দিন", "citations": [{"source_id": "a", "quote": "বছরে ২৮ দিন ছুটি।"}]}, src)
```

```
{'status': 'rejected', 'answer': 'আমি জানি না। ...', 'why': 'quote মেলেনি: বছরে ২৮ দিন ছুটি।'}
```

**সমাধান চলছে:** একটা অঙ্ক বদলালেও ধরা পড়ে। আসল model বারবার `rejected` হলে prompt-এ জোর দিন: "quote-এ বানান বা চিহ্ন বদলাবে না"।

### 💥 ভাঙা ২: বাংলা tokenizer

`m07_rag.py`-তে `CREATE VIRTUAL TABLE`-এর `tokenize=...` অংশ মুছে শুধু `USING fts5(body)` রাখুন, তারপর এমন শব্দ খুঁজুন যা কোনো দলিলে **নেই**:

```bash
python3 -c "from m07_rag import Index; print(Index().keyword('দান', 5))"
```

| Tokenizer | ফল | কেন |
|---|---|---|
| Default | `[4, 3, 1, 0]` ❌ | "দান" ও "দিন" দুটোই ভেঙে `দ ন` হয়ে যায়, তাই "দিন" পেয়ে ভাবে মিলেছে! |
| আমাদেরটা | `[]` ✅ | কার-চিহ্ন শব্দের অংশ |

**সমাধান:** tokenizer ফেরান। বাংলা system বানালে এই পরীক্ষা সবার আগে।

## 7.6 ✅ Mini-rubric

- [ ] ৫টা জানা প্রশ্নে `ok` আর ৩টা অজানা প্রশ্নে `abstained` পেয়েছি।
- [ ] প্রতিটি `ok` উত্তরের `start:end` মূল file-এ মিলেছে।
- [ ] নিজের একটা `.md` দলিল যোগ করে তার একটা কোড (যেমন `EXP-77`) দিয়ে ও অর্থ দিয়ে, দুভাবেই খুঁজে পেয়েছি।

---

[⬅ পূর্ববর্তী: Reasoning Model ও যাচাইয়ের Loop](06-reasoning-and-verification.md) | [Course home](README.md) | [পরবর্তী: n8n-এ Multi-Agent Orchestration ➡](08-multi-agent-orchestration.md)
