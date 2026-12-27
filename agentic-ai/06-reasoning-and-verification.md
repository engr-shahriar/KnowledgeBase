# Module 06: Reasoning Model ও যাচাইয়ের Loop

[⬅ পূর্ববর্তী: Tool, API, MCP ও Idempotency](05-tools-apis-mcp.md) | [Course home](README.md) | [পরবর্তী: RAG ও Document Agent ➡](07-rag-and-document-agents.md)

**Level:** Advanced · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 6.1 🍋 গল্পে বুঝি

অঙ্ক করে খাতা জমা দেওয়ার আগে তিনভাবে দেখা যায়:

1. **নিজে আবার পড়া**: কিছু ভুল ধরা পড়ে, কিন্তু নিজের ভুল নিজের চোখে সহজে পড়ে না।
2. **বন্ধুকে দেখানো**: সে নতুন চোখে দেখে।
3. **উত্তর বসিয়ে মিলিয়ে দেখা**: ৩ + x = ৭, x = ৪ বসালে মেলে? এটাই সবচেয়ে শক্ত প্রমাণ।

আর নিয়ম: তিনবার চেষ্টায় না হলে **শিক্ষককে ডাকো**। সারারাত একই অঙ্ক মুছে লিখো না।

## 6.2 কেন (Engineering reasoning)

### শব্দগুলো

| নাম | মানে | শক্তি |
|---|---|---|
| **Reasoning trace** | উত্তরের আগে model-এর ভাবনার লেখা | ধাপের কাজে ভালো |
| **Self-critique** | একই model নিজের উত্তর দেখে | দুর্বল: একই ভুল ধারণা থেকে যায় |
| **Reflexion** | ব্যর্থতা থেকে "শিক্ষা" লিখে পরের চেষ্টায় দেওয়া | ভালো, যদি ব্যর্থতার সংকেত **আসল** হয় |
| **Dual-model verification** | অন্য model review করে | ভালো: ভুলের ধরন আলাদা |
| **Ground truth check** | চালিয়ে দেখা: SQL, test, হিসাব | ⭐ সবচেয়ে শক্ত |

**ক্রম মনে রাখুন:** আগে code দিয়ে যা যাচাই যায় (ফ্রি, নিশ্চিত), তারপর AI reviewer, শেষে মানুষ।

### ⚠️ Trace প্রমাণ নয়

DeepSeek-এর `reasoning_content` পড়তে ভালো লাগে, কিন্তু সেটা **সত্যিকারের কারণের নিশ্চিত দলিল নয়**। ভাবনা সুন্দর, উত্তর ভুল হতে পারে; উল্টোটাও। তাই trace দিয়ে debug করুন, সিদ্ধান্ত নয়। গ্রাহককে দেখাবেন না: ভেতরের তথ্য ফাঁস হতে পারে।

### Loop-এর চারটা তালা

| তালা | কেন |
|---|---|
| সর্বোচ্চ বার (`MAX_ITER = 3`) | অনন্ত loop |
| সর্বোচ্চ টাকা (`MAX_COST`) | ৩ বারই দামি হতে পারে |
| **অগ্রগতি নেই** (একই উত্তর আবার) | একই ভুলে টাকা নষ্ট |
| হাল ছাড়ার পথ (`needs_human`) | চুপচাপ ভুল পাঠানো |

**বিনিময়:** প্রতিটা review = বাড়তি টাকা ও সময়। আর reviewer-কে "ভুল ধরো" বললে সে **বানিয়েও** ভুল ধরে। তাই বলুন "শুধু যে ভুলে ফল বদলায়"।

## 6.3 Model comparison

| | DeepSeek | Claude | ChatGPT |
|---|---|---|---|
| ভাবনা দেখা | পুরোটা, `reasoning_content` | সারাংশ (`thinking.display: "summarized"`) | সারাংশ (`reasoning.summary: "auto"`) |
| Default | চালু, `high` | চালু; Opus/Sonnet 5.6-এ `medium` | চালু, `medium` |
| মাত্রা | `low` `high` `max` | `low` `medium` `high` `xhigh` `max` | একই পাঁচটা; Luna/Terra-তে `none`-ও |
| Prompt-এর ধরন | কাজ ও আকৃতি পরিষ্কার করে দিন, শেষে output-এর নিয়ম আবার | লক্ষ্য ও সীমা দিন, পদ্ধতি নয় | শেষ অবস্থা কেমন হবে বলুন; অনুমতি দিন অনুমান করে এগোতে |
| কোথায় ভাঙে | লম্বা ভাবনায় `max_tokens` শেষ, উত্তর ফাঁকা (`finish_reason: length`) | `max_tokens` ছোট হলে একই | `status: "incomplete"` |
| ভূমিকা | **লেখক**: সস্তায় চেষ্টা | **Reviewer** | যেকোনোটা |

⭐ তিন model-ই এখন নিজে থেকে ভাবে। "Let's think step by step" লেখার দরকার নেই। `effort` বদলান, prompt নয়।

💡 লেখক ও reviewer **আলাদা পরিবারের** model রাখুন। আর reviewer-কে লেখকের যুক্তি দেখাবেন না, শুধু প্রশ্ন, উত্তর ও ফল দিন; যুক্তি পড়লে সে সহজে রাজি হয়ে যায়।

## 6.4 Exact config

### DeepSeek: ভাবনা সহ

```bash
curl -sS "${DEEPSEEK_BASE_URL:-https://api.deepseek.com}/chat/completions" \
  -H "Authorization: Bearer $DEEPSEEK_API_KEY" -H "Content-Type: application/json" \
  -d '{"model":"deepseek-flash",
       "thinking":{"type":"enabled"}, "reasoning_effort":"high", "max_tokens":16000,
       "messages":[{"role":"user","content":"একটা bat ও ball মিলে ১১০ টাকা, bat ১০০ টাকা বেশি দামি। ball কত?"}]}' \
  | jq '.choices[0] | {finish_reason, ভাবনা: .message.reasoning_content, উত্তর: .message.content}'
```

| Field | কারণ |
|---|---|
| `thinking.type` | ভাবনা চালু/বন্ধ |
| `reasoning_effort` | কতটা; `medium` দিলেও `high` ধরা হয় |
| `max_tokens` | ভাবনা **ও** উত্তর মিলিয়ে, তাই বড় দিন |

### Claude: `"output_config": {"effort": "high"}`, সারাংশ চাইলে `"thinking": {"type": "adaptive", "display": "summarized"}`

`temperature` ও `budget_tokens` দেবেন না, নতুন model-এ 400।

### ChatGPT: `"reasoning": {"effort": "high", "summary": "auto"}`

### কোন effort

| কাজ | Effort |
|---|---|
| ভাগ করা, তথ্য তোলা | `low` |
| সাধারণ লেখা, review | `medium` |
| SQL, code, হিসাব | `high` |
| `xhigh` / `max` | মেপে লাভ দেখলে তবেই |

### Read-only পাহারা (SQL agent-এর জন্য বাধ্যতামূলক)

```python
db.execute("PRAGMA query_only = ON")                  # SQLite: লেখা বন্ধ
db.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)   # ২ সেকেন্ডে থামাও
db.execute(sql).fetchmany(50)                         # ৫০ row-এর বেশি নয়
```

Postgres-এ আলাদা user:

```sql
CREATE ROLE ai_reader LOGIN PASSWORD 'বদলান';
GRANT CONNECT ON DATABASE shop TO ai_reader;
GRANT USAGE ON SCHEMA public TO ai_reader;
GRANT SELECT ON orders, customers TO ai_reader;
ALTER ROLE ai_reader SET default_transaction_read_only = on;
ALTER ROLE ai_reader SET statement_timeout = '5s';
```

⭐ আসল তালা `GRANT SELECT`। Role নিজে চাইলে `default_transaction_read_only` বদলাতে পারে, কিন্তু যে অধিকার দেওয়াই হয়নি তা নিতে পারে না। "শুধু SELECT দিয়ে শুরু" পরীক্ষাটা সুবিধার জন্য, নিরাপত্তার জন্য নয়।

## 6.5 🧪 Lab: SQL লেখো → চালাও → review → ঠিক করো

```
প্রশ্ন → DeepSeek SQL → SQLite চালায় ── error ─→ error সহ আবার
                            │ ok
                            ↓
                       Claude: প্রশ্নের অর্থ ধরেছে? ── fail ─→ কারণ সহ আবার
                            │ pass
                            ↓
                          উত্তর          (সর্বোচ্চ ৩ বার → needs_human)
```

```bash
python3 m06_sql_loop.py "আসল (paid) বিক্রিতে সেরা ৩ জন গ্রাহক কে?"
```

**Expected output:**

```
--- ধাপ 1 ---
SELECT customer_name, SUM(amount) AS total FROM orders GROUP BY customer_name ...
❌ database: no such column: customer_name

--- ধাপ 2 ---
SELECT c.name, SUM(o.amount) AS total FROM orders o JOIN customers c ON c.id = o.customer_id WHERE o.status = 'paid' ...

{"status": "ok", "iterations": 2, "rows": [["সালমা", 1200.0], ["রফিক", 750.0], ["করিম", 500.0]], "cost_usd": 0.001891}
```

**হাতে মিলিয়ে দেখুন:** করিমের ৫০০ paid ও ৯০০ refunded, নীলার ২০০০ cancelled। `status` না দেখলে নীলা প্রথম হতো! এই ভুল database ধরবে **না** (SQL তো চলে), তাই reviewer দরকার।

### 💥 ভাঙা ১: Reviewer ছাড়া অর্থের ভুল

`python3` খুলে:

```python
from m06_sql_loop import open_db, run
run(open_db(), "SELECT c.name, SUM(o.amount) t FROM orders o JOIN customers c ON c.id=o.customer_id GROUP BY c.id ORDER BY t DESC LIMIT 3")
```

```
[('নীলা', 2000.0), ('করিম', 1400.0), ('সালমা', 1200.0)]
```

চলে, সুন্দর দেখায়, **পুরো ভুল**। **সমাধান:** অর্থ-যাচাইয়ের reviewer, আর schema-তে লিখে দেওয়া "status-এর মান: paid, refunded, cancelled"।

### 💥 ভাঙা ২: ধ্বংসাত্মক SQL

```python
run(open_db(), "DROP TABLE orders")
run(open_db(), "WITH x AS (SELECT 1) DELETE FROM orders")
```

প্রথমটা `ValueError: শুধু SELECT চালানো যাবে`। দ্বিতীয়টা `WITH` দিয়ে শুরু, তাই প্রথম পাহারা **পার হয়ে যায়**, কিন্তু `query_only` আটকায়: `OperationalError: attempt to write a readonly database`। **শিক্ষা:** লেখা মিলিয়ে নিরাপত্তা হয় না, database-এর অধিকারই আসল তালা।

### n8n-এ একই loop

Module 08-এর workflow-তে একই ছাঁচ দেখবেন: `Decide` (Code) গুনতি বাড়ায় → `If again?` → আগের node-এ ফেরত তার। গুনতি না রাখলে n8n চলতেই থাকবে।

## 6.6 ✅ Mini-rubric

- [ ] Loop ২ বারে সঠিক তিনজনের নাম দিয়েছে, আর কেন নীলা নেই বলতে পারি।
- [ ] `m06_sql_loop.py`-তে `MAX_ITER` ৩ থেকে ১ করলে `needs_human` আসে, ভুল উত্তর নয়।
- [ ] নিজের কাজের জন্য একটা **code দিয়ে করা যায়** এমন যাচাই লিখেছি (AI ছাড়া)।

---

[⬅ পূর্ববর্তী: Tool, API, MCP ও Idempotency](05-tools-apis-mcp.md) | [Course home](README.md) | [পরবর্তী: RAG ও Document Agent ➡](07-rag-and-document-agents.md)
