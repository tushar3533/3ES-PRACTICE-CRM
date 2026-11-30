from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.database.connection import engine
from app.api.v1.auth import router as auth_router
from app.api.v1.admin import router as admin_router
from app.api.v1.users import router as users_router
from app.api.v1.clients.routes import router as clients_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()

app = FastAPI(
    title="3ES Practice Management CRM",
    description="Accountancy Practice Management API",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(users_router, prefix="/api/v1")
app.include_router(clients_router, prefix="/api/v1")

@app.get("/")
async def root():
    return {"application": "3ES Practice Management CRM", "message": "Backend is running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}
