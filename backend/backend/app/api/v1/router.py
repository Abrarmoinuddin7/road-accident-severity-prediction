"""Top-level API v1 router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    analytics,
    auth,
    health,
    hospitals,
    predictions,
    public,
    reports,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(public.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(hospitals.router)
api_v1_router.include_router(predictions.router)
api_v1_router.include_router(reports.router)
api_v1_router.include_router(analytics.router)
api_v1_router.include_router(admin.router)
