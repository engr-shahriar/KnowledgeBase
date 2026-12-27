# Module 05: Tool, API, MCP ও Idempotency

[⬅ পূর্ববর্তী: AI Agent Node, Memory ও Context Hygiene](04-memory-and-context.md) | [Course home](README.md) | [পরবর্তী: Reasoning Model ও যাচাইয়ের Loop ➡](06-reasoning-and-verification.md)

**Level:** Intermediate · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 5.1 🍋 গল্পে বুঝি

খুব বুদ্ধিমান এক বন্ধু ঘরে বন্দি, হাত-পা নেই। সে সব জানে, কিন্তু বৃষ্টি হচ্ছে কি না দেখতে পারে না। তুমি তাকে একটা **বোতামের board** দিলে: "আবহাওয়া দেখো", "কাজ লিখে রাখো"। সে বোতামের নাম বলে, **তুমি** চাপো, ফল পড়ে শোনাও। এই বোতামই **tool**।

**MCP** হলো সব board-এর জন্য একই মাপের plug। আগে প্রতি বন্ধুর আলাদা তার লাগত, এখন USB-র মতো এক তারেই সব।

**Idempotency**: lift-এর বোতাম দশবার চাপলেও lift একবারই আসে। "টাকা পাঠাও" বোতামও এমন হওয়া চাই!

## 5.2 কেন (Engineering reasoning)

⭐ **Model কখনো নিজে tool চালায় না।** সে শুধু লেখে "এই tool এই মান দিয়ে চালাও"। চালায় আপনার code। তাই নিরাপত্তার শেষ দরজাও আপনার code।

### কেন duplicate হয়

```
Agent → create_task → server কাজ করল → উত্তর পথে হারাল (timeout)
Agent → (ভাবল হয়নি) আবার create_task → দ্বিতীয় task!
```

Network-এ "হয়েছে কি না জানি না" অবস্থা এড়ানো যায় না। সমাধান retry বন্ধ করা নয়, **retry-কে নিরীহ করা**।

**Idempotency key** = কাজের আঙুলের ছাপ। একই কাজ → একই key → database-এ `UNIQUE` → দ্বিতীয়বার ঢোকে না।

| Key কী দিয়ে বানাবেন | ঠিক? |
|---|---|
| কাজের আসল পরিচয় (`title+due`, `invoice_no`) | ✅ |
| Webhook-এর event id | ✅ |
| এলোমেলো UUID, প্রতি চেষ্টায় নতুন | ❌ প্রতিবার আলাদা, কিছুই আটকায় না |
| বর্তমান সময় | ❌ একই কারণ |
| AI-কে বানাতে বলা | ❌ প্রতিবার একটু আলাদা |

⚠️ "আগে খুঁজে দেখো, না থাকলে বানাও" যথেষ্ট নয়: দুটো request একসাথে এলে দুজনেই "নেই" দেখবে। `UNIQUE` constraint-ই আসল তালা।

### কোন error-এ retry

| Code | মানে | করণীয় |
|---|---|---|
| 429 | বেশি দ্রুত | `retry-after` মেনে, নইলে 1→2→4 সেকেন্ড + jitter |
| 500, 502, 503, 504, 529 | server-এর সমস্যা | একইভাবে, সর্বোচ্চ ৩–৪ বার |
| timeout | জানি না হয়েছে কি না | **শুধু idempotent হলে** retry |
| 400, 401, 403, 404, 422 | আমার ভুল | Retry **নয়**; ঠিক করুন |

### MCP কেন, কখন নয়

| | সরাসরি tool | HTTP Request tool | MCP server |
|---|---|---|---|
| কোথায় | নিজের code-এ | n8n-এর ভেতর | আলাদা server |
| ভালো | দ্রুত, সহজ | একটা API | একই tool Claude, ChatGPT, n8n সবাই ব্যবহার করবে |
| দাম | প্রতি app-এ আবার লেখা | node-এ ছড়িয়ে যায় | আরেকটা server চালানো ও পাহারা দেওয়া |

এক app, দুটো tool? MCP লাগবে না।

## 5.3 Model comparison

| | ChatGPT | Claude | DeepSeek |
|---|---|---|---|
| Tool-এর আকৃতি | `{"type":"function","name",...,"parameters"}` (Responses) | `{"name","description","input_schema"}` | `{"type":"function","function":{...}}` |
| Tool চাওয়ার চিহ্ন | output-এ `function_call` item | `stop_reason: "tool_use"` | `finish_reason: "tool_calls"` |
| ফল ফেরত | `function_call_output` + `call_id` | user message-এ `tool_result` + `tool_use_id` | `role:"tool"` + `tool_call_id` |
| Argument | JSON **string** | তৈরি object | JSON **string** |
| জোর করে tool ডাকানো | `tool_choice` | নতুন model-এ `any`/`tool` 400; prompt-এ বলুন | thinking mode-এ চলে না, 400 |
| Strict argument | `strict: true` | `strict: true` | `strict` (beta) |
| ফাঁদ | নতুন Astra/Sol-এ Chat Completions-এ tool নেই, Responses লাগবে | এক সাথে কয়েকটা tool চাইলে **সব ফল এক message-এ** ফেরত দিন | `reasoning_content` ফেরত না দিলে 400 |

## 5.4 Exact commands ও config

### একটা public API, আগে হাতে

```bash
curl -sS --get "https://api.open-meteo.com/v1/forecast" \
  --data-urlencode "latitude=23.81" --data-urlencode "longitude=90.41" \
  --data-urlencode "daily=temperature_2m_max,precipitation_sum" \
  --data-urlencode "timezone=Asia/Dhaka" --data-urlencode "forecast_days=1" | jq .daily
```

`--get` = `--data` গুলো body-তে নয়, URL-এর `?` অংশে দাও। `--data-urlencode` = বিশেষ চিহ্ন নিরাপদ করো। Open-Meteo-তে key লাগে না (অবাণিজ্যিক ব্যবহারে)।

### Tool-এর সংজ্ঞা (Claude আকৃতি)

```json
{
  "name": "create_task",
  "description": "একটি কাজ তৈরি করে। একই title ও due দিলে নতুন তৈরি না করে আগেরটাই ফেরত দেয়।",
  "strict": true,
  "input_schema": {
    "type": "object",
    "properties": {
      "title": {"type": "string"},
      "due": {"type": "string", "description": "YYYY-MM-DD"}
    },
    "required": ["title", "due"],
    "additionalProperties": false
  }
}
```

ভালো description-এর সূত্র: **কী করে + কখন ডাকবে + কখন ডাকবে না + মানের আকৃতি**। Tool বেশি হলে model গুলিয়ে ফেলে; প্রতি agent-এ ৫–১০টার মধ্যে রাখুন।

### OpenAPI → tool

বেশিরভাগ service একটা OpenAPI file দেয়। সেখান থেকে **একটা** operation নিয়ে tool বানান:

| OpenAPI | Tool |
|---|---|
| `operationId` | `name` |
| `summary` + `description` | `description` (নিজে সহজ করে লিখুন) |
| `parameters` + `requestBody.schema` | `input_schema` |
| `security` | tool-এ **নয়**, আপনার server-এ |

⚠️ ২০০টা endpoint একসাথে tool বানাবেন না। দরকারি ৩–৪টা বাছুন।

### Idempotent লেখা

```sql
CREATE TABLE tasks (id INTEGER PRIMARY KEY, key TEXT UNIQUE, title TEXT, due TEXT);
INSERT INTO tasks (key, title, due) VALUES (?,?,?) ON CONFLICT(key) DO NOTHING;
```

`UNIQUE` = একই key দুবার নয়। `ON CONFLICT ... DO NOTHING` = থাকলে চুপচাপ বাদ দাও। অন্য service ডাকলে তাদের header দেখুন; Stripe-এর মতো অনেকে `Idempotency-Key` নেয়।

### MCP server (`m05_mcp_server.py`)

```python
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
server = MCPServer("task-tools")
server.tool(annotations=ToolAnnotations(read_only_hint=True))(get_weather)
```

Function-এর docstring হয় description, type hint থেকে হয় schema।

💡 **পুরনো tutorial-এর ফাঁদ:** `from mcp.server.fastmcp import FastMCP` এখন `mcp` 2.x-এ `ModuleNotFoundError` দেয়; নতুন নাম `MCPServer`। আর পুরনো SSE transport deprecated: **Streamable HTTP** ব্যবহার করুন। ২০২৬-০৭-২৮ সংস্করণে protocol **stateless**, session ও `initialize` হাতমেলানো বাদ; SDK নতুন-পুরনো দুই client-ই সামলায়।

```bash
python3 -m venv .venv && source .venv/bin/activate     # আলাদা Python বাক্স
pip install "mcp>=2,<3"                                 # 2.x, কিন্তু 3 নয়
MCP_TOKEN=$(openssl rand -hex 16) python3 m05_mcp_server.py
npx @modelcontextprotocol/inspector                     # browser-এ tool হাতে পরীক্ষা (Node.js লাগে)
```

### n8n: MCP Client Tool node

| Field | মান | কারণ |
|---|---|---|
| Endpoint | `http://mcp:8901/mcp` | compose-এর ভেতরে service-এর নামই ঠিকানা |
| Server Transport | HTTP Streamable | SSE পুরনো |
| Authentication | Bearer Auth | token ছাড়া server 401 দেয় |
| Tools to Include | **Selected** → দুটো | server-এ কাল নতুন tool এলে agent যেন নিজে থেকে না পায় ⭐ |
| Timeout | 30000 ms | আটকে থাকা ঠেকায় |

উল্টো দিক: **MCP Server Trigger** node দিয়ে আপনার n8n workflow-কেই Claude/ChatGPT-র জন্য tool বানানো যায়। Authentication `None` রাখবেন না।

## 5.5 🧪 Lab: আবহাওয়া দেখো, একবারই task বানাও

### অংশ ক: খালি Python-এ (loop-এর ভেতর দেখা)

```bash
rm -f tasks.db
python3 m05_agent.py
python3 m05_agent.py       # একই কাজ আবার
```

**Expected output:**

```
ধাপ 1: get_weather({'city': 'Dhaka'}) → {'city': 'Dhaka', 'temp_max_c': 27.5, 'rain_mm': 12.0, ...}
ধাপ 2: create_task({...}) → {'task_id': 1, 'created': True, 'idempotency_key': '5885676a841ca3b8'}
```

দ্বিতীয়বার: `'task_id': 1, 'created': False`। দুবার চাপলাম, lift একটাই এলো ✅

`agent()` function-এর ৪টা জরুরি কথা: (১) model-এর উত্তর **হুবহু** history-তে রাখা; (২) সব tool-এর ফল এক message-এ; (৩) tool ভাঙলে থামা নয়, `is_error: true` দিয়ে model-কে জানানো; (৪) `max_steps`।

### অংশ খ: n8n + MCP

```bash
cd n8n && docker compose --profile mcp up -d && cd ..
curl -s -X POST http://localhost:5678/webhook/goal \
  -H "X-Webhook-Token: practice-token" -H "Content-Type: application/json" \
  -d '{"goal":"ঢাকার আবহাওয়া দেখে ছাতা কেনার task বানাও"}'
```

`mcp` container প্রথমবার `pip install` করে, ২০–৩০ সেকেন্ড দিন। দুবার চালান: `created` প্রথমবার `true`, পরেরবার `false`।

### 💥 ভাঙা ১: Key-তে সময় ঢোকানো

`create_task`-এ `f"{normal}|{due}"`-এর বদলে `f"{normal}|{due}|{__import__('time').time()}"` লিখে দুবার চালান: দুটো task। **সমাধান:** key শুধু কাজের পরিচয় দিয়ে।

💡 আসল model title একটু আলাদা করে লিখতে পারে ("ছাতা কেনা" বনাম "একটা ছাতা কিনুন")। তাই production-এ key বানান উপরের উৎস দিয়ে (webhook event id, `ছাতা:2026-12-27`), AI-এর লেখা বাক্য দিয়ে নয়।

### 💥 ভাঙা ২: ভুল MCP token

`n8n` → Credentials → "MCP token" বদলে `wrong` দিন, আবার curl: `{"message":"Error in workflow"}`, আর Slack-এ:

```
🔥 05 Agent + MCP tools ব্যর্থ। Node: Task agent | Error in sub-node MCP tools | http://localhost:5678/workflow/...
```

`docker compose logs mcp --tail 5`-এ `401`। **সমাধান:** `.env`-এর `MCP_TOKEN` আর credential এক করুন। 401 হলে retry নয়, চাবি ঠিক করুন।

## 5.6 ✅ Mini-rubric

- [ ] একই লক্ষ্য দুবার চালিয়ে একটাই task পেয়েছি (`created: false`)।
- [ ] ৪২৯, ৪০১ ও timeout-এর কোনটায় retry করব, কারণসহ বলতে পারি।
- [ ] নিজের একটা API-কে tool বানিয়ে description-এ "কখন ডাকবে না" লিখেছি।

---

[⬅ পূর্ববর্তী: AI Agent Node, Memory ও Context Hygiene](04-memory-and-context.md) | [Course home](README.md) | [পরবর্তী: Reasoning Model ও যাচাইয়ের Loop ➡](06-reasoning-and-verification.md)
