"""অনুশীলনের নকল AI server: কোনো API key বা টাকা ছাড়াই সব lab চালানোর জন্য।

তিন provider-এর API-র আকৃতি নকল করে, আর তাদের documentation-এর কিছু কড়া নিয়মও
মানায় (ভুল করলে 400)। উত্তরগুলো আগে থেকে লেখা সহজ নিয়মে তৈরি: এটা কোনো AI নয়।

চালানো:  python3 mock_llm.py            # http://localhost:8900
"""
import hashlib, json, math, os, re, sys, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.getenv("MOCK_PORT", "8900"))
OUTBOX = []                    # /slack-এ আসা বার্তা জমা থাকে
LAST = []                      # শেষ ২০টি AI request (GET /last দিয়ে দেখুন কী পাঠালেন)
DELAY = float(os.getenv("MOCK_DELAY", "0"))      # প্রতি উত্তরে এত সেকেন্ড দেরি
FAIL = {"left": 0, "code": 429}   # /admin/fail দিয়ে ইচ্ছাকৃত error
ORDERS = {
    "1001": {"order_id": "1001", "status": "shipped", "eta_days": 2, "total_bdt": 2450},
    "1002": {"order_id": "1002", "status": "processing", "eta_days": 5, "total_bdt": 890},
}
BN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


class Bad(Exception):
    pass


def J(x):
    return json.dumps(x, ensure_ascii=False)


def words(s):
    return {w for w in re.findall(r"[\w\u0980-\u09ff]+", s.lower()) if len(w) > 2}


# ---------- "মগজ": system prompt-এর TASK দেখে উত্তর ----------

def invoice(user):
    t = user.translate(BN)
    def grab(p, d=None):
        m = re.search(p, t, re.I)
        return m.group(1).strip() if m else d
    items = [{"name": n.strip(), "qty": int(q), "unit_price": float(p.replace(",", ""))}
             for n, q, p in re.findall(r"^-\s*(.+?)\s*[x×]\s*(\d+)\s*@\s*([\d,.]+)", t, re.M)]
    total = float(grab(r"(?:মোট|total)\s*[:=]?\s*([\d,.]+)", "0").replace(",", "").rstrip("."))
    messy = "HANDWRITTEN" in t and "VALIDATION ERRORS" not in t
    return J({
        "invoice_no": grab(r"(?:invoice|ইনভয়েস)\s*(?:no|নং)?\s*[:#]?\s*([A-Z]+-\d+)"),
        "vendor": grab(r"(?:vendor|বিক্রেতা)\s*:\s*(.+)"),
        "date": grab(r"(\d{4}-\d\d-\d\d)"),
        "currency": "BDT",
        "items": items,
        "total": f"{total:.0f} টাকা" if messy else total,
    })


def triage(user):
    u = user.lower()
    urgent = any(w in u for w in ("বন্ধ", "down", "জরুরি", "urgent", "hack"))
    cat = ("billing" if any(w in u for w in ("বিল", "টাকা", "refund", "invoice")) else
           "technical" if urgent or any(w in u for w in ("error", "login", "লগইন")) else "general")
    return J({"category": cat, "priority": "high" if urgent else "normal",
              "summary": re.sub(r"<[^>]+>", "", user).strip().split("\n")[0][:80]})


def policy(user):
    q = re.search(r"<question>(.*?)</question>", user, re.S)
    question = q.group(1) if q else user
    best, score = None, 0
    for cid, body in re.findall(r'<source id="([^"]+)">\n?(.*?)\n?</source>', user, re.S):
        for sent in re.split(r"(?<=[।.])\s+", body):
            common = {a for a in words(question) for b in words(sent) if a[:4] == b[:4]}
            if len(common) > score:
                best, score = (cid, sent.strip()), len(common)
    if score < 2:
        return J({"answerable": False, "answer": "", "citations": []})
    return J({"answerable": True, "answer": best[1],
              "citations": [{"source_id": best[0], "quote": best[1]}]})


def sql_write(user):
    if "no such column" in user or "REVIEWER" in user:
        return ("SELECT c.name, SUM(o.amount) AS total FROM orders o JOIN customers c "
                "ON c.id = o.customer_id WHERE o.status = 'paid' "
                "GROUP BY c.id ORDER BY total DESC LIMIT 3")
    return ("SELECT customer_name, SUM(amount) AS total FROM orders "
            "GROUP BY customer_name ORDER BY total DESC LIMIT 3")


def judge(user):
    def tag(n):
        m = re.search(rf"<{n}>(.*?)</{n}>", user, re.S)
        return m.group(1) if m else ""
    want, got = words(tag("expected")), words(tag("actual"))
    ratio = len(want & got) / max(1, len(want))
    return J({"reasoning": f"প্রত্যাশিত শব্দের {ratio:.0%} মিলেছে",
              "verdict": "pass" if ratio >= 0.5 else "fail"})


def brain(system, user):
    m = re.search(r"TASK:\s*(\w+)", system)
    task = m.group(1) if m else ""
    if task == "DRAFT":
        return f"[খসড়া] {user.strip()[:200]}"
    if task == "REVIEW":
        return J({"approved": True, "issues": [], "final": user.replace("[খসড়া]", "").strip()[:300]})
    if task == "INVOICE":
        return invoice(user)
    if task == "TRIAGE":
        return triage(user)
    if task == "ROUTE":
        for route, words in (("order", ("order",)), ("lead", ("দাম", "কিনতে")), ("article", ("লেখা বানাও", "article")), ("policy", ("ছুটি", "ভ্রমণ", "laptop", "নিয়ম", "অফিস"))):
            if any(w in user.lower() for w in words):
                return J({"route": route})
        return J({"route": "human"})
    if task == "POLICY_QA":
        return policy(user)
    if task == "SQL_WRITE":
        return sql_write(user)
    if task == "SQL_REVIEW":
        ok = "'paid'" in user
        return J({"verdict": "pass" if ok else "fail",
                  "problems": [] if ok else ["শুধু paid order গোনা হয়নি"]})
    if task == "JUDGE":
        return judge(user)
    if task == "RESEARCH":
        return J({"facts": [{"claim": f"{user.strip()[:60]} সম্পর্কে একটি তথ্য", "source": "practice-source-1"}]})
    if task == "WRITE":
        fixed = "COMPLIANCE_FEEDBACK" in user
        return ("পণ্যটি অনেকের কাজে লাগতে পারে। সূত্র: practice-source-1।" if fixed
                else "এই পণ্য ১০০% নিশ্চিত ফল দেয়! সূত্র: practice-source-1।")
    if task == "COMPLIANCE":
        bad = "১০০%" in user or "100%" in user
        return J({"verdict": "fail" if bad else "pass",
                  "issues": ["নিশ্চিত ফলের দাবি করা যাবে না"] if bad else []})
    if task == "EMAIL_DRAFT":
        return J({"subject": "আপনার আগ্রহের জন্য ধন্যবাদ",
                  "body": "প্রিয় গ্রাহক,\nআপনার অনুরোধ আমরা পেয়েছি। শিগগিরই বিস্তারিত জানাব।"})
    if "রাজধানী" in user:
        return "ঢাকা"
    return f"(practice উত্তর) আপনি লিখেছেন: {user.strip()[:120]}"


def pick_tool(tools, system, user, results, history=""):
    """agent-এর মতো আচরণ: কোন tool ডাকা দরকার? না লাগলে None।"""
    names = {t["name"].lower(): t["name"] for t in tools}
    def find(part):
        return next((real for low, real in names.items() if part in low), None)
    order, weather, task = find("order"), find("weather"), find("task")
    m = re.search(r"\b(\d{4})\b", user.translate(BN)) or \
        re.search(r"\b(\d{4})\b", history.translate(BN))
    if order and m and not results and re.search("order|অর্ডার|কবে|কোথায়", user, re.I):
        return order, {"order_id": m.group(1)}
    if weather and not results:
        return weather, {"city": "Dhaka"}
    if task and len(results) == (1 if weather else 0):
        if not weather and "task" not in user.lower():
            return None
        return task, {"title": "ঢাকার আবহাওয়া দেখে ছাতা কেনা", "due": "2026-12-31"}
    return None


def after_tools(results):
    last = results[-1]
    m = re.search(r'\\?"status\\?":\s*\\?"(\w+)', last)
    if m and "eta_days" in last:
        eta = re.search(r'eta_days\\?":\s*(\d+)', last).group(1)
        return f"আপনার order-এর অবস্থা: {m.group(1)}। আনুমানিক {eta} দিনে পৌঁছাবে।"
    if "not found" in last.lower() or "error" in last.lower():
        return "দুঃখিত, এই তথ্য খুঁজে পাইনি। একজন মানুষ সহকর্মীকে জানাচ্ছি।"
    return "কাজ শেষ। Tool-এর ফল: " + last[:200]


def flat(content):
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    return "\n".join(c.get("text") or flat(c.get("content")) for c in content
                     if isinstance(c, dict))


def think(system, turns, tools):
    """turns: [(role, text)], role = user|assistant|tool। ফেরত: ("text", str) বা ("tool", name, args)"""
    last_user = max((i for i, t in enumerate(turns) if t[0] == "user"), default=0)
    user = turns[last_user][1] if turns else ""
    history = "\n".join(t[1] for t in turns[:last_user])
    results = [t[1] for t in turns[last_user + 1:]
               if t[0] == "tool" and not t[1].startswith('{"assistant"')]   # handoff-এর ফল বাদ
    if tools:
        call = pick_tool(tools, system, user, results, history)
        if call:
            return ("tool", *call)
        if results:
            return ("text", after_tools(results))
    return ("text", brain(system, user))


# ---------- তিন provider-এর আকৃতি ----------

def tok(s):
    return max(1, len(s) // 3)


def anthropic(h, b):
    if not (h.get("x-api-key") or h.get("authorization")):
        raise Bad("x-api-key header নেই")
    if not h.get("anthropic-version"):
        raise Bad("anthropic-version: header is required")
    if "max_tokens" not in b:
        raise Bad("max_tokens: Field required")
    for p in ("temperature", "top_p", "top_k"):
        if p in b:
            raise Bad(f"{p}: not supported on this model")
    if (b.get("thinking") or {}).get("type") in ("disabled", "enabled"):
        raise Bad("thinking: only adaptive is supported on this model")
    if b["messages"][-1]["role"] == "assistant":
        raise Bad("prefill is not supported on this model")
    turns = []
    for m in b["messages"]:
        blocks = m["content"] if isinstance(m["content"], list) else [{"type": "text", "text": m["content"]}]
        for c in blocks:
            if c["type"] == "tool_result":
                turns.append(("tool", flat(c.get("content"))))
            elif c["type"] == "text":
                turns.append((m["role"], c["text"]))
    r = think(flat(b.get("system")), turns, [t for t in b.get("tools", []) if "name" in t])
    if r[0] == "tool":
        content = [{"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:12], "name": r[1], "input": r[2]}]
    else:
        content = [{"type": "text", "text": r[1]}]
    out = J(content)
    return {"id": "msg_" + uuid.uuid4().hex[:12], "type": "message", "role": "assistant",
            "model": b["model"], "content": content,
            "stop_reason": "tool_use" if r[0] == "tool" else "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": tok(J(b)), "output_tokens": tok(out),
                      "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}


def responses(h, b):
    if not h.get("authorization"):
        raise Bad("Authorization header নেই")
    for p in ("temperature", "top_p"):
        if b.get(p) is not None and str(b["model"]).startswith("gpt-6"):
            raise Bad(f"Unsupported parameter: '{p}' is not supported with this model.")
    items = b["input"] if isinstance(b["input"], list) else [{"role": "user", "content": b["input"]}]
    system, turns = b.get("instructions") or "", []
    for i in items:
        if i.get("type") == "function_call_output":
            turns.append(("tool", flat(i["output"])))
        elif i.get("role") in ("system", "developer"):
            system += "\n" + flat(i["content"])
        elif i.get("role"):
            turns.append((i["role"], flat(i["content"])))
    r = think(system, turns, [t for t in b.get("tools") or [] if t.get("type") == "function"])
    if r[0] == "tool":
        out = {"type": "function_call", "id": "fc_" + uuid.uuid4().hex[:12], "status": "completed",
               "call_id": "call_" + uuid.uuid4().hex[:12], "name": r[1], "arguments": J(r[2])}
    else:
        out = {"type": "message", "id": "msg_" + uuid.uuid4().hex[:12], "role": "assistant", "status": "completed",
               "content": [{"type": "output_text", "text": r[1], "annotations": []}]}
    i, o = tok(J(b)), tok(J(out))
    return {"id": "resp_" + uuid.uuid4().hex[:12], "object": "response", "created_at": int(time.time()),
            "status": "completed", "model": b["model"], "output": [out], "error": None,
            "incomplete_details": None, "parallel_tool_calls": True, "tool_choice": "auto",
            "tools": b.get("tools") or [],
            "usage": {"input_tokens": i, "output_tokens": o, "total_tokens": i + o,
                      "input_tokens_details": {"cached_tokens": 0},
                      "output_tokens_details": {"reasoning_tokens": 0}}}


def chat(h, b):
    if not h.get("authorization"):
        raise Bad("Authorization header নেই")
    deepseek = str(b["model"]).startswith("deepseek")
    fmt = (b.get("response_format") or {}).get("type")
    thinking = (b.get("thinking") or {}).get("type", "enabled") == "enabled" and b.get("reasoning_effort") != "none"
    if deepseek and fmt == "json_schema":
        raise Bad("This response_format type is unavailable now")
    if deepseek and fmt == "json_object" and "json" not in J(b["messages"]).lower():
        raise Bad("Prompt must contain the word 'json' in some form to use 'response_format' of type 'json_object'.")
    if deepseek and thinking and b.get("tools"):
        if b.get("tool_choice") not in (None, "auto", "none"):
            raise Bad("tool_choice required/named is not supported in thinking mode")
        if any(m["role"] == "assistant" and not m.get("reasoning_content") for m in b["messages"]):
            raise Bad("The `reasoning_content` in the thinking mode must be passed back to the API.")
    system, turns = "", []
    for m in b["messages"]:
        if m["role"] in ("system", "developer"):
            system += "\n" + flat(m["content"])
        else:
            turns.append((m["role"], flat(m.get("content"))))
    r = think(system, turns, [t["function"] for t in b.get("tools") or []])
    msg = {"role": "assistant", "content": None if r[0] == "tool" else r[1]}
    if deepseek and thinking:
        msg["reasoning_content"] = "(practice চিন্তা) আগে প্রশ্নটা বুঝি, তারপর উত্তর দিই।"
    if r[0] == "tool":
        msg["tool_calls"] = [{"id": "call_" + uuid.uuid4().hex[:12], "type": "function",
                              "function": {"name": r[1], "arguments": J(r[2])}}]
    i, o = tok(J(b)), tok(J(msg))
    return {"id": "chatcmpl-" + uuid.uuid4().hex[:12], "object": "chat.completion",
            "created": int(time.time()), "model": b["model"],
            "choices": [{"index": 0, "message": msg, "logprobs": None,
                         "finish_reason": "tool_calls" if r[0] == "tool" else "stop"}],
            "usage": {"prompt_tokens": i, "completion_tokens": o, "total_tokens": i + o,
                      "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": i}}


def embeddings(h, b):
    texts = b["input"] if isinstance(b["input"], list) else [b["input"]]
    data = []
    for n, t in enumerate(texts):
        v = [0.0] * 256
        for w in words(t):
            v[int(hashlib.md5(w[:4].encode()).hexdigest(), 16) % 256] += 1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        data.append({"object": "embedding", "index": n, "embedding": [x / norm for x in v]})
    return {"object": "list", "model": b["model"], "data": data,
            "usage": {"prompt_tokens": 1, "total_tokens": 1}}


ROUTES = {"/v1/messages": anthropic, "/v1/responses": responses,
          "/chat/completions": chat, "/v1/chat/completions": chat, "/v1/embeddings": embeddings}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def send(self, code, obj, extra=None):
        body = J(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/shop/orders/"):
            o = ORDERS.get(path.rsplit("/", 1)[1])
            return self.send(200 if o else 404, o or {"error": "order not found"})
        if path == "/slack":
            return self.send(200, OUTBOX)
        if path == "/last":
            return self.send(200, LAST[-20:])
        if path in ("/", "/health"):
            return self.send(200, {"ok": True})
        if path in ("/models", "/v1/models"):
            ids = ["claude-opus-5-6", "gpt-6.2-sol", "gpt-6-luna", "deepseek-flash", "deepseek-v4-pro"]
            return self.send(200, {"object": "list", "data": [{"id": i, "object": "model"} for i in ids]})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?")[0]
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        try:
            b = json.loads(raw or b"{}")
        except ValueError:
            return self.send(400, {"error": {"type": "invalid_request_error", "message": "body valid JSON নয়"}})
        if path == "/slack":
            OUTBOX.append(b)
            return self.send(200, {"ok": True})
        if path == "/admin/fail":
            FAIL.update(left=int(b.get("times", 1)), code=int(b.get("code", 429)))
            return self.send(200, FAIL)
        fn = ROUTES.get(path)
        if not fn:
            return self.send(404, {"error": {"message": f"অচেনা path {path}"}})
        LAST.append({"path": path, "body": b})
        time.sleep(DELAY)
        if FAIL["left"] > 0:
            FAIL["left"] -= 1
            return self.send(FAIL["code"], {"error": {"type": "rate_limit_error", "message": "practice: rate limited"}},
                             {"retry-after": "1"})
        try:
            self.send(200, fn({k.lower(): v for k, v in self.headers.items()}, b))
        except Bad as e:
            self.send(400, {"error": {"type": "invalid_request_error", "message": str(e)}})

    def log_message(self, fmt, *args):
        print("mock", fmt % args, file=sys.stderr, flush=True)


if __name__ == "__main__":
    print(f"Practice AI server: http://localhost:{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
