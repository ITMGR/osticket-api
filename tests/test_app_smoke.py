import asyncio

import pytest
from fastapi import HTTPException

from app.main import app
from app.routers.ai_agent import _select_final_output
from app.routers.health import health_check
from app.routers.tickets import _render_html_template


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
    assert "/api/tickets/{ticket_id}/reply-template" in paths
    assert "/api/tickets/{ticket_id}/reply-generic" in paths
    assert "/api/ai-agent" in paths
    assert "/api/prompt-groups" in paths
    assert "/api/prompt-groups/{group_id}" in paths
    assert "/api/prompt-groups/{group_id}/prompts" in paths
    assert "/api/prompts/{prompt_id}" in paths
    assert "/prompt-editor" in paths
    assert "/ai-agent-runner" in paths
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


def test_render_html_template_uses_ticket_and_context_values():
    body = _render_html_template(
        "<p>Hello {{ticket.user_name}}, ticket {{ticket.number}}: {{context.answer}}</p>",
        {"user_name": "Steve", "number": "123456"},
        {"answer": "fixed"},
    )

    assert body == "<p>Hello Steve, ticket 123456: fixed</p>"


def test_render_html_template_escapes_values():
    body = _render_html_template(
        "<p>{{ticket.user_name}}</p>",
        {"user_name": "<script>alert(1)</script>"},
        {},
    )

    assert body == "<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>"


def test_render_html_template_rejects_unknown_values():
    with pytest.raises(HTTPException) as exc:
        _render_html_template("<p>{{context.missing}}</p>", {}, {})

    assert exc.value.status_code == 400


def test_ai_agent_uses_last_step_output_by_default():
    steps = [
        {"prompt_id": 1, "output": "first"},
        {"prompt_id": 2, "output": "second"},
    ]

    assert _select_final_output(steps, None) == "second"


def test_ai_agent_can_select_explicit_final_prompt_output():
    steps = [
        {"prompt_id": 1, "output": "contract check"},
        {"prompt_id": 2, "output": "debug helper"},
    ]

    assert _select_final_output(steps, 1) == "contract check"


def test_ai_agent_rejects_unexecuted_final_prompt():
    with pytest.raises(HTTPException) as exc:
        _select_final_output([{"prompt_id": 1, "output": "first"}], 2)

    assert exc.value.status_code == 400
