"""Ollama: নিজের কম্পিউটারের model দিয়ে গোপন তথ্যের কাজ। কোনো package লাগে না।

python3 ollama_local.py qwen3:8b "রহিমের ফোন 01712345678, বেতন ৫০ হাজার"
"""
import json, os, sys, urllib.error, urllib.request

HOST = os.getenv("OLLAMA_URL", "http://localhost:11434")
SCHEMA = {"type": "object", "required": ["has_personal_data", "why"],
          "properties": {"has_personal_data": {"type": "boolean"}, "why": {"type": "string"}}}


def chat(model, text):
    body = {"model": model, "stream": False, "think": False, "format": SCHEMA,
            "options": {"num_ctx": 8192, "num_predict": 300, "temperature": 0},
            "messages": [{"role": "system", "content": "লেখায় কারও ব্যক্তিগত তথ্য আছে কি না বলো। JSON দাও।"},
                         {"role": "user", "content": text}]}
    req = urllib.request.Request(HOST + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:      # প্রথমবার model load হতে সময় লাগে
        return json.load(r)


if __name__ == "__main__":
    try:
        out = chat(sys.argv[1], sys.argv[2])
    except urllib.error.HTTPError as e:
        sys.exit(f"❌ {e.code}: {e.read().decode()}")
    except urllib.error.URLError as e:
        sys.exit(f"❌ Ollama চলছে না ({e.reason}). `ollama serve` দিন।")
    print(json.loads(out["message"]["content"]))
    sec = out["eval_duration"] / 1e9
    print(f"{out['prompt_eval_count']} token পড়েছে, {out['eval_count']} লিখেছে, {out['eval_count'] / sec:.0f} token/s, খরচ $0")
