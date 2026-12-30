"""FINN FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.config import get_settings
from app.database import engine
from app.routers import auth, banking, admin, deposits, verification, billflow, assistant, firebase_proxy, smart_transfer, kyc

settings = get_settings()
app = FastAPI(
    title="FINN Online Banking API",
    version="1.0.0",
    description="Educational online banking system. Synthetic data only, not a live banking service.",
    docs_url="/docs" if settings.app_env != "production" else None,
    redoc_url=None,
    openapi_url="/openapi.json" if settings.app_env != "production" else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)

app.include_router(auth.router)
app.include_router(banking.router)
app.include_router(admin.router)
app.include_router(deposits.router)
app.include_router(verification.router)
app.include_router(billflow.router)
app.include_router(assistant.router)
app.include_router(smart_transfer.router)
app.include_router(kyc.router)
app.include_router(firebase_proxy.router)


@app.middleware("http")
async def same_origin_protection(request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path != "/api/kyc/webhook":
        origin = request.headers.get("origin")
        if origin and origin not in settings.cors_origin_list:
            from fastapi.responses import JSONResponse
            return JSONResponse(status_code=403, content={"detail": "Request origin is not permitted"})
    return await call_next(request)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if settings.app_env == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.get("/health", tags=["system"])
def health():
    """Readiness check includes a lightweight database connectivity probe."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "ok", "service": "FINN API", "database": "postgresql"}


@app.get("/")
def root():
    return {"name": "FINN", "message": "Online Banking API", "docs": "/docs"}
