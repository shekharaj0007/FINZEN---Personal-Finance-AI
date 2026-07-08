"""FinZen AI Engine — data-driven personal finance advisor."""
from datetime import datetime, timedelta
from sqlalchemy import func
from collections import defaultdict
import statistics


def _monthly_expenses(db, Transaction, months=6):
    """Return list of (month_str, expense_total) for last N months."""
    end = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    start = end
    for _ in range(months - 1):
        start = (start - timedelta(days=1)).replace(day=1)

    rows = db.session.query(
        func.strftime('%Y-%m', Transaction.date).label('month'),
        func.sum(Transaction.amount).label('total')
    ).filter(
        Transaction.type == 'expense',
        Transaction.date >= start
    ).group_by(func.strftime('%Y-%m', Transaction.date)).all()

    month_map = {m: float(t) for m, t in rows}
    result = []
    current = start
    while current <= end:
        key = current.strftime('%Y-%m')
        result.append((key, month_map.get(key, 0.0)))
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)
    return result


def _monthly_income(db, Transaction, months=6):
    end = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    start = end
    for _ in range(months - 1):
        start = (start - timedelta(days=1)).replace(day=1)

    rows = db.session.query(
        func.strftime('%Y-%m', Transaction.date).label('month'),
        func.sum(Transaction.amount).label('total')
    ).filter(
        Transaction.type == 'income',
        Transaction.date >= start
    ).group_by(func.strftime('%Y-%m', Transaction.date)).all()

    month_map = {m: float(t) for m, t in rows}
    result = []
    current = start
    while current <= end:
        key = current.strftime('%Y-%m')
        result.append((key, month_map.get(key, 0.0)))
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)
    return result


def linear_forecast(values, periods_ahead=1):
    """Simple linear regression forecast. Returns (predicted, trend, confidence)."""
    if not values:
        return 0.0, 'stable', 0.0
    if len(values) == 1:
        return values[0], 'stable', 0.5

    n = len(values)
    x = list(range(n))
    x_mean = sum(x) / n
    y_mean = sum(values) / n
    num = sum((x[i] - x_mean) * (values[i] - y_mean) for i in range(n))
    den = sum((x[i] - x_mean) ** 2 for i in range(n))
    slope = num / den if den else 0
    intercept = y_mean - slope * x_mean
    predicted = intercept + slope * (n - 1 + periods_ahead)

    if len(values) >= 2:
        pct_change = ((values[-1] - values[0]) / values[0] * 100) if values[0] else 0
        if pct_change > 5:
            trend = 'increasing'
        elif pct_change < -5:
            trend = 'decreasing'
        else:
            trend = 'stable'
    else:
        trend = 'stable'

    if n >= 3:
        residuals = [values[i] - (intercept + slope * i) for i in range(n)]
        std_err = statistics.stdev(residuals) if len(residuals) > 1 else 0
        confidence = max(0.3, min(0.95, 1 - (std_err / (y_mean + 1))))
    else:
        confidence = 0.5

    return max(0, predicted), trend, round(confidence, 2)


def forecast_expenses(db, Transaction):
    monthly = _monthly_expenses(db, Transaction, 6)
    values = [v for _, v in monthly]
    predicted, trend, confidence = linear_forecast(values)

    category_forecast = {}
    now = datetime.utcnow()
    start = now.replace(day=1) - timedelta(days=180)
    cat_rows = db.session.query(
        Transaction.category_id,
        func.sum(Transaction.amount).label('total')
    ).filter(
        Transaction.type == 'expense',
        Transaction.date >= start
    ).group_by(Transaction.category_id).all()

    total_6mo = sum(r.total for r in cat_rows) or 1
    for row in cat_rows:
        share = row.total / total_6mo
        category_forecast[row.category_id] = round(predicted * share, 2)

    return {
        'next_month_expense': round(predicted, 2),
        'trend': trend,
        'confidence': confidence,
        'historical': [{'month': m, 'expense': v} for m, v in monthly],
        'category_forecast': category_forecast,
    }


def forecast_balance(db, Transaction):
    exp_monthly = _monthly_expenses(db, Transaction, 6)
    inc_monthly = _monthly_income(db, Transaction, 6)

    exp_values = [v for _, v in exp_monthly]
    inc_values = [v for _, v in inc_monthly]

    pred_exp, exp_trend, _ = linear_forecast(exp_values)
    pred_inc, inc_trend, _ = linear_forecast(inc_values)

    total_income = db.session.query(func.sum(Transaction.amount)).filter_by(type='income').scalar() or 0
    total_expenses = db.session.query(func.sum(Transaction.amount)).filter_by(type='expense').scalar() or 0
    current_balance = total_income - total_expenses
    predicted_balance = current_balance + (pred_inc - pred_exp)

    if predicted_balance > current_balance:
        trend = 'increasing'
    elif predicted_balance < current_balance:
        trend = 'decreasing'
    else:
        trend = 'stable'

    return {
        'predicted_balance': round(predicted_balance, 2),
        'current_balance': round(current_balance, 2),
        'predicted_income': round(pred_inc, 2),
        'predicted_expense': round(pred_exp, 2),
        'trend': trend,
        'projections': [
            {
                'month': exp_monthly[i][0],
                'income': inc_monthly[i][1] if i < len(inc_monthly) else 0,
                'expense': exp_monthly[i][1],
                'balance': (inc_monthly[i][1] if i < len(inc_monthly) else 0) - exp_monthly[i][1],
            }
            for i in range(len(exp_monthly))
        ],
    }


def budget_suggestions(db, Category, Transaction, Budget):
    """Recommend budgets based on 3-month average spending + 10% buffer."""
    now = datetime.utcnow()
    start = (now.replace(day=1) - timedelta(days=90))

    categories = Category.query.all()
    suggestions = []
    existing = {b.category_id: b for b in Budget.query.all()}

    for cat in categories:
        avg = db.session.query(func.avg(Transaction.amount)).filter(
            Transaction.type == 'expense',
            Transaction.category_id == cat.id,
            Transaction.date >= start
        ).scalar()

        total = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.type == 'expense',
            Transaction.category_id == cat.id,
            Transaction.date >= start
        ).scalar() or 0

        count = db.session.query(func.count(Transaction.id)).filter(
            Transaction.type == 'expense',
            Transaction.category_id == cat.id,
            Transaction.date >= start
        ).scalar() or 0

        if count == 0:
            continue

        monthly_avg = total / 3
        recommended = round(monthly_avg * 1.1, 2)
        current = existing.get(cat.id)

        suggestions.append({
            'category_id': cat.id,
            'category_name': cat.name,
            'recommended_amount': recommended,
            'current_budget': current.amount if current else None,
            'avg_monthly_spent': round(monthly_avg, 2),
            'transaction_count': count,
        })

    suggestions.sort(key=lambda x: x['avg_monthly_spent'], reverse=True)
    return suggestions


def investment_insights(db, Transaction, Investment):
    total_income = db.session.query(func.sum(Transaction.amount)).filter_by(type='income').scalar() or 0
    total_expenses = db.session.query(func.sum(Transaction.amount)).filter_by(type='expense').scalar() or 0
    savings = total_income - total_expenses
    savings_rate = (savings / total_income * 100) if total_income else 0

    monthly_income = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.type == 'income',
        Transaction.date >= datetime.utcnow().replace(day=1)
    ).scalar() or 0

    monthly_expenses = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.type == 'expense',
        Transaction.date >= datetime.utcnow().replace(day=1)
    ).scalar() or 0

    monthly_surplus = monthly_income - monthly_expenses

    investments = Investment.query.all() if Investment else []
    total_invested = sum(i.amount for i in investments)
    total_current = sum(i.current_value or i.amount for i in investments)
    total_returns = total_current - total_invested

    allocation = defaultdict(float)
    for inv in investments:
        allocation[inv.type] += inv.current_value or inv.amount

    insights = []
    recommendations = []

    if savings_rate >= 20:
        insights.append(f'Excellent savings rate of {savings_rate:.1f}%. You\'re on track for financial independence.')
    elif savings_rate >= 10:
        insights.append(f'Good savings rate of {savings_rate:.1f}%. Aim for 20% to accelerate wealth building.')
    elif savings_rate > 0:
        insights.append(f'Savings rate is {savings_rate:.1f}%. Try reducing discretionary spending to reach 10%.')
    else:
        insights.append('You\'re spending more than you earn. Review budgets and cut non-essential expenses.')

    if monthly_surplus > 0:
        sip_amount = round(monthly_surplus * 0.5, 2)
        recommendations.append({
            'type': 'SIP',
            'title': 'Start a Monthly SIP',
            'description': f'Invest ₹{sip_amount:,.0f}/month in index mutual funds for long-term growth.',
            'amount': sip_amount,
            'priority': 'high' if savings_rate < 15 else 'medium',
        })

    if total_invested == 0 and savings > 5000:
        recommendations.append({
            'type': 'emergency_fund',
            'title': 'Build Emergency Fund First',
            'description': f'Keep ₹{min(savings, monthly_expenses * 3):,.0f} in a liquid fund before investing.',
            'amount': min(savings, monthly_expenses * 3),
            'priority': 'high',
        })

    if total_invested > 0:
        roi = (total_returns / total_invested * 100) if total_invested else 0
        insights.append(f'Portfolio value: ₹{total_current:,.0f} ({roi:+.1f}% returns).')

        if 'equity' not in allocation and monthly_surplus > 3000:
            recommendations.append({
                'type': 'diversification',
                'title': 'Diversify into Equity',
                'description': 'Consider 60-70% equity allocation for long-term goals (5+ years).',
                'amount': round(monthly_surplus * 0.3, 2),
                'priority': 'medium',
            })

    if not recommendations and total_invested == 0:
        recommendations.append({
            'type': 'track',
            'title': 'Start Tracking Investments',
            'description': 'Add your existing investments to get personalized portfolio insights.',
            'amount': 0,
            'priority': 'low',
        })

    return {
        'savings_rate': round(savings_rate, 1),
        'monthly_surplus': round(monthly_surplus, 2),
        'total_invested': round(total_invested, 2),
        'total_portfolio_value': round(total_current, 2),
        'total_returns': round(total_returns, 2),
        'allocation': dict(allocation),
        'insights': insights,
        'recommendations': recommendations,
    }


def detect_anomalies(db, Transaction, Category):
    """Flag transactions > 2 standard deviations above category mean."""
    anomalies = []
    categories = Category.query.all()

    for cat in categories:
        amounts = [t.amount for t in cat.transactions if t.type == 'expense']
        if len(amounts) < 3:
            continue
        mean = statistics.mean(amounts)
        stdev = statistics.stdev(amounts)
        threshold = mean + 2 * stdev

        for t in cat.transactions:
            if t.type == 'expense' and t.amount > threshold and t.amount > mean * 1.5:
                anomalies.append({
                    'id': t.id,
                    'amount': t.amount,
                    'category': cat.name,
                    'date': t.date.isoformat(),
                    'description': t.description,
                    'reason': f'₹{t.amount:,.0f} is {((t.amount - mean) / mean * 100):.0f}% above avg for {cat.name} (avg ₹{mean:,.0f})',
                })

    anomalies.sort(key=lambda x: x['amount'], reverse=True)
    return anomalies[:10]


def generate_goal_suggestions(db, Transaction, Budget):
    now = datetime.utcnow()
    start_month = now.replace(day=1)
    monthly_exp = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.type == 'expense', Transaction.date >= start_month
    ).scalar() or 0

    total_income = db.session.query(func.sum(Transaction.amount)).filter_by(type='income').scalar() or 0
    total_expenses = db.session.query(func.sum(Transaction.amount)).filter_by(type='expense').scalar() or 0
    savings = total_income - total_expenses

    goals = []
    if savings < 10000:
        target = 10000 - savings
        months = max(1, int(target / (monthly_exp * 0.1))) if monthly_exp else 3
        goals.append(f'Save ₹{target:,.0f} for emergency fund in {months} months')

    if monthly_exp > 0:
        goals.append(f'Reduce monthly expenses by 10% (save ₹{monthly_exp * 0.1:,.0f}/month)')

    monthly_income = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.type == 'income', Transaction.date >= start_month
    ).scalar() or 0
    if monthly_income > 0:
        sip = round((monthly_income - monthly_exp) * 0.3, 0)
        if sip > 500:
            goals.append(f'Invest ₹{sip:,.0f}/month in mutual funds via SIP')

    over_budget = []
    for b in Budget.query.all():
        spent = sum(t.amount for t in b.category.transactions if t.type == 'expense' and b.start_date <= t.date <= b.end_date)
        if spent > b.amount:
            over_budget.append(b.category.name)
    if over_budget:
        goals.append(f'Cut spending in {", ".join(over_budget)} to stay within budget')

    if not goals:
        goals.append('Maintain current savings rate and review investments quarterly')

    return goals


def smart_categorize(description, categories):
    """Keyword-based categorization with category list matching."""
    desc = description.lower()
    rules = {
        'Transport': ['uber', 'ola', 'taxi', 'metro', 'bus', 'fuel', 'petrol', 'parking', 'rapido'],
        'Food': ['pizza', 'restaurant', 'swiggy', 'zomato', 'cafe', 'food', 'dining', 'lunch', 'dinner'],
        'Shopping': ['amazon', 'flipkart', 'myntra', 'shop', 'mall', 'clothes', 'purchase'],
        'Entertainment': ['netflix', 'spotify', 'movie', 'game', 'subscription', 'prime'],
        'Utilities': ['electricity', 'water', 'gas', 'internet', 'wifi', 'mobile', 'recharge', 'bill'],
        'Healthcare': ['pharmacy', 'doctor', 'hospital', 'medicine', 'health'],
        'Salary': ['salary', 'payroll', 'income', 'freelance', 'payment received'],
        'Rent': ['rent', 'housing', 'maintenance'],
    }

    cat_names = {c.name.lower(): c for c in categories}

    for cat_name, keywords in rules.items():
        if any(kw in desc for kw in keywords):
            for existing in categories:
                if existing.name.lower() == cat_name.lower():
                    return existing.name
            return cat_name

    for cat in categories:
        if cat.name.lower() in desc:
            return cat.name

    return 'Other'


def advisor_summary(db, Transaction, Category, Budget, Investment):
    """Unified advisor payload for the dashboard."""
    insights_data = forecast_expenses(db, Transaction)
    balance_data = forecast_balance(db, Transaction)
    invest_data = investment_insights(db, Transaction, Investment)
    budget_data = budget_suggestions(db, Category, Transaction, Budget)
    anomalies = detect_anomalies(db, Transaction, Category)
    goals = generate_goal_suggestions(db, Transaction, Budget)

    now = datetime.utcnow()
    start_month = now.replace(day=1)
    this_month_exp = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.type == 'expense', Transaction.date >= start_month
    ).scalar() or 0

    tips = []
    if insights_data['trend'] == 'increasing':
        tips.append(f'Spending is trending up. Next month forecast: ₹{insights_data["next_month_expense"]:,.0f}')
    if invest_data['savings_rate'] < 10:
        tips.append('Boost your savings rate — aim for at least 10% of income.')
    if anomalies:
        tips.append(f'{len(anomalies)} unusual transaction(s) detected — review them.')
    if not tips:
        tips.append('Your finances look healthy. Keep tracking!')

    return {
        'tips': tips,
        'spending_forecast': insights_data,
        'balance_forecast': balance_data,
        'investment_insights': invest_data,
        'budget_suggestions': budget_data[:5],
        'anomalies': anomalies[:5],
        'suggested_goals': goals,
        'this_month_spending': round(this_month_exp, 2),
        'category_breakdown': [
            {'name': name, 'amount': round(float(amt), 2)}
            for name, amt in _category_spending(db, Transaction, Category, start_month)
        ],
    }


def _category_spending(db, Transaction, Category, start_month):
    return db.session.query(
        Category.name, func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.type == 'expense', Transaction.date >= start_month
    ).group_by(Category.id).order_by(func.sum(Transaction.amount).desc()).all()


def chat_response(db, Transaction, Category, Budget, Investment, message: str) -> str:
    """Context-aware advisor replies — ordered intents, no generic fallthrough."""
    msg = message.lower().strip()
    now = datetime.utcnow()
    start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    cats = _category_spending(db, Transaction, Category, start_month)
    total_exp = sum(float(c[1]) for c in cats)

    # --- Cut / spend less ---
    if any(k in msg for k in ['spend less', 'reduce', 'cut back', 'cut spending', 'where should i spend', 'spending less', 'save more', 'reduce expense']):
        if not cats:
            return "I don't have expense data yet. Add transactions or load demo data, then ask again."
        lines = []
        for name, amt in cats[:3]:
            pct = float(amt) / total_exp * 100 if total_exp else 0
            cut = float(amt) * 0.15
            lines.append(f"• {name}: ₹{amt:,.0f} ({pct:.0f}%) — cut ~15% to save ₹{cut:,.0f}/mo")
        return (
            f"Here's where to spend less this month (total: ₹{total_exp:,.0f}):\n\n"
            + "\n".join(lines)
            + f"\n\nStart with {cats[0][0]} — it's your biggest category."
        )

    # --- Top / maximum / most spending ---
    if any(k in msg for k in ['maximum', 'most', 'biggest', 'highest', 'top spend', 'top categor', 'where am i spending', 'where i am spending', 'most amount', 'maximum amount']):
        if not cats:
            return "No expenses recorded this month yet."
        lines = [f"{i + 1}. {name} — ₹{float(amt):,.0f}" for i, (name, amt) in enumerate(cats[:5])]
        top_name, top_amt = cats[0]
        pct = float(top_amt) / total_exp * 100 if total_exp else 0
        return (
            "Your top spending categories this month:\n\n"
            + "\n".join(lines)
            + f"\n\n{top_name} is highest — ₹{float(top_amt):,.0f} ({pct:.0f}% of expenses)."
        )

    # --- Category breakdown ---
    if any(k in msg for k in ['breakdown', 'by category', 'categories', 'split', 'distribution']):
        if not cats:
            return "No expense breakdown available yet."
        lines = [f"• {name}: ₹{float(amt):,.0f}" for name, amt in cats]
        return "Monthly spending by category:\n\n" + "\n".join(lines)

    # --- Forecast ---
    if any(k in msg for k in ['forecast', 'predict', 'next month', 'projection', 'future']):
        data = forecast_expenses(db, Transaction)
        return (
            f"Next month expense forecast: ₹{data['next_month_expense']:,.0f} "
            f"({data['trend']}, {data['confidence'] * 100:.0f}% confidence).\n"
            f"Tip: {'Tighten discretionary spending early in the month.' if data['trend'] == 'increasing' else 'Good trend — maintain current habits.'}"
        )

    # --- Investment ---
    if any(k in msg for k in ['invest', 'sip', 'portfolio', 'mutual fund', 'stock']):
        data = investment_insights(db, Transaction, Investment)
        recs = data.get('recommendations', [])
        rec_text = recs[0]['description'] if recs else 'Track your holdings in the Investments tab.'
        return (
            f"Savings rate: {data['savings_rate']}% · Portfolio: ₹{data['total_portfolio_value']:,.0f}\n\n"
            f"Recommendation: {recs[0]['title'] if recs else 'Start investing'} — {rec_text}"
        )

    # --- Budget ---
    if 'budget' in msg:
        budgets = Budget.query.all()
        if not budgets:
            return "No budgets set. Go to Budgets tab or ask me for spending breakdown first."
        over, ok = [], []
        for b in budgets:
            spent = sum(
                t.amount for t in b.category.transactions
                if t.type == 'expense' and b.start_date <= t.date <= b.end_date
            )
            line = f"• {b.category.name}: ₹{spent:,.0f} / ₹{b.amount:,.0f}"
            (over if spent > b.amount else ok).append(line)
        parts = []
        if over:
            parts.append("Over budget:\n" + "\n".join(over))
        if ok:
            parts.append("On track:\n" + "\n".join(ok))
        return "\n\n".join(parts) if parts else "All budgets look good."

    # --- Balance ---
    if any(k in msg for k in ['balance', 'net worth', 'how much do i have', 'total savings']):
        inc = db.session.query(func.sum(Transaction.amount)).filter_by(type='income').scalar() or 0
        exp = db.session.query(func.sum(Transaction.amount)).filter_by(type='expense').scalar() or 0
        return f"Your overall balance is ₹{float(inc) - float(exp):,.0f} (income ₹{float(inc):,.0f}, expenses ₹{float(exp):,.0f})."

    # --- Specific category ---
    for cat in Category.query.all():
        if cat.name.lower() in msg:
            total = db.session.query(func.sum(Transaction.amount)).filter(
                Transaction.type == 'expense',
                Transaction.category_id == cat.id,
                Transaction.date >= start_month,
            ).scalar() or 0
            return f"You spent ₹{float(total):,.0f} on {cat.name} this month."

    # --- Total spend (explicit) ---
    if any(k in msg for k in ['total spend', 'how much did i spend', 'how much have i spent', 'total expense', 'spent in total', 'spending this month']):
        return f"You spent ₹{total_exp:,.0f} in total this month across {len(cats)} categories."

    # --- Tips ---
    if any(k in msg for k in ['tip', 'advice', 'suggest', 'help me']):
        summary = advisor_summary(db, Transaction, Category, Budget, Investment)
        tips = summary.get('tips', [])
        goals = summary.get('suggested_goals', [])
        text = tips[0] if tips else "Keep tracking daily — small habits compound."
        if goals:
            text += f"\n\nGoal idea: {goals[0]}"
        return text

    # --- Large transactions ---
    if any(k in msg for k in ['large transaction', 'unusual', 'anomaly']):
        anomalies = detect_anomalies(db, Transaction, Category)
        if not anomalies:
            return "No unusual transactions detected — your spending looks consistent."
        lines = [f"• ₹{a['amount']:,.0f} on {a['category']}: {a['reason']}" for a in anomalies[:3]]
        return "Unusual transactions flagged:\n\n" + "\n".join(lines)

    return (
        "I can help with:\n"
        "• Where am I spending the most?\n"
        "• Where should I spend less?\n"
        "• Am I over budget?\n"
        "• What's my balance / forecast?\n"
        "• Investment & SIP advice\n\n"
        "Try one of the quick prompts below!"
    )
