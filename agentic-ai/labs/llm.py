"""তিন provider-এর জন্য একটাই ছোট helper। শুধু Python standard library লাগে।

ব্যবহার:
    from llm import ask
    r = ask("deepseek", system="TASK: DRAFT ...", user="...")
    print(r.text, r.cost, r.ms)

Base URL ও key environment থেকে আসে, code-এ কখনো key লিখবেন না।
"""
import json, os, random, time, urllib.error, urllib.request
from dataclasses import dataclass, field

# USD, প্রতি ১০ লাখ (1M) token: (input, cached input, output)। যাচাই: ডিসেম্বর ২০২৬।
# DeepSeek-এর দাম peak সময়ের; off-peak-এ অর্ধেক।
PRICES = {
    "gpt-6.3-astra":    (8.00, 0.40, 40.00),
    "gpt-6.2-sol":      (2.00, 0.10, 10.00),
    "gpt-6.1-terra":    (1.00, 0.05, 5.00),
    "gpt-6-luna":       (0.10, 0.01, 0.50),
    "claude-opus-5-6":  (4.00, 0.20, 20.00),
    "claude-sonnet-5-6": (2.00, 0.10, 10.00),
    "claude-haiku-5-5": (0.10, 0.01, 0.50),
    "deepseek-flash":   (0.30, 0.006, 1.20),
    "deepseek-v4-pro":  (1.32, 0.044, 3.96),
}
DEFAULT_MODEL = {
    "openai": "gpt-6-luna",
    "anthropic": "claude-opus-5-6",
    "deepseek": "deepseek-flash",
}
BASE = {
    "openai": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
    "anthropic": os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com"),
    "deepseek": os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
}
RETRYABLE = {408, 409, 429, 500, 502, 503, 504, 529}


class LLMError(RuntimeError):
    """API বা model এমন কিছু ফেরত দিয়েছে যা ব্যবহার করা যাবে না।"""


@dataclass
class Reply:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    cached_tokens: int
    ms: int
    cost: float
    raw: dict = field(repr=False, default_factory=dict)

    def json(self):
        return json.loads(self.text)


def _key(name):
    value = os.getenv(name)
    if not value:
        raise LLMError(f"{name} সেট করা নেই। আগে export করুন (Module 00 দেখুন)।")
    return value


def post(url, headers, body, tries=4, timeout=300):
    """POST করে JSON ফেরত দেয়। সাময়িক error-এ বাড়তে থাকা বিরতি দিয়ে আবার চেষ্টা করে।"""
    data = json.dumps(body, ensure_ascii=False).encode()
    for attempt in range(1, tries + 1):
        req = urllib.request.Request(
            url, data=data, headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:500]
            if e.code not in RETRYABLE or attempt == tries:
                raise LLMError(f"HTTP {e.code}: {detail}") from None
            wait = float(e.headers.get("retry-after") or 0) or 2 ** (attempt - 1)
        except urllib.error.URLError as e:
            if attempt == tries:
                raise LLMError(f"সংযোগ হয়নি {url}: {e.reason}") from None
            wait = 2 ** (attempt - 1)
        time.sleep(wait + random.random() * 0.3)      # jitter: সবাই একসাথে retry না করুক


def cost_usd(model, input_tokens, cached_tokens, output_tokens):
    p_in, p_cached, p_out = PRICES[model]
    return ((input_tokens - cached_tokens) * p_in
            + cached_tokens * p_cached
            + output_tokens * p_out) / 1_000_000


def ask(provider, system, user, model=None, effort="low", schema=None, max_tokens=8000):
    """এক প্রশ্ন, এক উত্তর। schema দিলে উত্তর JSON text হয়।"""
    model = model or DEFAULT_MODEL[provider]
    start = time.perf_counter()

    if provider == "openai":
        body = {
            "model": model,
            "input": [{"role": "developer", "content": system},
                      {"role": "user", "content": user}],
            "reasoning": {"effort": effort},
            "max_output_tokens": max_tokens,
            "store": False,
        }
        if schema:
            body["text"] = {"format": {"type": "json_schema", "name": "result",
                                       "schema": schema, "strict": True}}
        raw = post(f"{BASE['openai']}/responses",
                   {"Authorization": f"Bearer {_key('OPENAI_API_KEY')}"}, body)
        if raw["status"] != "completed":
            raise LLMError(f"উত্তর অসম্পূর্ণ: {raw.get('incomplete_details')}")
        parts = [c for item in raw["output"] if item["type"] == "message"
                 for c in item["content"]]
        if any(c["type"] == "refusal" for c in parts):
            raise LLMError("model উত্তর দিতে অস্বীকার করেছে (refusal)")
        text = "".join(c["text"] for c in parts if c["type"] == "output_text")
        u = raw["usage"]
        tokens = (u["input_tokens"], u["output_tokens"],
                  u.get("input_tokens_details", {}).get("cached_tokens", 0))

    elif provider == "anthropic":
        body = {
            "model": model,
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "output_config": {"effort": effort},
        }
        if schema:
            body["output_config"]["format"] = {"type": "json_schema", "schema": schema}
        raw = post(f"{BASE['anthropic']}/v1/messages",
                   {"x-api-key": _key("ANTHROPIC_API_KEY"),
                    "anthropic-version": "2026-10-21"}, body)
        if raw["stop_reason"] != "end_turn":
            raise LLMError(f"উত্তর ব্যবহারযোগ্য নয়: stop_reason={raw['stop_reason']}")
        text = "".join(b["text"] for b in raw["content"] if b["type"] == "text")
        u = raw["usage"]
        cached = u.get("cache_read_input_tokens") or 0
        # Claude-এর input_tokens-এ cache-এর অংশ ধরা থাকে না, তাই যোগ করতে হয়
        total_in = u["input_tokens"] + cached + (u.get("cache_creation_input_tokens") or 0)
        tokens = (total_in, u["output_tokens"], cached)

    elif provider == "deepseek":
        if schema:      # DeepSeek-এ json_schema নেই: json_object + prompt-এ schema
            system += ("\n\nশুধু একটি JSON object ফেরত দাও, এই JSON Schema মেনে:\n"
                       + json.dumps(schema, ensure_ascii=False))
        body = {
            "model": model,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
            "thinking": {"type": "disabled" if effort == "none" else "enabled"},
            "max_tokens": max_tokens,
        }
        if effort != "none":
            body["reasoning_effort"] = effort
        if schema:
            body["response_format"] = {"type": "json_object"}
        raw = post(f"{BASE['deepseek']}/chat/completions",
                   {"Authorization": f"Bearer {_key('DEEPSEEK_API_KEY')}"}, body)
        choice = raw["choices"][0]
        if choice["finish_reason"] != "stop":
            raise LLMError(f"উত্তর অসম্পূর্ণ: finish_reason={choice['finish_reason']}")
        text = choice["message"]["content"]
        u = raw["usage"]
        tokens = (u["prompt_tokens"], u["completion_tokens"],
                  u.get("prompt_cache_hit_tokens", 0))
    else:
        raise ValueError(f"অচেনা provider: {provider}")

    if not text.strip():
        raise LLMError("model ফাঁকা উত্তর দিয়েছে")
    ms = int((time.perf_counter() - start) * 1000)
    return Reply(text, model, tokens[0], tokens[1], tokens[2], ms,
                 cost_usd(model, tokens[0], tokens[2], tokens[1]), raw)


def embed(texts, model="text-embedding-3-small"):
    """প্রতিটি লেখার জন্য একটা vector (সংখ্যার তালিকা)।"""
    raw = post(f"{BASE['openai']}/embeddings",
               {"Authorization": f"Bearer {_key('OPENAI_API_KEY')}"},
               {"model": model, "input": texts})
    return [d["embedding"] for d in sorted(raw["data"], key=lambda d: d["index"])]


if __name__ == "__main__":
    for provider in ("deepseek", "openai", "anthropic"):
        try:
            r = ask(provider, "তুমি সংক্ষেপে উত্তর দাও।", "এক বাক্যে বলো: AI agent কী?")
            print(f"✅ {provider:9} {r.model:16} {r.ms:5} ms  ${r.cost:.6f}  {r.text[:60]}")
        except LLMError as e:
            print(f"❌ {provider:9} {e}")
