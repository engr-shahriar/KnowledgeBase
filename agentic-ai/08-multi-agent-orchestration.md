# Module 08: n8n-এ Multi-Agent Orchestration

<!-- {% raw %} -->

[⬅ পূর্ববর্তী: RAG ও Document Agent](07-rag-and-document-agents.md) | [Course home](README.md) | [পরবর্তী: Human-in-the-Loop ও Guardrail ➡](09-human-in-the-loop-guardrails.md)

**Level:** Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 8.1 🍋 গল্পে বুঝি

স্কুলের দেয়ালপত্রিকা বানাতে হবে। একজন **ক্যাপ্টেন** (supervisor) কাজ ভাগ করে: তিনজন একসাথে তথ্য খোঁজে, একজন লেখে, একজন বানান ও নিয়ম দেখে। ভুল পেলে লেখকের কাছে ফেরত যায়, কিন্তু **সর্বোচ্চ তিনবার**, তারপর শিক্ষক দেখেন।

সবার হাতে হাতে ঘোরে একটা **ফাইল**: বিষয়, তথ্য, খসড়া, ভুলের তালিকা। এই ফাইলটাই **state**। কেউ ফাইল হারিয়ে ফেললে পরেরজন কিছুই জানে না।

## 8.2 কেন (Engineering reasoning)

### আগে প্রশ্ন করুন: সত্যিই কি অনেক agent লাগবে?

একটা ভালো agent আর ৫টা tool বেশিরভাগ কাজ সারে। আলাদা agent তখনই, যখন:

| কারণ | উদাহরণ |
|---|---|
| স্বাধীন চোখ দরকার | লেখক নিজে নিজের compliance review করবে না |
| একসাথে চলতে পারে | ৩টা দিকের গবেষণা |
| ক্ষমতা আলাদা | একজন শুধু পড়বে, একজন পাঠাবে |
| Context আলাদা রাখা | গবেষণার ১০০ পাতা লেখকের দেখার দরকার নেই |

"মার্কেটিং agent, CEO agent, বন্ধু agent": এগুলো নাটক, engineering নয়।

### নকশার ধরন

| ধরন | কেমন | কখন |
|---|---|---|
| **Pipeline** | ক → খ → গ | ধাপ জানা ⭐ সবচেয়ে নির্ভরযোগ্য |
| **Router** | একজন ঠিক করে কার কাছে যাবে | ধরন আলাদা |
| **Fan-out / fan-in** | একসাথে অনেকে, তারপর মেলানো | স্বাধীন কাজ |
| **Supervisor** | ক্যাপ্টেন loop-এ ঠিক করে | ধাপ আগে জানা নেই |
| **Evaluator loop** | লেখো ↔ বিচার করো | মান দরকার |

### ব্যর্থতার ধরন

| ব্যর্থতা | কারণ | তালা |
|---|---|---|
| অনন্ত loop | লেখক ও reviewer একমত হয় না | state-এ `revision` গুনতি |
| Context loss | sub-workflow শুধু text ফেরত দিল, state হারাল | state নিজে আবার জোড়া |
| Context bleed | সবাইকে সব দেওয়া | প্রত্যেককে শুধু তার দরকারি অংশ |
| এক ভুল সবখানে ছড়ানো | গবেষকের বানানো তথ্য লেখক বিশ্বাস করল | উৎস বাধ্যতামূলক, মাঝপথে যাচাই |
| খরচের বিস্ফোরণ | agent agent-কে ডাকে, সে আরেকজনকে | গভীরতা ১, মোট call-এর সীমা |

## 8.3 Model comparison: ভূমিকা ভাগ

| ভূমিকা | এই lab-এ | কেন | বদলে |
|---|---|---|---|
| গবেষক ×৩ | DeepSeek flash | পরিমাণ বেশি, output সস্তা | `gpt-6-luna` |
| লেখক | GPT-6.2 Sol | স্বাভাবিক, সংক্ষিপ্ত লেখা | Claude Sonnet |
| Compliance | Claude Opus 5.6 | কড়া নিয়ম মানা, আলাদা পরিবারের চোখ | `gpt-6.3-astra` |

খেয়াল: ৩ provider মানে ৩টা জায়গা ভাঙতে পারে, ৩টা bill, ৩টা data নীতি। শেখার জন্য ভালো; production-এ কারণ থাকলে তবেই।

## 8.4 Node setup

### Sub-workflow: "08b Specialist"

একটাই সাধারণ কর্মী; ভূমিকা আসে input থেকে।

| Node | Setting | কারণ |
|---|---|---|
| Execute Workflow Trigger | Define using fields: `provider`, `system`, `user` | চুক্তি: ঠিক এই তিনটাই নেবে |
| Settings | তিন URL | বদলের এক জায়গা |
| Build request (Code) | তিন provider-এর body | আকৃতির পার্থক্য এক জায়গায় বন্দি |
| Which provider? (Switch) | `openai` / `anthropic` / `deepseek` | credential আলাদা, তাই ৩টা HTTP node |
| Normalize (Code) | সব উত্তর → `{text, tokens}` | বাকি workflow provider চেনে না ⭐ |

### মূল workflow থেকে ডাকা (Execute Sub-workflow node)

| Field | মান | কারণ |
|---|---|---|
| Source | Database | আগে publish করা workflow |
| Workflow Inputs | `{{ $json.provider }}` ... | নাম মিলিয়ে |
| Mode | **Run once with all items** | ৩ item একবারে ঢোকে |
| Wait For Sub-Workflow | চালু | উত্তর চাই |

### ⭐ n8n-এ "parallel" আসলে কীভাবে হয়

ভুল ধারণা: এক node থেকে তিন দিকে তার টানলেই একসাথে চলে। **না।** n8n একটার পর একটা শাখা চালায়। কিন্তু **HTTP Request node একসাথে পাওয়া সব item-এর call একসাথে পাঠায়।** তাই ৩টা কাজ = ৩টা **item**, ৩টা শাখা নয়।

প্রমাণ (নিজে মাপা): practice server-এ প্রতি উত্তরে ২ সেকেন্ড দেরি রেখে ৭টা call:

```bash
cd n8n && MOCK_DELAY=2 docker compose up -d practice-ai && cd ..
```

একে একে হলে ৭ × ২ = ১৪ সেকেন্ড। মাপা হলো **১০.৪ সেকেন্ড**: ৩ গবেষণা মিলে ২, বাকি ৪টা ৮। Rate limit-এ পড়লে HTTP Request → Options → Batching দিয়ে গতি কমান। শেষে `docker compose up -d practice-ai` দিলে দেরি আবার শূন্য।

### State

```json
{"topic": "ভেষজ চা", "facts": [], "draft": "", "issues": [], "revision": 0}
```

নিয়ম: (১) এক জায়গায় তৈরি; (২) প্রতি ধাপ পুরোনোটা না বদলে নতুন কপি বানায় (`{ ...old, draft }`); (৩) বড় জিনিস (১০০ পাতা) state-এ নয়, table-এ রেখে শুধু id।

## 8.5 🧪 Lab: Research → Draft → Compliance

```
Webhook → Plan → [গবেষণা ×৩] → Merge → Ask writer → Writer → Ask compliance → Compliance → Decide
                                           ↑                                                 │
                                           └────────── Try again? (revision < 3) ────────────┤
                                                                                             └→ Reply
```

```bash
curl -s -X POST http://localhost:5678/webhook/article \
  -H "X-Webhook-Token: practice-token" -H "Content-Type: application/json" \
  -d '{"topic":"ভেষজ চা"}' | jq
```

**Expected output:**

```json
{
  "status": "approved",
  "drafts": 2,
  "facts": 3,
  "article": "পণ্যটি অনেকের কাজে লাগতে পারে। সূত্র: practice-source-1।",
  "issues": []
}
```

`drafts: 2` কেন? প্রথম খসড়ায় ছিল "১০০% নিশ্চিত ফল দেয়!", compliance আটকেছে, লেখক শুধরেছে। Editor → Executions-এ খুলে `Decide` node-এর দুটো run পাশাপাশি দেখুন।

কোন model কোন ক্রমে ডাকা হলো:

```bash
curl -s localhost:8900/last | jq -r '.[-7:][] | .body.model'
```

⚠️ Practice গবেষকের "তথ্য" বানানো। আসল গবেষকের হাতে খোঁজার tool (web search, নিজের দলিল) দিতে হবে, নইলে সে স্মৃতি থেকে "উৎস" বানাবে।

### 💥 ভাঙা ১: State হারানো

`Ask compliance` node-এর প্রথম লাইন বদলান:

```javascript
const state = { ...$input.first().json.state, draft: $input.first().json.text };
```

`$input` এখন Writer sub-workflow-এর উত্তর, সেখানে শুধু `{text, tokens}`; `state` নেই। ফলে `topic`, `facts`, `revision` উধাও, `revision + 1` হয় `NaN`, আর উত্তর আসে `200`, কিন্তু **একদম ফাঁকা**। ভয়ংকর অংশ: Executions-এ লেখা **Success**! কোনো alarm বাজে না। **সমাধান:** state আনুন `$('Ask writer').first().json.state` থেকে। আর শেষে একটা যাচাই রাখুন: `facts` বা `draft` ফাঁকা হলে `throw`, যাতে নীরব ব্যর্থতা জোরে ব্যর্থ হয়।

### 💥 ভাঙা ২: Loop-এর তালা খোলা

⚠️ শুধু practice server-এ করুন! `Decide`-এ `state.revision < 3` বদলে `true` করুন, আর practice compliance যাতে কখনো পাস না দেয় সেজন্য `verdict === 'pass'`-কে `verdict === 'never'`। চালালে থামবে না। আমাদের পরীক্ষায় ২ মিনিট ২০ সেকেন্ডে প্রায় **১,৮০০ বার** sub-workflow চলেছে; আসল API হলে bill ভাবুন! Executions থেকে **Stop** করুন (`docker-compose.yml`-এর `EXECUTIONS_TIMEOUT: 600` হলো দ্বিতীয় তালা: ১০ মিনিটের বেশি চলা workflow থামানোর জন্য)। **সমাধান:** গুনতি ফেরান। প্রতিটি পিছনে-যাওয়া তারের পাশে একটা গুনতি থাকবেই।

## 8.6 ✅ Mini-rubric

- [ ] `approved` পেয়েছি, আর কেন ২ খসড়া লেগেছে execution খুলে দেখাতে পারি।
- [ ] ২ সেকেন্ড দেরি দিয়ে প্রমাণ করেছি গবেষণা ৩টা একসাথে চলে।
- [ ] `Plan`-এ চতুর্থ দিক ("খরচ") যোগ করে `facts: 4` পেয়েছি, অন্য কোনো node না ছুঁয়ে।

---

[⬅ পূর্ববর্তী: RAG ও Document Agent](07-rag-and-document-agents.md) | [Course home](README.md) | [পরবর্তী: Human-in-the-Loop ও Guardrail ➡](09-human-in-the-loop-guardrails.md)

<!-- {% endraw %} -->
