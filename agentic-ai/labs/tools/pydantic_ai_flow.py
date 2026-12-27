"""Pydantic AI: উত্তর একটি Python type; যাচাইয়ে ভুল হলে নিজে থেকে আবার চেষ্টা।"""
from dataclasses import dataclass
from pydantic import BaseModel, Field
from pydantic_ai import Agent, NativeOutput, RunContext, UsageLimits
from pydantic_ai.models.test import TestModel
from pydantic_ai.profiles import ModelProfile


class Reply(BaseModel):
    answer: str = Field(description="গ্রাহকের জন্য উত্তর")
    need_human: bool


@dataclass
class Deps:
    orders: dict


agent = Agent("anthropic:claude-opus-5-6", deps_type=Deps, output_type=NativeOutput(Reply), retries=2,
              defer_model_check=True, instructions="তুমি দোকানের সহকারী। তথ্য না পেলে need_human=true।")


@agent.tool
def get_order(ctx: RunContext[Deps], order_id: str) -> dict:
    """order-এর অবস্থা দেয়।"""
    return ctx.deps.orders.get(order_id, {"error": "not found"})


if __name__ == "__main__":
    deps = Deps(orders={"1001": {"status": "shipped"}})
    fake = TestModel(custom_output_text='{"answer": "পাঠানো হয়েছে", "need_human": false}',
                     profile=ModelProfile(supports_json_schema_output=True))
    with agent.override(model=fake):          # টাকা ছাড়া unit test: কোনো API call নেই
        r = agent.run_sync("order 1001 কোথায়?", deps=deps, usage_limits=UsageLimits(request_limit=5))
        print(type(r.output).__name__, r.output, r.usage)
