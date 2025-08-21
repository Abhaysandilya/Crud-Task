from fastapi import APIRouter
from app.api.v1.endpoints import auth, files, websocket

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(files.router, prefix="/files", tags=["files"])
api_router.include_router(websocket.router, tags=["websocket"])
