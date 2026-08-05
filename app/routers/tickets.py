"""
Tickets CRUD — the core resource.

Reads/writes directly to the osTicket MySQL database.
Ticket creation also posts to the native osTicket HTTP API
so that internal hooks/filters/notifications fire.
"""

from datetime import datetime
from html import escape
import re
from typing import Optional, List, Any, Mapping

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.auth import verify_api_key
from app.core.config import settings
from app.core.database import database
from app.schemas.common import PaginatedResponse, offset_limit
from app.schemas.tickets import (
    TicketCreate,
    TicketUpdate,
    TicketResponse,
    TicketDetailResponse,
    TicketStatusResponse,
    ThreadEntryCreate,
    ThreadEntryResponse,
    TicketTemplateReplyCreate,
    TicketTemplateReplyResponse,
    TicketGenericReplyCreate,
    TicketGenericReplyResponse,
)

router = APIRouter()


# ── Helpers ──

TICKET_QUERY = """
    SELECT t.ticket_id, t.number, t.user_id, t.staff_id, t.team_id, t.dept_id,
           t.topic_id, t.sla_id, t.status_id, t.source,
           t.created, t.updated, t.closed, t.duedate,
           t.isoverdue, t.isanswered,
           cd.subject,
           u.name AS user_name, ue.address AS user_email
    FROM ost_ticket t
    LEFT JOIN ost_user u ON t.user_id = u.id
    LEFT JOIN ost_user_email ue ON u.default_email_id = ue.id
    LEFT JOIN ost_ticket__cdata cd ON t.ticket_id = cd.ticket_id
"""

THREAD_QUERY = """
    SELECT p.id, p.thread_id, p.staff_id, p.user_id, p.type, p.poster,
           p.title, p.body, p.format, p.ip_address, p.created
    FROM ost_thread_entry p
    WHERE p.thread_id = :thread_id
    ORDER BY p.created ASC
"""

TEMPLATE_VAR_PATTERN = re.compile(
    r"{{\s*([a-zA-Z_][\w]*(?:\.[a-zA-Z_][\w]*)?)\s*}}"
)

GENERIC_REPLY_TEMPLATE = (
    "<p>Dobry den {{ticket.user_name}},</p>"
    "<p>dakujeme za spravu v tickete <strong>#{{ticket.number}}</strong>. "
    "Vasu poziadavku sme precitali a je zaradena na spracovanie.</p>"
    "<p>Ak budeme potrebovat dalsie informacie, ozveme sa v tomto tickete.</p>"
    "<p>S pozdravom,<br>IT Support</p>"
)


def _row_to_ticket(row) -> dict:
    row_dict = dict(row)
    return {
        "ticket_id": row_dict["ticket_id"],
        "number": row_dict["number"],
        "user_id": row_dict["user_id"],
        "user_email": row_dict.get("user_email"),
        "user_name": row_dict.get("user_name"),
        "staff_id": row_dict["staff_id"],
        "team_id": row_dict["team_id"],
        "dept_id": row_dict["dept_id"],
        "topic_id": row_dict["topic_id"],
        "sla_id": row_dict["sla_id"],
        "status_id": row_dict["status_id"],
        "source": row_dict["source"],
        "subject": row_dict.get("subject"),
        "created": row_dict["created"],
        "updated": row_dict["updated"],
        "closed": row_dict["closed"],
        "duedate": row_dict["duedate"],
        "isoverdue": bool(row_dict["isoverdue"]),
        "isanswered": bool(row_dict["isanswered"]),
    }


def _row_to_thread_entry(row) -> dict:
    row_dict = dict(row)
    return {
        "id": row_dict["id"],
        "thread_id": row_dict["thread_id"],
        "staff_id": row_dict["staff_id"],
        "user_id": row_dict["user_id"],
        "type": row_dict["type"],
        "poster": row_dict["poster"],
        "title": row_dict["title"],
        "body": row_dict["body"],
        "format": row_dict["format"],
        "ip_address": row_dict["ip_address"],
        "created": row_dict["created"],
    }


def _lookup_template_value(
    name: str, ticket: Mapping[str, Any], context: Mapping[str, Any]
) -> Any:
    if "." in name:
        scope, key = name.split(".", 1)
        if scope == "ticket" and key in ticket:
            return ticket[key]
        if scope == "context" and key in context:
            return context[key]
    elif name in ticket:
        return ticket[name]
    elif name in context:
        return context[name]

    raise HTTPException(
        status_code=400,
        detail=f"Unknown template variable: {name}",
    )


def _render_html_template(
    template: str, ticket: Mapping[str, Any], context: Mapping[str, Any]
) -> str:
    def replace(match: re.Match) -> str:
        value = _lookup_template_value(match.group(1), ticket, context)
        if value is None:
            return ""
        return escape(str(value), quote=True)

    return TEMPLATE_VAR_PATTERN.sub(replace, template)


async def _insert_ticket_response(
    thread_id: int,
    body: str,
    staff_id: Optional[int],
    poster: Optional[str],
    title: Optional[str],
    ip_address: Optional[str],
) -> int:
    return await database.execute(
        """INSERT INTO ost_thread_entry (
            pid, thread_id, staff_id, user_id, type, flags, poster,
            title, body, format, ip_address, source, created, updated
        ) VALUES (
            0, :thread_id, :staff_id, 0, 'R', 0, :poster,
            :title, :body, 'html', :ip, 'API', NOW(), NOW()
        )""",
        {
            "thread_id": thread_id,
            "staff_id": staff_id or 0,
            "poster": poster or "API",
            "title": title or "",
            "body": body,
            "ip": ip_address or "",
        },
    )


async def _mark_ticket_answered(ticket_id: int) -> None:
    await database.execute(
        "UPDATE ost_ticket SET isanswered = 1, updated = NOW() WHERE ticket_id = :tid",
        {"tid": ticket_id},
    )


# ── List tickets ──

@router.get("/", response_model=PaginatedResponse[TicketResponse])
async def list_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    status_id: Optional[int] = None,
    dept_id: Optional[int] = None,
    staff_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    query: Optional[str] = None,
    _api_key: str = Depends(verify_api_key),
):
    """List tickets with optional filters and pagination."""
    conditions = []
    params = {}

    if status_id is not None:
        conditions.append("t.status_id = :status_id")
        params["status_id"] = status_id
    if dept_id is not None:
        conditions.append("t.dept_id = :dept_id")
        params["dept_id"] = dept_id
    if staff_id is not None:
        conditions.append("t.staff_id = :staff_id")
        params["staff_id"] = staff_id
    if topic_id is not None:
        conditions.append("t.topic_id = :topic_id")
        params["topic_id"] = topic_id
    if query:
        conditions.append("(cd.subject LIKE :q OR t.number LIKE :q)")
        params["q"] = f"%{query}%"

    where = ""
    if conditions:
        where = "WHERE " + " AND ".join(conditions)

    count_row = await database.fetch_one(
        f"SELECT COUNT(*) AS cnt FROM ost_ticket t {where}", params
    )
    total = count_row["cnt"]

    off, lim = offset_limit(page, page_size)
    params["_off"] = off
    params["_lim"] = lim
    rows = await database.fetch_all(
        f"{TICKET_QUERY} {where} ORDER BY t.created DESC LIMIT :_lim OFFSET :_off",
        params,
    )

    items = [_row_to_ticket(r) for r in rows]
    return PaginatedResponse.create(items, total, page, page_size)


# ── Get ticket ──

@router.get("/{ticket_id}", response_model=TicketDetailResponse)
async def get_ticket(ticket_id: int, _api_key: str = Depends(verify_api_key)):
    """Get a single ticket with its thread entries."""
    row = await database.fetch_one(
        f"{TICKET_QUERY} WHERE t.ticket_id = :tid", {"tid": ticket_id}
    )
    if not row:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket = _row_to_ticket(row)

    # Fetch thread
    thread_row = await database.fetch_one(
        "SELECT id FROM ost_thread WHERE object_id = :tid AND object_type = 'T'",
        {"tid": ticket_id},
    )
    entries = []
    if thread_row:
        thread_rows = await database.fetch_all(
            THREAD_QUERY, {"thread_id": thread_row["id"]}
        )
        entries = [_row_to_thread_entry(r) for r in thread_rows]

    ticket["thread_entries"] = entries
    return ticket


# ── Create ticket ──

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_ticket(payload: TicketCreate, _api_key: str = Depends(verify_api_key)):
    """
    Create a ticket. Tries native osTicket HTTP API first (so hooks/filters fire).
    Falls back to direct DB insert if native API is unavailable.
    """
    # Try native osTicket API
    if settings.osticket_url and settings.osticket_api_key:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    f"{settings.osticket_url}/api/http.php/tickets.json",
                    json={
                        "name": payload.name,
                        "email": payload.email,
                        "subject": payload.subject,
                        "message": payload.message,
                        "topicId": payload.topic_id,
                        "deptId": payload.dept_id,
                        "priorityId": payload.priority_id,
                        "slaId": payload.sla_id,
                        "source": payload.source,
                        "alert": payload.alert,
                        "autorespond": payload.autorespond,
                        "ip": payload.ip or "",
                    },
                    headers={"X-API-Key": settings.osticket_api_key},
                )
                if resp.status_code == 201:
                    ticket_number = resp.text.strip('"')
                    ticket = await database.fetch_one(
                        "SELECT ticket_id FROM ost_ticket WHERE number = :num",
                        {"num": ticket_number},
                    )
                    if ticket:
                        return {"ticket_id": ticket["ticket_id"], "number": ticket_number}
                    return {"number": ticket_number}
        except httpx.HTTPError:
            pass

    # Fallback: direct DB insert
    # 1. Find or create user by email (email is in ost_user_email table)
    user_email_row = await database.fetch_one(
        "SELECT ue.user_id FROM ost_user_email ue WHERE ue.address = :email",
        {"email": payload.email},
    )
    if user_email_row:
        user_id = user_email_row["user_id"]
    else:
        # Create user first
        user_result = await database.execute(
            "INSERT INTO ost_user (name, org_id, default_email_id, status, created, updated) VALUES (:name, 0, 0, 0, NOW(), NOW())",
            {"name": payload.name},
        )
        user_id = user_result
        # Create email entry
        email_result = await database.execute(
            "INSERT INTO ost_user_email (user_id, flags, address) VALUES (:uid, 0, :email)",
            {"uid": user_id, "email": payload.email},
        )
        # Link default email
        await database.execute(
            "UPDATE ost_user SET default_email_id = :eid WHERE id = :uid",
            {"eid": email_result, "uid": user_id},
        )

    # 2. Generate ticket number
    import random, string
    number = "".join(random.choices(string.digits, k=6))

    # 3. Get default status
    status_id = await database.fetch_val(
        "SELECT id FROM ost_ticket_status WHERE state = 'open' LIMIT 1"
    ) or 1

    # 4. Insert ticket (subject/priority are in ost_ticket__cdata)
    ticket_result = await database.execute(
        """INSERT INTO ost_ticket (
            number, user_id, user_email_id, dept_id, topic_id, sla_id,
            staff_id, team_id, email_id, lock_id, flags, sort,
            source, status_id, ip_address, created, updated, isoverdue, isanswered
        ) VALUES (
            :number, :user_id, 0, :dept_id, :topic_id, :sla_id,
            0, 0, 0, 0, 0, 0,
            :source, :status_id, :ip, NOW(), NOW(), 0, 0
        )""",
        {
            "number": number,
            "user_id": user_id,
            "dept_id": payload.dept_id or 1,
            "topic_id": payload.topic_id or 1,
            "sla_id": payload.sla_id or 0,
            "source": payload.source,
            "status_id": status_id,
            "ip": payload.ip or "",
        },
    )
    ticket_id = ticket_result

    # 4b. Insert cdata (subject, priority)
    await database.execute(
        "INSERT INTO ost_ticket__cdata (ticket_id, subject, priority) VALUES (:tid, :subject, :priority)",
        {"tid": ticket_id, "subject": payload.subject, "priority": str(payload.priority_id or 2)},
    )

    # 5. Create thread
    thread_result = await database.execute(
        "INSERT INTO ost_thread (object_id, object_type, created) VALUES (:tid, 'T', NOW())",
        {"tid": ticket_id},
    )
    thread_id = thread_result

    # 6. Insert initial message
    await database.execute(
        """INSERT INTO ost_thread_entry (
            pid, thread_id, staff_id, user_id, type, flags, poster,
            title, body, format, ip_address, source, created, updated
        ) VALUES (
            0, :thread_id, 0, :user_id, 'M', 0, :poster,
            :title, :body, 'html', :ip, 'API', NOW(), NOW()
        )""",
        {
            "thread_id": thread_id,
            "user_id": user_id,
            "poster": payload.name,
            "title": payload.subject,
            "body": payload.message,
            "ip": payload.ip or "",
        },
    )

    return {"ticket_id": ticket_id, "number": number}


# ── Update ticket ──

@router.patch("/{ticket_id}")
async def update_ticket(
    ticket_id: int, payload: TicketUpdate, _api_key: str = Depends(verify_api_key)
):
    """Partial update of a ticket."""
    existing = await database.fetch_one(
        "SELECT ticket_id FROM ost_ticket WHERE ticket_id = :tid", {"tid": ticket_id}
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Ticket not found")

    fields = []
    params = {"tid": ticket_id}

    if payload.subject is not None:
        # Subject is in ost_ticket__cdata
        await database.execute(
            "INSERT INTO ost_ticket__cdata (ticket_id, subject, priority) VALUES (:tid, :subject, '2') ON DUPLICATE KEY UPDATE subject = :subject",
            {"tid": ticket_id, "subject": payload.subject},
        )
    if payload.priority_id is not None:
        await database.execute(
            "INSERT INTO ost_ticket__cdata (ticket_id, subject, priority) VALUES (:tid, '', :priority) ON DUPLICATE KEY UPDATE priority = :priority",
            {"tid": ticket_id, "priority": str(payload.priority_id)},
        )
    if payload.status_id is not None:
        fields.append("status_id = :status_id")
        params["status_id"] = payload.status_id
    if payload.staff_id is not None:
        fields.append("staff_id = :staff_id")
        params["staff_id"] = payload.staff_id
    if payload.team_id is not None:
        fields.append("team_id = :team_id")
        params["team_id"] = payload.team_id
    if payload.sla_id is not None:
        fields.append("sla_id = :sla_id")
        params["sla_id"] = payload.sla_id
    if payload.dept_id is not None:
        fields.append("dept_id = :dept_id")
        params["dept_id"] = payload.dept_id
    if payload.topic_id is not None:
        fields.append("topic_id = :topic_id")
        params["topic_id"] = payload.topic_id
    if payload.due_date is not None:
        fields.append("duedate = :duedate")
        params["duedate"] = payload.due_date

    if not fields:
        return {"message": "No changes"}

    fields.append("updated = NOW()")
    await database.execute(
        f"UPDATE ost_ticket SET {', '.join(fields)} WHERE ticket_id = :tid", params
    )
    return {"message": "Updated"}


# ── Ticket thread entries ──

@router.get("/{ticket_id}/threads", response_model=List[ThreadEntryResponse])
async def get_ticket_threads(ticket_id: int, _api_key: str = Depends(verify_api_key)):
    """Get all thread entries for a ticket."""
    thread_row = await database.fetch_one(
        "SELECT id FROM ost_thread WHERE object_id = :tid AND object_type = 'T'",
        {"tid": ticket_id},
    )
    if not thread_row:
        raise HTTPException(status_code=404, detail="Thread not found")

    rows = await database.fetch_all(THREAD_QUERY, {"thread_id": thread_row["id"]})
    return [_row_to_thread_entry(r) for r in rows]


@router.post("/{ticket_id}/threads", status_code=status.HTTP_201_CREATED)
async def add_thread_entry(
    ticket_id: int, payload: ThreadEntryCreate, _api_key: str = Depends(verify_api_key)
):
    """Add a reply, response, or internal note to a ticket."""
    thread_row = await database.fetch_one(
        "SELECT id FROM ost_thread WHERE object_id = :tid AND object_type = 'T'",
        {"tid": ticket_id},
    )
    if not thread_row:
        raise HTTPException(status_code=404, detail="Thread not found")

    result = await database.execute(
        """INSERT INTO ost_thread_entry (
            pid, thread_id, staff_id, user_id, type, flags, poster,
            title, body, format, ip_address, source, created, updated
        ) VALUES (
            0, :thread_id, :staff_id, 0, :type, 0, :poster,
            :title, :body, :format, :ip, 'API', NOW(), NOW()
        )""",
        {
            "thread_id": thread_row["id"],
            "staff_id": payload.staff_id or 0,
            "type": payload.type,
            "poster": payload.poster or "API",
            "title": payload.title or "",
            "body": payload.body,
            "format": payload.format,
            "ip": payload.ip_address or "",
        },
    )

    # Mark ticket as answered if it's a response
    if payload.type == "R":
        await database.execute(
            "UPDATE ost_ticket SET isanswered = 1, updated = NOW() WHERE ticket_id = :tid",
            {"tid": ticket_id},
        )

    return {"entry_id": result, "message": "Entry added"}


@router.post(
    "/{ticket_id}/reply-template",
    status_code=status.HTTP_201_CREATED,
    response_model=TicketTemplateReplyResponse,
)
async def reply_ticket_from_template(
    ticket_id: int,
    payload: TicketTemplateReplyCreate,
    _api_key: str = Depends(verify_api_key),
):
    """Render an HTML template with ticket data and add it as a public response."""
    row = await database.fetch_one(
        f"{TICKET_QUERY} WHERE t.ticket_id = :tid", {"tid": ticket_id}
    )
    if not row:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket = _row_to_ticket(row)
    body = _render_html_template(payload.template, ticket, payload.context)

    thread_row = await database.fetch_one(
        "SELECT id FROM ost_thread WHERE object_id = :tid AND object_type = 'T'",
        {"tid": ticket_id},
    )
    if not thread_row:
        raise HTTPException(status_code=404, detail="Thread not found")

    result = await _insert_ticket_response(
        thread_row["id"],
        body,
        payload.staff_id,
        payload.poster,
        payload.title or ticket.get("subject") or "",
        payload.ip_address,
    )

    await _mark_ticket_answered(ticket_id)

    return {
        "entry_id": result,
        "ticket_id": ticket_id,
        "message": "Template reply added",
        "body": body,
    }


@router.post(
    "/{ticket_id}/reply-generic",
    status_code=status.HTTP_201_CREATED,
    response_model=TicketGenericReplyResponse,
)
async def reply_ticket_generic(
    ticket_id: int,
    payload: TicketGenericReplyCreate,
    _api_key: str = Depends(verify_api_key),
):
    """Read a ticket thread and add a generic public response."""
    row = await database.fetch_one(
        f"{TICKET_QUERY} WHERE t.ticket_id = :tid", {"tid": ticket_id}
    )
    if not row:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket = _row_to_ticket(row)

    thread_row = await database.fetch_one(
        "SELECT id FROM ost_thread WHERE object_id = :tid AND object_type = 'T'",
        {"tid": ticket_id},
    )
    if not thread_row:
        raise HTTPException(status_code=404, detail="Thread not found")

    thread_rows = await database.fetch_all(
        THREAD_QUERY, {"thread_id": thread_row["id"]}
    )
    thread_entries = [_row_to_thread_entry(r) for r in thread_rows]
    latest_entry = thread_entries[-1] if thread_entries else None

    body_template = payload.body or GENERIC_REPLY_TEMPLATE
    body = _render_html_template(
        body_template,
        ticket,
        {
            "threads_read": len(thread_entries),
            "latest_thread_entry_id": latest_entry["id"] if latest_entry else "",
            "latest_thread_body": latest_entry["body"] if latest_entry else "",
        },
    )

    result = await _insert_ticket_response(
        thread_row["id"],
        body,
        payload.staff_id,
        payload.poster,
        payload.title or ticket.get("subject") or "",
        payload.ip_address,
    )

    await _mark_ticket_answered(ticket_id)

    return {
        "entry_id": result,
        "ticket_id": ticket_id,
        "message": "Generic reply added",
        "body": body,
        "threads_read": len(thread_entries),
        "latest_thread_entry_id": latest_entry["id"] if latest_entry else None,
    }


# ── Ticket statuses ──

@router.get("/statuses/", response_model=List[TicketStatusResponse])
async def list_ticket_statuses(_api_key: str = Depends(verify_api_key)):
    """List all ticket statuses."""
    rows = await database.fetch_all(
        "SELECT id, name, state, mode FROM ost_ticket_status ORDER BY id"
    )
    return [dict(r) for r in rows]
