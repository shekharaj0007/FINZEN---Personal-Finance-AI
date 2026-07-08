"""
Advisory/LLM Service — conversational financial advisor.

RAG-lite for the scaffold: pulls the user's recent transactions and budgets
straight from Postgres and injects them as context. In production, swap the
context-builder for a pgvector similarity search over embedded transaction
summaries (see infra: DATA LAYER -> Vector DB in the architecture doc) so
the context scales past a few hundred rows.
"""
from anthropic import Anthropic

from app.core.config import get_settings

settings = get_settings()

SYSTEM_PROMPT = """You are FinZen's financial advisor. You answer questions about the
user's own spending using ONLY the transaction/budget context provided below.
Never invent numbers. If the context is insufficient, say so plainly.
Keep answers concise, concrete, and in INR. Do not give regulated investment
advice — frame investment-related answers as general insights, not advice,
unless explicitly told the user has an active SEBI-RIA advisory relationship."""


def build_context(transactions: list[dict], budgets: list[dict]) -> str:
    txn_lines = [
        f"- {t['txn_date']}: ₹{t['amount']} at {t.get('merchant', 'unknown')} ({t.get('category', 'uncategorized')})"
        for t in transactions[:50]
    ]
    budget_lines = [f"- {b['category']}: limit ₹{b['monthly_limit']}" for b in budgets]
    return (
        "Recent transactions:\n" + "\n".join(txn_lines or ["(none)"]) +
        "\n\nActive budgets:\n" + "\n".join(budget_lines or ["(none)"])
    )


def ask_advisor(user_message: str, transactions: list[dict], budgets: list[dict]) -> str:
    if not settings.ANTHROPIC_API_KEY:
        return (
            "Advisor is not configured yet — set ANTHROPIC_API_KEY in your .env to enable "
            "the conversational advisor. (This is a stub response.)"
        )

    client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    context = build_context(transactions, budgets)

    response = client.messages.create(
        model=settings.ADVISOR_MODEL,
        max_tokens=500,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {user_message}"}
        ],
    )
    return "".join(block.text for block in response.content if block.type == "text")
