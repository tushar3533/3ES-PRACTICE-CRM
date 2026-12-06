import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.routes import auth, clients, client_services, dashboards, staff, timelogs_xero_hmrc, tools_comms_admin, workflows_tasks, reports_search, parity, xero_integration
from app.services.demo_accounts import ensure_demo_login_accounts

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    if settings.ENVIRONMENT != "test":
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            ensure_demo_login_accounts(db)
        finally:
            db.close()


@app.get("/health", tags=["Health"])
def health_check():
    db_ok = False
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db_ok = True
        db.close()
    except Exception:
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "database": "connected" if db_ok else "unreachable", "app": settings.APP_NAME}


prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(dashboards.router, prefix=prefix)
app.include_router(clients.router, prefix=prefix)
app.include_router(client_services.router, prefix=prefix)
app.include_router(staff.router, prefix=prefix)
app.include_router(workflows_tasks.router, prefix=prefix)
app.include_router(timelogs_xero_hmrc.router, prefix=prefix)
app.include_router(xero_integration.router, prefix=prefix)
app.include_router(tools_comms_admin.router, prefix=prefix)
app.include_router(reports_search.router, prefix=prefix)
app.include_router(parity.router, prefix=prefix)
