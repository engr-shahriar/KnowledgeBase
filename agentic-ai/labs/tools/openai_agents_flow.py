"""OpenAI Agents SDK: tool, handoff, guardrail ও session।"""
import asyncio
from agents import (Agent, GuardrailFunctionOutput, InputGuardrailTripwireTriggered, Runner,
                    SQLiteSession, function_tool, input_guardrail, set_tracing_disabled)

set_tracing_disabled(True)       # true না দিলে trace OpenAI-এর dashboard-এ যায়
ORDERS = {"1001": {"status": "shipped", "eta_days": 2}}


@function_tool
def get_order(order_id: str) -> dict:
    """একটি order-এর অবস্থা দেয়।

    Args:
        order_id: ৪ অঙ্কের order নম্বর
    """
    return ORDERS.get(order_id, {"error": "order not found"})


@input_guardrail
def no_card(ctx, agent, text):
    digits = sum(ch.isdigit() for ch in str(text))
    return GuardrailFunctionOutput(output_info=digits, tripwire_triggered=digits >= 13)


orders = Agent(name="Orders", model="gpt-6.2-sol", tools=[get_order],
               handoff_description="order কোথায়, কবে আসবে",
               instructions="order-এর প্রশ্নের উত্তর দাও। সবসময় get_order ব্যবহার করো।")
triage = Agent(name="Triage", model="gpt-6-luna", handoffs=[orders], input_guardrails=[no_card],
               instructions="প্রশ্ন কোন বিভাগের তা ঠিক করে সেখানে পাঠাও। নিজে উত্তর দিও না।")


async def main():
    session = SQLiteSession("customer-1", "sessions.db")
    r = await Runner.run(triage, "আমার order 1001 কোথায়?", session=session, max_turns=6)
    print(r.last_agent.name, "→", r.final_output)
    try:
        await Runner.run(triage, "আমার card 4111 1111 1111 1111", max_turns=6)
    except InputGuardrailTripwireTriggered:
        print("🛑 guardrail: card নম্বর আটকানো হলো")


asyncio.run(main())
