# Agentic AI: শূন্য থেকে Expert

> ChatGPT, Claude, DeepSeek ও n8n দিয়ে নির্ভরযোগ্য AI agent বানানোর পূর্ণাঙ্গ হাতে-কলমে course।
> আগে থেকে AI জানার দরকার **নেই**। প্রতিটি ধারণা গল্প দিয়ে শুরু, আর প্রতিটি command ও option-এর কারণ লেখা।

---

## প্রতিটি module-এ যা পাবেন

1. 🍋 **গল্প**: ১০ বছরের শিশুও বুঝবে
2. **কেন**: না করলে কী ভাঙে, বিনিময়ে কী দিতে হয়
3. **Model comparison**: ChatGPT, Claude, DeepSeek কে কেমন করে
4. **Exact commands ও config**: প্রতিটি অংশের কারণ
5. 🧪 **Lab**: sample input, expected output, আর 💥 ইচ্ছা করে দুইভাবে ভাঙা ও সমাধান
6. ✅ **Mini-rubric**: ৩টি পাস/ফেল পরীক্ষা। তিনটাই পাস না হলে পরের module নয়

## কীভাবে শিখবেন

1. [Module 00](00-setup.md) দিয়ে শুরু করুন। **API key ও টাকা ছাড়াই** practice server দিয়ে lab চলবে।
2. 00 থেকে 10 **ক্রমানুসারে**। এটাই মূল course।
3. 11 থেকে 19 দরকার মতো। সব নয়, নিজের কাজের একটা-দুটো।
4. কাজের সময় [Module 20](20-cheatsheet-troubleshooting-roadmap.md) খোলা রাখুন।

Lab-এর সব code ও n8n workflow: [`labs/`](labs/README.md)

| চিহ্ন | মানে |
|---|---|
| ⭐ | খুব গুরুত্বপূর্ণ |
| 💡 / ⚠️ | টিপস / সতর্কতা |
| 🧪 / 💥 | অনুশীলন / ইচ্ছা করে ভাঙা |

---

## Roadmap

### Level 1: ভিত্তি

| # | Module | যা শিখবেন |
|---|---|---|
| 00 | [প্রস্তুতি: Terminal, API Key ও বিনা টাকার Lab](00-setup.md) | Terminal, API key, practice server, খরচের তালা |
| 01 | [Agentic AI-র ধারণা ও Model Routing](01-mental-models-and-routing.md) | কোন কাজে কোন model, decision matrix, সস্তা খসড়া → frontier review |
| 02 | [চুক্তির মতো Prompt ও Structured Output](02-contract-prompting-structured-outputs.md) | নিয়ম-data-আকৃতি, JSON schema, যাচাই ও retry |
| 03 | [n8n: শূন্য থেকে চালু Workflow](03-n8n-setup.md) | Docker, webhook, credential, Slack/email, backup |

### Level 2: Agent বানানো

| # | Module | যা শিখবেন |
|---|---|---|
| 04 | [AI Agent Node, Memory ও Context Hygiene](04-memory-and-context.md) | AI Agent node, session, context rot, prompt caching |
| 05 | [Tool, API, MCP ও Idempotency](05-tools-apis-mcp.md) | Tool, retry, MCP server, দুবার চললেও একবার ফল |

### Level 3: নির্ভরযোগ্য Agent

| # | Module | যা শিখবেন |
|---|---|---|
| 06 | [Reasoning Model ও যাচাইয়ের Loop](06-reasoning-and-verification.md) | Reasoning trace, Reflexion, dual-model review, SQL loop |
| 07 | [RAG ও Document Agent](07-rag-and-document-agents.md) | Chunking, hybrid search, হুবহু উৎস, "জানি না" বলানো |
| 08 | [n8n-এ Multi-Agent Orchestration](08-multi-agent-orchestration.md) | Supervisor, fan-out, state, অনন্ত loop ঠেকানো |

### Level 4: Production

| # | Module | যা শিখবেন |
|---|---|---|
| 09 | [Human-in-the-Loop ও Guardrail](09-human-in-the-loop-guardrails.md) | অনুমোদন, prompt injection, PII ঢাকা, least privilege |
| 10 | [Eval, Observability ও Capstone](10-evals-observability-capstone.md) | Golden dataset, LLM judge, CI, বাজেট, পুরো capstone |

### Level 5: আধুনিক জনপ্রিয় Tool

| # | Module | যা শিখবেন |
|---|---|---|
| 11 | [LangGraph: নিয়ন্ত্রিত Agent, Code-এ](11-langgraph.md) | Graph, checkpoint, থামা ও আবার চালু |
| 12 | [OpenAI Agents SDK](12-openai-agents-sdk.md) | Handoff, guardrail, session |
| 13 | [Claude Agent SDK](13-claude-agent-sdk.md) | অনুমতি, বাজেট, নিজের tool |
| 14 | [CrewAI ও Pydantic AI](14-crewai-pydantic-ai.md) | ভূমিকার দল বনাম type-নির্ভর agent, framework বাছাই |
| 15 | [LiteLLM: সব Model-এর এক দরজা](15-litellm-gateway.md) | এক দরজায় সব model, fallback |
| 16 | [Ollama: নিজের কম্পিউটারে Model](16-ollama-local-models.md) | Local model, GPU/context, গোপন data |
| 17 | [Vector Database: pgvector ও Qdrant](17-vector-databases.md) | Embedding, HNSW, filter |
| 18 | [Langfuse ও promptfoo: দেখা আর মাপা](18-langfuse-promptfoo.md) | Trace, তুলনা, assert |
| 19 | [Coding Agent: Claude Code, Codex, Gemini CLI, OpenCode](19-coding-agents-cli.md) | একবারে কাজ, sandbox, নিয়মের file |

### Level 6: Mastery

| # | Module | যা শিখবেন |
|---|---|---|
| 20 | [Cheatsheet, Troubleshooting ও Expert Roadmap](20-cheatsheet-troubleshooting-roadmap.md) | দশ নিয়ম, লক্ষণ → সমাধান, interview, ৯০ দিন |

---

## বিশেষ বিষয় কোথায় পাবেন

| বিষয় | Module |
|---|---|
| ChatGPT, Claude, DeepSeek তুলনা | [Module 01](01-mental-models-and-routing.md), [Module 20](20-cheatsheet-troubleshooting-roadmap.md) |
| Prompt ও JSON | [Module 02](02-contract-prompting-structured-outputs.md) |
| n8n | [Module 03](03-n8n-setup.md), [Module 04](04-memory-and-context.md), [Module 05](05-tools-apis-mcp.md), [Module 07](07-rag-and-document-agents.md), [Module 08](08-multi-agent-orchestration.md), [Module 09](09-human-in-the-loop-guardrails.md), [Module 10](10-evals-observability-capstone.md) |
| Memory, context, caching | [Module 04](04-memory-and-context.md) |
| MCP | [Module 05](05-tools-apis-mcp.md) |
| Reasoning ও যাচাই | [Module 06](06-reasoning-and-verification.md) |
| RAG ও vector database | [Module 07](07-rag-and-document-agents.md), [Module 17](17-vector-databases.md) |
| Multi-agent | [Module 08](08-multi-agent-orchestration.md), [Module 11](11-langgraph.md), [Module 12](12-openai-agents-sdk.md), [Module 14](14-crewai-pydantic-ai.md) |
| Security ও অনুমোদন | [Module 09](09-human-in-the-loop-guardrails.md) |
| Eval ও monitoring | [Module 10](10-evals-observability-capstone.md), [Module 18](18-langfuse-promptfoo.md) |
| খরচ কমানো | [Module 01](01-mental-models-and-routing.md), [Module 04](04-memory-and-context.md), [Module 10](10-evals-observability-capstone.md), [Module 15](15-litellm-gateway.md) |
| Local/গোপন data | [Module 16](16-ollama-local-models.md) |
| Coding agent | [Module 13](13-claude-agent-sdk.md), [Module 19](19-coding-agents-cli.md) |
| সমস্যা → সমাধান, cheatsheet | [Module 20](20-cheatsheet-troubleshooting-roadmap.md) |

---

## কী পরীক্ষা করা, কী নয়

দাম, model-এর নাম ও version ডিসেম্বর ২০২৬-এ official docs থেকে নেওয়া। এগুলো দ্রুত বদলায়, কাজের আগে মিলিয়ে নিন।

| পরীক্ষা করা ✅ | পরীক্ষা করা হয়নি ⚠️ |
|---|---|
| সব Python lab ও n8n 3.7.6 workflow, practice server-এর সাথে | আসল ChatGPT, Claude, DeepSeek API-তে (key লাগে) |
| Module 11–15, 17–18-এর উদাহরণ | Langfuse server-এ trace পাঠানো |
| Ollama, ছোট Qwen3 0.6B দিয়ে, GPU ছাড়া | `qwen3:8b` ও বড় model |
| Backup ও restore, Caddy config-এর বানান | আসল domain-এ HTTPS |
| Coding CLI-এর option, `--help` থেকে | CLI দিয়ে আসল model-এর কাজ |

Practice server আসল AI নয়, বাঁধা উত্তর দেয়। এটা শেখায় **নকশা ও ব্যর্থতা সামলানো**; উত্তরের মান মাপতে আসল key দিয়ে [Module 10](10-evals-observability-capstone.md)-এর eval চালান।

শুরু করুন: **[Module 00: প্রস্তুতি: Terminal, API Key ও বিনা টাকার Lab](00-setup.md)** 🚀
