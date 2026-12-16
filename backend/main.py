"""
FastAPI application entry point for the Unified Online Quiz Web Platform.

Configures:
- Lifespan database initialization
- Static file serving (/static)
- CORS middleware
- API route registration (/api/quizzes, /api/questions, /api/auth, /api/sessions)
- Web route registration (SSR Jinja2 templates for auth, teacher, student)
- OpenAPI / Swagger documentation (/docs)
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.api import auth, cbt, institutions, questions, quizzes, sessions, super_admin
from backend.config import validate_production_security
from backend.database import init_db
from backend.middleware.rate_limit import app_rate_limiter
from frontend.routes import web_router

STATIC_DIR = Path(__file__).resolve().parent.parent / "frontend" / "static"

STRICT_CSP_HEADER = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)

# Swagger UI (/docs) & ReDoc (/redoc) load CDN bundles and Swagger's inline initializer;
# keep STRICT_CSP_HEADER enforced everywhere else in the application.
DOCS_CSP_PATHS = frozenset({"/docs", "/docs/oauth2-redirect", "/redoc"})
DOCS_CSP_HEADER = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
    "img-src 'self' data: https://fastapi.tiangolo.com https://cdn.jsdelivr.net https://cdn.redoc.ly; "
    "font-src 'self' data: https://fonts.gstatic.com; "
    "worker-src 'self' blob:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Enforce production security preconditions and initialize database schema on startup."""
    validate_production_security()
    init_db()
    yield


app = FastAPI(
    title="Online Quiz System — Web Platform",
    description="Unified Web Application for Online Quiz Assessment",
    version="3.0.0",
    lifespan=lifespan,
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Automated Rate Limiting (NFR-12), Security / CSP Headers & Cache-Control Middleware (DEF-009, DEF-020)
@app.middleware("http")
async def security_and_cache_middleware(request: Request, call_next):
    """Enforce endpoint rate limits, strict CSP headers, and bfcache/static cache controls."""
    rate_rule = app_rate_limiter.classify_request(request.method, request.url.path)
    if rate_rule is not None:
        bucket, limit = rate_rule
        forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        client_id = forwarded or (request.client.host if request.client else "unknown")
        if not app_rate_limiter.is_allowed(bucket=bucket, client_id=client_id, limit=limit):
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please wait briefly before retrying."},
                headers={"Retry-After": "60"},
            )

    response = await call_next(request)
    csp_policy = DOCS_CSP_HEADER if request.url.path in DOCS_CSP_PATHS else STRICT_CSP_HEADER
    response.headers["Content-Security-Policy"] = csp_policy
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

    if request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    else:
        # Prevent browser bfcache and history cache from storing authenticated views
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response

# Mount static assets
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Register REST API routes
app.include_router(auth.router)
app.include_router(institutions.router)
app.include_router(super_admin.router)
app.include_router(cbt.router)
app.include_router(quizzes.router)
app.include_router(questions.router)
app.include_router(sessions.router)

# Register SSR Web Page routes
app.include_router(web_router)


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Online Quiz System Unified Web Platform",
        "documentation": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
