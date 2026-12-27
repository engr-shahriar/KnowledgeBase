"""Langfuse: প্রতিটি ধাপের সময়, token ও খরচ দেখা। LANGFUSE_* env না থাকলে কিছু পাঠায় না।"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from langfuse import get_client, observe
import llm

lf = get_client()


@observe(as_type="generation", capture_input=False, capture_output=False)   # গ্রাহকের লেখা log-এ যাবে না
def ask(provider, system, user, **kw):
    r = llm.ask(provider, system, user, **kw)
    lf.update_current_generation(model=r.model, cost_details={"total": r.cost},
                                 usage_details={"input": r.input_tokens, "output": r.output_tokens})
    return r


@observe(name="answer-customer")
def answer(q):
    draft = ask("deepseek", "TASK: DRAFT", q)
    return draft.text


if __name__ == "__main__":
    print(answer("দোকান কয়টায় খোলে?"))
    lf.flush()          # ছোট script শেষ হওয়ার আগে জমে থাকা trace পাঠিয়ে দেয়
