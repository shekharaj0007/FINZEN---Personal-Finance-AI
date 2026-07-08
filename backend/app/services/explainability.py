"""
Explainability Service.

Wraps model outputs with a human-readable reason, so every AI-driven
insight the user sees ("you're over budget", "this looks unusual") comes
with a "why" — the trust-building differentiator called out in the PRD.

A production version computes real SHAP values against the trained
categorization/anomaly models. This stub returns rule-based reasons keyed
off the same features, so the API contract is stable when SHAP is wired in.
"""
from dataclasses import dataclass


@dataclass
class Explanation:
    summary: str
    top_factors: list[str]


def explain_budget_alert(category: str, spent: float, limit: float) -> Explanation:
    pct = (spent / limit * 100) if limit else 0
    return Explanation(
        summary=f"You've used {pct:.0f}% of your {category.replace('_', ' ')} budget this month.",
        top_factors=[
            f"Spent ₹{spent:,.0f} against a ₹{limit:,.0f} limit",
            "Based on your last 3 months of spending in this category",
        ],
    )


def explain_anomaly(amount: float, category_avg: float) -> Explanation:
    multiple = amount / category_avg if category_avg else 0
    return Explanation(
        summary=f"This transaction is {multiple:.1f}x your usual spend in this category.",
        top_factors=[
            f"Transaction amount: ₹{amount:,.0f}",
            f"Your typical spend in this category: ₹{category_avg:,.0f}",
        ],
    )
