"""Claude Agent SDK: Claude Code-এর engine নিজের program-এ, সীমিত অনুমতিতে।"""
import asyncio
from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock,
                              create_sdk_mcp_server, query, tool)


@tool("get_order", "একটি order-এর অবস্থা দেয়", {"order_id": str})
async def get_order(args):
    found = {"1001": "shipped, 2 দিনে পৌঁছাবে"}.get(args["order_id"], "পাওয়া যায়নি")
    return {"content": [{"type": "text", "text": found}]}


async def main():
    options = ClaudeAgentOptions(
        model="claude-opus-5-6",
        system_prompt="তুমি দোকানের সহকারী।",
        mcp_servers={"shop": create_sdk_mcp_server("shop", tools=[get_order])},
        tools=[],                                       # file/bash-এর built-in tool বন্ধ
        allowed_tools=["mcp__shop__get_order"],         # শুধু এটা বিনা প্রশ্নে চলবে
        setting_sources=[],                             # কম্পিউটারের CLAUDE.md, settings পড়বে না
        max_turns=6, max_budget_usd=0.20)
    async for m in query(prompt="order 1001 কোথায়?", options=options):
        if isinstance(m, AssistantMessage):
            print("".join(b.text for b in m.content if isinstance(b, TextBlock)))
        elif isinstance(m, ResultMessage):
            print(f"[{m.subtype}] ধাপ={m.num_turns} খরচ=${m.total_cost_usd}")


if __name__ == "__main__":
    asyncio.run(main())
