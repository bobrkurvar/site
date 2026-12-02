from fastapi import APIRouter

from .entities import admin_router
from .views import view_router
from .websockets import router as ws_router

main_router = APIRouter()
main_router.include_router(admin_router)
main_router.include_router(view_router)
main_router.include_router(ws_router)