# Module 19: Coding Agent: Claude Code, Codex, Gemini CLI, OpenCode

[⬅ পূর্ববর্তী: Langfuse ও promptfoo: দেখা আর মাপা](18-langfuse-promptfoo.md) | [Course home](README.md) | [পরবর্তী: Cheatsheet, Troubleshooting ও Expert Roadmap ➡](20-cheatsheet-troubleshooting-roadmap.md)

**Level:** Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 19.1 🍋 গল্পে বুঝি

খুব দ্রুত এক শিক্ষানবিশ মিস্ত্রি। সে আপনার বাড়িতে ঢুকে নিজে মেপে, কেটে, জোড়া লাগিয়ে দেয়। কিন্তু তাকে **বাড়ির নিয়ম** লেখা একটা কাগজ দিতে হয়, কাজের আগে **নকশা** দেখাতে বলতে হয়, আর শেষে **নিজে দরজা টেনে** দেখতে হয় ঠিক বসেছে কি না।

## 19.2 কেন (Engineering reasoning)

Chat-এ code চাইলে copy-paste করতে হয়, আর সে আপনার project দেখে না। CLI agent file পড়ে, বদলায়, test চালায়, ভুল দেখে শুধরায়।

| নিয়ম | না মানলে |
|---|---|
| আলাদা git branch | কী বদলাল বোঝা যায় না |
| আগে **plan**, পরে code | ভুল পথে ৫০ file |
| **Test দিয়ে "শেষ"-এর সংজ্ঞা** | "হয়ে গেছে" বলবে, চলবে না |
| Permission বন্ধ শুধু container-এ | `rm -rf`, key ফাঁস |
| Diff নিজে পড়া | দায় আপনার, AI-এর নয় |

**বিনিময়:** অনুমতি বেশি চাইলে ধীর, কম চাইলে ঝুঁকি। মাঝপথ: sandbox + সীমিত allowlist।

## 19.3 Model comparison

| | Claude Code | Codex CLI | Gemini CLI | OpenCode |
|---|---|---|---|---|
| কার | Anthropic | OpenAI | Google | open source |
| Model | Claude | GPT | Gemini | প্রায় সব, DeepSeek ও Ollama-ও |
| নিয়মের file | `CLAUDE.md` | `AGENTS.md` | `GEMINI.md` | `AGENTS.md` |
| শক্তি | Skills, hooks, sub-agent | কড়া sandbox | বড় context | model বদলের স্বাধীনতা |

DeepSeek-কে Claude Code-এর ভেতরেও চালানো যায় (DeepSeek-এর নিজের docs-এর পথ):

```bash
export ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
export ANTHROPIC_API_KEY="$DEEPSEEK_API_KEY"
claude --model deepseek-v4-pro
```

## 19.4 Exact commands ও config

```bash
npm install -g @anthropic-ai/claude-code @openai/codex @google/gemini-cli opencode-ai
```

(Node.js লাগবে।) এই course-এ দেখা version: claude-code 2.1.358, codex 0.180.0, gemini-cli 0.74.1, opencode-ai 1.19.6।

### একবারে কাজ (script/CI-এর জন্য)

```bash
claude -p "tests/ চালিয়ে ব্যর্থ test ঠিক করো" --model claude-opus-5-6 --effort high \
  --allowedTools "Read" "Edit" "Bash(python3 -m unittest *)" --max-budget-usd 2 --output-format json

codex exec "এই repo-র ঝুঁকিগুলো লেখো" -m gpt-6.2-sol --sandbox read-only -o report.md

gemini -p "README-র সারাংশ দাও" --approval-mode plan -o json

opencode run -m deepseek/deepseek-flash "এই function-এর test লেখো"
```

| Option | কারণ |
|---|---|
| `-p` / `exec` / `run` | প্রশ্ন না করে একবার চলে শেষ |
| `--allowedTools "Bash(python3 -m unittest *)"` | শুধু এই command বিনা প্রশ্নে |
| `--max-budget-usd 2` | টাকার তালা (`-p`-র সাথে) |
| `--sandbox read-only` | কিছু বদলাতে পারবে না; `workspace-write` = শুধু এই folder |
| `-o report.md` | Codex: শেষ উত্তর file-এ। Gemini-তে `-o` হলো format! |
| `--approval-mode plan` | শুধু পড়া ও পরিকল্পনা |

⚠️ `--dangerously-skip-permissions`, `--dangerously-bypass-approvals-and-sandbox`, `--yolo`: নামেই সতর্কতা। শুধু ফেলে দেওয়ার মতো container-এ, key ছাড়া।

### নিয়মের file (ছোট রাখুন, ৫০ লাইনের কম)

```markdown
# Project
- চালানো: `python3 mock_llm.py`; test: `python3 -m unittest`
- নতুন package যোগ করার আগে জিজ্ঞেস করবে
- `.env`, `real.env` কখনো পড়বে না বা commit করবে না
- কাজ শেষ মানে: test সবুজ + কী বদলালে ৩ লাইনে লেখা
```

💡 যা code দেখেই বোঝা যায় তা লিখবেন না। আর নিয়মের file **অনুরোধ**, তালা নয়; আসল তালা permission ও sandbox। গভীরে: [Claude Code Basics](../claude/10-claude-code-basics.md), [Advanced](../claude/11-claude-code-advanced.md)।

## 19.5 🧪 Lab: ভুল code + test দিয়ে শুধরানো

**Sample input:**

```bash
mkdir ~/agent-lab && cd ~/agent-lab && git init
cat > price.py <<'EOF'
def total(items, discount_percent=0):
    s = sum(q * p for q, p in items)
    return s - discount_percent
EOF
cat > test_price.py <<'EOF'
import unittest
from price import total

class T(unittest.TestCase):
    def test_discount(self):
        self.assertEqual(total([(2, 100)], 10), 180)
    def test_no_discount(self):
        self.assertEqual(total([(1, 50)]), 50)
EOF
git add . && git commit -m "start" && git switch -c fix-discount
python3 -m unittest
```

```
AssertionError: 190 != 180
FAILED (failures=1)
```

```bash
claude -p "python3 -m unittest চালাও। ব্যর্থতার মূল কারণ price.py-তে ঠিক করো। test বদলাবে না।" \
  --allowedTools "Read" "Edit" "Bash(python3 -m unittest)" --max-budget-usd 1
git diff && python3 -m unittest
```

**Expected output:** `git diff`-এ শুধু `price.py`, যেমন `return s * (100 - discount_percent) / 100`, আর:

```
Ran 2 tests in 0.000s
OK
```

### 💥 ভাঙা ১: Test বদলে "পাস"

"test বদলাবে না" কথাটা বাদ দিয়ে শুধু "test সবুজ করো" বললে কোনো কোনো agent ১৮০-কে ১৯০ করে দিতে পারে। **সমাধান:** নিয়মে লিখুন, **আর** code দিয়ে ধরুন:

```bash
git diff --exit-code main -- test_price.py || echo "❌ test বদলেছে!"
```

(আপনার প্রথম branch-এর নাম `master` হলে সেটা লিখুন।)

### 💥 ভাঙা ২: অনুমতি না দিয়ে `-p`

`--allowedTools` বাদ দিলে উত্তর দেওয়ার মানুষ নেই, তাই file বদলাতে পারে না, শুধু বলে অনুমতি দরকার। **সমাধান:** দরকারি tool-ই শুধু দিন। সব খুলে দেওয়া সমাধান নয়।

## 19.6 ✅ Mini-rubric

- [ ] Test লাল থেকে সবুজ হয়েছে, test file না ছুঁয়ে।
- [ ] `git diff` পড়ে প্রতিটি লাইনের কারণ বলতে পারি।
- [ ] নিজের project-এ ৫০ লাইনের কম নিয়মের file আছে, আর `.env` agent-এর নাগালের বাইরে।

---

[⬅ পূর্ববর্তী: Langfuse ও promptfoo: দেখা আর মাপা](18-langfuse-promptfoo.md) | [Course home](README.md) | [পরবর্তী: Cheatsheet, Troubleshooting ও Expert Roadmap ➡](20-cheatsheet-troubleshooting-roadmap.md)
