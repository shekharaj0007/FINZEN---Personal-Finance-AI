"""
Analytics/Prediction Service.

- forecast_month_end_balance: simple trend-based projection (swap for
  Prophet/LSTM in production — the interface stays the same).
- detect_anomaly: z-score based outlier flag per category, a reasonable
  MVP stand-in for a trained anomaly-detection model.
"""
from dataclasses import dataclass
from datetime import date
from statistics import mean, pstdev


@dataclass
class ForecastResult:
    projected_month_end_balance: float
    projected_shortfall: float | None
    message: str


def forecast_month_end_balance(
    current_balance: float,
    daily_spend_history: list[float],
    days_remaining_in_month: int,
) -> ForecastResult:
    if not daily_spend_history:
        return ForecastResult(current_balance, None, "Not enough data yet to forecast.")

    avg_daily_spend = mean(daily_spend_history)
    projected_spend = avg_daily_spend * days_remaining_in_month
    projected_balance = current_balance - projected_spend

    shortfall = None
    message = f"Projected balance at month end: ₹{projected_balance:,.0f}."
    if projected_balance < 0:
        shortfall = abs(projected_balance)
        message = (
            f"At this rate, you will be short by ₹{shortfall:,.0f} this month. "
            f"Consider reducing daily spend by ₹{shortfall / max(days_remaining_in_month, 1):,.0f}/day."
        )
    return ForecastResult(projected_balance, shortfall, message)


def detect_anomaly(amount: float, category_history: list[float], z_threshold: float = 2.5) -> bool:
    """Flags a transaction as anomalous if it's a z_threshold-sigma outlier
    versus the user's own historical spend in that category."""
    if len(category_history) < 5:
        return False
    mu = mean(category_history)
    sigma = pstdev(category_history) or 1.0
    z_score = (amount - mu) / sigma
    return z_score > z_threshold


def days_remaining_in_month(today: date | None = None) -> int:
    today = today or date.today()
    if today.month == 12:
        next_month = date(today.year + 1, 1, 1)
    else:
        next_month = date(today.year, today.month + 1, 1)
    return (next_month - today).days
