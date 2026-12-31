# API (same-origin session authentication)
All data routes require an authenticated session, and state-changing requests require a CSRF token. State is isolated by owner. JSON responses are the default except CSV report.

| Method | Path | Purpose |
|---|---|---|
| GET | /api/session/ | Session information and CSRF token |
| POST | /api/login/ | username, password |
| POST | /api/logout/ | End session |
| GET | /api/dashboard/ | Aggregate counts and recent anomalies |
| GET | /api/incidents/ | Paginated query with q, predicted, status, page |
| GET | /api/incidents/{id}/ | Details and similar reviewed records |
| POST | /api/incidents/{id}/feedback/ | label (0/1), notes |
| POST | /api/demo/ | Load synthetic demo (once per account) |
| POST | /api/ingest/ | Multipart file field named file (CSV) |
| GET | /api/models/ | Holdout metrics, training history, reviewed count |
| POST | /api/train/ | use_feedback true/false |
| GET | /api/report/ | CSV export for current analyst |

The API doesn't accept model pickle files or arbitrary command inputs.
