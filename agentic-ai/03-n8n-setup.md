# Module 03: n8n: শূন্য থেকে চালু Workflow

<!-- {% raw %} -->

[⬅ পূর্ববর্তী: চুক্তির মতো Prompt ও Structured Output](02-contract-prompting-structured-outputs.md) | [Course home](README.md) | [পরবর্তী: AI Agent Node, Memory ও Context Hygiene ➡](04-memory-and-context.md)

**Level:** Beginner · **সময়:** ৪–৫ ঘণ্টা · **Hands-on:** হ্যাঁ (Docker)

---

## 3.1 🍋 গল্পে বুঝি

Domino সাজিয়েছ কখনো? প্রথমটায় টোকা দিলে একটার পর একটা পড়ে।

**n8n** হলো বুদ্ধিমান domino। প্রথম টোকা = **trigger** (কেউ form ভরল, ঘড়িতে ৯টা বাজল)। প্রতিটা domino = **node**, একটা ছোট কাজ করে পরেরটাকে জিনিস এগিয়ে দেয়। আর যদি মাঝখানে একটা আটকে যায়? তখন আরেকটা ঘণ্টা বাজে: "এখানে আটকেছে!" সেটাই **error workflow**।

## 3.2 কেন (Engineering reasoning)

**কেন n8n, শুধু Python নয়?** চোখে দেখা যায়, শত শত service-এর তৈরি node আছে, আর প্রতিটা চলার ইতিহাস (execution) খুলে প্রতি node-এর input/output দেখা যায়। বিনিময়ে জটিল logic ছবিতে জট পাকায়, আর Git-এ বদল দেখা কঠিন। নিয়ম: **জোড়া লাগানো n8n-এ, ভারী হিসাব Code node বা আলাদা service-এ।**

| সিদ্ধান্ত | না করলে কী ভাঙে |
|---|---|
| `N8N_ENCRYPTION_KEY` নিজে ঠিক করে আলাদা জায়গায় রাখা | নতুন server-এ backup ফেরালে সব password অপাঠ্য |
| SQLite-এর বদলে Postgres | একসাথে অনেক execution-এ database lock |
| Version pin (`3.7.6`) | হঠাৎ update-এ workflow ভাঙে |
| `127.0.0.1:5678` | `5678:5678` লিখলে পুরো internet n8n-এর দরজায় |
| Webhook-এ authentication | যে কেউ URL পেলেই আপনার AI-এর টাকা খরচ করবে |
| পুরনো execution মুছে ফেলা | Disk ভরে n8n বন্ধ |

### n8n 2 ও 3-এ যা বদলেছে (পুরনো tutorial-এর ফাঁদ)

- Self-host এখন **শুধু Docker**; `npx n8n` আর সমর্থিত নয়।
- Active/Inactive সুইচের বদলে **Publish / Unpublish**। Save করলেই live হয় না।
- Code node থেকে environment variable পড়া default-এ বন্ধ।
- Execute Command node default-এ বন্ধ।
- Code node-এর default timeout ৬০ সেকেন্ড।
- Slack Trigger-এ signing secret বাধ্যতামূলক।

## 3.3 Model comparison: n8n-এ তিন provider

| | OpenAI Chat Model node | Anthropic Chat Model node | DeepSeek Chat Model node |
|---|---|---|---|
| Credential | OpenAI | Anthropic | DeepSeek |
| যা খেয়াল রাখবেন | **Use Responses API** চালু রাখুন; নতুন GPT-6-এ tool ব্যবহারে এটা লাগে | Options → Thinking Mode = **Adaptive**, Effort বাছুন; "Disabled" দিলে নতুন Opus/Sonnet 400 দেয় | Thinking বন্ধ করার option নেই; বন্ধ চাইলে HTTP Request node |
| `temperature` option | যোগ করবেন না | যোগ করবেন না | thinking mode-এ কাজ করে না |
| Default model | তালিকায় যেটা আসে সেটা পুরনো হতে পারে, নিজে বাছুন | একই | `deepseek-flash` |

**AI node না HTTP Request node?** Memory ও tool লাগলে AI Agent node। এক প্রশ্ন-এক উত্তর হলে HTTP Request: পুরো request আপনার হাতে, নতুন parameter সাথে সাথে ব্যবহার করা যায়।

## 3.4 Exact commands ও config

### একবার চেখে দেখা (SQLite, এক command)

```bash
docker volume create n8n_try
docker run -it --rm --name n8n-try \
  -p 127.0.0.1:5679:5678 \
  -e GENERIC_TIMEZONE=Asia/Dhaka -e TZ=Asia/Dhaka \
  -v n8n_try:/home/node/.n8n \
  n8nio/n8n:3.7.6
```

| অংশ | কারণ |
|---|---|
| `volume create` | data রাখার আলাদা বাক্স; container মুছলেও থাকে |
| `-it` | output দেখাও, `Ctrl+C` কাজ করুক |
| `--rm` | থামলে container মুছে দাও (volume থাকে) |
| `-p 127.0.0.1:5679:5678` | শুধু এই কম্পিউটারের 5679 → container-এর 5678 |
| `-e` | setting; `GENERIC_TIMEZONE` Schedule node-এর ঘড়ি |
| `-v` | volume : container-এর ভেতরের folder |

### আসল setup: Compose

```bash
cd labs/n8n
cp .env.example .env
sed -i "s/^N8N_ENCRYPTION_KEY=.*/N8N_ENCRYPTION_KEY=$(openssl rand -hex 32)/" .env
sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 16)/" .env
chmod 600 .env
sudo chown -R 1000:1000 backup      # n8n container-এর user (uid 1000) এখানে লিখবে
docker compose up -d
docker compose ps
```

`openssl rand -hex 32` = ৩২টা এলোমেলো byte, hex অক্ষরে। `up -d` = পেছনে চালাও (detached)। ⚠️ `.env`-এর encryption key password manager-এ রাখুন। Postgres একবার চালু হওয়ার পর `POSTGRES_PASSWORD` বদলালে login ভাঙবে।

⚠️ Module 00-এর `python3 mock_llm.py` চলতে থাকলে আগে বন্ধ করুন: compose নিজেই port 8900-এ একটা চালায়।

**`docker-compose.yml`-এর n8n অংশের প্রতিটি setting:**

| Setting | কারণ |
|---|---|
| `N8N_ENCRYPTION_KEY` | credential তালা দেওয়ার চাবি |
| `DB_TYPE: postgresdb` ও `DB_POSTGRESDB_*` | কোন database, কোন user |
| `N8N_LISTEN_ADDRESS: 0.0.0.0` | IPv6 নেই এমন server-এ n8n চালু না হওয়া ঠেকায় |
| `N8N_HOST`, `N8N_PROTOCOL` | নিজের ঠিকানা চেনা |
| `WEBHOOK_URL` | বাইরের জগৎকে যে webhook ঠিকানা দেখাবে |
| `N8N_PROXY_HOPS` | সামনে কয়টা reverse proxy; Caddy থাকলে `1` |
| `EXECUTIONS_DATA_PRUNE`, `..._MAX_AGE: 168` | ১৬৮ ঘণ্টার (৭ দিন) পুরনো ইতিহাস মুছো |
| `EXECUTIONS_TIMEOUT: 600` | কোনো workflow ১০ মিনিটের বেশি নয় |
| `N8N_DIAGNOSTICS_ENABLED: false` | ব্যবহারের পরিসংখ্যান বাইরে পাঠিও না |
| `depends_on ... service_healthy` | Postgres প্রস্তুত হলে তবেই n8n |

এবার browser-এ `http://localhost:5678` খুলে owner account বানান।

### Practice workflow ঢোকানো

```bash
./setup-practice.sh
```

Script-টা ভেতরে এগুলো করে:

```bash
docker compose exec -T n8n n8n import:credentials --input=/practice-credentials.json
docker compose exec -T n8n n8n import:workflow --separate --input=/workflows
docker compose exec -T n8n n8n publish:workflow --id=lab03triage00001
```

| অংশ | কারণ |
|---|---|
| `exec -T n8n` | চলন্ত n8n container-এর ভেতরে চালাও; `-T` = script-এর জন্য terminal ছাড়া |
| দ্বিতীয় `n8n` | container-এর ভেতরের program |
| `--separate` | একটা folder-এর প্রতিটা JSON আলাদা workflow |
| `publish:workflow` | production webhook চালু করো |

💡 **দুটো সত্যিকারের ফাঁদ:** (১) প্রথমবার চালুর সময় সাথে সাথে import করলে `No active encryption key found` আসে, তাই script আগে `/healthz/readiness` দেখে। (২) sub-workflow আগে publish না করলে মূল workflow publish হয় না।

### নিজের domain ও HTTPS (production)

`.env`-এ:

```
N8N_HOST=n8n.example.com
N8N_PROTOCOL=https
WEBHOOK_URL=https://n8n.example.com/
N8N_PROXY_HOPS=1
```

```bash
docker compose --profile prod up -d
```

`Caddyfile`:

```
{$N8N_HOST} {
	encode zstd gzip
	reverse_proxy n8n:5678 {
		flush_interval -1
	}
}
```

`{$N8N_HOST}` = environment থেকে domain; Caddy নিজেই Let's Encrypt certificate আনে। `encode` = ছোট করে পাঠাও। `flush_interval -1` = streaming উত্তর জমিয়ে না রেখে সাথে সাথে পাঠাও। শর্ত: domain-এর DNS এই server-এ, port 80 ও 443 খোলা। Nginx চাইলে [এই module](../devops/08-nginx-web-servers.md)।

### Backup ও restore ⭐

```bash
# Backup: database + পড়ার মতো workflow JSON
docker compose exec -T postgres pg_dump -U n8n -d n8n -Fc > backup/n8n-$(date +%F).dump
docker compose exec -T n8n n8n export:workflow --backup --output=/backup/workflows/

# Restore (বর্তমান data মুছে যাবে!)
docker compose stop n8n
docker compose exec -T postgres pg_restore -U n8n -d n8n --clean --if-exists < backup/n8n-2026-12-27.dump
docker compose start n8n
```

| অংশ | কারণ |
|---|---|
| `-U`, `-d` | user, database |
| `-Fc` | custom format: ছোট, আর বেছে restore করা যায় |
| `$(date +%F)` | আজকের তারিখ, 2026-12-27 |
| `export:workflow --backup` | সব workflow, আলাদা file, সুন্দর JSON: Git-এ রাখার জন্য |
| `--clean --if-exists` | আগের table থাকলে মুছে তারপর বসাও |

⚠️ Dump-এর credential তালা দেওয়া। একই `N8N_ENCRYPTION_KEY` ছাড়া খুলবে না। `export:credentials --decrypted` কখনো Git-এ নয়।

**Upgrade:** backup → `.env`-এ `N8N_VERSION` বদল → `docker compose pull && docker compose up -d` → একটা test webhook।

### Expression: এক node থেকে আরেক node-এর data

| লিখুন | মানে |
|---|---|
| `{{ $json.email }}` | ঠিক আগের node-এর এই item-এর `email` |
| `{{ $json.body.message }}` | Webhook-এ পাঠানো body **`body`-র ভেতরে** থাকে ⭐ |
| `{{ $('Settings').first().json.slack_url }}` | নাম ধরে দূরের node |
| `{{ $json.name ?? 'অজানা' }}` | না থাকলে default |
| `{{ $now.toFormat('yyyy-MM-dd') }}` | আজকের তারিখ |
| `{{ JSON.stringify({ text: $json.msg }) }}` | নিরাপদ JSON বানানো ⭐ |

⚠️ JSON body হাতে জোড়া দেবেন না (`{"text": "{{ $json.msg }}"}`)। লেখায় একটা `"` বা নতুন লাইন এলেই ভাঙে। সবসময় `JSON.stringify`।

### Trigger-এর ধরন

| Node | কখন |
|---|---|
| Webhook | বাইরের app POST করলে |
| Schedule Trigger | ঘড়ি ধরে |
| Chat Trigger | Chat box |
| Error Trigger | অন্য workflow ব্যর্থ হলে |
| Execute Workflow Trigger | অন্য workflow ডাকলে |

**Test URL বনাম Production URL:** `/webhook-test/...` শুধু editor-এ "Listen for test event" চাপার পর একবার কাজ করে। `/webhook/...` কাজ করে publish করার পর।

## 3.5 🧪 Lab: Webhook → AI বাছাই → Slack/email

```
Webhook → Settings → Check input → ঠিক? ─ না → 400
                                     └ হ্যাঁ → DeepSeek → Validate → জরুরি? ─ হ্যাঁ → Slack ┐
                                                                         └ না → Email ─┴→ 200
```

Editor-এ **"03 Triage"** খুলুন। প্রতিটি node:

| Node | গুরুত্বপূর্ণ setting | কারণ |
|---|---|---|
| Webhook | POST, path `triage`, Header Auth, Respond = Using 'Respond to Webhook' node | token ছাড়া ঢোকা বন্ধ; উত্তর আমরা ঠিক করব |
| Settings (Edit Fields) | URL ও email এক জায়গায় | practice → আসল বদলাতে শুধু এখানে হাত |
| Check input (Code) | দৈর্ঘ্য ৩–৪০০০ | ফাঁকা বা বিশাল লেখায় AI-এর টাকা নষ্ট নয় |
| Classify (HTTP Request) | Authentication = Predefined Credential Type → DeepSeek; Retry On Fail ৩ বার, ২ সেকেন্ড; Timeout 120000 ms | key node-এ লেখা থাকে না; সাময়িক সমস্যা সারে |
| Validate answer (Code) | তালিকার বাইরের উত্তর → `high` | **সন্দেহ হলে মানুষ দেখুক** (fail safe) |
| High priority? (If) | boolean | দুই পথ |
| Workflow settings | Error Workflow = "03b Error handler" | ব্যর্থ হলে ঘণ্টা |

**চালান:**

```bash
curl -s -X POST http://localhost:5678/webhook/triage \
  -H "X-Webhook-Token: practice-token" -H "Content-Type: application/json" \
  -d '{"from":"rahim@example.com","message":"জরুরি! আমাদের server বন্ধ হয়ে গেছে"}'
```

```
{"category":"technical","priority":"high"}
```

```bash
curl -s localhost:8900/slack | jq        # practice "Slack"
```

```
"🚨 [technical] জরুরি! আমাদের server বন্ধ হয়ে গেছে\nপ্রেরক: rahim@example.com"
```

এবার `"গত মাসের বিল কত টাকা?"` পাঠিয়ে browser-এ `http://localhost:8025` (Mailpit, নকল inbox) খুলুন: email এসেছে।

**আসল Slack:** api.slack.com/apps → app → Incoming Webhooks → URL কপি → Settings node-এর `slack_url`। **আসল AI:** Settings-এ `deepseek_url` = `https://api.deepseek.com`, আর Credentials → DeepSeek-এ আসল key ও URL।

### 💥 ভাঙা ১: Token ছাড়া

`X-Webhook-Token` header বাদ দিন → `403`। **সমাধান:** header দিন। এটাই চাই: বাইরের কেউ যেন ঢুকতে না পারে।

### 💥 ভাঙা ২: AI server বন্ধ

```bash
docker compose stop practice-ai
curl -s -X POST http://localhost:5678/webhook/triage -H "X-Webhook-Token: practice-token" \
  -H "Content-Type: application/json" -d '{"message":"server down"}'
docker compose start practice-ai
```

৩ বার চেষ্টার পর `500`। Editor → **Executions**-এ লাল দাগের execution খুলে দেখুন কোন node, কোন data নিয়ে থেমেছে। (এখানে নকল Slack-ও একই server-এ, তাই error বার্তাও পৌঁছাবে না। শিক্ষা: **alarm-এর পথ কখনো সেই জিনিসের উপর রাখবেন না যা ভাঙতে পারে।**)
**সমাধান:** Classify node → Settings → On Error = *Continue (using error output)*, আর error পথ থেকে সরাসরি Slack-এ "মানুষ দেখুন"।

## 3.6 ✅ Mini-rubric

- [ ] চারটা request পাঠিয়ে `200 high`, `200 normal`, `400` ও `403` পেয়েছি।
- [ ] Backup নিয়ে একটা workflow মুছে restore করে ফিরিয়ে এনেছি।
- [ ] বলতে পারি: Test URL ও Production URL-এর পার্থক্য, আর encryption key হারালে কী হয়।

---

[⬅ পূর্ববর্তী: চুক্তির মতো Prompt ও Structured Output](02-contract-prompting-structured-outputs.md) | [Course home](README.md) | [পরবর্তী: AI Agent Node, Memory ও Context Hygiene ➡](04-memory-and-context.md)

<!-- {% endraw %} -->
