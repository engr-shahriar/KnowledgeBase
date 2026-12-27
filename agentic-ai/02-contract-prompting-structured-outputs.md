# Module 02: চুক্তির মতো Prompt ও Structured Output

[⬅ পূর্ববর্তী: Agentic AI-র ধারণা ও Model Routing](01-mental-models-and-routing.md) | [Course home](README.md) | [পরবর্তী: n8n: শূন্য থেকে চালু Workflow ➡](03-n8n-setup.md)

**Level:** Beginner · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 2.1 🍋 গল্পে বুঝি

মা বললেন, "দোকান থেকে কিছু নিয়ে আয়।" তুমি চকলেট আনলে। মা রেগে গেলেন, চেয়েছিলেন ডিম!

এবার মা লিখে দিলেন: "**১ ডজন** ডিম, **ভাঙা চলবে না**, ১৬০ টাকার বেশি হলে **আনবে না, আমাকে ফোন করবে**।" এবার ভুল হওয়ার জায়গা নেই।

Prompt-ও তাই। "ভালো করে করো" হলো প্রথম মা। **চুক্তি (contract)** হলো দ্বিতীয় মা: কী চাই, কী আকৃতিতে চাই, না পারলে কী করবে।

## 2.2 কেন (Engineering reasoning)

মানুষ পড়লে "মোট প্রায় ১২,৫০০ টাকা" চলে। কিন্তু পরের node একটা program, সে চায় `12500`। তাই agent-এর প্রতিটা জোড়ায় চুক্তি লাগে।

| চুক্তির অংশ | না থাকলে কী হয় |
|---|---|
| ভূমিকা ও লক্ষ্য | উত্তর এলোমেলো দিকে যায় |
| নিয়ম | বানানো তথ্য (hallucination) ঢোকে |
| Delimiter (`<document>`) | দলিলের ভেতরের লেখাকে model নির্দেশ ভেবে মানে |
| উদাহরণ (few-shot) | আকৃতি একেকবার একেক রকম |
| Output schema | `JSON.parse` ভাঙে, রাত ৩টায় workflow থামে |
| "না জানলে null" | Model ফাঁকা ঘর আন্দাজে ভরে |

### দুই স্তরের যাচাই ⭐

1. **আকৃতি** (schema): `total` কি সংখ্যা?
2. **অর্থ** (business rule): item-এর যোগফল কি `total`-এর সমান?

Strict schema শুধু প্রথমটা নিশ্চিত করে। `{"total": 999999}` নিখুঁত JSON, কিন্তু ভুল হতে পারে। দ্বিতীয়টা আপনার code-এর দায়িত্ব।

**বিনিময়:** চুক্তি যত বড়, input token তত বেশি। আর নিয়ম বেশি কড়া হলে model আসল কাজ ছেড়ে নিয়ম মানায় ব্যস্ত হয়। প্রতিটা নিয়মের পেছনে একটা আসল ভুলের ঘটনা থাকা উচিত।

## 2.3 Model comparison: খারাপ বনাম production prompt

**খারাপ (তিন model-এই):**

```
এই invoice থেকে সব তথ্য বের করে JSON দাও। ভুল কোরো না!
```

সমস্যা: কোন field? তারিখের আকৃতি? না থাকলে কী? "ভুল কোরো না" কোনো নির্দেশ নয়।

### ChatGPT

```json
{
  "model": "gpt-6-luna",
  "input": [
    {"role": "developer", "content": "# কাজ\nInvoice থেকে তথ্য তোলো।\n# নিয়ম\n- দলিলে না থাকলে null।\n- তথ্য অস্পষ্ট হলেও প্রশ্ন কোরো না, null দিয়ে শেষ করো।"},
    {"role": "user", "content": "<document>...</document>"}
  ],
  "text": {"format": {"type": "json_schema", "name": "invoice", "strict": true, "schema": {}}}
}
```

- Strict mode-এ প্রতিটা field `required`-এ থাকতে হবে, আর প্রতিটা object-এ `additionalProperties: false`। ঐচ্ছিক field বোঝাতে `"type": ["string","null"]`।
- অস্বীকার করলে উত্তরে `refusal` অংশ আসে, JSON নয়। আগে `status`, তারপর `refusal` দেখুন।

### Claude

```json
{
  "model": "claude-opus-5-6",
  "max_tokens": 8000,
  "system": "<role>...</role><rules>...</rules><example>...</example>",
  "messages": [{"role": "user", "content": "<document>...</document>"}],
  "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": {}}}
}
```

- XML tag দিয়ে অংশ ভাগ করলে সবচেয়ে পরিষ্কার বোঝে।
- পুরনো কৌশল "উত্তর `{` দিয়ে শুরু করিয়ে দেওয়া" (prefill) নতুন model-এ **400 error**। `output_config.format` দিন।
- `stop_reason` `end_turn` না হলে JSON ব্যবহার করবেন না (`max_tokens`, `refusal`, `schema_enforcement_failed` হতে পারে)।

### DeepSeek

```json
{
  "model": "deepseek-flash",
  "messages": [{"role": "system", "content": "... শুধু একটি JSON object দাও। নমুনা: {\"total\": 20}"}],
  "response_format": {"type": "json_object"}
}
```

- `json_schema` **নেই**। `json_object` শুধু বলে "valid JSON হবে", field ঠিক থাকবে তা নয়। তাই schema prompt-এ দিন আর নিজে যাচাই করুন।
- Prompt-এ "json" শব্দটা না থাকলে 400।

| | Schema কে মানায় | আপনার বাড়তি কাজ | কখন নেবেন |
|---|---|---|---|
| ChatGPT / Claude | API নিজে | ব্যবসার নিয়ম যাচাই | JSON ভাঙলে ক্ষতি বেশি |
| DeepSeek | আপনি | আকৃতি + ব্যবসার নিয়ম + retry | পরিমাণ বেশি, retry সহ্য হয় |

## 2.4 JSON Schema: প্রতিটি শব্দের মানে

```json
{
  "type": "object",
  "properties": {
    "invoice_no": {"type": ["string", "null"], "description": "যেমন INV-204; না থাকলে null"},
    "currency":   {"type": "string", "enum": ["BDT", "USD"]},
    "items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "name": {"type": "string"},
          "qty": {"type": "number"},
          "unit_price": {"type": "number"}
        },
        "required": ["name", "qty", "unit_price"],
        "additionalProperties": false
      }
    },
    "total": {"type": "number", "description": "শুধু সংখ্যা, টাকা চিহ্ন ছাড়া"}
  },
  "required": ["invoice_no", "currency", "items", "total"],
  "additionalProperties": false
}
```

| শব্দ | কারণ |
|---|---|
| `type` | কী ধরনের মান; `["string","null"]` = লেখা অথবা ফাঁকা |
| `description` | Model এটা পড়ে! ছোট নির্দেশ লেখার সেরা জায়গা |
| `enum` | শুধু এই তালিকা থেকে; "Taka", "৳" ইত্যাদি ঢোকা বন্ধ |
| `items` | তালিকার প্রতিটা সদস্যের আকৃতি |
| `required` | এগুলো থাকতেই হবে |
| `additionalProperties: false` | বাড়তি বানানো field নিষেধ |

💡 বিচার করতে হলে `reasoning` field-টা সিদ্ধান্তের **আগে** রাখুন। Model বাঁ থেকে ডানে লেখে, তাই আগে কারণ লিখলে সিদ্ধান্ত ভালো হয়।

## 2.5 🧪 Lab: Invoice → যাচাই করা JSON, ভুল হলে retry

```
invoice text → LLM → JSON? → নিয়ম ঠিক? ── হ্যাঁ → ok
                 ↑              │ না
                 └─ error সহ ───┘  (সর্বোচ্চ ৩ বার, তারপর needs_human)
```

**Sample input** `data/invoice_messy.txt`:

```
(HANDWRITTEN scan)
ইনভয়েস নং INV-205
বিক্রেতা: রহিম ট্রেডার্স
তারিখ 2026-12-22
- চেয়ার x ২ @ 3,500
- টেবিল x ১ @ 5,500
মোট: ১২,৫০০
```

**চালান:**

```bash
python3 m02_invoice.py data/invoice_clean.txt openai     # file, provider
python3 m02_invoice.py data/invoice_messy.txt deepseek
```

**Expected output (messy):**

```
  চেষ্টা 1: ❌ total সংখ্যা নয়: '12500 টাকা'
  চেষ্টা 2: ✅ ঠিক
{
  "status": "ok",
  "tries": 2,
  "data": { "invoice_no": "INV-205", ..., "total": 12500.0 }
}
```

**কোডের প্রাণ:** দ্বিতীয়বার শুধু "আবার করো" নয়, **কী ভুল হয়েছে** সেটা বলা হয়:

```python
user = (f"<document>\n{document}\n</document>\n\nVALIDATION ERRORS (আগের উত্তরে):\n- "
        + "\n- ".join(problems) + "\nদলিলটা আবার পড়ে শুধু সঠিক JSON দাও।")
```

### 💥 ভাঙা ১: দলিলই ভুল

```bash
python3 m02_invoice.py data/invoice_wrong_total.txt anthropic
```

```
  চেষ্টা 1: ❌ যোগফল মেলে না: item-এর যোগ 4000.0, total 5000.0
  চেষ্টা 2: ❌ ...
  চেষ্টা 3: ❌ ...
{ "status": "needs_human", ... }
```

এখানে model ঠিক, কাগজটাই ভুল। Retry দিয়ে সমাধান **হবে না**, আর ঠিক এই কারণেই সীমা দরকার। **সমাধান:** `needs_human` হলে মানুষের queue-তে পাঠান। ⚠️ Prompt-এ কখনো বলবেন না "যোগফল মিলিয়ে দাও", তাহলে model সংখ্যা **বানিয়ে** মিলিয়ে দেবে।

### 💥 ভাঙা ২: DeepSeek-কে `json_schema` দেওয়া

```bash
curl -s "$DEEPSEEK_BASE_URL/chat/completions" -H "Authorization: Bearer $DEEPSEEK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-flash","messages":[{"role":"user","content":"hi"}],"response_format":{"type":"json_schema"}}'
```

```
{"error": {"type": "invalid_request_error", "message": "This response_format type is unavailable now"}}
```

**সমাধান:** `{"type":"json_object"}` + schema prompt-এ + নিজের যাচাই। `llm.py`-র `ask(..., schema=...)` provider দেখে নিজেই এটা করে।

## 2.6 ✅ Mini-rubric

- [ ] তিনটা invoice-এ যথাক্রমে `ok` (১ চেষ্টা), `ok` (২ চেষ্টা) ও `needs_human` পেয়েছি।
- [ ] `check()`-এ নিজের একটা নিয়ম যোগ করেছি (যেমন তারিখ ভবিষ্যতের হতে পারবে না) ও সেটা ভাঙে এমন file দিয়ে দেখেছি।
- [ ] ব্যাখ্যা করতে পারি কেন strict schema থাকা সত্ত্বেও ভুল তথ্য আসতে পারে।

---

[⬅ পূর্ববর্তী: Agentic AI-র ধারণা ও Model Routing](01-mental-models-and-routing.md) | [Course home](README.md) | [পরবর্তী: n8n: শূন্য থেকে চালু Workflow ➡](03-n8n-setup.md)
