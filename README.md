# osTicket REST API Proxy

Comprehensive REST API proxy for osTicket, built with Python FastAPI.
Communicates directly with the osTicket MySQL database for reads,
and uses the native osTicket HTTP API for ticket creation (so hooks/filters/notifications fire).

## Architecture

```
Client ──▶ osticket-api (FastAPI :8000) ──▶ osticket-mysql (MySQL :3306)
                                        └──▶ osticket (native HTTP API, internal)
```

## API Endpoints

| Endpoint | Methods | Description |
|---|---|---|
| `/docs` | GET | Swagger UI |
| `/api/tickets` | GET, POST | List / create tickets |
| `/api/tickets/{id}` | GET, PATCH | Get / update ticket |
| `/api/tickets/{id}/threads` | GET, POST | List / add thread entries |
| `/api/tickets/{id}/reply-template` | POST | Render an HTML template and add it as a ticket response |
| `/api/tickets/{id}/reply-generic` | POST | Read ticket threads and add a generic HTML response |
| `/api/ai-agent` | POST | Read ticket + threads, call OpenAI, and optionally append the AI reply |
| `/api/prompt-groups` | GET, POST | List / create prompt groups |
| `/api/prompt-groups/{id}` | GET, PATCH, DELETE | Get / update / delete a prompt group |
| `/api/prompt-groups/{id}/prompts` | POST | Create a prompt inside a group |
| `/api/prompts/{id}` | PATCH, DELETE | Update / delete a prompt |
| `/prompt-editor` | GET | Browser editor for prompt groups and prompts |
| `/ai-agent-runner` | GET | Browser runner for `/api/ai-agent` with prompt group selection |
| `/api/tickets/statuses/` | GET | List ticket statuses |
| `/api/staff` | GET | List staff members |
| `/api/staff/{id}` | GET | Get staff member |
| `/api/departments` | GET | List departments |
| `/api/departments/{id}` | GET | Get department |
| `/api/topics` | GET | List help topics |
| `/api/topics/{id}` | GET | Get help topic |
| `/api/organizations` | GET | List organizations |
| `/api/organizations/{id}` | GET | Get organization |
| `/api/sla` | GET | List SLAs |
| `/api/sla/{id}` | GET | Get SLA |

## Quick Start

```bash
cp .env.example .env
# Edit .env with your passwords and API keys
docker compose up -d
```

API available at `http://localhost:8080/docs`

## Template Replies

Add an HTML response to an existing ticket from a template:

```bash
curl -X POST http://localhost:8080/api/tickets/1/reply-template \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: your-key-here' \
  -d '{
    "title": "Support response",
    "poster": "API",
    "template": "<p>Hello {{ticket.user_name}},</p><p>{{context.answer}}</p><p>Ticket: {{ticket.number}}</p>",
    "context": {
      "answer": "Your request has been processed."
    }
  }'
```

Template placeholders support ticket fields via `{{ticket.number}}`,
`{{ticket.subject}}`, `{{ticket.user_name}}`, etc. Additional values can be
passed under `context` and used as `{{context.answer}}`. Inserted values are
HTML-escaped before rendering.

Ready-to-use sample payloads are in `examples/template-replies/`:

- `acknowledgement.json` — confirm ticket receipt
- `request-more-info.json` — ask for missing details
- `resolved.json` — send a resolved/fixed response
- `maintenance-notice.json` — notify about planned maintenance

To read the ticket thread and add a generic acknowledgement:

```bash
curl -X POST http://localhost:8080/api/tickets/1/reply-generic \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: your-key-here' \
  -d '{}'
```

## AI Agent

Run the AI agent for a ticket:

```bash
curl -X POST http://localhost:8080/api/ai-agent \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: your-key-here' \
  -d '{
    "ticket_id": 1,
    "execute": true
  }'
```

The agent reads the ticket and its thread entries, calls the OpenAI Responses
API, and appends the generated HTML reply when `execute` is `true`. Use
`execute: false` to preview the generated reply without writing it to osTicket.
When `prompt_group_ids` are provided, active prompts from the selected active
groups are executed sequentially. The output of each prompt is included as
context for the next prompt, and the final prompt output is used as the reply.
Pass `final_prompt_id` to write the output of a specific executed prompt instead
of the last executed prompt.

```json
{
  "ticket_id": 2,
  "execute": false,
  "prompt_group_ids": [1, 2],
  "final_prompt_id": 4
}
```

The browser runner is available at:

```text
http://localhost:8080/ai-agent-runner
```

## Prompt Editor

Prompt groups and prompts can be managed through the API or the browser editor:

```text
http://localhost:8080/prompt-editor
```

The editor stores the `X-API-Key` in browser local storage and uses it for API
calls. Prompt data is stored in the osTicket MySQL database using app-owned
tables `ost_api_prompt_groups` and `ost_api_prompts`.

## Tests

Run tests in an isolated Docker Compose test container:

```bash
./tests.sh
```

This does not require `pytest` or project dependencies to be installed on the host.
The test container is built from the project Dockerfile and runs `python -m pytest`.

## Authentication

Send API key in header:
```
X-API-Key: your-key-here
```

If `OSTICKET_API_KEYS` is empty, all requests are allowed (dev mode).

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `OSTICKET_API_DB_HOST` | osticket-mysql | MySQL host |
| `OSTICKET_API_DB_PORT` | 3306 | MySQL port |
| `OSTICKET_API_DB_USER` | osticket | MySQL user |
| `OSTICKET_API_DB_PASSWORD` | osticket | MySQL password |
| `OSTICKET_API_DB_NAME` | osticket | MySQL database |
| `OSTICKET_API_API_KEYS` | (empty) | Comma-separated valid API keys |
| `OSTICKET_API_OSTICKET_URL` | http://osticket | osTicket web URL (for native API) |
| `OSTICKET_API_OSTICKET_API_KEY` | (empty) | osTicket native API key |
| `OSTICKET_API_OPENAI_API_KEY` | (empty) | OpenAI API key for AI-Agent |
| `OSTICKET_API_OPENAI_MODEL` | gpt-5.5 | OpenAI model used by AI-Agent |
