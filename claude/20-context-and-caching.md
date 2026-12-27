# Module 20: Context Management, Token Optimization আর Prompt Caching (গভীরে)

> **কেন এটা জরুরি:** Module 04-এ token আর ২৫টা সাশ্রয়ের টিপ শিখেছেন। এই module-এ বুঝবেন ভেতরে আসলে কী হয়: Claude প্রতিবার কী কী "পড়ে", কেন লম্বা chat ধীর আর দামি হয়, আর prompt caching কীভাবে একই কাজের খরচ ৯০%-এর বেশি কমাতে পারে। claude.ai, Claude Code আর API তিন জায়গাতেই ধাপে ধাপে।

**সময়:** ২–৩ ঘণ্টা · **Level:** Power user → Expert · **লাগবে:** claude.ai account; Claude Code (Part B); API key আর Python 3.10+ (Part C)

---

## ১. Context window: Claude-এর "কাজের টেবিল"

ভাবুন Claude একজন কর্মী, যার একটা টেবিল আছে। প্রতিবার আপনি message পাঠালে Claude টেবিলের **সব কাগজ শুরু থেকে আবার পড়ে**, তারপর উত্তর দেয়। Claude-এর আগের কথা "মনে" থাকে না; কথোপকথনের পুরো লেখাটাই প্রতিবার টেবিলে আবার রাখা হয়।

এই টেবিলটাই **context window**। বর্তমান model-এ এটা প্রায় ১০ লাখ (1M) token পর্যন্ত বড়।

**টেবিলে প্রতিবার যা যা থাকে:**

| জিনিস | উদাহরণ | কে ঠিক করে |
|---|---|---|
| System prompt | Claude-এর মূল নির্দেশনা, tool-এর বিবরণ | App / আপনি (API-তে) |
| Project instructions আর knowledge | Project-এর file, নির্দেশনা | আপনি |
| Memory, profile preference | "আমি বাংলায় উত্তর চাই" | আপনি |
| পুরো chat history | আপনার আর Claude-এর আগের সব message | জমতে থাকে |
| Upload করা file, ছবি | PDF, screenshot, spreadsheet | আপনি |
| Tool-এর ফলাফল | web search-এর ফল, connector থেকে আনা email, Claude Code-এ পড়া file | Claude |
| Thinking | Claude-এর ভেতরের চিন্তা (output হিসেবে গোনা হয়) | Claude |

**তিনটা মূল সত্য:**
1. **প্রতিটা নতুন message-এ আগের সবকিছু আবার input হিসেবে গোনা হয়।** ৫০তম message-এ আপনি আসলে আগের ৪৯টা message আবার পাঠাচ্ছেন।
2. **টেবিল যত ভরা, মনোযোগ তত ছড়ানো।** অনেক অপ্রাসঙ্গিক লেখা থাকলে Claude গুরুত্বপূর্ণ নির্দেশ মিস করতে পারে, আর উত্তর ধীর হয়।
3. **টেবিল পূর্ণ হয়ে গেলে** app পুরনো অংশের সারাংশ (compaction) বানায়; তখন খুঁটিনাটি হারাতে পারে।

**Context management** মানে টেবিলে শুধু দরকারি কাগজ রাখা। **Token optimization** মানে একই ফল কম token-এ পাওয়া। **Prompt caching** মানে যে কাগজ প্রতিবার একই, সেটা আবার "পড়ার" খরচ প্রায় নেই করে ফেলা।

## ২. একটা হিসাব দিয়ে বুঝুন: কেন লম্বা chat দামি

ধরুন প্রতিটা প্রশ্ন আর উত্তর মিলে ১,০০০ token।

| Message নম্বর | ওই message-এ input হিসেবে পড়া হয় |
|---|---|
| ১ | ১,০০০ |
| ১০ | ১০,০০০ |
| ৫০ | ৫০,০০০ |
| ৫০টা message-এ মোট | প্রায় **১২,৭৫,০০০** token |

আর ৫টা আলাদা chat-এ ১০টা করে প্রশ্ন করলে মোট প্রায় **২,৭৫,০০০** token। একই কাজ, প্রায় **৪.৬ গুণ কম**। এজন্যই "প্রতিটা নতুন বিষয়ে নতুন chat" সবচেয়ে বড় সাশ্রয়।

---

# Part A: claude.ai, Desktop আর Mobile-এ Context Management

## ৩. ১২টা অভ্যাস (সহজ থেকে কঠিন)

1. **এক বিষয়, এক chat।** বিষয় বদলালে নতুন chat (বাম পাশে "New chat")।
2. **ভুল উত্তরে নতুন message না দিয়ে নিজের আগের message edit করুন।** Message-এর পাশে ✏️ (Edit) চাপলে পুরনো ভুল পথটা context থেকে বাদ যায়।
3. **লম্বা chat শেষ হওয়ার আগে "সারাংশ নিয়ে নতুন শুরু":**
   ```
   Summarize everything important from this conversation for a fresh chat:
   goal, decisions made, final versions of key text/code, open questions, and next steps.
   Keep it under 300 words. Format it so I can paste it as the first message of a new chat.
   ```
   সারাংশ copy করে নতুন chat-এ paste করুন। ১০০ message-এর বোঝা ৩০০ শব্দে নেমে এলো।
4. **বারবার লাগে এমন জিনিস Project-এ রাখুন** (Module 06): প্রতিটা chat-এ একই file upload করার বদলে project knowledge-এ একবার। Project-এর knowledge বড় হলে Claude শুধু প্রাসঙ্গিক অংশ খুঁজে পড়ে, পুরোটা নয়।
5. **ছবি নয়, লেখা দিন।** Error message-এর screenshot-এর বদলে লেখাটা copy-paste করুন; ছবি অনেক বেশি token নেয়।
6. **পুরো file নয়, দরকারি অংশ দিন।** ২০০ পাতার PDF-এর বদলে সংশ্লিষ্ট ১০ পাতা।
7. **দরকার না হলে tool বন্ধ রাখুন।** Web search, Research, অপ্রয়োজনীয় connector বন্ধ থাকলে তাদের ফল টেবিলে জমে না (message box-এর নিচের tools/"+" menu)।
8. **Extended thinking শুধু কঠিন কাজে।** সাধারণ লেখা বা অনুবাদে বন্ধ রাখুন।
9. **সঠিক model বাছুন:** সহজ কাজে Haiku বা Sonnet, কঠিন বিশ্লেষণে Opus (Module 01)।
10. **Output-এর দৈর্ঘ্য বলে দিন:** "উত্তর ৫টা bullet-এ", "শুধু পরিবর্তিত অংশ দেখাও, পুরো লেখা নয়"।
11. **Skill ব্যবহার করুন** (Module 07): skill-এর পুরো নির্দেশনা শুধু দরকারের সময় load হয়, সবসময় টেবিলে থাকে না।
12. **Usage দেখুন:** Settings → Usage-এ দেখুন কতটা limit খরচ হলো; কোন ধরনের কাজে বেশি যায় লক্ষ্য করুন।

---

# Part B: Claude Code-এ Context Management

Claude Code-এ context দ্রুত ভরে, কারণ Claude file পড়ে, command চালায়, আর সব ফল টেবিলে জমে।

## ৪. Context দেখা আর পরিষ্কার করার command

| Command | কী করে | কখন |
|---|---|---|
| `/context` | Context window কী দিয়ে কতটা ভরা, রঙিন ছবিতে দেখায় (system, CLAUDE.md, MCP tool, message...) | মাঝে মাঝে, বিশেষ করে ধীর লাগলে |
| `/clear` | পুরো কথোপকথন মুছে নতুন শুরু (CLAUDE.md থাকে) | একটা কাজ শেষ, নতুন কাজ শুরু |
| `/compact` | এখন পর্যন্ত কথোপকথনের সারাংশ বানিয়ে context ছোট করে | একই কাজ চালিয়ে যেতে চান কিন্তু context ভারী |
| `/compact focus on the API changes, drop the debugging logs` | কী রাখতে হবে বলে দিয়ে compact | যখন জানেন কোনটা গুরুত্বপূর্ণ |
| `/usage` | Plan-এর limit কতটা খরচ হলো | দিনে একবার |
| `/cost` | এই session-এর token আর আনুমানিক খরচ (API key ব্যবহারকারীর জন্য) | API দিয়ে চালালে |
| `/model` | Model বদলানো | সহজ কাজে কম দামি model |
| `/resume` | পুরনো session আবার খোলা | আগের কাজ চালিয়ে যেতে |

Context প্রায় পূর্ণ হলে Claude Code নিজেই **auto-compact** করে। কিন্তু নিজে সময়মতো `/compact` বা `/clear` করলে আপনি ঠিক করতে পারেন কী থাকবে।

## ৫. Claude Code-এর ৮টা context কৌশল

1. **CLAUDE.md ছোট আর তীক্ষ্ণ রাখুন** (২০০ লাইনের কম)। এটা প্রতিটা session-এ, প্রতিটা message-এ টেবিলে থাকে। বড় বিবরণ আলাদা file-এ রেখে CLAUDE.md-তে শুধু লিখুন: "API নিয়ে কাজ করলে `docs/api.md` পড়ো"।
2. **নির্দিষ্ট file দেখিয়ে দিন:** "পুরো project দেখো" না বলে `@src/auth/login.ts` লিখুন। Claude-কে খুঁজতে হয় না, অপ্রয়োজনীয় file পড়া হয় না।
3. **বড় খোঁজাখুঁজি subagent-কে দিন** (Module 11): "Use a subagent to find every place we call the payment API and report only the file paths." Subagent নিজের আলাদা টেবিলে কাজ করে, মূল session-এ শুধু ছোট ফলাফল ফেরে।
4. **অপ্রয়োজনীয় folder আটকে দিন** `.claude/settings.json`-এ, যাতে Claude বিশাল build/log folder না পড়ে:
   ```json
   {
     "permissions": {
       "deny": ["Read(./node_modules/**)", "Read(./dist/**)", "Read(./logs/**)", "Read(./.env)"]
     }
   }
   ```
5. **লম্বা output ছোট করুন:** "Run the tests and show only the failing test names and the first error line." হাজার লাইনের test log context-এ না ঢুকলে অনেক token বাঁচে।
6. **অব্যবহৃত MCP server বন্ধ রাখুন:** প্রতিটা MCP server-এর tool বিবরণ context-এ জায়গা নেয়। `/context`-এ দেখুন, দরকার না থাকলে `/mcp` থেকে disable বা `claude mcp remove <name>`।
7. **Plan mode আগে** (Shift+Tab দুবার): আগে পরিকল্পনা মেনে নিলে ভুল পথে ঘুরে context নষ্ট হয় না।
8. **কাজের মাঝে নোট file:** বড় কাজে Claude-কে বলুন `PROGRESS.md`-তে অগ্রগতি লিখে রাখতে। তারপর `/clear` করলেও "Read PROGRESS.md and continue" বলে চালিয়ে যাওয়া যায়।

---

# Part C: API-তে Token Optimization

API-তে আপনি প্রতিটা token-এর জন্য টাকা দেন, তাই এখানে হিসাব সবচেয়ে জরুরি।

## ৬. আগে মাপুন: token count

Request পাঠানোর আগেই কত token হবে জানতে পারেন (এই call-এর জন্য টাকা লাগে না):

```python
import anthropic

client = anthropic.Anthropic()  # ANTHROPIC_API_KEY environment variable থেকে key নেয়

count = client.messages.count_tokens(
    model="claude-sonnet-5-5",
    system="You are a helpful assistant.",
    messages=[{"role": "user", "content": open("report.txt", encoding="utf-8").read()}],
)
print("Input tokens:", count.input_tokens)
```

আর প্রতিটা আসল response-এ `response.usage` দেখুন: `input_tokens`, `output_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`। এগুলো log করে রাখুন; না মাপলে কমানো যায় না।

## ৭. খরচ কমানোর ক্রম (প্রথমে বিনা মূল্যের লাভ)

| ক্রম | কৌশল | কতটা বাঁচে | গুণমানে প্রভাব |
|---|---|---|---|
| ১ | **Prompt caching** (নিচে বিস্তারিত) | বারবারের input-এ ৯০–৯৫% | কোনো প্রভাব নেই |
| ২ | **Input ছাঁটাই:** অপ্রয়োজনীয় history, পুরনো tool result, বড় JSON-এর অদরকারি field বাদ | ২০–৭০% | সাধারণত ভালো হয় |
| ৩ | **Output ছোট:** `max_tokens` সীমা, "শুধু JSON দাও", structured output | output দাম ৫ গুণ, তাই বড় সাশ্রয় | সাধারণত প্রভাব নেই |
| ৪ | **Batch API:** তাড়া নেই এমন কাজ (রাতের report, হাজার file) | ৫০% | কোনো প্রভাব নেই |
| ৫ | **`effort` কমানো:** সহজ কাজে `output_config={"effort": "low"}` | thinking token কমে | সহজ কাজে প্রায় নেই |
| ৬ | **ছোট model:** শ্রেণিবিভাগ, extraction-এ Haiku | Opus-এর তুলনায় ৪০ গুণ সস্তা | কাজ অনুযায়ী পরীক্ষা করুন |

**Output-এর দাম input-এর ৫ গুণ** (যেমন Opus 5.5: input $4, output $20 প্রতি ১০ লাখ token)। তাই "লম্বা ব্যাখ্যা দিও না, শুধু উত্তর দাও" বলাও টাকা বাঁচায়।

---

# Part D: Prompt Caching (ধাপে ধাপে)

## ৮. Caching কী, সহজ ভাষায়

ধরুন আপনি একজন শিক্ষককে প্রতিদিন একই ৫০০ পাতার বই পড়িয়ে তারপর একটা প্রশ্ন করেন। প্রতিদিন পুরো বই পড়াতে অনেক সময় আর টাকা। Caching মানে শিক্ষক বইটা একবার পড়ে "মাথায় রেখে দেন" (কিছু সময়ের জন্য), তারপর শুধু নতুন প্রশ্নটা শোনেন।

API-তে: request-এর **শুরুর যে অংশ প্রতিবার হুবহু একই** (system prompt, tool definition, বড় document), সেটা cache-এ রাখা হয়। পরের request-এ ওই অংশ আবার process করতে হয় না, তাই:
- **খরচ:** cache থেকে পড়া অংশের দাম স্বাভাবিক input-এর মাত্র ৫–১০% (Opus 5.5 আর Sonnet 5.5-এ ৫%)।
- **গতি:** প্রথম শব্দ আসতে অনেক কম সময় লাগে।

## ৯. দাম আর মেয়াদ

| বিষয় | মান |
|---|---|
| Cache-এ **লেখা** (প্রথমবার), ৫ মিনিট মেয়াদ | স্বাভাবিক input দামের ১.২৫ গুণ |
| Cache-এ **লেখা**, ১ ঘণ্টা মেয়াদ | স্বাভাবিক input দামের ২ গুণ |
| Cache থেকে **পড়া** | Opus 5.5: $0.20, Sonnet 5.5: $0.10 প্রতি ১০ লাখ token (স্বাভাবিকের ৫%) |
| মেয়াদ | Default ৫ মিনিট; প্রতিবার পড়লে মেয়াদ আবার নতুন করে শুরু হয় |
| সর্বনিম্ন আকার | বর্তমান model-এ অন্তত ৫১২ token; এর ছোট হলে cache হয় না (কোনো error-ও দেয় না) |
| Breakpoint | এক request-এ সর্বোচ্চ ৪টা `cache_control` চিহ্ন |

**কখন লাভ:** ৫ মিনিট মেয়াদে মাত্র **২টা request**-এই লাভ শুরু (১.২৫ + ০.১ < ২)। Request গুলো ৫ মিনিটের কম ব্যবধানে এলে cache নিজে নিজেই গরম থাকে। ৫–৬০ মিনিট ব্যবধান হলে ১ ঘণ্টা মেয়াদ ভালো।

## ১০. একটা বাস্তব হিসাব

একটা ৫০,০০০ token-এর product manual নিয়ে দিনে ১০০টা প্রশ্ন, Opus 5.5 (input $4 প্রতি ১০ লাখ):

| | হিসাব | দৈনিক খরচ |
|---|---|---|
| Cache ছাড়া | ১০০ × ৫০,০০০ × $4 / ১০,০০,০০০ | **$20.00** |
| Cache সহ | ১টা লেখা: ৫০,০০০ × $4 × ১.২৫ / ১০ লাখ = $0.25<br>৯৯টা পড়া: ৯৯ × ৫০,০০০ × $0.20 / ১০ লাখ = $0.99 | **$1.24** |

একই কাজ, প্রায় **৯৪% কম** (প্রশ্ন আর উত্তরের token আলাদা, দুই ক্ষেত্রেই একই)। মাসে $600 থেকে $37।

## ১১. ধাপে ধাপে: প্রথম cached request

**ধাপ ১: Setup** (Module 13-এর মতো)

| 🐧 Linux | 🪟 Windows (PowerShell) |
|---|---|
| `python3 -m venv venv && source venv/bin/activate`<br>`pip install anthropic`<br>`export ANTHROPIC_API_KEY="sk-ant-..."` | `py -m venv venv; venv\Scripts\activate`<br>`pip install anthropic`<br>`$env:ANTHROPIC_API_KEY="sk-ant-..."` |

**ধাপ ২:** একটা বড় text file রাখুন `manual.txt` (অন্তত কয়েক হাজার শব্দ)।

**ধাপ ৩:** `cache_demo.py` লিখুন:

```python
import anthropic

client = anthropic.Anthropic()
MANUAL = open("manual.txt", encoding="utf-8").read()

def ask(question):
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        system=[
            {"type": "text", "text": "Answer only from the manual below. Reply in Bengali, keep technical terms in English."},
            # এই অংশটা প্রতিবার একই, তাই এখানে cache চিহ্ন
            {"type": "text", "text": MANUAL, "cache_control": {"type": "ephemeral"}},
        ],
        messages=[{"role": "user", "content": question}],  # প্রশ্ন বদলায়, তাই cache-এর পরে
    )
    u = response.usage
    print(f"cache write: {u.cache_creation_input_tokens} | cache read: {u.cache_read_input_tokens} | new input: {u.input_tokens}")
    return next(block.text for block in response.content if block.type == "text")

print(ask("How do I reset the device?"))
print(ask("What is the warranty period?"))
```

**ধাপ ৪:** চালান: `python cache_demo.py`

**প্রত্যাশিত ফল:**
```
cache write: 48210 | cache read: 0 | new input: 12      ← প্রথম call: cache-এ লেখা
cache write: 0 | cache read: 48210 | new input: 11      ← দ্বিতীয় call: cache থেকে পড়া ✅
```

দ্বিতীয় লাইনে `cache read` শূন্য হলে নিচের §১৩ দেখুন।

**১ ঘণ্টা মেয়াদ চাইলে:** `"cache_control": {"type": "ephemeral", "ttl": "1h"}`

## ১২. লম্বা কথোপকথন (chatbot, agent) cache করা

Chatbot-এ history প্রতিবার বাড়ে। সবচেয়ে সহজ উপায়: request-এর top level-এ `cache_control` দিন, API নিজেই শেষ অংশ পর্যন্ত cache করবে আর প্রতিবার সামনে সরাবে:

```python
history = []

def chat(user_text):
    history.append({"role": "user", "content": user_text})
    response = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=1024,
        system=[{"type": "text", "text": LONG_SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
        cache_control={"type": "ephemeral"},   # automatic caching: বাড়তে থাকা history-র জন্য
        messages=history,
    )
    history.append({"role": "assistant", "content": response.content})  # পুরো content রাখুন
    return next(b.text for b in response.content if b.type == "text")
```

এখানে দুই স্তর: স্থির system prompt-এ নিজের চিহ্ন (সবসময় নিরাপদ পড়ার জায়গা), আর বাড়তে থাকা history-র জন্য automatic caching। প্রতিটা নতুন turn-এ শুধু নতুন অংশটুকু লেখা হয়, বাকিটা পড়া হয়।

## ১৩. Cache কেন কাজ করছে না (নীরব ঘাতক)

Cache **হুবহু শুরুর অংশ (prefix)** মেলায়। ক্রম: `tools` → `system` → `messages`। কোথাও একটা অক্ষর বদলালেই ওই জায়গার পরের সব cache বাতিল।

| ভুল | কেন cache ভাঙে | সমাধান |
|---|---|---|
| System prompt-এ এখনকার সময়/তারিখ (`datetime.now()`) | প্রতিবার আলাদা লেখা | তারিখ user message-এ, cache চিহ্নের পরে রাখুন |
| প্রতিবার tool-এর ক্রম বা তালিকা বদলায় | tools সবার আগে, তাই সব ভাঙে | Tool তালিকা স্থির আর একই ক্রমে রাখুন |
| JSON-এর key-এর ক্রম এলোমেলো | লেখা বদলে যায় | `json.dumps(data, sort_keys=True)` |
| বদলানো অংশ cache চিহ্নের আগে | Prefix প্রতিবার আলাদা | স্থির জিনিস আগে, পরিবর্তনশীল পরে |
| Prefix ৫১২ token-এর কম | সর্বনিম্ন আকারের নিচে | বড় অংশ cache করুন, না হলে cache দরকার নেই |
| মাঝপথে model বা `effort`/thinking setting বদলানো | Cache প্রতিটা model-এর আলাদা, setting-ও prefix-এর অংশ | এক কথোপকথনে একই model আর setting |
| ৫ মিনিটের বেশি বিরতি | মেয়াদ শেষ | `"ttl": "1h"` বা request-গুলো কাছাকাছি রাখুন |

**যাচাই করার নিয়ম:** বারবারের request-এ `cache_read_input_tokens` শূন্যের বেশি হওয়া উচিত। শূন্য থাকলে পরপর দুটো request-এর পুরো body (`tools`, `system`, `messages`) file-এ লিখে `diff` দিয়ে দেখুন কোথায় আলাদা।

## ১৪. claude.ai আর Claude Code-এও caching আছে

আপনি না জানলেও claude.ai আর Claude Code ভেতরে caching ব্যবহার করে। তাই:
- **Claude Code-এ CLAUDE.md আর settings ঘন ঘন বদলাবেন না** session-এর মাঝখানে; স্থির থাকলে প্রতিটা message-এ তা cache থেকে পড়া হয়, limit কম খরচ হয়।
- **Session-এর মাঝে model বদলালে** নতুন model-এর cache শূন্য থেকে শুরু হয়। Model বদলানোর ভালো সময় হলো `/clear`-এর পর, নতুন কাজের শুরুতে।
- **লম্বা বিরতির পর** (যেমন lunch break) প্রথম message একটু বেশি খরচ হয়, কারণ cache-এর মেয়াদ শেষ।

## ১৫. খুব লম্বা কাজের জন্য: compaction আর memory

- **Compaction (API, beta `compact-2026-01-12`):** context প্রায় পূর্ণ হলে API নিজেই পুরনো অংশের সারাংশ বানায়। Response-এর পুরো `content` history-তে রাখতে হয় (শুধু text নয়), না হলে সারাংশ হারায়।
- **নিজস্ব "memory file":** agent-কে বলুন গুরুত্বপূর্ণ সিদ্ধান্ত একটা file-এ লিখে রাখতে, আর পুরনো tool result context থেকে মুছে দিন। পুরো history রাখার চেয়ে অনেক সস্তা।
- **Batch + caching একসাথে:** একই বড় document নিয়ে হাজার প্রশ্ন হলে batch-এর ৫০% ছাড় আর caching দুটোই কাজে লাগে।

## ১৬. Cheat sheet

```
claude.ai           Claude Code                   API
─────────           ───────────                   ───
নতুন বিষয় = নতুন chat   /clear প্রতি কাজে               count_tokens আগে মাপুন
Edit, follow-up নয়    /compact <কী রাখবে>              cache_control স্থির অংশে
সারাংশ → নতুন chat    /context দেখুন                  স্থির আগে, পরিবর্তনশীল পরে
Project knowledge     ছোট CLAUDE.md, @file            usage.cache_read > 0 যাচাই
অদরকারি tool বন্ধ      subagent-এ বড় খোঁজ              max_tokens, ছোট output
সহজ কাজে ছোট model    deny node_modules/logs           Batch (৫০%), effort, Haiku
```

## 🛠 Hands-on

1. claude.ai-তে একটা লম্বা পুরনো chat খুলে §৩-এর prompt দিয়ে সারাংশ নিন, নতুন chat-এ চালিয়ে যান।
2. Claude Code-এ `/context` চালান, সবচেয়ে বেশি জায়গা কী নিচ্ছে লিখে রাখুন; তারপর `/compact` করে আবার দেখুন।
3. আপনার project-এর `.claude/settings.json`-এ `node_modules` বা `logs` folder deny করুন।
4. `cache_demo.py` চালিয়ে দ্বিতীয় call-এ `cache read > 0` দেখুন।
5. ইচ্ছা করে system prompt-এ `datetime.now()` যোগ করে দেখুন cache ভেঙে যায়, তারপর ঠিক করুন।
6. আপনার নিজের কাজের জন্য §১০-এর মতো একটা হিসাব বানান: cache ছাড়া আর cache সহ মাসিক খরচ।

## ✅ Checkpoint

- [ ] Context window-এ প্রতিবার কী কী থাকে আর কেন লম্বা chat দামি, ব্যাখ্যা করতে পারি।
- [ ] claude.ai-তে সারাংশ নিয়ে নতুন chat শুরু করতে পারি।
- [ ] Claude Code-এ `/context`, `/clear`, `/compact` আর subagent দিয়ে context সামলাতে পারি।
- [ ] API-তে token মাপতে আর খরচ কমানোর ক্রম জানি।
- [ ] Prompt caching চালু করে `cache_read_input_tokens` দিয়ে যাচাই করতে পারি।
- [ ] Cache ভাঙার সাধারণ কারণগুলো চিনি আর ঠিক করতে পারি।

**পরবর্তী:** [Module 21: Claude Code-এর সব option আর আধুনিক AI tool-এর ecosystem](21-ecosystem-and-modern-tools.md)
