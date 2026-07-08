from flask import Flask, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
from models import db, Category, Transaction, Budget, SafeWallet, Investment
import ai_engine
from datetime import datetime, timedelta
import json
import csv
import io
from sqlalchemy import func
import os
try:
    import openai
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', None)
    if OPENAI_API_KEY:
        openai.api_key = OPENAI_API_KEY
except ImportError:
    openai = None
    OPENAI_API_KEY = None

app = Flask(__name__)
CORS(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///finzen.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

@app.before_request
def create_tables():
    db.create_all()

@app.route('/')
def index():
    return send_from_directory('static', 'app.html')

@app.route('/app')
def app_ui():
    return send_from_directory('static', 'app.html')

# Category endpoints
@app.route('/categories', methods=['POST'])
def add_category():
    data = request.get_json()
    name = data.get('name')
    color = data.get('color', '#1976d2')
    icon = data.get('icon', 'category')
    
    if not name:
        return jsonify({'error': 'Category name is required'}), 400
    if Category.query.filter_by(name=name).first():
        return jsonify({'error': 'Category already exists'}), 400
    
    category = Category(name=name, color=color, icon=icon)
    db.session.add(category)
    db.session.commit()
    return jsonify({'id': category.id, 'name': category.name, 'color': category.color, 'icon': category.icon}), 201

@app.route('/categories', methods=['GET'])
def get_categories():
    categories = Category.query.all()
    return jsonify([{
        'id': c.id, 
        'name': c.name, 
        'color': c.color, 
        'icon': c.icon,
        'transaction_count': len(c.transactions)
    } for c in categories])

@app.route('/categories/<int:category_id>', methods=['PUT'])
def update_category(category_id):
    category = Category.query.get(category_id)
    if not category:
        return jsonify({'error': 'Category not found'}), 404
    
    data = request.get_json()
    if 'name' in data:
        if Category.query.filter_by(name=data['name']).first() and Category.query.filter_by(name=data['name']).first().id != category_id:
            return jsonify({'error': 'Category name already exists'}), 400
        category.name = data['name']
    if 'color' in data:
        category.color = data['color']
    if 'icon' in data:
        category.icon = data['icon']
    
    db.session.commit()
    return jsonify({'id': category.id, 'name': category.name, 'color': category.color, 'icon': category.icon})

@app.route('/categories/<int:category_id>', methods=['DELETE'])
def delete_category(category_id):
    category = Category.query.get(category_id)
    if not category:
        return jsonify({'error': 'Category not found'}), 404
    if category.transactions:
        return jsonify({'error': 'Cannot delete category with transactions'}), 400
    db.session.delete(category)
    db.session.commit()
    return jsonify({'message': 'Category deleted'})

# Transaction endpoints
@app.route('/transactions', methods=['POST'])
def add_transaction():
    data = request.get_json()
    amount = data.get('amount')
    type_ = data.get('type')
    category_id = data.get('category_id')
    description = data.get('description', '')
    date = data.get('date')
    
    if not all([amount, type_, category_id]):
        return jsonify({'error': 'amount, type, and category_id are required'}), 400
    
    if date:
        try:
            date = datetime.fromisoformat(date.replace('Z', '+00:00'))
        except:
            date = datetime.utcnow()
    else:
        date = datetime.utcnow()
    
    transaction = Transaction(
        amount=amount, 
        type=type_, 
        category_id=category_id, 
        description=description,
        date=date
    )
    db.session.add(transaction)
    db.session.commit()
    
    return jsonify({
        'id': transaction.id,
        'amount': transaction.amount,
        'type': transaction.type,
        'date': transaction.date.isoformat(),
        'description': transaction.description,
        'category_id': transaction.category_id,
        'category': transaction.category.name
    }), 201

@app.route('/transactions', methods=['GET'])
def get_transactions():
    transactions = Transaction.query.order_by(Transaction.date.desc()).all()
    return jsonify([
        {
            'id': t.id,
            'amount': t.amount,
            'type': t.type,
            'date': t.date.isoformat(),
            'description': t.description,
            'category_id': t.category_id,
            'category': t.category.name,
            'category_color': t.category.color
        } for t in transactions
    ])

@app.route('/transactions/<int:transaction_id>', methods=['PUT'])
def update_transaction(transaction_id):
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return jsonify({'error': 'Transaction not found'}), 404
    
    data = request.get_json()
    if 'amount' in data:
        transaction.amount = data['amount']
    if 'type' in data:
        transaction.type = data['type']
    if 'category_id' in data:
        transaction.category_id = data['category_id']
    if 'description' in data:
        transaction.description = data['description']
    if 'date' in data:
        try:
            transaction.date = datetime.fromisoformat(data['date'].replace('Z', '+00:00'))
        except:
            pass
    
    db.session.commit()
    return jsonify({
        'id': transaction.id,
        'amount': transaction.amount,
        'type': transaction.type,
        'date': transaction.date.isoformat(),
        'description': transaction.description,
        'category_id': transaction.category_id,
        'category': transaction.category.name
    })

@app.route('/transactions/<int:transaction_id>', methods=['DELETE'])
def delete_transaction(transaction_id):
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return jsonify({'error': 'Transaction not found'}), 404
    db.session.delete(transaction)
    db.session.commit()
    return jsonify({'message': 'Transaction deleted'})

# Budget endpoints
@app.route('/budgets', methods=['POST'])
def add_budget():
    data = request.get_json()
    category_id = data.get('category_id')
    amount = data.get('amount')
    period = data.get('period', 'monthly')
    
    if not all([category_id, amount]):
        return jsonify({'error': 'category_id and amount are required'}), 400
    
    # Calculate start and end dates based on period
    now = datetime.utcnow()
    if period == 'weekly':
        start_date = now - timedelta(days=now.weekday())
        end_date = start_date + timedelta(days=6)
    elif period == 'monthly':
        start_date = now.replace(day=1)
        if now.month == 12:
            end_date = now.replace(year=now.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            end_date = now.replace(month=now.month + 1, day=1) - timedelta(days=1)
    else:  # yearly
        start_date = now.replace(month=1, day=1)
        end_date = now.replace(month=12, day=31)
    
    budget = Budget(
        category_id=category_id,
        amount=amount,
        period=period,
        start_date=start_date,
        end_date=end_date
    )
    db.session.add(budget)
    db.session.commit()
    
    return jsonify({
        'id': budget.id,
        'category_id': budget.category_id,
        'amount': budget.amount,
        'period': budget.period,
        'start_date': budget.start_date.isoformat(),
        'end_date': budget.end_date.isoformat()
    }), 201

@app.route('/budgets', methods=['GET'])
def get_budgets():
    budgets = Budget.query.all()
    return jsonify([{
        'id': b.id,
        'category_id': b.category_id,
        'category_name': b.category.name,
        'amount': b.amount,
        'period': b.period,
        'start_date': b.start_date.isoformat(),
        'end_date': b.end_date.isoformat(),
        'spent': sum(t.amount for t in b.category.transactions if t.type == 'expense' and b.start_date <= t.date <= b.end_date)
    } for b in budgets])

@app.route('/budgets/<int:budget_id>', methods=['DELETE'])
def delete_budget(budget_id):
    budget = Budget.query.get(budget_id)
    if not budget:
        return jsonify({'error': 'Budget not found'}), 404
    db.session.delete(budget)
    db.session.commit()
    return jsonify({'message': 'Budget deleted'})

# Analytics endpoints
@app.route('/analytics/summary')
def get_summary():
    total_income = db.session.query(func.sum(Transaction.amount)).filter_by(type='income').scalar() or 0
    total_expenses = db.session.query(func.sum(Transaction.amount)).filter_by(type='expense').scalar() or 0
    balance = total_income - total_expenses
    
    # Monthly breakdown
    current_month = datetime.utcnow().replace(day=1)
    monthly_income = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.type == 'income',
        Transaction.date >= current_month
    ).scalar() or 0
    monthly_expenses = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.type == 'expense',
        Transaction.date >= current_month
    ).scalar() or 0
    
    return jsonify({
        'total_income': total_income,
        'total_expenses': total_expenses,
        'balance': balance,
        'monthly_income': monthly_income,
        'monthly_expenses': monthly_expenses,
        'monthly_balance': monthly_income - monthly_expenses
    })

@app.route('/analytics/category-breakdown')
def get_category_breakdown():
    # Get expenses and income by category for all time
    category_data = db.session.query(
        Category.name,
        Category.color,
        Transaction.type,
        func.sum(Transaction.amount).label('total')
    ).join(Transaction).group_by(Category.id, Transaction.type).all()

    return jsonify([
        {
            'category': name,
            'color': color,
            'type': type_,
            'amount': float(total)
        } for name, color, type_, total in category_data
    ])

@app.route('/analytics/trends')
def get_trends():
    # Get last 6 months of data
    end_date = datetime.utcnow().replace(day=1)
    start_date = (end_date - timedelta(days=180)).replace(day=1)

    # Get all months in range
    months = []
    current = start_date
    while current <= end_date:
        months.append(current.strftime('%Y-%m'))
        if current.month == 12:
            current = current.replace(year=current.year+1, month=1)
        else:
            current = current.replace(month=current.month+1)

    # Query sums by month and type
    monthly_data = db.session.query(
        func.strftime('%Y-%m', Transaction.date).label('month'),
        func.sum(Transaction.amount).label('amount'),
        Transaction.type
    ).filter(
        Transaction.date >= start_date
    ).group_by(
        func.strftime('%Y-%m', Transaction.date),
        Transaction.type
    ).all()

    trends = {m: {'income': 0, 'expense': 0} for m in months}
    for month, amount, type_ in monthly_data:
        if month in trends:
            trends[month][type_] = float(amount)

    # --- Add per-category monthly expenses for top 3 categories ---
    # Find top 3 categories overall
    top_cats = db.session.query(
        Category.name, func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.type == 'expense',
        Transaction.date >= start_date
    ).group_by(Category.id).order_by(func.sum(Transaction.amount).desc()).limit(3).all()
    top_cat_names = [c[0] for c in top_cats]
    # Query per-category per-month
    cat_month_data = db.session.query(
        func.strftime('%Y-%m', Transaction.date).label('month'),
        Category.name,
        func.sum(Transaction.amount).label('total')
    ).join(Category).filter(
        Transaction.type == 'expense',
        Transaction.date >= start_date,
        Category.name.in_(top_cat_names)
    ).group_by(
        func.strftime('%Y-%m', Transaction.date),
        Category.id
    ).all()
    # Add to trends
    for m in months:
        trends[m]['category_expenses'] = {cat: 0 for cat in top_cat_names}
    for month, cat, total in cat_month_data:
        if month in trends and cat in top_cat_names:
            trends[month]['category_expenses'][cat] = float(total)

    return jsonify([
        {
            'month': month,
            'income': data['income'],
            'expense': data['expense'],
            'balance': data['income'] - data['expense'],
            'category_expenses': data['category_expenses']
        } for month, data in sorted(trends.items())
    ])

# Export endpoints
@app.route('/export/transactions')
def export_transactions():
    transactions = Transaction.query.order_by(Transaction.date.desc()).all()
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Type', 'Category', 'Description', 'Amount'])
    
    for t in transactions:
        writer.writerow([
            t.date.strftime('%Y-%m-%d'),
            t.type.title(),
            t.category.name,
            t.description,
            t.amount
        ])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'finzen_transactions_{datetime.utcnow().strftime("%Y%m%d")}.csv'
    )

@app.route('/export/json')
def export_json():
    transactions = Transaction.query.order_by(Transaction.date.desc()).all()
    categories = Category.query.all()
    
    data = {
        'export_date': datetime.utcnow().isoformat(),
        'categories': [{
            'id': c.id,
            'name': c.name,
            'color': c.color,
            'icon': c.icon
        } for c in categories],
        'transactions': [{
            'id': t.id,
            'amount': t.amount,
            'type': t.type,
            'date': t.date.isoformat(),
            'description': t.description,
            'category_id': t.category_id
        } for t in transactions]
    }
    
    return jsonify(data)

# --- AI Endpoints ---
@app.route('/ai/insights')
def ai_insights():
    now = datetime.utcnow()
    start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    # Spending trend
    last_month = (start_month - timedelta(days=1)).replace(day=1)
    this_month_exp = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.type == 'expense', Transaction.date >= start_month
    ).scalar() or 0
    last_month_exp = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.type == 'expense', Transaction.date >= last_month, Transaction.date < start_month
    ).scalar() or 0
    trend = 'increased' if this_month_exp > last_month_exp else 'decreased'
    trend_pct = 0
    if last_month_exp > 0:
        trend_pct = abs(this_month_exp - last_month_exp) / last_month_exp * 100
    # Top categories
    cat_data = db.session.query(
        Category.name, func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.type == 'expense', Transaction.date >= start_month
    ).group_by(Category.id).order_by(func.sum(Transaction.amount).desc()).all()
    top_categories = [c[0] for c in cat_data[:3]]
    # Budget status
    budgets = Budget.query.all()
    over = []
    for b in budgets:
        spent = sum(t.amount for t in b.category.transactions if t.type == 'expense' and b.start_date <= t.date <= b.end_date)
        if spent > b.amount:
            over.append(b.category.name)
    # Savings progress
    total_income = db.session.query(func.sum(Transaction.amount)).filter_by(type='income').scalar() or 0
    total_expenses = db.session.query(func.sum(Transaction.amount)).filter_by(type='expense').scalar() or 0
    savings = total_income - total_expenses
    tips = []
    if trend_pct > 10:
        tips.append(f"Your spending has {trend} by {trend_pct:.1f}% compared to last month.")
    if over:
        tips.append(f"You are over budget in: {', '.join(over)}. Consider adjusting your spending.")
    if savings > 0:
        tips.append(f"Great job! You have saved ₹{savings:.2f} so far.")
    if not tips:
        tips.append("You're on track! Keep monitoring your spending for more insights.")
    return jsonify({
        'tips': tips,
        'top_categories': top_categories
    })

@app.route('/ai/budget-suggestion')
def ai_budget_suggestion():
    suggestions = ai_engine.budget_suggestions(db, Category, Transaction, Budget)
    return jsonify({'suggestions': suggestions})

@app.route('/ai/categorize', methods=['POST'])
def ai_categorize():
    desc = request.json.get('description', '')
    categories = Category.query.all()
    category = ai_engine.smart_categorize(desc, categories)
    matched = next((c for c in categories if c.name == category), None)
    return jsonify({
        'category': category,
        'category_id': matched.id if matched else None,
        'confidence': 0.85 if matched else 0.5
    })

@app.route('/ai/forecast-expenses')
def ai_forecast_expenses():
    return jsonify(ai_engine.forecast_expenses(db, Transaction))

@app.route('/ai/forecast-balance')
def ai_forecast_balance():
    return jsonify(ai_engine.forecast_balance(db, Transaction))

@app.route('/ai/investment-insights')
def ai_investment_insights():
    return jsonify(ai_engine.investment_insights(db, Transaction, Investment))

@app.route('/ai/advisor')
def ai_advisor_dashboard():
    return jsonify(ai_engine.advisor_summary(db, Transaction, Category, Budget, Investment))

@app.route('/ai/chat', methods=['POST'])
def ai_chat():
    user_message = request.json.get('message', '')
    if not user_message.strip():
        return jsonify({'response': 'Ask me anything about your spending, budgets, or investments.'})

    # Optional OpenAI — skip if no key
    if openai and OPENAI_API_KEY:
        try:
            now = datetime.utcnow()
            start_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            txs = Transaction.query.order_by(Transaction.date.desc()).limit(15).all()
            cat_rows = ai_engine._category_spending(db, Transaction, Category, start_month)
            cat_lines = ', '.join(f"{n}: ₹{a:,.0f}" for n, a in cat_rows[:5])
            tx_lines = '\n'.join([
                f"{t.date.strftime('%Y-%m-%d')}: {t.type} ₹{t.amount} {t.category.name}" for t in txs
            ])
            prompt = (
                "You are FinZen, a personal finance advisor for India. Be specific, use ₹ amounts.\n"
                f"Category spending this month: {cat_lines}\n"
                f"Recent transactions:\n{tx_lines}\n"
                f"User question: {user_message}\n"
                "Give actionable advice in 2-4 short paragraphs."
            )
            response = openai.ChatCompletion.create(
                model='gpt-3.5-turbo',
                messages=[{'role': 'system', 'content': prompt}],
            )
            return jsonify({'response': response['choices'][0]['message']['content']})
        except Exception:
            pass

    return jsonify({'response': ai_engine.chat_response(db, Transaction, Category, Budget, Investment, user_message)})

@app.route('/ai/anomaly-detection')
def ai_anomaly_detection():
    anomalies = ai_engine.detect_anomalies(db, Transaction, Category)
    return jsonify({'anomalies': anomalies})

@app.route('/ai/goal-suggestion')
def ai_goal_suggestion():
    goals = ai_engine.generate_goal_suggestions(db, Transaction, Budget)
    return jsonify({'suggested_goals': goals})

@app.route('/ai/progress-feedback')
def ai_progress_feedback():
    data = ai_engine.investment_insights(db, Transaction, Investment)
    rate = data['savings_rate']
    if rate >= 20:
        msg = f'Outstanding! You saved {rate:.0f}% of your income. You\'re building real wealth.'
    elif rate >= 10:
        msg = f'Great job! You saved {rate:.0f}% of your income this month. Keep it up!'
    elif rate > 0:
        msg = f'You saved {rate:.0f}% of income. Try pushing toward 10% next month.'
    else:
        msg = 'Focus on reducing expenses this month. Small changes add up fast.'
    return jsonify({'message': msg, 'savings_rate': rate})

# Investment endpoints
@app.route('/investments', methods=['GET'])
def get_investments():
    investments = Investment.query.order_by(Investment.purchase_date.desc()).all()
    return jsonify([{
        'id': i.id,
        'name': i.name,
        'type': i.type,
        'amount': i.amount,
        'current_value': i.current_value or i.amount,
        'returns': (i.current_value or i.amount) - i.amount,
        'returns_pct': (((i.current_value or i.amount) - i.amount) / i.amount * 100) if i.amount else 0,
        'purchase_date': i.purchase_date.isoformat(),
        'notes': i.notes,
    } for i in investments])

@app.route('/investments', methods=['POST'])
def add_investment():
    data = request.get_json()
    name = data.get('name')
    type_ = data.get('type', 'mutual_fund')
    amount = data.get('amount')
    if not all([name, amount]):
        return jsonify({'error': 'name and amount are required'}), 400
    inv = Investment(
        name=name,
        type=type_,
        amount=amount,
        current_value=data.get('current_value', amount),
        notes=data.get('notes', ''),
    )
    if data.get('purchase_date'):
        try:
            inv.purchase_date = datetime.fromisoformat(data['purchase_date'].replace('Z', '+00:00'))
        except ValueError:
            pass
    db.session.add(inv)
    db.session.commit()
    return jsonify({'id': inv.id, 'name': inv.name, 'amount': inv.amount}), 201

@app.route('/investments/<int:inv_id>', methods=['PUT'])
def update_investment(inv_id):
    inv = Investment.query.get(inv_id)
    if not inv:
        return jsonify({'error': 'Investment not found'}), 404
    data = request.get_json()
    for field in ('name', 'type', 'amount', 'current_value', 'notes'):
        if field in data:
            setattr(inv, field, data[field])
    db.session.commit()
    return jsonify({'id': inv.id, 'name': inv.name})

@app.route('/investments/<int:inv_id>', methods=['DELETE'])
def delete_investment(inv_id):
    inv = Investment.query.get(inv_id)
    if not inv:
        return jsonify({'error': 'Investment not found'}), 404
    db.session.delete(inv)
    db.session.commit()
    return jsonify({'message': 'Investment deleted'})

@app.route('/seed/demo', methods=['POST'])
def seed_demo_data():
    """Seed demo data for showcasing AI advisor."""
    if Transaction.query.count() > 0:
        return jsonify({'message': 'Data already exists. Clear DB first.'}), 400

    cats = [
        Category(name='Salary', color='#4caf50', icon='payments'),
        Category(name='Food', color='#ff9800', icon='restaurant'),
        Category(name='Transport', color='#2196f3', icon='directions_car'),
        Category(name='Shopping', color='#e91e63', icon='shopping_bag'),
        Category(name='Entertainment', color='#9c27b0', icon='movie'),
        Category(name='Utilities', color='#607d8b', icon='bolt'),
    ]
    for c in cats:
        db.session.add(c)
    db.session.commit()

    cat_map = {c.name: c.id for c in Category.query.all()}
    now = datetime.utcnow()

    demo_txs = []
    for m in range(6):
        month_start = (now.replace(day=1) - timedelta(days=30 * m)).replace(day=1)
        demo_txs.append(Transaction(amount=75000, type='income', category_id=cat_map['Salary'],
                                     description='Monthly salary', date=month_start))
        demo_txs.append(Transaction(amount=8000 + m * 200, type='expense', category_id=cat_map['Food'],
                                     description='Groceries & dining', date=month_start + timedelta(days=5)))
        demo_txs.append(Transaction(amount=3000, type='expense', category_id=cat_map['Transport'],
                                     description='Commute & fuel', date=month_start + timedelta(days=10)))
        demo_txs.append(Transaction(amount=5000 + m * 500, type='expense', category_id=cat_map['Shopping'],
                                     description='Online shopping', date=month_start + timedelta(days=15)))
        demo_txs.append(Transaction(amount=1500, type='expense', category_id=cat_map['Entertainment'],
                                     description='Subscriptions', date=month_start + timedelta(days=20)))
        demo_txs.append(Transaction(amount=2500, type='expense', category_id=cat_map['Utilities'],
                                     description='Bills', date=month_start + timedelta(days=25)))

    for t in demo_txs:
        db.session.add(t)

    month_start = now.replace(day=1)
    if now.month == 12:
        month_end = now.replace(year=now.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        month_end = now.replace(month=now.month + 1, day=1) - timedelta(days=1)

    for cat_name in ['Food', 'Transport', 'Shopping']:
        b = Budget(category_id=cat_map[cat_name], amount=10000 if cat_name == 'Food' else 5000,
                   period='monthly', start_date=month_start, end_date=month_end)
        db.session.add(b)

    db.session.add(Investment(name='Nifty 50 Index Fund', type='mutual_fund', amount=50000, current_value=58000))
    db.session.add(Investment(name='PPF Account', type='debt', amount=100000, current_value=112000))
    db.session.commit()
    return jsonify({'message': 'Demo data seeded successfully', 'transactions': len(demo_txs)})

@app.route('/safe-wallet/balance')
def get_safe_wallet_balance():
    wallet = SafeWallet.query.first()
    if not wallet:
        wallet = SafeWallet(balance=0)
        db.session.add(wallet)
        db.session.commit()
    return jsonify({'balance': wallet.balance})

@app.route('/safe-wallet/transfer', methods=['POST'])
def transfer_to_safe_wallet():
    # Move up to 20% of available balance to Safe Wallet, only once, max 10,000
    wallet = SafeWallet.query.first()
    if not wallet:
        wallet = SafeWallet(balance=0)
        db.session.add(wallet)
    # Calculate available balance (not already in Safe Wallet)
    total_income = db.session.query(func.sum(Transaction.amount)).filter_by(type='income').scalar() or 0
    total_expenses = db.session.query(func.sum(Transaction.amount)).filter_by(type='expense').scalar() or 0
    available_balance = total_income - total_expenses - wallet.balance
    if available_balance <= 0:
        return jsonify({'message': 'No funds to transfer.'}), 400
    # Only allow one transfer ever (or per month, if you want to reset monthly)
    if wallet.balance > 0:
        return jsonify({'message': 'Safe Wallet transfer already done.'}), 400
    amount = min(available_balance * 0.20, 10000 - wallet.balance)
    if amount <= 0:
        return jsonify({'message': 'No funds to transfer.'}), 400
    wallet.balance += amount
    wallet.last_transfer_date = datetime.utcnow()
    # Deduct from savings only, not from expenses or balance. Mark as emergency transaction.
    safe_wallet_category = Category.query.filter_by(name='Safe Wallet').first()
    if not safe_wallet_category:
        safe_wallet_category = Category(name='Safe Wallet', color='#43cea2', icon='savings')
        db.session.add(safe_wallet_category)
        db.session.commit()
    transaction = Transaction(
        amount=amount,
        type='emergency',
        category_id=safe_wallet_category.id,
        description='Safe Wallet Transfer',
        date=datetime.utcnow()
    )
    db.session.add(transaction)
    db.session.commit()
    return jsonify({'message': f'Transferred ₹{amount:.2f} to Safe Wallet.', 'balance': wallet.balance})

@app.route('/safe-wallet/use', methods=['POST'])
def use_safe_wallet():
    # Use Safe Wallet to cover over-budget amount
    wallet = SafeWallet.query.first()
    if not wallet or wallet.balance <= 0:
        return jsonify({'message': 'Safe Wallet is empty.'}), 400
    # Calculate over-budget amount
    budgets = Budget.query.all()
    over_amount = 0
    for b in budgets:
        spent = sum(t.amount for t in b.category.transactions if t.type == 'expense' and b.start_date <= t.date <= b.end_date)
        if spent > b.amount:
            over_amount += spent - b.amount
    if over_amount <= 0:
        return jsonify({'message': 'You are not over budget.'}), 400
    used = min(wallet.balance, over_amount)
    wallet.balance -= used
    # Record as emergency transaction (negative amount)
    safe_wallet_category = Category.query.filter_by(name='Safe Wallet').first()
    if not safe_wallet_category:
        safe_wallet_category = Category(name='Safe Wallet', color='#43cea2', icon='savings')
        db.session.add(safe_wallet_category)
        db.session.commit()
    transaction = Transaction(
        amount=-used,
        type='emergency',
        category_id=safe_wallet_category.id,
        description='Safe Wallet Used (returned to savings)',
        date=datetime.utcnow()
    )
    db.session.add(transaction)
    db.session.commit()
    return jsonify({'message': f'Used ₹{used:.2f} from Safe Wallet to cover over-budget expenses.', 'balance': wallet.balance})

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5001))
    print(f'FinZen running at http://127.0.0.1:{port}/')
    app.run(host='127.0.0.1', port=port, debug=False) 