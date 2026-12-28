# Module 21: Claude Code-এর সব Option আর আধুনিক AI Tool-এর Ecosystem

> **কেন এটা জরুরি:** Claude শুধু একটা chat website নয়। একই Claude আপনার terminal-এ, VS Code-এ, desktop app-এ, browser-এ, Slack-এ, GitHub-এ, আর আপনার নিজের লেখা program-এ চলে। আবার Claude Code-কে project setting, skill, subagent, hook, MCP আর plugin দিয়ে নিজের মতো বানানো যায়। এই module একটা পূর্ণ মানচিত্র: কোনটা কী, কখন কোনটা নেবেন, আর কোন আধুনিক tool Claude-এর সাথে মিলে সবচেয়ে ভালো কাজ করে।

**সময়:** ২–৩ ঘণ্টা · **Level:** Builder → Expert · **লাগবে:** Claude Code install করা (Module 10), paid plan বা API account, ঐচ্ছিক: VS Code, Node.js 18+, Python 3.10+

> Tool আর feature-এর তথ্য December 2026-এ যাচাই করা। এই ক্ষেত্র খুব দ্রুত বদলায়; কিছু নাম বা menu বদলে গেলে official docs (https://code.claude.com/docs) দেখুন।

---

## ১. বড় মানচিত্র: Claude কোথায় কোথায় চলে

```
                         ┌─────────── Claude (একই model) ───────────┐
   মানুষের জন্য app          Developer-এর জন্য                    নিজের program-এ
   ────────────────        ─────────────────                    ───────────────
   claude.ai (web)          Claude Code: terminal (CLI)           Claude API (SDK)
   Desktop app              Claude Code: VS Code / JetBrains      Agent SDK
   Mobile app               Claude Code: desktop app-এর Code tab   Managed Agents (beta)
   Cowork                   Claude Code: web (claude.ai/code)      MCP server/client
   Claude in Chrome         Slack-এ Claude, GitHub Action          Bedrock / Vertex AI / Foundry
```

| আপনি চান... | ব্যবহার করুন | Module |
|---|---|---|
| প্রশ্ন, লেখা, research, analysis | claude.ai / desktop / mobile | 02, 05, 08 |
| নিয়মিত file-এর কাজ, কম্পিউটারের কাজ automation | Cowork | 09 |
| Code লেখা, project-এ কাজ | Claude Code | 10, 11 |
| Browser-এ form পূরণ, website-এর কাজ | Claude in Chrome (extension) | 08 |
| নিজের app-এ AI যোগ | Claude API | 13, 14 |
| নিজের agent বানানো | Agent SDK / Managed Agents | 15 |
| Claude-কে অন্য service-এর সাথে যুক্ত করা | Connector / MCP | 12 |

## ২. Claude Code চালানোর ৬টা জায়গা

একই Claude Code engine, আলাদা চেহারা। একটা জায়গার setting (CLAUDE.md, skill, MCP) সাধারণত অন্যগুলোতেও কাজ করে।

| জায়গা | কীভাবে শুরু | কাদের জন্য ভালো |
|---|---|---|
| **Terminal (CLI)** | `claude` | পূর্ণ নিয়ন্ত্রণ, script, server |
| **VS Code extension** | VS Code → Extensions (Ctrl+Shift+X) → "Claude Code" খুঁজে Install → বাম পাশে Claude icon | যারা editor-এ থেকেই কাজ করতে চান; diff সরাসরি editor-এ দেখা যায় |
| **JetBrains plugin** | IntelliJ/PyCharm → Settings → Plugins → Marketplace → "Claude Code" | JetBrains ব্যবহারকারী |
| **Desktop app (Code tab)** | Claude desktop app → বাম পাশে Code | Terminal পছন্দ না হলে; ছবি দিয়ে সহজ |
| **Web (claude.ai/code)** | Browser-এ claude.ai/code, GitHub repo যুক্ত করুন | কম্পিউটার ছাড়া, cloud-এ কাজ; ফোন থেকেও |
| **CI / GitHub** | `anthropics/claude-code-action@v1` (Module 11), `claude -p "..."` headless | PR review, স্বয়ংক্রিয় কাজ |

**নতুনদের পরামর্শ:** VS Code ব্যবহার করলে extension দিয়ে শুরু করুন; না হলে desktop app-এর Code tab। পরে terminal শিখুন।

## ৩. Claude Code-এ "Project" মানে কী

claude.ai-এর Project (Module 06) আর Claude Code-এর project আলাদা জিনিস:
- **claude.ai Project:** cloud-এ রাখা file আর instructions-এর একটা folder।
- **Claude Code project:** আপনার কম্পিউটারের একটা আসল folder (সাধারণত git repo), যেখানে আপনি `claude` চালান। সেই folder-এর ভেতরের বিশেষ file গুলোই Claude Code-কে বলে কীভাবে কাজ করতে হবে।

```
my-project/
├── CLAUDE.md                 # project-এর নিয়ম আর তথ্য (সবাই share করে, git-এ commit)
├── .mcp.json                 # এই project-এর MCP server (git-এ commit করা যায়)
└── .claude/
    ├── settings.json         # permission, hook, env (দলের জন্য, git-এ commit)
    ├── settings.local.json   # শুধু আপনার নিজের setting (git-এ commit করবেন না)
    ├── skills/<name>/SKILL.md  # এই project-এর skill (slash command হিসেবেও চলে)
    └── agents/<name>.md      # এই project-এর subagent
```

**তিন স্তরের scope (কোন setting কোথায় প্রযোজ্য):**

| Scope | কোথায় থাকে | কার উপর প্রযোজ্য |
|---|---|---|
| User | 🐧 `~/.claude/` · 🪟 `C:\Users\<you>\.claude\` | আপনার সব project |
| Project | `<project>/.claude/`, `CLAUDE.md`, `.mcp.json` | এই project-এ কাজ করা সবাই (git-এর মাধ্যমে) |
| Local | `<project>/.claude/settings.local.json` | শুধু আপনি, শুধু এই project |

দলের সাথে কাজ করলে project scope git-এ রাখুন: নতুন সদস্য repo clone করলেই একই নিয়ম, skill আর tool পেয়ে যাবে।

## ৪. Claude Code-কে বাড়ানোর ৮টা উপায়: কোনটা কখন

| উপায় | এক কথায় | কখন ব্যবহার করবেন | কোথায় দেখবেন |
|---|---|---|---|
| **CLAUDE.md** | স্থায়ী নোট, প্রতিটা session-এ পড়া হয় | project-এর নিয়ম, command, গঠন | `/memory`, `/init` |
| **Settings / permissions** | কী করতে পারবে, কী পারবে না | নিরাপত্তা, প্রশ্ন কম করা | `/permissions` |
| **Skill** | দরকারের সময় load হওয়া নির্দেশনা ও script; `/name` দিয়েও চালানো যায় | বারবারের workflow (release note, report) | `/skills` |
| **Subagent** | আলাদা context-এ কাজ করা সহকারী | বড় খোঁজ, review, আলাদা দক্ষতা | `.claude/agents/` (Module 23) |
| **Hook** | নির্দিষ্ট ঘটনায় স্বয়ংক্রিয় command | প্রতিবার edit-এর পর format, বিপজ্জনক command আটকানো | `/hooks` |
| **MCP server** | বাইরের service-এর tool (GitHub, database, Figma, ElevenLabs) | Claude-কে নতুন ক্ষমতা দেওয়া | `/mcp`, `claude mcp add` |
| **Plugin** | উপরের সবকিছু একটা package-এ, এক command-এ install | অন্যের বানানো set নেওয়া বা নিজেরটা share করা | `/plugin` |
| **Status line** | নিচে সবসময় দেখানো তথ্য (model, branch, context %) | context আর খরচের দিকে নজর রাখা | `/statusline` |

**মনে রাখার সহজ নিয়ম:** "সবসময় জানা দরকার" → CLAUDE.md। "মাঝে মাঝে কীভাবে করতে হয়" → Skill। "আলাদা মাথায় ভাবতে হবে" → Subagent। "প্রতিবার নিশ্চিতভাবে হতেই হবে" → Hook। "বাইরের কিছু ছুঁতে হবে" → MCP। "সব একসাথে বিলি করতে হবে" → Plugin।

## ৫. Plugin আর Marketplace: ধাপে ধাপে

### ক. Plugin খুঁজে install করা

1. Claude Code চালান, লিখুন `/plugin`। একটা menu খুলবে: Discover (খুঁজুন), Installed, Marketplaces।
2. Discover-এ official marketplace আগে থেকেই থাকে। একটা plugin বাছুন → Install।
3. অন্য কারো marketplace যুক্ত করতে (GitHub repo):
   ```bash
   /plugin marketplace add owner/repo-name
   /plugin install plugin-name@marketplace-name
   ```
   বাস্তব উদাহরণ (Module 19-এর Remotion):
   ```bash
   claude plugin marketplace add remotion-dev/claude-code-plugin
   claude plugin install remotion@remotion
   ```
4. Install-এর পর Claude Code restart করুন। Plugin-এর command `/plugin-name:command` আকারে দেখা যায়।
5. বন্ধ বা মুছতে: `/plugin` → Installed → disable/uninstall।

> **নিরাপত্তা:** Plugin-এ hook আর MCP server থাকতে পারে, যা আপনার কম্পিউটারে command চালায়। শুধু বিশ্বস্ত উৎস থেকে install করুন, আর install-এর আগে GitHub-এ এর file গুলো দেখে নিন।

### খ. নিজের plugin বানানো (১৫ মিনিট)

**ধাপ ১: Folder বানান**

```
my-marketplace/
├── .claude-plugin/
│   └── marketplace.json
└── bangla-writer/
    ├── .claude-plugin/
    │   └── plugin.json
    └── skills/
        └── bangla-post/
            └── SKILL.md
```

**ধাপ ২: `bangla-writer/.claude-plugin/plugin.json`**

```json
{
  "name": "bangla-writer",
  "version": "1.0.0",
  "description": "Skills for writing Bengali social media posts and tutorials"
}
```

**ধাপ ৩: `bangla-writer/skills/bangla-post/SKILL.md`**

```markdown
---
name: bangla-post
description: Writes a Facebook/LinkedIn post in simple Bengali from a topic or a draft. Use when I ask for a Bengali post.
---
1. Ask for the topic and the platform if missing.
2. Write in simple spoken Bengali; keep technical terms and product names in English.
3. Hook in the first line, 3 short paragraphs, one call to action, 3-5 hashtags.
4. Give 2 versions: short (under 80 words) and long (under 200 words).
```

**ধাপ ৪: `my-marketplace/.claude-plugin/marketplace.json`**

```json
{
  "name": "my-marketplace",
  "owner": { "name": "Your Name" },
  "plugins": [
    { "name": "bangla-writer", "source": "./bangla-writer", "description": "Bengali writing skills" }
  ]
}
```

**ধাপ ৫: নিজের কম্পিউটারে পরীক্ষা**

```bash
/plugin marketplace add ./my-marketplace
/plugin install bangla-writer@my-marketplace
```

Restart করে লিখুন: "Write a Bengali post about prompt caching." Claude নিজেই skill টা ব্যবহার করবে।

**ধাপ ৬: Share করুন:** `my-marketplace` folder একটা GitHub repo হিসেবে push করুন (Git course দেখুন)। অন্যরা `/plugin marketplace add your-github-name/my-marketplace` দিয়ে যুক্ত করবে।

Plugin-এ আরও রাখা যায়: `agents/` (subagent), `hooks/hooks.json` (hook), `.mcp.json` (MCP server), `commands/` (পুরনো ধাঁচের slash command)।

## ৬. Library আর SDK: Claude-কে নিজের code-এ

| কী | কী কাজে | Install |
|---|---|---|
| **Anthropic Python SDK** | Claude API call | `pip install anthropic` |
| **Anthropic TypeScript SDK** | Node.js/web app | `npm install @anthropic-ai/sdk` |
| অন্যান্য official SDK | Java, Go, C#, Ruby, PHP | docs: https://platform.claude.com/docs |
| **Claude Agent SDK (Python)** | Claude Code-এর engine নিজের agent-এ | `pip install claude-agent-sdk` |
| **Claude Agent SDK (TypeScript)** | একই, JavaScript-এ | `npm install @anthropic-ai/claude-agent-sdk` |
| **MCP Python SDK** | নিজের MCP server | `pip install "mcp[cli]"` |
| **MCP TypeScript SDK** | একই, JavaScript-এ | `npm install @modelcontextprotocol/sdk` |

**কোনটা নেবেন:**
- একটা প্রশ্ন → একটা উত্তর (summary, অনুবাদ, শ্রেণিবিভাগ): **Anthropic SDK** (Module 13–14)।
- File পড়া, command চালানো, নিজে নিজে অনেক ধাপের কাজ: **Agent SDK** (Module 15)।
- Server চালানোর ঝামেলা ছাড়া agent, Anthropic host করবে: **Managed Agents** (beta, Module 15)।
- Claude-কে (আর অন্য AI-কে) আপনার data বা service দেওয়া: **MCP server** (Module 12)।

## ৭. আধুনিক tool যেগুলো Claude-এর সাথে ভালো কাজ করে (December 2026)

এগুলো Claude-এর বিকল্প নয়, সঙ্গী। বেশিরভাগই Claude model ব্যবহার করতে দেয় বা MCP/connector দিয়ে যুক্ত হয়।

### Coding আর development

| Tool | কী | Claude-এর সাথে সম্পর্ক |
|---|---|---|
| VS Code + Claude Code extension | সবচেয়ে জনপ্রিয় editor | সরাসরি Claude Code |
| Cursor, Windsurf, Zed | AI-কেন্দ্রিক editor | Claude model বাছাই করা যায় |
| GitHub Copilot | GitHub-এর AI assistant | Claude model বাছাই করা যায় (plan অনুযায়ী) |
| GitHub, GitLab | code রাখা, PR | Claude Code action, MCP |
| Docker | পরিবেশ আলাদা রাখা | Claude Code-কে container-এ নিরাপদে চালানো |

### Automation (code ছাড়া)

| Tool | কী | Claude-এর সাথে |
|---|---|---|
| **n8n** | open-source workflow automation (নিজের server-এও চালানো যায়) | Anthropic/Claude node আছে; MCP |
| **Zapier**, **Make** | cloud automation | Claude/Anthropic app আছে |
| Cowork scheduled task | Claude-এর নিজের automation | Module 09, 17 |

উদাহরণ: "নতুন Google Form উত্তর এলে → Claude দিয়ে সারাংশ → Slack-এ পাঠাও" n8n বা Zapier-এ ১০ মিনিটে বানানো যায়।

### জ্ঞান, নোট আর research

| Tool | Claude-এর সাথে |
|---|---|
| Google Drive, Gmail, Calendar | claude.ai connector |
| Notion, Obsidian | connector / MCP দিয়ে নোট পড়া-লেখা |
| Claude-এর নিজের Research আর web search | Module 05 |
| NotebookLM (Google) | নিজের document থেকে audio overview; Claude-এর পাশাপাশি পড়ার সহায়ক |

### Design আর content

| Tool | Claude-এর সাথে |
|---|---|
| Canva, Figma | connector / MCP; Claude design-এর লেখা আর নির্দেশনা দেয় |
| ElevenLabs | hosted MCP (Module 19) |
| Remotion, Manim | Claude Code দিয়ে video code (Module 19) |
| Image ও video AI (Veo, Kling, Runway, Midjourney) | Claude prompt লেখে (Module 19) |

### AI app বানানোর framework

| Framework | কী |
|---|---|
| LangChain / LangGraph | AI workflow আর agent framework, Claude support করে |
| LlamaIndex | নিজের document থেকে খোঁজা (RAG) |
| Vercel AI SDK | web app-এ AI chat, Claude provider আছে |
| CrewAI | একাধিক agent একসাথে |

> **পরামর্শ:** শুরুতে framework লাগে না। Anthropic SDK বা Agent SDK দিয়ে সরাসরি শুরু করুন; জটিলতা সত্যিই বাড়লে framework ভাবুন।

### নিরাপত্তা আর গোপনীয়তার নিয়ম (সব tool-এ)

1. Official connector আর পরিচিত publisher-এর MCP/plugin আগে নিন।
2. API key কখনো code বা git-এ রাখবেন না; environment variable বা secret manager ব্যবহার করুন।
3. কোনো tool-কে আপনার email/drive-এ access দেওয়ার আগে দেখুন সে কী কী permission চাইছে।
4. গোপন company data বাইরের tool-এ পাঠানোর আগে company-র নিয়ম দেখুন (Module 16)।

## ৮. আপনার জন্য কোন setup: তিনটা নমুনা

**ক. Content creator (code জানেন না)**
claude.ai Pro + Projects + Skills (Module 06, 07, 18) → Cowork scheduled task (Module 09) → Canva/ElevenLabs/video AI (Module 19) → Zapier বা n8n দিয়ে post schedule।

**খ. Developer (একা)**
VS Code + Claude Code extension → project-এ CLAUDE.md + `.claude/settings.json` → GitHub MCP → ২–৩টা নিজের skill → GitHub Action দিয়ে PR review (Module 11)।

**গ. ছোট দল / company**
Team plan → shared Projects → দলের plugin marketplace (§৫) git-এ → project scope-এর settings আর hook দিয়ে নিয়ম → API + Agent SDK দিয়ে ভেতরের tool (Module 15, 16)।

## 🛠 Hands-on

1. VS Code-এ Claude Code extension install করে একটা folder-এ একটা ছোট কাজ করান।
2. একটা project-এ `.claude/settings.json`, `CLAUDE.md` আর একটা skill বানিয়ে git-এ commit করুন।
3. `/plugin`-এর Discover থেকে একটা plugin install করে ব্যবহার করুন, তারপর uninstall করুন।
4. §৫-এর `bangla-writer` plugin বানিয়ে নিজের কম্পিউটারে install করে পরীক্ষা করুন।
5. `/statusline` দিয়ে status line-এ model আর context-এর পরিমাণ দেখান।
6. n8n বা Zapier-এ Claude দিয়ে একটা ছোট automation বানান।

## ✅ Checkpoint

- [ ] Claude আর Claude Code কোন কোন জায়গায় চলে, আর কখন কোনটা নেব জানি।
- [ ] Claude Code project-এর file (CLAUDE.md, .claude/, .mcp.json) আর তিনটা scope বুঝি।
- [ ] CLAUDE.md, skill, subagent, hook, MCP আর plugin-এর পার্থক্য বলতে পারি।
- [ ] Marketplace থেকে plugin install করতে আর নিজের plugin বানাতে পারি।
- [ ] কোন কাজে কোন SDK বা library লাগবে জানি।
- [ ] নিজের কাজের জন্য আধুনিক tool মিলিয়ে একটা setup সাজাতে পারি।

**পরবর্তী:** [Module 22: নিজের কণ্ঠ আর নিজের মতো avatar দিয়ে tutorial](22-voice-avatar-tutorials.md)
