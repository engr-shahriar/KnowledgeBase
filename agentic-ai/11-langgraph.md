# Module 11: LangGraph: নিয়ন্ত্রিত Agent, Code-এ

[⬅ পূর্ববর্তী: Eval, Observability ও Capstone](10-evals-observability-capstone.md) | [Course home](README.md) | [পরবর্তী: OpenAI Agents SDK ➡](12-openai-agents-sdk.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 11.1 🍋 গল্পে বুঝি

লুডুর board ভাবুন। ঘর (node), ঘর থেকে ঘরে যাওয়ার রাস্তা (edge), আর হাতে একটা খাতা (state) যাতে লেখা কী কী হয়েছে। খেলা মাঝপথে থামালে খাতা আর গুটির জায়গা লিখে রাখলে (checkpoint) কাল ঠিক সেখান থেকেই শুরু করা যায়।

LangGraph = সেই board বানানোর যন্ত্র।

## 11.2 কেন (Engineering reasoning)

| n8n | LangGraph |
|---|---|
| ছবি দেখে বানানো, ৪০০+ app জোড়া | Python code, git-এ review, unit test |
| ছোট-মাঝারি process ⭐ | জটিল loop, লম্বা state, নিজের product-এর ভেতরে |

**কেন সাধারণ `while` loop নয়?** যদি process মাঝপথে মরে, `while` সব ভোলে। Graph প্রতি ধাপের পর checkpoint লেখে। তাই মানুষের অনুমোদনের জন্য ৩ দিন অপেক্ষাও সম্ভব।

**কী ভাঙে:** resume করলে `interrupt()` থাকা node-টা **শুরু থেকে আবার** চলে। তাই ওই node-এ interrupt-এর **আগে** email পাঠানো রাখবেন না, দুবার যাবে।

**বিনিময়:** শেখার বোঝা, আর package ঘন ঘন বদলায়: version pin করুন। দুই ধাপের কাজে LangGraph অতিরিক্ত।

## 11.3 Model comparison

| | LangGraph-এ |
|---|---|
| ChatGPT | `ChatOpenAI(..., use_responses_api=True)`: নতুন Sol/Astra-তে tool লাগলে দরকার |
| Claude | `ChatAnthropic(model=..., max_tokens=4000)`; `temperature` দেবেন না। Structured output-এ `method="json_schema"`, কারণ জোর করে tool ডাকানো নতুন model-এ 400 |
| DeepSeek | OpenAI-ধাঁচের `base_url`; কিন্তু tool সহ ভাবনা চালু থাকলে `reasoning_content` ফেরত দিতে হয়, wrapper তা করে কি না আগে test করুন |

খরচ framework-এ নয়, model call-এ। Loop-এর প্রতি পাক গুনুন।

## 11.4 Exact commands ও config

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install "langgraph==1.3.6" "langgraph-checkpoint-sqlite==3.2.0" "langchain-openai==1.8.11" "langchain-anthropic==1.9.3"
```

`-m venv .venv` = আলাদা package-এর ঘর; `==` = ঠিক এই version। ⭐ প্রতি framework-এর জন্য **আলাদা** venv রাখুন, কারণ এদের dependency-র version মেলে না।

[`langgraph_flow.py`](labs/tools/langgraph_flow.py)-এর মূল অংশ:

```python
class State(TypedDict):
    draft: str
    tries: Annotated[int, operator.add]    # নতুন মান যোগ হয়, মুছে যায় না

g = StateGraph(State)
g.add_node("write", write)
g.add_edge(START, "write")
g.add_conditional_edges("check", next_step, ["write", "human", END])
app = g.compile(checkpointer=saver)
cfg = {"configurable": {"thread_id": "t1"}, "recursion_limit": 15}
```

| অংশ | কারণ |
|---|---|
| `Annotated[int, operator.add]` | reducer: একই ঘরে নতুন মান এলে কী হবে |
| `next_step` | সাধারণ Python function; AI নয়, তাই নিশ্চিত |
| `checkpointer` | state কোথায় জমা; production-এ SQLite নয়, Postgres |
| `thread_id` | কোন কথোপকথন/কাজ |
| `recursion_limit` | শেষ তালা |
| `interrupt({...})` | এখানে থামো, মানুষকে এটা দেখাও |
| `Command(resume="yes")` | মানুষের উত্তর দিয়ে চালু |

## 11.5 🧪 Lab: লেখো → যাচাই → মানুষ

Practice server চালু রেখে:

```bash
cd tools
python langgraph_flow.py t1
```

```
tries = 2 | অপেক্ষা: {'draft': 'পণ্যটি অনেকের কাজে লাগতে পারে। ...', 'question': 'প্রকাশ করব? yes/no'}
```

Program **শেষ হয়ে গেছে**। এবার নতুন process:

```bash
python langgraph_flow.py t1 yes
```

```
approved = True
```

### 💥 ভাঙা ১: Loop-এর তালা খোলা

`next_step`-এ সবসময় `return "write"` করুন:

```
langgraph.errors.GraphRecursionError: Recursion limit of 15 reached without hitting a stop condition.
```

**সমাধান:** নিজের গুনতি (`tries < 3`) ফেরান। Limit বাড়ানো সমাধান **নয়**।

### 💥 ভাঙা ২: Checkpointer ছাড়া

`g.compile()` (checkpointer বাদ) করে `t2`, তারপর `t2 yes` চালান:

```
RuntimeError: Cannot use Command(resume=...) without checkpointer
```

প্রথম ধাপ ঠিকই চলে, তাই ভুলটা ধরা পড়ে অনেক পরে, মানুষ অনুমোদন দেওয়ার সময়! **সমাধান:** deploy-এর আগে থামা **ও** চালু, দুটোই test করুন।

## 11.6 ✅ Mini-rubric

- [ ] দুই আলাদা process-এ থামা ও চালু দেখেছি।
- [ ] "না" (`no`) দিলে `approved = False` পেয়েছি।
- [ ] বলতে পারি কেন interrupt-এর আগে email পাঠানো বিপজ্জনক।

---

[⬅ পূর্ববর্তী: Eval, Observability ও Capstone](10-evals-observability-capstone.md) | [Course home](README.md) | [পরবর্তী: OpenAI Agents SDK ➡](12-openai-agents-sdk.md)
