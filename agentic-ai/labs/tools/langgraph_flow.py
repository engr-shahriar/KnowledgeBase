"""LangGraph: লেখো → যাচাই → (দরকারে আবার) → মানুষের অনুমোদন। Checkpoint SQLite-এ।"""
import operator, sys
from typing import Annotated, TypedDict
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

writer = ChatOpenAI(model="gpt-6.2-sol", use_responses_api=True, reasoning={"effort": "low"})
checker = ChatAnthropic(model="claude-opus-5-6", max_tokens=4000)


class State(TypedDict):
    topic: str
    draft: str
    issues: list[str]
    tries: Annotated[int, operator.add]      # নতুন মান যোগ হয়, মুছে যায় না
    approved: bool


def write(s: State):
    fix = "\nCOMPLIANCE_FEEDBACK: " + "; ".join(s["issues"]) if s.get("issues") else ""
    r = writer.invoke([("system", "TASK: WRITE\nছোট বাংলা লেখা দাও।"), ("user", s["topic"] + fix)])
    return {"draft": r.text, "tries": 1}


def check(s: State):
    schema = {"title": "verdict", "type": "object", "additionalProperties": False,
              "required": ["verdict", "issues"],
              "properties": {"verdict": {"type": "string", "enum": ["pass", "fail"]},
                             "issues": {"type": "array", "items": {"type": "string"}}}}
    llm = checker.with_structured_output(schema, method="json_schema")
    v = llm.invoke([("system", "TASK: COMPLIANCE\nনিশ্চিত ফলের দাবি থাকলে fail।"), ("user", s["draft"])])
    return {"issues": v["issues"] if v["verdict"] == "fail" else []}


def next_step(s: State):
    if not s["issues"]:
        return "human"
    return "write" if s["tries"] < 3 else END


def human(s: State):
    answer = interrupt({"draft": s["draft"], "question": "প্রকাশ করব? yes/no"})   # এখানে থেমে যায়
    return {"approved": answer == "yes"}


g = StateGraph(State)
g.add_node("write", write)
g.add_node("check", check)
g.add_node("human", human)
g.add_edge(START, "write")
g.add_edge("write", "check")
g.add_conditional_edges("check", next_step, ["write", "human", END])
g.add_edge("human", END)

if __name__ == "__main__":
    with SqliteSaver.from_conn_string("graph.db") as saver:
        app = g.compile(checkpointer=saver)
        cfg = {"configurable": {"thread_id": sys.argv[1]}, "recursion_limit": 15}
        if len(sys.argv) > 2:                                  # দ্বিতীয়বার: মানুষের উত্তর
            out = app.invoke(Command(resume=sys.argv[2]), cfg)
            print("approved =", out["approved"])
        else:
            out = app.invoke({"topic": "ভেষজ চা", "tries": 0}, cfg)
            print("tries =", out["tries"], "| অপেক্ষা:", out["__interrupt__"][0].value)
