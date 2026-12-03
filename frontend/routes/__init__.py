"""
Frontend Web Routes Package.
Exports page routers for auth, teacher administrative workflows, and student assessment flows.
"""

from fastapi import APIRouter

from frontend.routes.auth_routes import router as auth_pages_router
from frontend.routes.controller_routes import router as controller_pages_router
from frontend.routes.institution_routes import router as institution_pages_router
from frontend.routes.student_routes import router as student_pages_router
from frontend.routes.super_admin_routes import router as super_admin_pages_router
from frontend.routes.teacher_routes import router as teacher_pages_router

web_router = APIRouter()
web_router.include_router(auth_pages_router)
web_router.include_router(institution_pages_router)
web_router.include_router(super_admin_pages_router)
web_router.include_router(controller_pages_router)
web_router.include_router(teacher_pages_router)
web_router.include_router(student_pages_router)
