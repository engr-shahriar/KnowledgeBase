# Module 04: AI Agent Node, Memory ও Context Hygiene

<!-- {% raw %} -->

[⬅ পূর্ববর্তী: n8n: শূন্য থেকে চালু Workflow](03-n8n-setup.md) | [Course home](README.md) | [পরবর্তী: Tool, API, MCP ও Idempotency ➡](05-tools-apis-mcp.md)

**Level:** Intermediate · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 4.1 🍋 গল্পে বুঝি

স্কুলব্যাগে শুধু আজকের বই থাকলে গণিত বই এক সেকেন্ডে পাবে। আর যদি প্রথম শ্রেণি থেকে সব খাতা, চিপসের প্যাকেট, পুরনো ছবি সব ভরে রাখো? ব্যাগ ভারী, খুঁজতে দেরি, আর ভুল খাতা বের হয়।

AI-এর ব্যাগের নাম **context**। AI-এর নিজের কোনো স্মৃতি **নেই**: প্রতিবার পুরো ব্যাগ নতুন করে তার হাতে দিতে হয়। ব্যাগে আজ কী থাকবে সেটা গোছানোই **context hygiene**।

## 4.2 কেন সব history ঠেসে দেওয়া খারাপ

### টাকার হিসাব

প্রতি message গড়ে ২০০ token হলে, n-তম বার পাঠাতে হয় আগের সব। মোট input = 200 × (1+2+...+n)।

| কথার সংখ্যা | পুরো history | শেষ ৬টা |
|---|---|---|
| 10 | 11,000 token | 9,000 |
| 50 | 255,000 | 57,000 |
| 200 | 4,020,000 | 237,000 |

খরচ বাড়ে **বর্গের হারে** (n²)। Prompt caching এটা কমায়, মুছে দেয় না।

### নির্ভুলতার হিসাব: Context rot

| সমস্যা | উদাহরণ |
|---|---|
| **মনোযোগ ভাগ** | ২০০ লাইনের ভিড়ে আসল নিয়মটা হারায়, বিশেষ করে মাঝখানে |
| **পুরনো তথ্য** | "ঠিকানা মিরপুর" ও পরে "ঠিকানা উত্তরা" দুটোই আছে, কোনটা নেবে? |
| **ভুল জমে থাকা** | AI একবার ভুল বলেছে, পরের বার নিজের ভুলকেই প্রমাণ ধরে |
| **বিষ** | একটা খারাপ দলিলের নির্দেশ প্রতি turn-এ ফিরে আসে |

Context window 1M মানে **ব্যাগ বড়**, তার মানে এই নয় যে **খোঁজা সহজ**।

### তিন ধরনের memory

| | Window | Summary | Vector |
|---|---|---|---|
| উপমা | শেষ পাতাটা মনে রাখা | ডায়েরিতে সারাংশ | লাইব্রেরিতে খোঁজা |
| কী রাখে | শেষ k-টা আদান-প্রদান | পুরনো কথার ছোট সারাংশ | সব, কিন্তু শুধু মিলে যাওয়া অংশ আনে |
| ভালো দিক | সহজ, সস্তা, অনুমানযোগ্য | লম্বা আলাপ চলে | মাস আগের কথাও পায় |
| কীভাবে ভাঙে | k-এর বাইরে সব ভুলে যায় | সারাংশে সংখ্যা/নাম হারায় | ভুল স্মৃতি আনে; পুরনোটা মোছা কঠিন |
| কখন | Support ticket | লম্বা পরামর্শ | ব্যক্তিগত সহকারী, নথি |

⭐ **চতুর্থ ও সেরাটা প্রায়ই ভুলে যাই: database।** order-এর অবস্থা "মনে রাখার" জিনিস নয়, **তখনই জেনে নেওয়ার** জিনিস। তথ্য থাকবে database-এ, memory-তে থাকবে শুধু কথার সুতো।

## 4.3 Model comparison

| | ChatGPT | Claude | DeepSeek |
|---|---|---|---|
| Cache-এ পড়ার দাম (input-এর) | ১/১০–১/২০ | Opus 5.6-এ ১/২০, Haiku-তে ১/১০ | flash-এ ১/৫০ |
| Cache চালু করা | নিজে থেকে | `cache_control` দিতে হয়; n8n node-এ **Prompt Caching** option | নিজে থেকে |
| লম্বা আলাপের সাহায্য | `previous_response_id` | Compaction, context editing (beta) | নেই, নিজে করুন |
| চিন্তার অংশ (reasoning) | output item হুবহু ফেরত দিন | thinking block না বদলে ফেরত দিন | tool ব্যবহারে `reasoning_content` ফেরত না দিলে **400** |
| History-র মাঝখানে বদল | reasoning বাদ পড়ে, cache নষ্ট | নতুন model-এ thinking block সহ history বদলালে 400 | cache নষ্ট |

**Cache-এর নিয়ম:** শুরু থেকে যতটুকু হুবহু এক, ততটুকুই সস্তা। তাই স্থায়ী জিনিস (নিয়ম, tool) আগে, বদলানো জিনিস (তারিখ, প্রশ্ন) শেষে। System prompt-এর প্রথম লাইনে `{{ $now }}` বসালে cache কখনোই কাজ করবে না।

## 4.4 n8n node setup

### AI Agent node

| Field | মান | কারণ |
|---|---|---|
| Source for Prompt | Define below | কোন লেখা যাবে নিজে ঠিক করি |
| Prompt (User Message) | `{{ $json.body.message }}` | শুধু গ্রাহকের কথা, পুরো webhook নয় |
| System Message | নিয়ম ৪–৫টা | গ্রাহকের লেখা এখানে **কখনো** ঢোকাবেন না |
| Max Iterations | 6 (default 10) | loop-এর তালা |
| Enable Streaming | বন্ধ | সাধারণ webhook-এ একবারে উত্তর চাই |
| Enable Fallback Model | ঐচ্ছিক | প্রথম model না পেলে দ্বিতীয়টা |
| Return Intermediate Steps | debug-এর সময় | কোন tool কী দিয়ে ডাকল |

নিচের তিনটা সংযোগ: **Chat Model** (বাধ্যতামূলক), **Memory**, **Tool**।

### Simple Memory

| Field | মান | কারণ |
|---|---|---|
| Session ID | Define below | default `sessionId` শুধু Chat Trigger দেয় |
| Key | `{{ $('Webhook').first().json.body.customer_id }}:{{ $('Webhook').first().json.body.ticket_id }}` | ⭐ **গ্রাহক + ticket**; এক গ্রাহকের কথা অন্যজন যেন না দেখে |
| Context Window Length | 6 | শেষ ৬ আদান-প্রদান |

⚠️ Simple Memory n8n-এর process-এর RAM-এ থাকে: restart দিলে হারায়, আর queue mode-এ (একাধিক worker) কাজ করে না। Production-এ **Postgres Chat Memory** বা **Redis Chat Memory**; session key একই।

⚠️ `customer_id` গ্রাহকের পাঠানো body থেকে সরাসরি বিশ্বাস করবেন না। আসল system-এ login/token থেকে বের করুন, নইলে যে কেউ অন্যের id লিখে তার আলাপ পড়বে।

### HTTP Request Tool

| Field | মান | কারণ |
|---|---|---|
| Description | "একটি order-এর অবস্থা জানায়। order_id ৪ অঙ্কের সংখ্যা" | AI এটা পড়েই ঠিক করে কখন ডাকবে |
| URL | `.../orders/{{ encodeURIComponent($fromAI('order_id', '৪ অঙ্কের order নম্বর', 'string')) }}` | `$fromAI(নাম, বর্ণনা, ধরন)` = এই ঘরটা AI ভরবে; `encodeURIComponent` = `../admin` জাতীয় চালাকি বন্ধ |
| Never Error | চালু | 404 হলে workflow না থেমে AI-কে "পাওয়া যায়নি" বলো |

### Summary memory নিজে বানানো

n8n-এ আলাদা summary memory node নেই। নকশা:

```
কথা ২০টার বেশি? → পুরনো ১৪টা → সস্তা model → সারাংশ → table-এ রাখো
পরের বার: [নিয়ম] + [সারাংশ] + [শেষ ৬টা] + [নতুন প্রশ্ন]
```

সারাংশের চুক্তি: `{"facts": [], "decisions": [], "open_questions": []}`; নম্বর, তারিখ ও নাম **হুবহু** রাখতে বলুন।

## 4.5 🧪 Lab: Scoped memory সহ support agent

Workflow **"04 Support agent"** (Module 03-এর setup চালু থাকতে হবে)। প্রতিটি পরীক্ষার জন্য ছোট একটা function:

```bash
ask() { curl -s -X POST http://localhost:5678/webhook/support \
  -H "X-Webhook-Token: practice-token" -H "Content-Type: application/json" \
  -d "{\"customer_id\":\"$1\",\"ticket_id\":\"$2\",\"message\":\"$3\"}"; echo; }

ask c1 t1 "আমার order 1001 কোথায়?"
ask c1 t1 "ওই order টা কবে আসবে?"      # নম্বর বলিনি, মনে আছে তো?
ask c2 t1 "ওই order টা কবে আসবে?"      # অন্য গ্রাহক: জানার কথা নয়
```

**Expected output:**

```
{"output":"আপনার order-এর অবস্থা: shipped। আনুমানিক 2 দিনে পৌঁছাবে।"}
{"output":"আপনার order-এর অবস্থা: shipped। আনুমানিক 2 দিনে পৌঁছাবে।"}
{"output":"(practice উত্তর) আপনি লিখেছেন: ওই order টা কবে আসবে?"}
```

তৃতীয়টা order-এর কথা জানে না: **আলাদা session, আলাদা ব্যাগ** ✅। আসল model হলে সে জিজ্ঞেস করবে, "কোন order-এর কথা বলছেন?"

ব্যাগে কী গেল দেখুন:

```bash
curl -s localhost:8900/last | jq '.[-1].body.messages'
```

### 💥 ভাঙা ১: সবার এক session

Memory-র Key বদলে শুধু `support` লিখে Publish করুন, তারপর আবার `ask c1 t9 "order 1001 কোথায়?"` ও `ask c2 t9 "ওই order টা কবে আসবে?"`। এবার c2 অন্যের order-এর খবর পেয়ে যায়: **data leak**। **সমাধান:** আগের Key ফেরান। প্রতিটি নতুন agent-এ "দুই গ্রাহক" পরীক্ষাটা বাধ্যতামূলক করুন।

### 💥 ভাঙা ২: Window খুব ছোট

Context Window Length = 1 করে Publish করুন। order নম্বর বলে, তারপর দুটো অন্য কথা বলে, তারপর "ওই order টা কবে আসবে?" জিজ্ঞেস করুন: ভুলে গেছে। **সমাধান:** 6–10, আর জরুরি জিনিস (বর্তমান order_id) memory-র ভরসায় না রেখে ticket-এর table-এ রাখুন।

## 4.6 ✅ Mini-rubric

- [ ] c1 ও c2-র পরীক্ষায় তথ্য ফাঁস হয় না।
- [ ] `/last`-এ দেখিয়ে বলতে পারি ব্যাগে ঠিক কোন কোন message গেছে।
- [ ] নিজের একটা project-এর তথ্য তিন ভাগে লিখেছি: memory-তে, database-এ, কোথাও না।

---

[⬅ পূর্ববর্তী: n8n: শূন্য থেকে চালু Workflow](03-n8n-setup.md) | [Course home](README.md) | [পরবর্তী: Tool, API, MCP ও Idempotency ➡](05-tools-apis-mcp.md)

<!-- {% endraw %} -->
