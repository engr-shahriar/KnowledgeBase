# Module 15: LiteLLM: সব Model-এর এক দরজা

[⬅ পূর্ববর্তী: CrewAI ও Pydantic AI](14-crewai-pydantic-ai.md) | [Course home](README.md) | [পরবর্তী: Ollama: নিজের কম্পিউটারে Model ➡](16-ollama-local-models.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 15.1 🍋 গল্পে বুঝি

বাসায় তিন দেশের তিন রকম plug। প্রতিবার আলাদা adapter খোঁজার বদলে একটা **multi-plug** কিনলেন। যেকোনো যন্ত্র এক রকম plug-এ ঢোকে। এক লাইনের বিদ্যুৎ গেলে multi-plug নিজেই অন্য লাইনে যায়, আর কে কত বিদ্যুৎ খেল খাতায় লেখে।

## 15.2 কেন (Engineering reasoning)

| সমস্যা | Gateway-তে |
|---|---|
| ৫টা app-এ ৩ provider-এর key ছড়ানো | key এক জায়গায়, app পায় virtual key |
| Provider বন্ধ | নিজে থেকে fallback |
| Model বদলাতে ৫ app-এ code বদল | `smart` নামের পেছনে model বদলান |
| কে কত খরচ করল? | team/key অনুযায়ী হিসাব ও বাজেট |

**বিনিময়:** সব request এক জায়গা দিয়ে যায়: সেটা মরলে সব মরে (তাই ২টা copy), আর সব key এক জায়গায়, তাই **সবচেয়ে দামি নিশানা**। Internet-এ খোলা রাখবেন না, version pin করুন, নিরাপত্তা update দেখুন। একটা app, একটা provider? দরকার নেই।

⚠️ সব provider-এর বিশেষ সুবিধা এক ছাঁচে মেলে না (Claude-এর citation, reasoning item)। দরকার হলে সরাসরি SDK।

## 15.3 Model comparison

| নাম (alias) | পেছনে | কাজ |
|---|---|---|
| `cheap` | DeepSeek flash | ভাগ, খসড়া |
| `cheap-backup` | `gpt-6-luna` | cheap মরলে |
| `smart` | `claude-opus-5-6` | কঠিন কাজ, review |

⭐ Fallback **কাছাকাছি মানের** model-এ দিন, আর দুটোই Module 10-এর eval-এ পাস করা চাই। Prompt এক model-এ ভালো মানেই অন্যটায় ভালো নয়।

## 15.4 Exact commands ও config

```bash
pip install "litellm[proxy]==1.115.1"
export LITELLM_MASTER_KEY="sk-$(openssl rand -hex 16)"      # নিজের তৈরি চাবি
litellm --config litellm.yaml --host 127.0.0.1 --port 4000
```

`--config` = নিয়মের file; `--host 127.0.0.1` = শুধু নিজের কম্পিউটার থেকে ঢোকা যাবে; `openssl rand -hex 16` = ৩২ অক্ষরের এলোমেলো চাবি।

[`litellm.yaml`](labs/tools/litellm.yaml):

| Key | কারণ |
|---|---|
| `model_name` | app যে নামে ডাকবে |
| `litellm_params.model` | `provider/model` |
| `os.environ/DEEPSEEK_API_KEY` | key file-এ নয়, environment থেকে |
| `num_retries: 2` | একই model-এ আগে আবার |
| `fallbacks` | তারপর অন্যটায় |
| `drop_params: true` | model যে option চেনে না তা বাদ (যেমন Claude-এ `temperature`)। সুবিধা, কিন্তু **নীরবে** বাদ যায় |
| `master_key` | এটা ছাড়া কেউ ঢুকবে না |

## 15.5 🧪 Lab

Practice server চালু রেখে gateway চালান। অন্য terminal-এ (একই `LITELLM_MASTER_KEY` দিয়ে):

```bash
curl -s http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" -H "Content-Type: application/json" \
  -d '{"model":"smart","messages":[{"role":"user","content":"hi"}]}' | jq '.model, .choices[0].message.content'
```

Model বদলাতে শুধু `"smart"` → `"cheap"`। n8n-এও OpenAI credential-এর Base URL `http://<gateway>:4000/v1` দিলেই চলে।

### 💥 ভাঙা ১: DeepSeek মরে গেছে

Gateway বন্ধ করে ভুল ঠিকানা দিয়ে চালান:

```bash
DEEPSEEK_BASE_URL=http://localhost:1 litellm --config litellm.yaml --port 4000
```

`cheap` ডাকুন, `-D-` দিয়ে header দেখুন:

```
HTTP/1.1 200 OK
x-litellm-model-group: cheap-backup
x-litellm-attempted-fallbacks: 1
```

App কিছু টেরই পায়নি! **শিক্ষা:** এটা ভালো, কিন্তু `attempted-fallbacks` বাড়লে alarm দিন, নইলে মাসের পর মাস backup-এ চলবে, কেউ জানবে না।

### 💥 ভাঙা ২: ভুল চাবি

```
{"error":{"message":"Authentication Error, Invalid proxy server token passed. ...", "code":"401"}}
```

**সমাধান:** সঠিক key। প্রতি app-কে আলাদা virtual key দিতে `DATABASE_URL` (Postgres) লাগে।

## 15.6 ✅ Mini-rubric

- [ ] একই curl-এ শুধু নাম বদলে দুই provider-এর উত্তর পেয়েছি।
- [ ] Fallback নিজে ঘটিয়ে header-এ প্রমাণ দেখেছি।
- [ ] Gateway-র port বাইরে থেকে বন্ধ, আর key git-এ নেই।

---

[⬅ পূর্ববর্তী: CrewAI ও Pydantic AI](14-crewai-pydantic-ai.md) | [Course home](README.md) | [পরবর্তী: Ollama: নিজের কম্পিউটারে Model ➡](16-ollama-local-models.md)
