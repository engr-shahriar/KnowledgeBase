"""Module 01: সস্তা model খসড়া লেখে, frontier model শেষ review করে।"""
import sys
from llm import ask, LLMError

DRAFT = "TASK: DRAFT\nগ্রাহকের প্রশ্নের একটি ছোট, ভদ্র উত্তর বাংলায় লেখো। না জানা তথ্য বানাবে না।"
REVIEW = ("TASK: REVIEW\nতুমি একজন কড়া সম্পাদক। খসড়ায় ভুল, বানানো তথ্য বা অভদ্র ভাষা আছে কি দেখো। "
          "final-এ সংশোধিত চূড়ান্ত লেখা দাও।")
SCHEMA = {
    "type": "object",
    "properties": {
        "approved": {"type": "boolean"},
        "issues": {"type": "array", "items": {"type": "string"}},
        "final": {"type": "string"},
    },
    "required": ["approved", "issues", "final"],
    "additionalProperties": False,
}
RISKY = ("refund", "ফেরত", "আইন", "মামলা", "hack", "চিকিৎসা")


def route(question):
    """কোন পথে যাবে: rule আগে, কারণ rule ফ্রি এবং সবসময় একই উত্তর দেয়।"""
    return "review" if any(w in question.lower() for w in RISKY) else "draft_only"


def answer(question):
    path = route(question)
    draft = ask("deepseek", DRAFT, question, effort="none")
    cost, ms, final = draft.cost, draft.ms, draft.text
    if path == "review":
        r = ask("anthropic", REVIEW, f"প্রশ্ন: {question}\n\nখসড়া: {draft.text}",
                effort="medium", schema=SCHEMA)
        cost, ms, final = cost + r.cost, ms + r.ms, r.json()["final"]
    return {"path": path, "cost_usd": round(cost, 6), "ms": ms, "final": final}


if __name__ == "__main__":
    questions = sys.argv[1:] or ["আপনাদের দোকান কয়টায় খোলে?", "আমার টাকা ফেরত চাই, না হলে মামলা করব।"]
    for q in questions:
        try:
            print(answer(q))
        except LLMError as e:
            print("❌ মানুষের কাছে পাঠাও:", e)
