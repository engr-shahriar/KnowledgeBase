# Module 18: Langfuse ও promptfoo: দেখা আর মাপা

<!-- {% raw %} -->

[⬅ পূর্ববর্তী: Vector Database: pgvector ও Qdrant](17-vector-databases.md) | [Course home](README.md) | [পরবর্তী: Coding Agent: Claude Code, Codex, Gemini CLI, OpenCode ➡](19-coding-agents-cli.md)

**Level:** Expert · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 18.1 🍋 গল্পে বুঝি

**promptfoo** = পরীক্ষার হল: তিন ছাত্রকে একই প্রশ্ন, পাশাপাশি খাতা দেখা।
**Langfuse** = স্কুলের CCTV ও হাজিরা খাতা: সারাদিন কে কী করল, কত সময় লাগল, পরে rewind করে দেখা।

## 18.2 কেন (Engineering reasoning)

| | promptfoo | Langfuse |
|---|---|---|
| কখন | বদলের **আগে** | চালু হওয়ার **পরে** |
| প্রশ্ন | কোন prompt/model ভালো? | গতকাল ৩টায় ওই উত্তরটা কেন এমন? |
| কোথায় | নিজের terminal, CI | cloud বা নিজের server |

[Module 10](10-evals-observability-capstone.md)-এর নিজের script কেন তাহলে? কারণ আপনার আসল pipeline (RAG + যাচাই) পরীক্ষা করতে নিজের code লাগে। promptfoo দ্রুত prompt/model তুলনায় সেরা।

**বিনিময়:** Trace মানে গ্রাহকের কথা আরেক জায়গায় জমা। Default-এ লেখা **বন্ধ** রাখুন, দরকারে নমুনা খুলুন।

## 18.3 Model comparison

promptfoo-র provider id:

| | id | খেয়াল |
|---|---|---|
| ChatGPT | `openai:responses:gpt-6-luna` | `max_output_tokens` বড় দিন, ভাবনা এর ভেতরেই |
| Claude | `anthropic:messages:claude-opus-5-5` | ⚠️ version 0.128 `claude-opus-5-6`-এ `temperature` পাঠিয়ে 400 খায় (নিচে) |
| DeepSeek | `deepseek:deepseek-flash` | |

এটা সব tool-এর সাধারণ ঘটনা: **নতুন model বের হলে framework কয়েক সপ্তাহ পিছিয়ে থাকে।**

## 18.4 Exact commands ও config

```bash
export PROMPTFOO_DISABLE_TELEMETRY=1
npx -y promptfoo@0.128.0 eval -c promptfooconfig.yaml --no-cache
npx -y promptfoo@0.128.0 view
```

`npx -y` = install না করে চালাও, প্রশ্ন ছাড়া; `-c` = config; `--no-cache` = আগের উত্তর নয়, নতুন করে; `view` = browser-এ পাশাপাশি দেখা।

[`promptfooconfig.yaml`](labs/tools/promptfooconfig.yaml):

| Key | কারণ |
|---|---|
| `prompts` | `{{question}}`-এ মান বসে |
| `providers` | যাদের তুলনা |
| `defaultTest.assert` | সব test-এ: ১৫ সেকেন্ডের বেশি হলে fail |
| `icontains-any` | এর যেকোনো একটা থাকলেই পাস (ছোট-বড় হাতের এক) |

দরকারি assert: `is-json`, `contains`, `regex`, `javascript`, `latency`, `llm-rubric` (LLM judge)।

### Langfuse ([`langfuse_trace.py`](labs/tools/langfuse_trace.py))

```bash
pip install "langfuse==5.3.0"
export LANGFUSE_PUBLIC_KEY=pk-lf-... LANGFUSE_SECRET_KEY=sk-lf-...
export LANGFUSE_BASE_URL=https://cloud.langfuse.com      # নিজের server হলে সেই ঠিকানা
```

```python
@observe(as_type="generation", capture_input=False, capture_output=False)
def ask(...): ...
```

| অংশ | কারণ |
|---|---|
| `@observe` | function-এর শুরু-শেষ-সময় নিজে লেখে; ভেতরে ভেতরে ডাকলে গাছ হয় |
| `as_type="generation"` | এটা model call, তাই token ও দাম দেখাবে |
| `capture_input=False` | গ্রাহকের লেখা যাবে না ⭐ |
| `lf.flush()` | ছোট script শেষ হওয়ার আগে জমা trace পাঠানো |

## 18.5 🧪 Lab

```bash
cd tools
npx -y promptfoo@0.128.0 eval -c promptfooconfig.yaml --no-cache
```

```
Results:
  ✓ 3 passed (100%)
```

```bash
python langfuse_trace.py
```

Key না থাকলেও চলে, শুধু কিছু পাঠায় না। (আসল Langfuse server-এ পাঠানো এই course-এ পরীক্ষা করা হয়নি; key দিয়ে নিজের dashboard-এ মিলিয়ে নিন।)

### 💥 ভাঙা ১: ভুল প্রত্যাশা

`["ঢাকা", "dhaka"]` বদলে `["দিল্লি"]`:

```
  0 passed (0%)
  ✗ 3 failed (100%)
```

`echo $?` দেয় **100**, তাই CI লাল হয়। **শিক্ষা:** **সবাই একসাথে** fail করলে আগে test-টাই সন্দেহ করুন, model নয়।

### 💥 ভাঙা ২: নতুন model, পুরোনো tool

`claude-opus-5-5` বদলে `claude-opus-5-6`:

```
400 {"error":{"type":"invalid_request_error","message":"temperature: not supported on this model"}}
  ✗ 1 error (33.33%)
```

আপনি `temperature` লেখেননি, tool নিজে পাঠিয়েছে। **সমাধান:** tool update করুন, বা ততদিন চেনা model। **Failed** (ভুল উত্তর) আর **error** (চলেইনি) আলাদা জিনিস, গুলিয়ে ফেলবেন না।

## 18.6 ✅ Mini-rubric

- [ ] নিজের ৫টা প্রশ্নে তিন model-এর পাশাপাশি ছক বানিয়েছি।
- [ ] ইচ্ছা করে fail করিয়ে exit code 100 দেখেছি।
- [ ] Trace-এ গ্রাহকের লেখা যাচ্ছে না, তা যাচাই করেছি।

---

[⬅ পূর্ববর্তী: Vector Database: pgvector ও Qdrant](17-vector-databases.md) | [Course home](README.md) | [পরবর্তী: Coding Agent: Claude Code, Codex, Gemini CLI, OpenCode ➡](19-coding-agents-cli.md)

<!-- {% endraw %} -->
