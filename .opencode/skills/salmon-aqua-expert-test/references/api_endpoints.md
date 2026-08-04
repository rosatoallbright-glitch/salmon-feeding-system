# API Endpoints Reference — Salmon Aquaculture System

Complete API documentation: 69 REST endpoints + 1 WebSocket + 18 pages.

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

Pool types: `recirculating` (RAS), `flow-through`, `net-pen`, `circular`

### Environment Module (3 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| GET | `/api/environment/current` | Current sensor data | `pool_id` |
| GET | `/api/environment/history` | Historical time-series | `pool_id`, `start`, `end`, `metric`, `interval` |
| POST | `/api/environment/record` | Manual data entry | `pool_id`, metrics dict |

Metrics: `dissolved_oxygen`, `temperature`, `pH`, `ammonia_nitrogen`, `nitrite`, `turbidity`

Backend: TimescaleDB hypertable, continuous aggregates for hourly/daily rollups.

Interval options: `1m`, `5m`, `15m`, `1h`, `6h`, `1d`

### Feeding Module (5 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| POST | `/api/feeding/calculate` | Calculate feeding rate | `model`, `temperature`, `avg_weight`, `fish_count` |
| GET | `/api/feeding/records` | List feeding records | `pool_id`, `batch_id`, `date_range` |
| POST | `/api/feeding/records` | Create feeding record | `pool_id`, `amount`, `feed_type`, `timestamp` |
| GET | `/api/feeding/growth-records` | List growth records | `batch_id`, `date_range` |
| POST | `/api/feeding/growth-records` | Create growth record | `batch_id`, `avg_weight`, `sample_count`, `date` |

Feeding models:
- `azevedo`: F = a * W^b * exp(c * T), valid range temp 4-18 degrees C, weight 0.01-5 kg
- `fao`: FAO general model, fallback when Azevedo out of range
- `manual`: direct input, no calculation

### Analytics Module (5 endpoints)

| Method | Path | Description | Key Params |
|--------|------|-------------|------------|
| GET | `/api/analytics/fcr` | Feed conversion ratio | `batch_id`, `pool_id`, `period` |
| GET | `/api/analytics/trends` | Trend analysis | `pool_id`, `metric`, `period` |
| GET | `/api/analytics/growth` | Growth curve (SGR) | `batch_id`, `period` |
| GET | `/api/analytics/efficiency` | Efficiency score | `pool_id`, `batch_id` |
| GET | `/api/analytics/summary` | Overall summary | `pool_id`, `period` |

FCR scoring:
- FCR < 1.0 -> excellent (score 90-100)
- FCR 1.0-1.2 -> good (score 75-89)
- FCR 1.2-1.3 -> acceptable (score 60-74)
- FCR > 1.3 -> needs_improvement (score < 60)

SGR formula: SGR = (ln(W2) - ln(W1)) / (t2 - t1) * 100, unit: %/day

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

Alert types: `low_oxygen`, `high_temperature`, `high_ammonia`, `pH_abnormal`, `feeding_anomaly`, `mortality`

WebSocket message format:
```json
{
  "alert_id": "uuid",
  "type": "low_oxygen",
  "severity": "P0",
  "pool_id": "uuid",
  "pool_name": "Pool-A1",
  "value": 2.5,
  "threshold": 4.0,
  "message": "Dissolved oxygen critically low: 2.5mg/L (threshold: 4.0mg/L)",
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

Batch statuses: `active`, `harvest_locked`, `completed`, `archived`

Harvest summary calculation:
- Initial biomass = initial_count * initial_avg_weight
- Final biomass = final_count * final_avg_weight
- Survival rate = final_count / initial_count * 100
- Total feed = sum of all feeding records
- FCR = total_feed / (final_biomass - initial_biomass)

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

Audit quality dimensions: `completeness`, `accuracy`, `relevance`, `freshness`, `coverage`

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

Agent roles: `Curator` (content filtering), `Scorer` (quality scoring)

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

### Dashboard Module (18 pages)

| Page | Route | Key Features |
|------|-------|-------------|
| Overview | `/dashboard` | Pool status grid, key metrics, recent alerts |
| Pool Detail | `/pools/{id}` | Real-time environment, feeding history, batch info |
| Environment | `/environment` | Sensor data charts, historical trends |
| Feeding | `/feeding` | Feeding calculator, records, growth curves |
| Analytics | `/analytics` | FCR, SGR, efficiency scores, trend analysis |
| Alerts | `/alerts` | Alert list, rules management, daily reports |
| Batches | `/batches` | Batch list, harvest management, summary |
| Batch Detail | `/batches/{id}` | Growth timeline, feeding records, survival chart |
| QA | `/qa` | Question input, SSE stream display, feedback |
| Knowledge | `/knowledge` | Document list, upload, audit dashboard |
| Knowledge Detail | `/knowledge/{id}` | Chunk viewer, quality scores, audit details |
| Coverage | `/knowledge/coverage` | 5-scenario coverage dashboard |
| Crawl | `/crawl` | Crawl management, preset sites, history |
| Agent | `/agent` | Decision history, agent statistics |
| Simulator | `/simulator` | Start/stop, anomaly injection, real-time chart |
| Users | `/users` | User management, role assignment |
| Settings | `/settings` | System configuration, thresholds, webhooks |
| Login | `/login` | Authentication page |
