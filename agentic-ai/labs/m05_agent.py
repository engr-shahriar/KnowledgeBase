"""Module 05: framework ছাড়া একটি agent loop, যাতে ভেতরে কী হয় দেখা যায় (Claude)।"""
import json, sys
from llm import BASE, LLMError, _key, post
from m05_mcp_server import create_task, get_weather

TOOLS = [
    {"name": "get_weather", "description": get_weather.__doc__, "strict": True,
     "input_schema": {"type": "object", "additionalProperties": False, "required": ["city"],
                      "properties": {"city": {"type": "string", "enum": ["Dhaka", "Chattogram", "Sylhet"]}}}},
    {"name": "create_task", "description": create_task.__doc__, "strict": True,
     "input_schema": {"type": "object", "additionalProperties": False, "required": ["title", "due"],
                      "properties": {"title": {"type": "string"},
                                     "due": {"type": "string", "description": "YYYY-MM-DD"}}}},
]
RUN = {"get_weather": get_weather, "create_task": create_task}
SYSTEM = "তুমি একজন কাজের সহকারী। তথ্য লাগলে tool ব্যবহার করো, আন্দাজ কোরো না।"


def agent(goal, max_steps=6):
    messages = [{"role": "user", "content": goal}]
    for step in range(1, max_steps + 1):
        r = post(f"{BASE['anthropic']}/v1/messages",
                 {"x-api-key": _key("ANTHROPIC_API_KEY"), "anthropic-version": "2026-10-21"},
                 {"model": "claude-opus-5-6", "max_tokens": 8000, "system": SYSTEM,
                  "output_config": {"effort": "medium"}, "tools": TOOLS, "messages": messages})
        if r["stop_reason"] == "end_turn":
            return "".join(b["text"] for b in r["content"] if b["type"] == "text")
        if r["stop_reason"] != "tool_use":
            raise LLMError(f"থামল: {r['stop_reason']}")
        messages.append({"role": "assistant", "content": r["content"]})    # হুবহু, কিছু না বদলে
        results = []
        for call in (b for b in r["content"] if b["type"] == "tool_use"):
            try:
                out, bad = RUN[call["name"]](**call["input"]), False
            except Exception as e:               # error-ও model-কে জানাই, যাতে সে শুধরাতে পারে
                out, bad = {"error": str(e)}, True
            print(f"ধাপ {step}: {call['name']}({call['input']}) → {out}")
            results.append({"type": "tool_result", "tool_use_id": call["id"],
                            "content": json.dumps(out, ensure_ascii=False), "is_error": bad})
        messages.append({"role": "user", "content": results})              # সব ফল এক message-এ
    raise LLMError(f"{max_steps} ধাপেও শেষ হয়নি")


if __name__ == "__main__":
    print(agent(" ".join(sys.argv[1:]) or "ঢাকার আবহাওয়া দেখো, বৃষ্টি হলে ছাতা কেনার একটা task বানাও।"))
