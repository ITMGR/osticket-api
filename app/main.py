"""
osTicket REST API Proxy — FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import database
from app.routers import (
    tickets,
    staff,
    departments,
    topics,
    organizations,
    sla,
    health,
    ai_agent,
    prompts,
    prompt_editor,
    ai_agent_runner,
)

app = FastAPI(
    title="osTicket REST API",
    description="Comprehensive REST API proxy for osTicket — read/write tickets, staff, departments, and more.",
    version="1.1.0",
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
app.include_router(ai_agent.router, prefix="/api", tags=["ai-agent"])
app.include_router(prompts.router, prefix="/api", tags=["prompts"])
app.include_router(prompt_editor.router, tags=["prompt-editor"])
app.include_router(ai_agent_runner.router, tags=["ai-agent-runner"])


@app.on_event("startup")
async def startup():
    await database.connect()


@app.on_event("shutdown")
async def shutdown():
    await database.disconnect()
