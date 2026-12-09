from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.coaching import router as coaching_router
from app.api.v1.coding import router as coding_router
from app.api.v1.health import router as health_router
from app.api.v1.interviews import router as interviews_router
from app.api.v1.rag import router as rag_router
from app.api.v1.voice import router as voice_router

v1_router = APIRouter(prefix="/v1")

# Register V1 Sub-routers
v1_router.include_router(health_router)
v1_router.include_router(auth_router)
v1_router.include_router(interviews_router)
v1_router.include_router(rag_router)
v1_router.include_router(coding_router)
v1_router.include_router(voice_router)
v1_router.include_router(coaching_router)


