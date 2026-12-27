"""Module 06: লেখো → চালাও → review → ঠিক করো। সর্বোচ্চ ৩ বার, তারপর মানুষ।

DeepSeek SQL লেখে, SQLite (আসল সত্য) চালিয়ে দেখে, Claude স্বাধীনভাবে review করে।
"""
import json, sqlite3, sys, time
from llm import ask, LLMError

DDL = """CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, amount REAL, status TEXT);"""
ROWS = """INSERT INTO customers VALUES (1,'করিম'),(2,'সালমা'),(3,'রফিক'),(4,'নীলা');
INSERT INTO orders VALUES (1,1,500,'paid'),(2,1,900,'refunded'),(3,2,1200,'paid'),
(4,3,300,'paid'),(5,4,2000,'cancelled'),(6,3,450,'paid');"""
WRITER = f"""TASK: SQL_WRITE
তুমি SQLite বিশেষজ্ঞ। শুধু একটি SELECT লেখো, কোনো ব্যাখ্যা বা ``` নয়।
Schema:
{DDL}
status-এর মান: paid, refunded, cancelled।"""
REVIEWER = """TASK: SQL_REVIEW
তুমি স্বাধীন reviewer। প্রশ্ন, SQL ও ফল দেখে বিচার করো SQL প্রশ্নের অর্থ ঠিকভাবে ধরেছে কি না।
শুধু সত্যিকারের ভুল ধরবে, style নয়।"""
VERDICT = {"type": "object",
           "properties": {"verdict": {"type": "string", "enum": ["pass", "fail"]},
                          "problems": {"type": "array", "items": {"type": "string"}}},
           "required": ["verdict", "problems"], "additionalProperties": False}
MAX_ITER, MAX_COST = 3, 0.05


def open_db():
    """নমুনা data ভরে, তারপর শুধু-পড়া mode-এ আটকে দেয়।"""
    db = sqlite3.connect(":memory:")
    db.executescript(DDL + ROWS)
    db.execute("PRAGMA query_only = ON")
    return db


def run(db, sql):
    """SQL চালায়, ২ সেকেন্ডের বেশি চললে থামায়, সর্বোচ্চ ৫০ row ফেরত দেয়।"""
    if not sql.lstrip().lower().startswith(("select", "with")):
        raise ValueError("শুধু SELECT চালানো যাবে")
    deadline = time.monotonic() + 2
    db.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
    return db.execute(sql).fetchmany(50)


def solve(question):
    db, cost, feedback, seen = open_db(), 0.0, "", set()
    for i in range(1, MAX_ITER + 1):
        w = ask("deepseek", WRITER, f"প্রশ্ন: {question}{feedback}", effort="high")
        cost += w.cost
        sql = w.text.strip().removeprefix("```sql").removesuffix("```").strip().rstrip(";")
        print(f"\n--- ধাপ {i} ---\n{sql}")
        if sql in seen:
            return {"status": "needs_human", "why": "একই SQL আবার এসেছে, আর এগোচ্ছে না", "iterations": i}
        seen.add(sql)
        try:
            rows = run(db, sql)
        except (sqlite3.Error, sqlite3.Warning, ValueError) as e:
            print("❌ database:", e)
            feedback = f"\n\nআগের SQL:\n{sql}\nDatabase error: {e}\nঠিক করো।"
            continue
        r = ask("anthropic", REVIEWER, f"প্রশ্ন: {question}\nSQL: {sql}\nফল: {rows}",
                effort="medium", schema=VERDICT)
        cost += r.cost
        v = r.json()
        if v["verdict"] == "pass":
            return {"status": "ok", "iterations": i, "rows": rows, "cost_usd": round(cost, 6)}
        print("❌ reviewer:", v["problems"])
        feedback = f"\n\nআগের SQL:\n{sql}\nREVIEWER বলেছে: {v['problems']}\nঠিক করো।"
        if cost > MAX_COST:
            return {"status": "needs_human", "why": "বাজেট শেষ", "iterations": i}
    return {"status": "needs_human", "why": f"{MAX_ITER} বারেও হয়নি", "iterations": MAX_ITER}


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "আসল (paid) বিক্রিতে সেরা ৩ জন গ্রাহক কে?"
    try:
        print("\n" + json.dumps(solve(q), ensure_ascii=False))
    except LLMError as e:
        sys.exit(f"❌ {e}")
