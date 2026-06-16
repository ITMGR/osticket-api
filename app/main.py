"""
osTicket REST API Proxy — FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import database
from app.routers import tickets, staff, departments, topics, organizations, sla, health

app = FastAPI(
    title="osTicket REST API",
    description="Comprehensive REST API proxy for osTicket — read/write tickets, staff, departments, and more.",
    version="1.0.1",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(tickets.router, prefix="/api/tickets", tags=["tickets"])
app.include_router(staff.router, prefix="/api/staff", tags=["staff"])
app.include_router(departments.router, prefix="/api/departments", tags=["departments"])
app.include_router(topics.router, prefix="/api/topics", tags=["topics"])
app.include_router(organizations.router, prefix="/api/organizations", tags=["organizations"])
app.include_router(sla.router, prefix="/api/sla", tags=["sla"])


@app.on_event("startup")
async def startup():
    await database.connect()


@app.on_event("shutdown")
async def shutdown():
    await database.disconnect()
