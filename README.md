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
