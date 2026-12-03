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
from fastapi.staticfiles import StaticFiles

from backend.api import auth, cbt, institutions, questions, quizzes, sessions, super_admin
from backend.database import init_db
from frontend.routes import web_router

STATIC_DIR = Path(__file__).resolve().parent.parent / "frontend" / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure database schema is created on startup."""
    init_db()
    yield


app = FastAPI(
    title="Online Quiz System — Web Platform",
    description="Unified Web Application for Online Quiz Assessment",
    version="2.0.0",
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

# Automated Cache-Control for Static Assets (DEF-009) and Dynamic HTML Documents (DEF-020 Prevention)
@app.middleware("http")
async def add_cache_control_headers(request: Request, call_next):
    """
    Ensure static assets are served with revalidation headers (DEF-009)
    and dynamic HTML documents are never stored in browser history cache / bfcache (DEF-020),
    preventing stale authenticated user data from leaking when navigating back after logout.
    """
    response = await call_next(request)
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
