# Module 13: Claude Agent SDK

[⬅ পূর্ববর্তী: OpenAI Agents SDK](12-openai-agents-sdk.md) | [Course home](README.md) | [পরবর্তী: CrewAI ও Pydantic AI ➡](14-crewai-pydantic-ai.md)

**Level:** Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 13.1 🍋 গল্পে বুঝি

একজন পাকা মিস্ত্রি ভাড়া করলেন, যার নিজের যন্ত্রের বাক্স আছে: file পড়া, লেখা, command চালানো, খোঁজা। আপনাকে যন্ত্র বানাতে হয় না, শুধু বলতে হয়: "এই ঘরে কাজ করো, **ওই আলমারিতে হাত দেবে না**, আর ১০০ টাকার বেশি খরচ করবে না।"

## 13.2 কেন (Engineering reasoning)

Claude Code (terminal-এর coding agent)-এর engine-টাই library হিসেবে। Context গোছানো, tool চালানো, অনুমতি, sub-agent সব ভেতরে।

| চাই | বেছে নিন |
|---|---|
| File/code/command নিয়ে লম্বা কাজ | ⭐ Claude Agent SDK |
| শুধু নিজের ২–৩টা API tool, web app-এ | সরাসরি Claude API |
| Server না চালিয়ে hosted agent | Claude Managed Agents (beta) |

**কী ভাঙে:** default-এ শক্তিশালী tool (bash!) হাতে থাকে। তাই আগে **সব বন্ধ**, তারপর একটা একটা খুলুন। অবিশ্বস্ত লেখা পড়লে container-এর ভেতরে চালান।

**বিনিময়:** বড় system prompt ও ভেতরের process, তাই ছোট প্রশ্নেও ধীর ও দামি।

## 13.3 Model comparison

| | |
|---|---|
| Claude | নিজের ঘর। `claude-opus-5-6` ডিফল্ট পছন্দ, সহজ কাজে `claude-haiku-5-5` |
| DeepSeek | তাদের Anthropic-ধাঁচের ঠিকানা আছে (`https://api.deepseek.com/anthropic`), তবে caching-এর মতো কিছু field উপেক্ষা করে; মান নিজে মাপুন |
| ChatGPT | সমতুল্য জিনিস: Codex ([Module 19](19-coding-agents-cli.md)) বা OpenAI Agents SDK |

## 13.4 Exact commands ও config

```bash
pip install "claude-agent-sdk==0.2.205"
```

[`claude_agent_flow.py`](labs/tools/claude_agent_flow.py):

```python
options = ClaudeAgentOptions(
    model="claude-opus-5-6",
    mcp_servers={"shop": create_sdk_mcp_server("shop", tools=[get_order])},
    tools=[],
    allowed_tools=["mcp__shop__get_order"],
    setting_sources=[],
    max_turns=6, max_budget_usd=0.20)
```

| Option | কারণ |
|---|---|
| `tools=[]` | built-in tool (Bash, Write ...) একটাও নয় ⭐ |
| `mcp_servers` | নিজের function একই process-এ tool হয়ে যায় |
| `allowed_tools` | না জিজ্ঞেস করে চালাতে পারবে; নাম = `mcp__<server>__<tool>` |
| `setting_sources=[]` | আপনার কম্পিউটারের `CLAUDE.md`/settings পড়বে না, তাই server-এ একই আচরণ |
| `max_turns`, `max_budget_usd` | দুই তালা |

⚠️ `allowed_tools` মানে "শুধু এগুলোই আছে" নয়, "এগুলোতে **জিজ্ঞেস লাগবে না**"। কী কী **আছে** তা ঠিক করে `tools`।

## 13.5 🧪 Lab

```bash
python claude_agent_flow.py
```

```
কাজ শেষ। Tool-এর ফল: shipped, 2 দিনে পৌঁছাবে
[success] ধাপ=2 খরচ=$0.0169
```

### 💥 ভাঙা ১: অনুমতি দিতে ভোলা

`allowed_tools=[]` করুন:

```
Claude requested permissions to use mcp__shop__get_order, but you haven't granted it yet.
[success] ধাপ=2 ...
```

দেখুন: tool চলেনি, তবু `success`! **সমাধান:** অনুমতি দিন, আর শুধু `subtype` নয়, আসল ফলও যাচাই করুন।

### 💥 ভাঙা ২: বাজেট শেষ

`max_budget_usd=0.001` করুন:

```
claude_agent_sdk._errors.ResultError: Claude Code returned an error result: Reached maximum budget ($0.001)
```

**সমাধান:** exception ধরুন, এ পর্যন্ত কী হয়েছে সেভ করুন, মানুষকে জানান। চুপচাপ বাজেট বাড়াবেন না।

## 13.6 ✅ Mini-rubric

- [ ] `tools` ও `allowed_tools`-এর পার্থক্য এক বাক্যে বলতে পারি।
- [ ] বাজেট শেষের exception নিজের code-এ ধরেছি।
- [ ] `tools=["Read"]` দিয়ে একটা folder-এর সারাংশ করিয়েছি, আর সে কিছু **লিখতে পারেনি**।

---

[⬅ পূর্ববর্তী: OpenAI Agents SDK](12-openai-agents-sdk.md) | [Course home](README.md) | [পরবর্তী: CrewAI ও Pydantic AI ➡](14-crewai-pydantic-ai.md)
