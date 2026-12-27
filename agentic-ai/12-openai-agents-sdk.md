# Module 12: OpenAI Agents SDK

[⬅ পূর্ববর্তী: LangGraph: নিয়ন্ত্রিত Agent, Code-এ](11-langgraph.md) | [Course home](README.md) | [পরবর্তী: Claude Agent SDK ➡](13-claude-agent-sdk.md)

**Level:** Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 12.1 🍋 গল্পে বুঝি

হাসপাতালের reception। প্রথমে একজন জিজ্ঞেস করে "কী সমস্যা?", তারপর বলে "দাঁতের ডাক্তার, ৩ নম্বর ঘর"। এরপর কথা বলে দাঁতের ডাক্তার নিজেই। এই হাত বদলই **handoff**। আর দরজার দারোয়ান, যে বিপজ্জনক জিনিস নিয়ে ঢুকতে দেয় না, সে **guardrail**।

## 12.2 কেন (Engineering reasoning)

Agent-এর loop (model → tool → model ...) নিজে লিখতে গেলে session, trace, retry সব লিখতে হয়। এই SDK ছোট, ৪টা ধারণা: **Agent, Tool, Handoff, Guardrail**।

| Handoff | Agent as tool |
|---|---|
| নতুন agent **কথা বলার দায়িত্ব** নেয় | মূল agent দায়িত্ব রাখে, শুধু ফল চায় |
| Support-এর বিভাগ বদল | "এটা অনুবাদ করে দাও" |

**কী ভাঙে:** (১) input guardrail শুধু **প্রথম** agent-এর উপর চলে; (২) default-এ guardrail model-এর **পাশাপাশি** চলে, তাই আটকানোর আগেই কিছু token খরচ হতে পারে; (৩) trace default-এ OpenAI-তে যায়।

**বিনিময়:** দ্রুত শুরু, কিন্তু চিন্তাধারা OpenAI-কেন্দ্রিক। জটিল নিয়ন্ত্রণ চাইলে LangGraph।

## 12.3 Model comparison

| | এই SDK-তে |
|---|---|
| ChatGPT | ⭐ নিজের ঘর: Responses API, reasoning item নিজে থেকেই রাখে |
| DeepSeek | `OpenAIChatCompletionsModel` + নিজের client (`base_url`) |
| Claude | LiteLLM extension বা gateway ([Module 15](15-litellm-gateway.md)) দিয়ে; Claude-এর নিজস্ব সুবিধা কিছু হারায় |

Router-এ `gpt-6-luna` (০.১০/০.৫০), কাজে `gpt-6.2-sol` (২/১০)।

## 12.4 Exact commands ও config

```bash
pip install "openai-agents==0.30.0"
```

[`openai_agents_flow.py`](labs/tools/openai_agents_flow.py):

```python
@function_tool
def get_order(order_id: str) -> dict:
    """একটি order-এর অবস্থা দেয়।

    Args:
        order_id: ৪ অঙ্কের order নম্বর
    """

triage = Agent(name="Triage", model="gpt-6-luna", handoffs=[orders], input_guardrails=[no_card], ...)
r = await Runner.run(triage, "আমার order 1001 কোথায়?", session=session, max_turns=6)
```

| অংশ | কারণ |
|---|---|
| Docstring ও type | এগুলো থেকেই tool-এর schema তৈরি হয়; model এটাই পড়ে |
| `handoff_description` | router কখন কাকে দেবে |
| `tripwire_triggered` | True হলে exception দিয়ে থামে |
| `SQLiteSession("customer-1", "sessions.db")` | গ্রাহক প্রতি আলাদা স্মৃতি |
| `max_turns=6` | loop-এর তালা |
| `set_tracing_disabled(True)` | trace OpenAI-তে যাবে না |

## 12.5 🧪 Lab: Triage → Orders

```bash
python openai_agents_flow.py
```

```
Orders → কাজ শেষ। Tool-এর ফল: {'status': 'shipped', 'eta_days': 2}
🛑 guardrail: card নম্বর আটকানো হলো
```

### 💥 ভাঙা ১: ভুল agent-এ guardrail

`input_guardrails=[no_card]` Triage থেকে সরিয়ে Orders-এ দিন, আর card-এর বার্তা করুন `"আমার order 1001, card 4111 1111 1111 1111"`। **কোনো আটকানো নেই**, card নম্বর model-এ চলে গেল! কারণ guardrail প্রথম agent-এ চলে, handoff-এর পরে নয়। **সমাধান:** ঢোকার দরজায় (প্রথম agent) guardrail; আরও ভালো, SDK-র আগেই নিজের code-এ ঢেকে দিন।

### 💥 ভাঙা ২: `max_turns=1`

```
agents.exceptions.MaxTurnsExceeded: Max turns (1) exceeded
```

Handoff-ও এক পাক খরচ করে। **সমাধান:** স্বাভাবিক পাক মেপে (এখানে ৩) দ্বিগুণ রাখুন, আর exception ধরে মানুষের কাছে পাঠান।

## 12.6 ✅ Mini-rubric

- [ ] `last_agent` "Orders" দেখেছি, আর বলতে পারি কোন model কোন ধাপে।
- [ ] Guardrail ভুল জায়গায় রেখে ফাঁক নিজে দেখেছি।
- [ ] নিজের একটা tool যোগ করেছি, যার docstring পড়েই অপরিচিত কেউ বুঝবে।

---

[⬅ পূর্ববর্তী: LangGraph: নিয়ন্ত্রিত Agent, Code-এ](11-langgraph.md) | [Course home](README.md) | [পরবর্তী: Claude Agent SDK ➡](13-claude-agent-sdk.md)
