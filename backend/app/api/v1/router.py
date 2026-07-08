from fastapi import APIRouter

from app.api.v1 import advisory, auth, budgets, transactions, aa, investments, analytics

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(transactions.router)
api_router.include_router(budgets.router)
api_router.include_router(advisory.router)
api_router.include_router(aa.router)
api_router.include_router(investments.router)
api_router.include_router(analytics.router)
