# API Endpoints Reference — Salmon Aquaculture System

Complete API documentation: 69 REST endpoints + 1 WebSocket + 18 pages.
Shared between expert and intern test skills.

## Authentication

All endpoints (except `/api/auth/login` and `/api/auth/register`) require `Authorization: Bearer <jwt_token>` header.

### Auth Module (7 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| POST | `/api/auth/login` | Login, returns JWT | `username`, `password` |
| POST | `/api/auth/refresh` | Refresh expired token | `refresh_token` |
| POST | `/api/auth/register` | Register new user | `username`, `password`, `email`, `role` |
| GET | `/api/auth/users` | List all users | — |
| GET | `/api/auth/users/{id}` | Get user detail | — |
| PUT | `/api/auth/users/{id}` | Update user | `role`, `email`, `status` |
| PUT | `/api/auth/users/{id}/role` | Change user role | `role` |

### Pools Module (5 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| GET | `/api/pools` | List all pools | `?status`, `?type` |
| POST | `/api/pools` | Create pool | `name`, `capacity`, `location`, `type` |
| GET | `/api/pools/{id}` | Get pool detail | — |
| PUT | `/api/pools/{id}` | Update pool | `capacity`, `status`, `location` |
| DELETE | `/api/pools/{id}` | Delete pool | — |

### Environment Module (3 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| GET | `/api/environment/current` | Current sensor data | `pool_id` |
| GET | `/api/environment/history` | Historical time-series | `pool_id`, `start`, `end`, `metric`, `interval` |
| POST | `/api/environment/record` | Manual data entry | `pool_id`, metrics dict |

Metrics: `dissolved_oxygen`, `temperature`, `pH`, `ammonia_nitrogen`, `nitrite`, `turbidity`

### Feeding Module (5 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| POST | `/api/feeding/calculate` | Calculate feeding rate | `model`, `temperature`, `avg_weight`, `fish_count` |
| GET | `/api/feeding/records` | List feeding records | `pool_id`, `batch_id`, `date_range` |
| POST | `/api/feeding/records` | Create feeding record | `pool_id`, `amount`, `feed_type`, `timestamp` |
| GET | `/api/feeding/growth-records` | List growth records | `batch_id`, `date_range` |
| POST | `/api/feeding/growth-records` | Create growth record | `batch_id`, `avg_weight`, `sample_count`, `date` |

Feeding models: `azevedo` (temp 4-18 degrees C), `fao` (fallback), `manual` (direct input)

### Analytics Module (5 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| GET | `/api/analytics/fcr` | Feed conversion ratio | `batch_id`, `pool_id`, `period` |
| GET | `/api/analytics/trends` | Trend analysis | `pool_id`, `metric`, `period` |
| GET | `/api/analytics/growth` | Growth curve (SGR) | `batch_id`, `period` |
| GET | `/api/analytics/efficiency` | Efficiency score | `pool_id`, `batch_id` |
| GET | `/api/analytics/summary` | Overall summary | `pool_id`, `period` |

### Alert Module (11 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| GET | `/api/alerts` | List alerts | `pool_id`, `status`, `severity`, `type`, `date_range` |
| GET | `/api/alerts/{id}` | Alert detail | — |
| POST | `/api/alerts/{id}/acknowledge` | Acknowledge alert | `acknowledged_by` |
| POST | `/api/alerts/{id}/recover` | Mark recovered | — |
| GET | `/api/alerts/rules` | List alert rules | `pool_id` |
| POST | `/api/alerts/rules` | Create alert rule | `pool_id`, `metric`, `threshold`, `severity`, `condition` |
| PUT | `/api/alerts/rules/{id}` | Update rule | `threshold`, `severity`, `enabled` |
| DELETE | `/api/alerts/rules/{id}` | Delete rule | — |
| GET | `/api/alerts/daily-report` | Daily report | `date` |
| POST | `/api/alerts/test-webhook` | Test WeChat webhook | `message` |
| WS | `/ws/alerts` | Real-time alert push | `token` query param |

Alert severities: `P0` (critical), `P1` (warning), `P2` (info)

WebSocket message format:
```json
{
  "alert_id": "uuid",
  "type": "low_oxygen",
  "severity": "P0",
  "pool_id": "uuid",
  "pool_name": "A1池",
  "value": 2.5,
  "threshold": 4.0,
  "message": "溶解氧严重偏低: 2.5mg/L (阈值: 4.0mg/L)，请立即增氧",
  "suggestion": "打开增氧机，检查进水系统",
  "timestamp": "2026-08-04T10:30:00Z"
}
```

### Batches Module (5 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| GET | `/api/batches` | List batches | `pool_id`, `status` |
| POST | `/api/batches` | Create batch | `pool_id`, `species`, `initial_count`, `initial_avg_weight`, `start_date` |
| GET | `/api/batches/{id}` | Batch detail | — |
| POST | `/api/batches/{id}/harvest-lock` | Lock for harvest | — |
| GET | `/api/batches/{id}/summary` | Batch summary | — |

### RAG QA Module (2 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| POST | `/api/qa/ask` | Ask question (SSE) | `question`, optional `pool_id`, `context` |
| POST | `/api/qa/feedback` | Submit feedback | `qa_id`, `rating` (up/down), `comment` |

SSE event sequence:
```
event: query_rewrite
data: {"original": "...", "rewritten": "...", "confidence": 0.85}

event: intent_classify
data: {"intent": "feeding_calculation", "confidence": 0.92, "entities": [...]}

event: retrieval
data: {"chunks": [...], "scores": [...], "total": 5}

event: generation
data: {"answer": "...", "sources": [...], "confidence": 0.88}

event: done
data: {"qa_id": "uuid", "timestamp": "..."}
```

For intern tests, focus on:
- `query_rewrite`: does it handle vague input?
- `intent_classify`: does it identify intent from ambiguous input?
- `generation`: does it ask clarifying questions when needed?

### Knowledge Module (9 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| GET | `/api/knowledge/documents` | List documents | `status`, `source` |
| POST | `/api/knowledge/documents` | Upload document | `file` or `url`, `title`, `tags` |
| GET | `/api/knowledge/documents/{id}` | Document detail | — |
| PUT | `/api/knowledge/documents/{id}` | Update metadata | `title`, `tags`, `status` |
| DELETE | `/api/knowledge/documents/{id}` | Delete document | — |
| GET | `/api/knowledge/audit/{doc_id}` | Chunk-level audit | — |
| GET | `/api/knowledge/qa-coverage` | Coverage dashboard | — |
| POST | `/api/knowledge/fetch-url` | Fetch URL to KB | `url`, `title` |
| GET | `/api/knowledge/audit/{doc_id}/chunks` | Chunk detail list | — |

Coverage scenarios (5): `feeding_management`, `water_quality`, `disease_control`, `harvest_management`, `environmental_monitoring`

### Crawl Module (9 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| POST | `/api/crawl/start` | Start full crawl | `urls`, `max_depth`, `preset` |
| POST | `/api/crawl/pause` | Pause crawl | `crawl_id` |
| POST | `/api/crawl/resume` | Resume crawl | `crawl_id` |
| POST | `/api/crawl/stop` | Stop crawl | `crawl_id` |
| GET | `/api/crawl/status` | Crawl status | `crawl_id` |
| GET | `/api/crawl/history` | Crawl history | `date_range` |
| POST | `/api/crawl/fetch-url` | Single page fetch | `url` |
| GET | `/api/crawl/presets` | List preset sites | — |
| POST | `/api/crawl/presets` | Create preset | `name`, `urls`, `schedule` |

### Agent Module (2 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| GET | `/api/agent/decisions` | Decision history | `date_range`, `type` |
| GET | `/api/agent/stats` | Agent statistics | `period` |

### Simulator Module (6 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| POST | `/api/simulator/start` | Start simulation | `pool_id` |
| POST | `/api/simulator/stop` | Stop simulation | `pool_id` |
| GET | `/api/simulator/status` | Simulator status | `pool_id` |
| POST | `/api/simulator/inject` | Inject anomaly | `type`, `pool_id`, `severity`, `value` |
| POST | `/api/simulator/restore` | Restore normal | `pool_id`, `type` |
| GET | `/api/simulator/anomalies` | List available anomalies | — |

Anomaly types: `low_oxygen`, `high_temperature`, `high_ammonia`, `pH_spike`, `feeding_stop`

### Dashboard (18 pages)

Overview, Pool Detail, Environment, Feeding, Analytics, Alerts, Batches, Batch Detail, QA, Knowledge, Knowledge Detail, Coverage, Crawl, Agent, Simulator, Users, Settings, Login.
