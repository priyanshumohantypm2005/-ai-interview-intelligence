from fastapi import APIRouter

from app.api.v1.router import v1_router

api_router = APIRouter(prefix="/api")

# Include versioned API routers
api_router.include_router(v1_router)
