# Module 01: Agentic AI-র ধারণা ও Model Routing

[⬅ পূর্ববর্তী: প্রস্তুতি: Terminal, API Key ও বিনা টাকার Lab](00-setup.md) | [Course home](README.md) | [পরবর্তী: চুক্তির মতো Prompt ও Structured Output ➡](02-contract-prompting-structured-outputs.md)

**Level:** Beginner · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 1.1 🍋 লেবুর শরবতের দোকান

তুমি একটা লেবুর শরবতের দোকান দিয়েছ। তিনজন বন্ধু সাহায্য করে:

- **টুনি** খুব দ্রুত, কম পয়সা নেয়। লেবু ধোয়া, গ্লাস সাজানো তার কাজ।
- **রানা** সবকিছু মোটামুটি ভালো পারে।
- **দাদু** সবচেয়ে অভিজ্ঞ, কিন্তু সময় ও পয়সা বেশি নেন। তিনি শুধু শেষে এক চুমুক দিয়ে বলেন: "ঠিক আছে, বিক্রি করো।"

দাদুকে দিয়ে লেবু ধোয়ালে টাকা নষ্ট। টুনিকে দিয়ে নতুন recipe বানালে শরবত নষ্ট। **কোন কাজ কাকে দেবে সেই সিদ্ধান্তের নাম routing।**

আর agent কী? তুমি যদি বলো "১০ গ্লাস শরবত বেচে এসো", আর বন্ধু নিজেই ঠিক করে আগে লেবু কিনবে, পরে চিনি, চিনি শেষ হলে আবার দোকানে যাবে, তাহলে সে **agent**। আর যদি তুমি প্রতিটা ধাপ কাগজে লিখে দাও, সেটা **workflow**।

## 1.2 কেন (Engineering reasoning)

### তিন স্তর

| স্তর | কে সিদ্ধান্ত নেয় | উদাহরণ | কখন |
|---|---|---|---|
| **একটা LLM call** | আপনি | email-এর সারাংশ | একবারে হয়ে যায় |
| **Workflow** | আপনার code/n8n | আসা email → ভাগ করো → Slack | ধাপগুলো আগে থেকে জানা |
| **Agent** | Model নিজে, loop-এ | "এই bug খুঁজে ঠিক করো" | ধাপ আগে বলা যায় না |

⭐ **সবচেয়ে নিচের যে স্তরে কাজ হয় সেটাই নিন।** উপরে উঠলে খরচ, সময় ও অনিশ্চয়তা তিনটাই বাড়ে।

### Agent-এর ভেতরের loop

```
লক্ষ্য → [ভাবো → tool ডাকো → ফল দেখো] → শেষ? ── না ──┐
              ↑                                        │
              └────────────────────────────────────────┘
থামার তালা: সর্বোচ্চ ধাপ, সর্বোচ্চ টাকা, সর্বোচ্চ সময়
```

তালা না থাকলে agent একই ভুল অনন্তকাল করতে পারে।

### কেন ভুল জমে

প্রতি ধাপ ৯৫% নির্ভুল হলে ১০ ধাপ পরে সব ঠিক থাকার সম্ভাবনা 0.95¹⁰ ≈ **৬০%**। তাই মাঝপথে যাচাই (Module 06) আর কম ধাপ, দুটোই দরকার।

### Routing না করলে

- সব কাজ frontier model-এ: bill বহু গুণ, উত্তর ধীর।
- সব কাজ সস্তা model-এ: কঠিন কাজে চুপচাপ ভুল, যা ধরা পড়ে গ্রাহকের কাছে।
- **বিনিময়:** router নিজেও একটা জিনিস যা ভুল করতে পারে, আর দুই model মানে দুই জায়গায় prompt রক্ষণাবেক্ষণ। আগে মেপে দেখুন: একটাই ভালো model কম `effort`-এ চালালে হয়তো router-ই লাগে না।

## 1.3 Model comparison

| বিষয় | ChatGPT (GPT-6 পরিবার) | Claude (5.x পরিবার) | DeepSeek (V4 পরিবার) |
|---|---|---|---|
| প্রধান API | Responses API (`/v1/responses`) | Messages API (`/v1/messages`) | Chat Completions; Anthropic ও Responses আকৃতিও চলে |
| চিন্তার নিয়ন্ত্রণ | `reasoning.effort` | `output_config.effort` | `thinking` + `reasoning_effort` (low/high/max) |
| চিন্তা পুরো বন্ধ | Luna ও Terra-তে `none`; Astra/Sol-এ যায় না | Opus/Sonnet 5.6-এ যায় না, `low` দিন | `thinking: disabled` |
| চিন্তার লেখা দেখা যায়? | শুধু সারাংশ | শুধু সারাংশ | হ্যাঁ, `reasoning_content` |
| `temperature` | নতুন model-এ নেই | নতুন API version-এ 400 error | শুধু non-thinking mode-এ কাজ করে |
| Strict JSON Schema | আছে | আছে | উত্তরে শুধু `json_object`; tool-এ strict (beta) |
| Context window | ~1.05M | 1M | 1M |
| স্বভাব (prompt করার সময়) | নির্দেশ অস্পষ্ট হলে থেমে পরের ধাপ প্রস্তাব করতে পারে; "অনুমান লিখে এগিয়ে যাও" বলে দিন | XML tag দিয়ে ভাগ করা prompt ভালো বোঝে; অতিরিক্ত খুঁটিনাটি নির্দেশ লাগে না | JSON চাইলে prompt-এ "json" শব্দ ও নমুনা দিতেই হয় |

### Decision matrix: কোন node-এ কে

| Node-এর কাজ | প্রথম পছন্দ | কেন | Backup |
|---|---|---|---|
| ভাগ করা, tag দেওয়া | `gpt-6-luna` / `claude-haiku-5-5` / `deepseek-flash` | সহজ, প্রচুর পরিমাণে | তিনটার যেকোনোটা |
| প্রথম খসড়া | `deepseek-flash` (off-peak) | output সস্তা | `gpt-6-luna` |
| Strict JSON তোলা | GPT বা Claude | schema server-ই মানায় | DeepSeek + নিজের যাচাই |
| Tool সহ agent | `gpt-6.2-sol` / `claude-opus-5-6` | অনেক ধাপে লক্ষ্য ধরে রাখা | `claude-sonnet-5-6` |
| শেষ review, ঝুঁকির কাজ | `claude-opus-5-6` / `gpt-6.3-astra` | ভুলের দাম বেশি | মানুষ |
| গোপন data, বাইরে যাবে না | Local model ([Module 16](16-ollama-local-models.md)) | Data ঘরেই থাকে | নেই: প্রক্রিয়াই করবেন না |

এটা **শুরুর অনুমান**, শেষ কথা নয়। নিজের ২০টা আসল উদাহরণে মেপে বদলান ([Module 10](10-evals-observability-capstone.md))।

## 1.4 Exact commands

### Key ঠিক আছে তো?

```bash
for k in OPENAI_API_KEY ANTHROPIC_API_KEY DEEPSEEK_API_KEY; do
  v="${!k}"; [ -n "$v" ] && echo "✅ $k (${#v} অক্ষর)" || echo "❌ $k নেই"
done
```

| অংশ | কাজ |
|---|---|
| `${!k}` | k-এর ভেতরে যে নাম, সেই নামের variable-এর মান |
| `[ -n "$v" ]` | -n = ফাঁকা নয় |
| `${#v}` | কত অক্ষর; key নিজে কখনো print করবেন না |

### ChatGPT

```bash
curl -sS --max-time 120 "${OPENAI_BASE_URL:-https://api.openai.com/v1}/responses" \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gpt-6-luna",
    "input": [
      {"role": "developer", "content": "এক বাক্যে উত্তর দাও।"},
      {"role": "user", "content": "Agent কী?"}
    ],
    "reasoning": {"effort": "low"},
    "max_output_tokens": 2000,
    "store": false
  }' | jq -r '.output[] | select(.type=="message") | .content[0].text'
```

| অংশ | কারণ |
|---|---|
| `-sS` | s = progress লুকাও, S = কিন্তু error দেখাও |
| `--max-time 120` | ১২০ সেকেন্ডে না এলে ছেড়ে দাও |
| `${VAR:-default}` | VAR না থাকলে default ঠিকানা |
| `-H` | header: কে আমি, কী আকৃতির data |
| `-d` | body; `-d` দিলে নিজে থেকেই POST হয় |
| `role: developer` | আপনার স্থায়ী নিয়ম |
| `reasoning.effort` | কত ভাববে |
| `max_output_tokens` | চিন্তা + উত্তর মিলে সর্বোচ্চ; খুব ছোট দিলে চিন্তাতেই শেষ হয়ে উত্তর ফাঁকা আসে |
| `store: false` | OpenAI-এর কাছে উত্তর জমা রেখো না |
| `jq -r` | r = raw, উদ্ধৃতি চিহ্ন ছাড়া |

### Claude

```bash
curl -sS --max-time 120 "${ANTHROPIC_BASE_URL:-https://api.anthropic.com}/v1/messages" \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "anthropic-version: 2026-10-21" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "claude-opus-5-6",
    "max_tokens": 2000,
    "system": "এক বাক্যে উত্তর দাও।",
    "output_config": {"effort": "low"},
    "messages": [{"role": "user", "content": "Agent কী?"}]
  }' | jq -r '.content[] | select(.type=="text") | .text'
```

| অংশ | কারণ |
|---|---|
| `x-api-key` | Claude-এ `Bearer` নয়, এই header |
| `anthropic-version` | কোন তারিখের API-র নিয়ম; বাধ্যতামূলক |
| `max_tokens` | বাধ্যতামূলক, না দিলে 400 |
| `system` | নিয়ম messages-এর বাইরে, আলাদা field |
| `select(.type=="text")` | উত্তরে thinking block-ও থাকতে পারে, শুধু text নাও |

### DeepSeek

```bash
curl -sS --max-time 120 "${DEEPSEEK_BASE_URL:-https://api.deepseek.com}/chat/completions" \
  -H "Authorization: Bearer $DEEPSEEK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-flash",
    "messages": [
      {"role": "system", "content": "এক বাক্যে উত্তর দাও।"},
      {"role": "user", "content": "Agent কী?"}
    ],
    "thinking": {"type": "disabled"},
    "max_tokens": 1000
  }' | jq -r '.choices[0].message.content'
```

`thinking` default-এ **চালু**। সহজ কাজে `disabled` দিলে দ্রুত ও সস্তা হয়।

## 1.5 🧪 Lab: সস্তা খসড়া, দামি review

**বানাব:** সাধারণ প্রশ্নে শুধু DeepSeek; ঝুঁকির প্রশ্নে DeepSeek খসড়া + Claude review।

```
প্রশ্ন → rule: ঝুঁকির শব্দ আছে? ── না ──→ DeepSeek → উত্তর
                              └─ হ্যাঁ ─→ DeepSeek খসড়া → Claude review → উত্তর
```

**ধাপ ১।** `m01_router.py` খুলে `route()` দেখুন। Router এখানে AI নয়, সাধারণ rule: ফ্রি, দ্রুত, প্রতিবার একই ফল। Rule-এ না কুলালে তবেই ছোট model দিয়ে ভাগ করান।

```python
RISKY = ("refund", "ফেরত", "আইন", "মামলা", "hack", "চিকিৎসা")

def route(question):
    return "review" if any(w in question.lower() for w in RISKY) else "draft_only"
```

**ধাপ ২।** চালান:

```bash
python3 m01_router.py
python3 m01_router.py "আপনাদের ঠিকানা কী?" "চিকিৎসার খরচ ফেরত পাব?"
```

**Sample output (practice mode):**

```
{'path': 'draft_only', 'cost_usd': 5.6e-05, 'ms': 19, 'final': '[খসড়া] আপনাদের দোকান কয়টায় খোলে?'}
{'path': 'review', 'cost_usd': 0.002105, 'ms': 1, 'final': 'প্রশ্ন: আমার টাকা ফেরত চাই, ...'}
```

দেখুন review পথের খরচ প্রায় ৩৭ গুণ। ১০০ প্রশ্নের ১০টা review-এ গেলে মোট খরচ সব review-এ পাঠানোর তুলনায় প্রায় ৮ ভাগের ১ ভাগ। এটাই routing-এর লাভ।

**ধাপ ৩।** `practice server-এ কী গেল` নিজে দেখুন:

```bash
curl -s localhost:8900/last | jq '.[-1].body'
```

### 💥 ভাঙা ১: Rate limit (429)

```bash
curl -s localhost:8900/admin/fail -d '{"times":2,"code":429}'
time python3 m01_router.py "দোকান কোথায়?"
```

`time`-এ দেখবেন ২ সেকেন্ডের বেশি লাগল, কিন্তু উত্তর এলো। `llm.py`-র `post()` `retry-after` header দেখে অপেক্ষা করে আবার চেষ্টা করেছে। এবার `"times":4` দিন: ৪ বারেই ব্যর্থ, তাই `❌ মানুষের কাছে পাঠাও: HTTP 429`।
**শিক্ষা:** retry-র সীমা থাকবে, আর সীমার পরে কী হবে তাও লেখা থাকবে।

### 💥 ভাঙা ২: Router ঝুঁকি চিনল না

```bash
python3 m01_router.py "আমি উকিলের কাছে যাচ্ছি"
```

`draft_only` এলো, কারণ তালিকায় "উকিল" নেই। **সমাধান:** `RISKY`-তে `"উকিল"` যোগ করুন, আর এই প্রশ্নটা test তালিকায় রাখুন যাতে ভবিষ্যতে আবার না ভাঙে। অনিশ্চিত হলে সস্তা নয়, **নিরাপদ** পথে পাঠান।

## 1.6 ✅ Mini-rubric

- [ ] তিনটা curl-ই উত্তর দিয়েছে, আর তিনটার header-এর পার্থক্য না দেখে বলতে পারি।
- [ ] আমার নিজের একটা কাজের ৫টা node লিখে প্রতিটার পাশে model ও **কারণ** লিখেছি।
- [ ] `times:4` দিয়ে ব্যর্থ করানোর পরও program traceback না দেখিয়ে পরিষ্কার বার্তা দিয়েছে।

---

[⬅ পূর্ববর্তী: প্রস্তুতি: Terminal, API Key ও বিনা টাকার Lab](00-setup.md) | [Course home](README.md) | [পরবর্তী: চুক্তির মতো Prompt ও Structured Output ➡](02-contract-prompting-structured-outputs.md)
