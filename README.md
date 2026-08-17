# FinZen — AI-Powered Personal Finance Advisor

Live Deployment at https://finzen-bdl6.onrender.com

Production-ready monorepo for the Indian market: expense tracking, adaptive budgeting, investment insights, and predictive spending — with RBI Account Aggregator integration, ML categorization, and LLM advisory.
# 📸 Application Screenshots

## 📊 Dashboard

![Dashboard](ASSETS/DASHBOARD.png)

---

## 💰 Budget Planner

![Budget Planner](ASSETS/BUDGET%20PLANNER.png)

---

## 💸 Expense Tracker

![Expense Tracker](ASSETS/EXPENSE%20TRACKER.png)

---

## 📈 Personal Investments

![Personal Investments](ASSETS/PERSONAL%20INVESTMENTS.png)

---

## 🤖 AI Financial Advisor

![AI Advisor](ASSETS/AI%20Advisor.png)

---

## Architecture

```
frontend/          Next.js 14 (App Router + Tailwind)
backend/           FastAPI + PostgreSQL + Celery + Redis
ml/                ML training pipeline (transaction categorization)
infra/             Reference K8s manifests
legacy/            Previous Flask + CRA prototypes (archived)
```

## Quick Start (Docker — recommended)

```powershell
copy backend\.env.example backend\.env
docker compose up --build
```

Then seed demo data:

```powershell
curl -X POST http://localhost:8000/seed/demo
```

Open http://localhost:3000 — login with **demo@finzen.app** / **finzen123**

## Quick Start (Local dev)

```powershell
.\scripts\setup.ps1
.\scripts\start.ps1
```

Requires Docker for Postgres + Redis only.

## Features

| Feature | Status |
|---------|--------|
| Auth (JWT signup/login) | ✅ Working |
| Expense tracking + ML categorization | ✅ TF-IDF model + keyword fallback |
| Adaptive budgeting + explainable alerts | ✅ Working |
| Goal-based budgeting | ✅ Working |
| Investment portfolio + tax hints | ✅ Working |
| Spending forecast | ✅ Real balance-based projection |
| Anomaly detection | ✅ Z-score per category |
| AI chat advisor | ✅ Anthropic RAG (or rule-based fallback) |
| Account Aggregator (Setu) | ✅ API flow coded — needs sandbox credentials |
| Multi-tenancy | 🟡 Data model ready, middleware next |

## API

- Swagger UI: http://localhost:8000/docs
- Health: http://localhost:8000/health
- Seed demo: `POST /seed/demo`

Key endpoints:
- `POST /api/v1/auth/signup` · `POST /api/v1/auth/login`
- `GET/POST /api/v1/transactions`
- `GET/POST /api/v1/budgets` · `GET /api/v1/budgets/alerts`
- `GET/POST /api/v1/investments` · `GET /api/v1/investments/insights`
- `GET /api/v1/analytics/summary` · `GET /api/v1/analytics/forecast`
- `POST /api/v1/advisor/chat`
- `POST /api/v1/aa/consent` · `POST /api/v1/aa/consent/{id}/sync`

## Environment

Copy `backend/.env.example` to `backend/.env` and set:

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | JWT signing (change in production!) |
| `DATABASE_URL` | PostgreSQL connection |
| `ANTHROPIC_API_KEY` | LLM advisor |
| `SETU_CLIENT_ID/SECRET` | Account Aggregator sandbox |

## ML Model

```powershell
cd ml/categorization
pip install scikit-learn joblib pandas
python train.py
copy categorizer_model.joblib ..\..\backend\app\ml_models\
```

## PRD

See `FinZen_PRD (1).docx` in project root for the full product requirements document.

## Legacy

Previous prototypes preserved in `legacy/flask-api/` and `legacy/cra-web/`.
