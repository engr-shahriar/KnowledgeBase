# Module 14: CrewAI ও Pydantic AI

[⬅ পূর্ববর্তী: Claude Agent SDK](13-claude-agent-sdk.md) | [Course home](README.md) | [পরবর্তী: LiteLLM: সব Model-এর এক দরজা ➡](15-litellm-gateway.md)

**Level:** Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 14.1 🍋 গল্পে বুঝি

**CrewAI**: নাটকের দল। একজনকে বলেন "তুমি গবেষক", আরেকজনকে "তুমি লেখক", কে কোন কাজ করবে তার তালিকা দেন, পর্দা ওঠে।

**Pydantic AI**: কড়া ফর্ম। যে ঘরে সংখ্যা চাই সেখানে লেখা দিলে ফর্ম ফেরত: "আবার পূরণ করো।"

## 14.2 কেন (Engineering reasoning)

| | CrewAI | Pydantic AI |
|---|---|---|
| ভাবনা | ভূমিকা ও কাজ | type ও যাচাই |
| ভালো | দ্রুত demo, content-এর দল | ⭐ production Python app, FastAPI-র পাশে |
| দুর্বল | লুকানো prompt, token বেশি, debug কঠিন | multi-agent নিজে গোছাতে হয় |
| Test | আসল/নকল model লাগে | `TestModel`: টাকা ছাড়া unit test |

**কোনটা নেবেন?**

```
ছবি দেখে, নানা app জোড়া?              → n8n
উত্তর নির্দিষ্ট আকারে, Python app?      → Pydantic AI
থামা-চালু, জটিল loop?                  → LangGraph
File/code নিয়ে কাজ?                   → Claude Agent SDK / Codex
OpenAI-কেন্দ্রিক support bot?          → OpenAI Agents SDK
এক বিকেলে "দল" demo?                   → CrewAI
```

⭐ সবগুলো শিখবেন না। একটা গভীরভাবে, বাকিগুলো চিনে রাখুন। Module 01–10-এর ধারণা সবখানে একই।

## 14.3 Model comparison

| | CrewAI | Pydantic AI |
|---|---|---|
| ChatGPT | `LLM(model="openai/gpt-6-luna")` | `"openai:gpt-6.2-sol"` |
| Claude | `"anthropic/..."` | `"anthropic:claude-opus-5-6"` + `NativeOutput` |
| DeepSeek | `openai/` + `base_url` | DeepSeek provider বা OpenAI-ধাঁচ |

⚠️ Pydantic AI সাধারণত output-কে tool হিসেবে জোর করে ডাকায়; Claude Opus/Sonnet 5.6 জোর করা মানে না (400)। তাই `NativeOutput(Reply)`।

## 14.4 Exact commands ও config

```bash
pip install "crewai==1.15.55"          # Python 3.14-এর নিচে লাগবে
pip install "pydantic-ai==2.84.0"      # আলাদা venv-এ
```

[`crewai_flow.py`](labs/tools/crewai_flow.py):

| অংশ | কারণ |
|---|---|
| `role`, `goal`, `backstory` | agent-এর prompt এগুলো দিয়েই তৈরি; ছোট রাখুন, প্রতি call-এ token লাগে |
| `context=[research]` | আগের কাজের ফল পরেরটায় ⭐ |
| `expected_output` | শেষ কেমন হবে |
| `max_iter=5`, `max_rpm=30` | loop ও গতির তালা |

[`pydantic_ai_flow.py`](labs/tools/pydantic_ai_flow.py):

```python
class Reply(BaseModel):
    answer: str
    need_human: bool

agent = Agent("anthropic:claude-opus-5-6", deps_type=Deps, output_type=NativeOutput(Reply), retries=2, ...)
r = agent.run_sync("...", deps=deps, usage_limits=UsageLimits(request_limit=5))
```

| অংশ | কারণ |
|---|---|
| `deps_type` | database ইত্যাদি বাইরে থেকে দেওয়া, তাই test-এ বদলানো যায় |
| `retries=2` | যাচাই ব্যর্থ হলে কতবার শুধরাতে বলবে |
| `UsageLimits` | call-এর তালা |

## 14.5 🧪 Lab

```bash
python crewai_flow.py
python pydantic_ai_flow.py
```

```
total_tokens=555 prompt_tokens=377 ... successful_requests=2
Reply answer='পাঠানো হয়েছে' need_human=False ...
```

### 💥 ভাঙা ১: ফর্ম অসম্পূর্ণ

`TestModel`-এর উত্তর থেকে `"need_human": false` মুছুন:

```
pydantic_ai.exceptions.OutputRetriesExceeded: Exceeded maximum output retries (2)
```

**সমাধান:** এটাই চাই! ভুল আকৃতি ভেতরে ঢোকেনি। Production-এ exception ধরে মানুষের কাছে পাঠান।

### 💥 ভাঙা ২: Call-এর সীমা

`request_limit=1` করুন:

```
pydantic_ai.exceptions.UsageLimitExceeded: The next request would exceed the request_limit of 1.
```

Tool ডাকা মানেই অন্তত ২ call: একবার "tool চাই", একবার উত্তর। **সমাধান:** স্বাভাবিক সংখ্যা মেপে একটু বেশি রাখুন।

## 14.6 ✅ Mini-rubric

- [ ] `TestModel` দিয়ে এক টাকাও খরচ না করে একটা test লিখেছি।
- [ ] CrewAI-র ২ agent-এর কাজ একটাই prompt-এ করে token তুলনা করেছি।
- [ ] উপরের ছক দেখে নিজের project-এর framework বেছে কারণ লিখেছি।

---

[⬅ পূর্ববর্তী: Claude Agent SDK](13-claude-agent-sdk.md) | [Course home](README.md) | [পরবর্তী: LiteLLM: সব Model-এর এক দরজা ➡](15-litellm-gateway.md)
