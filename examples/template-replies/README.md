# Template Reply Examples

Sample payloads for:

```bash
POST /api/tickets/{ticket_id}/reply-template
```

Use one of the JSON files directly:

```bash
curl -X POST http://localhost:8080/api/tickets/1/reply-template \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: your-key-here' \
  --data @examples/template-replies/acknowledgement.json
```

Each payload uses `{{ticket.*}}` values loaded from the ticket and optional
`{{context.*}}` values supplied in the JSON body.
