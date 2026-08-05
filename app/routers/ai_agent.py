"""
AI-Agent entrypoint for ticket-aware actions.
"""

from typing import Any, Mapping

import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import verify_api_key
from app.core.config import settings
from app.core.database import database
from app.routers.tickets import (
    TICKET_QUERY,
    THREAD_QUERY,
    _insert_ticket_response,
    _mark_ticket_answered,
    _row_to_thread_entry,
    _row_to_ticket,
)
from app.routers.prompts import ensure_prompt_tables
from app.schemas.ai_agent import AIAgentTicketRequest, AIAgentTicketResponse

router = APIRouter()


def _format_ticket_context(ticket: Mapping[str, Any], thread_entries: list[dict]) -> str:
    lines = [
        "Ticket:",
        f"- id: {ticket.get('ticket_id')}",
        f"- number: {ticket.get('number')}",
        f"- subject: {ticket.get('subject')}",
        f"- requester: {ticket.get('user_name')} <{ticket.get('user_email')}>",
        f"- status_id: {ticket.get('status_id')}",
        "",
        "Thread entries, oldest first:",
    ]

    for entry in thread_entries:
        body = (entry.get("body") or "").strip()
        if len(body) > 2500:
            body = body[:2500] + "\n[truncated]"
        lines.extend(
            [
                f"- entry_id: {entry.get('id')}",
                f"  type: {entry.get('type')}",
                f"  poster: {entry.get('poster')}",
                f"  title: {entry.get('title')}",
                f"  body: {body}",
            ]
        )

    context = "\n".join(lines)
    if len(context) > 16000:
        context = context[-16000:]
    return context


def _extract_openai_text(response_json: Mapping[str, Any]) -> str:
    output_text = response_json.get("output_text")
    if isinstance(output_text, str) and output_text.strip():
        return output_text.strip()

    parts = []
    for item in response_json.get("output", []):
        for content in item.get("content", []):
            text = content.get("text")
            if isinstance(text, str):
                parts.append(text)

    return "\n".join(parts).strip()


async def _call_openai_agent(ticket: Mapping[str, Any], thread_entries: list[dict], instruction: str | None) -> str:
    api_key = settings.effective_openai_api_key
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OpenAI API key is not configured",
        )

    default_instruction = (
        "You are an IT helpdesk agent. Read the ticket and thread history. "
        "Write a concise, helpful public reply in Slovak. "
        "Return only safe HTML body content using p, ul, li, strong, em, br. "
        "Do not include scripts, styles, markdown fences, or a full HTML document."
    )
    prompt = (
        f"{instruction or default_instruction}\n\n"
        f"{_format_ticket_context(ticket, thread_entries)}"
    )

    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                f"{settings.openai_base_url.rstrip('/')}/responses",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.openai_model,
                    "input": prompt,
                },
            )
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        detail: dict[str, Any] = {"status_code": exc.response.status_code}
        try:
            error = exc.response.json().get("error", {})
        except ValueError:
            error = {}
        if error:
            detail.update(
                {
                    "message": error.get("message"),
                    "type": error.get("type"),
                    "code": error.get("code"),
                }
            )
        else:
            detail["message"] = "OpenAI API returned an error"
        raise HTTPException(
            status_code=status.HTTP_424_FAILED_DEPENDENCY,
            detail=detail,
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenAI API request failed",
        ) from exc

    body = _extract_openai_text(response.json())
    if not body:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="OpenAI API returned empty response",
        )
    return body


async def _fetch_active_prompt_steps(group_ids: list[int]) -> list[dict]:
    await ensure_prompt_tables()
    steps = []
    for group_id in group_ids:
        rows = await database.fetch_all(
            """SELECT
                   g.id AS group_id,
                   g.name AS group_name,
                   p.id AS prompt_id,
                   p.name AS prompt_name,
                   p.role,
                   p.content,
                   p.sort_order
               FROM ost_api_prompt_groups g
               JOIN ost_api_prompts p ON p.group_id = g.id
               WHERE g.id = :group_id
                 AND g.is_active = 1
                 AND p.is_active = 1
               ORDER BY p.sort_order ASC, p.id ASC""",
            {"group_id": group_id},
        )
        steps.extend(dict(row) for row in rows)
    return steps


def _instruction_with_previous_output(instruction: str, outputs: list[dict]) -> str:
    if not outputs:
        return instruction

    previous = outputs[-1]
    output = previous["output"]
    if len(output) > 8000:
        output = output[:8000] + "\n[truncated]"

    return (
        instruction
        + "\n\nInput from previous prompt "
        + f"({previous['prompt_name']} / {previous['role']}):\n"
        + output
    )


def _select_final_output(step_outputs: list[dict], final_prompt_id: int | None) -> str:
    if not step_outputs:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI agent did not produce any prompt output",
        )

    if final_prompt_id is None:
        return step_outputs[-1]["output"]

    for step_output in step_outputs:
        if step_output["prompt_id"] == final_prompt_id:
            return step_output["output"]

    raise HTTPException(
        status_code=400,
        detail="final_prompt_id was not executed by the selected prompt groups",
    )


@router.post("/ai-agent", response_model=AIAgentTicketResponse)
async def run_ai_agent_for_ticket(
    payload: AIAgentTicketRequest,
    _api_key: str = Depends(verify_api_key),
):
    """Read a ticket and its threads, call OpenAI, and optionally append the reply."""
    row = await database.fetch_one(
        f"{TICKET_QUERY} WHERE t.ticket_id = :tid", {"tid": payload.ticket_id}
    )
    if not row:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket = _row_to_ticket(row)

    thread_row = await database.fetch_one(
        "SELECT id FROM ost_thread WHERE object_id = :tid AND object_type = 'T'",
        {"tid": payload.ticket_id},
    )
    if not thread_row:
        raise HTTPException(status_code=404, detail="Thread not found")

    rows = await database.fetch_all(THREAD_QUERY, {"thread_id": thread_row["id"]})
    thread_entries = [_row_to_thread_entry(r) for r in rows]
    latest_entry = thread_entries[-1] if thread_entries else None

    step_outputs = []
    if payload.prompt_group_ids:
        prompt_steps = await _fetch_active_prompt_steps(payload.prompt_group_ids)
        if not prompt_steps:
            raise HTTPException(
                status_code=400,
                detail="No active prompts found in selected prompt groups",
            )
        if payload.final_prompt_id is not None and payload.final_prompt_id not in {
            prompt_step["prompt_id"] for prompt_step in prompt_steps
        }:
            raise HTTPException(
                status_code=400,
                detail="final_prompt_id was not found in selected active prompt groups",
            )
        for prompt_step in prompt_steps:
            instruction = _instruction_with_previous_output(
                prompt_step["content"], step_outputs
            )
            output = await _call_openai_agent(ticket, thread_entries, instruction)
            step_outputs.append(
                {
                    "group_id": prompt_step["group_id"],
                    "group_name": prompt_step["group_name"],
                    "prompt_id": prompt_step["prompt_id"],
                    "prompt_name": prompt_step["prompt_name"],
                    "role": prompt_step["role"],
                    "output": output,
                }
            )
        body = _select_final_output(step_outputs, payload.final_prompt_id)
    else:
        if payload.final_prompt_id is not None:
            raise HTTPException(
                status_code=400,
                detail="final_prompt_id requires selected prompt groups",
            )
        body = await _call_openai_agent(ticket, thread_entries, payload.instruction)
        step_outputs.append(
            {
                "group_id": None,
                "group_name": None,
                "prompt_id": None,
                "prompt_name": "default",
                "role": "system",
                "output": body,
            }
        )

    entry_id = None
    if payload.execute:
        entry_id = await _insert_ticket_response(
            thread_row["id"],
            body,
            payload.staff_id,
            payload.poster,
            payload.title or ticket.get("subject") or "",
            payload.ip_address,
        )
        await _mark_ticket_answered(payload.ticket_id)

    return {
        "ticket_id": payload.ticket_id,
        "model": settings.openai_model,
        "executed": payload.execute,
        "body": body,
        "threads_read": len(thread_entries),
        "steps": step_outputs,
        "entry_id": entry_id,
        "latest_thread_entry_id": latest_entry["id"] if latest_entry else None,
    }
