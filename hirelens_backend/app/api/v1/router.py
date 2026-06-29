"""
app/api/v1/router.py – Aggregated v1 API router.

All sub-routers are registered here and included into main.py
under the /api/v1 prefix.
"""

from fastapi import APIRouter

from app.api.v1 import jobs, candidates, matching

api_router = APIRouter()

api_router.include_router(jobs.router)
api_router.include_router(candidates.router)
api_router.include_router(matching.router)
