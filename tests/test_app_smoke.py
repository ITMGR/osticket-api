import asyncio

from app.main import app
from app.routers.health import health_check


def route_paths():
    return {route.path for route in app.routes}


def test_app_metadata():
    assert app.title == "osTicket REST API"
    assert app.docs_url == "/docs"
    assert app.redoc_url == "/redoc"


def test_expected_routes_are_registered():
    paths = route_paths()

    assert "/api/health" in paths
    assert "/api/tickets/" in paths
    assert "/api/tickets/{ticket_id}" in paths
    assert "/api/staff/" in paths
    assert "/api/departments/" in paths
    assert "/api/topics/" in paths
    assert "/api/organizations/" in paths
    assert "/api/sla/" in paths


def test_health_check_reports_database_ok(monkeypatch):
    async def execute_ok(query):
        assert query == "SELECT 1"
        return 1

    monkeypatch.setattr("app.routers.health.database.execute", execute_ok)

    assert asyncio.run(health_check()) == {"status": "ok", "database": True}


def test_health_check_reports_degraded_on_database_error(monkeypatch):
    async def execute_error(query):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr("app.routers.health.database.execute", execute_error)

    assert asyncio.run(health_check()) == {"status": "degraded", "database": False}
