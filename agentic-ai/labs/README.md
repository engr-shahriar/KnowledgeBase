# Labs

[⬅ Course home](../README.md)

সব lab API key ছাড়াই চলে। প্রথমে এই folder থেকে:

```bash
# Terminal ১: practice server (নকল AI, port 8900)
python3 mock_llm.py
# Terminal ২
set -a; source practice.env; set +a
python3 llm.py
```

Python 3.11+ হলেই চলবে; `m01`, `m02`, `m06`, `m07`, `m10`-এ কোনো package লাগে না।

| File | Module | কাজ |
|---|---|---|
| `llm.py` | 00 | তিন provider-এর জন্য এক `ask()`, retry ও খরচের হিসাব |
| `mock_llm.py` | 00 | practice server: AI, Slack, দোকান; `/last`, `/slack`, `/admin/fail` |
| `m01_router.py` | 01 | সস্তা খসড়া → frontier review |
| `m02_invoice.py` | 02 | invoice → যাচাই করা JSON |
| `m05_mcp_server.py`, `m05_agent.py` | 05 | MCP server ও idempotent task (`pip install "mcp==2.4.1"`) |
| `m06_sql_loop.py` | 06 | SQL লেখো → চালাও → review |
| `m07_rag.py` | 07 | হুবহু উৎসসহ নীতিমালার প্রশ্নোত্তর |
| `m10_eval.py`, `ci/agent-eval.yml` | 10 | eval ও CI |
| `n8n/` | 03–10 | Docker Compose ও workflow-গুলো |
| `tools/` | 11–18 | framework-এর উদাহরণ |

## n8n

```bash
cd n8n
cp .env.example .env
sed -i "s/^N8N_ENCRYPTION_KEY=$/&$(openssl rand -hex 32)/; s/^POSTGRES_PASSWORD=$/&$(openssl rand -hex 32)/" .env
docker compose --profile rag up -d
./setup-practice.sh         # credential ও workflow import, publish
```

## tools/: প্রতিটার আলাদা venv

| File | Install |
|---|---|
| `langgraph_flow.py` | `pip install langgraph==1.3.6 langgraph-checkpoint-sqlite==3.2.0 langchain-openai==1.8.11 langchain-anthropic==1.9.3` |
| `openai_agents_flow.py` | `pip install openai-agents==0.30.0` |
| `claude_agent_flow.py` | `pip install claude-agent-sdk==0.2.205` |
| `crewai_flow.py` | `pip install crewai==1.15.55` (Python 3.14-এর নিচে) |
| `pydantic_ai_flow.py` | `pip install pydantic-ai==2.84.0` |
| `litellm.yaml` | `pip install "litellm[proxy]==1.115.1"` |
| `ollama_local.py` | package লাগে না, Ollama লাগে |
| `pgvector_search.py`, `qdrant_search.py` | `pip install "psycopg[binary]==3.3.11" pgvector==0.5.1 qdrant-client==1.21.0` |
| `langfuse_trace.py` | `pip install langfuse==5.3.0` |
| `promptfooconfig.yaml` | `npx -y promptfoo@0.128.0 eval -c promptfooconfig.yaml` |

⚠️ আসল API ব্যবহার করতে `real.env.example` থেকে `real.env` বানান। এটা কখনো commit করবেন না।
