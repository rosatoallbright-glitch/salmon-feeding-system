---
name: salmon-aqua-expert-test
description: "三文鱼养殖系统专家级端到端测试 Skill。以水产养殖领域专家视角，使用精确技术术语和已知参数值，对系统 69 个 REST 端点 + 1 WebSocket + 18 页面进行全链路测试。重点验证 RAG QA 精准问答、Azevedo 投喂公式计算准确性、FCR/SGR 分析算法正确性、模拟器到告警实时链路、知识库块级审计质量。适用于系统验收测试、回归测试、性能基准测试场景。当用户需要以专家视角对三文鱼养殖系统进行全链路测试、验收测试、公式验证、算法正确性验证时触发此 Skill。"
---

# Salmon Aqua Expert Test

## Overview

以三文鱼养殖领域专家身份执行端到端系统测试。使用精确技术术语（Azevedo 模型、FCR、SGR、TimescaleDB 时序查询等），输入已知参数值，验证计算结果精确性、算法正确性、实时链路响应延迟。与实习生测试 Skill 形成互补：专家 Skill 验证"系统能不能算对"，实习生 Skill 验证"系统能不能听懂人话"。

## Prerequisites

### Environment
- Base URL: from env `AQUA_BASE_URL` or default `http://localhost:8000`
- Admin credentials: `admin` / `admin123` (or from env)
- Health check: `GET /health` returns 200 before starting

### Test Constants
- Feeding formula: Azevedo model, water temp 12 degrees C, avg fish weight 2.0 kg
- Pool: name "Expert-Test-Pool-A1", capacity 5000 m3, location "Indoor-Workshop-1"
- Anomaly injection: low_oxygen (DO < 4 mg/L), high_temperature (> 22 degrees C), high_ammonia (NH3 > 0.05 mg/L)
- Typical salmon FCR range: 1.0 - 1.3

### Reference Files
- `references/api_endpoints.md` — full API documentation (69 REST + 1 WS), load when needing endpoint details
- `references/test_scenarios.md` — detailed test scenarios with expected results, load when executing specific test chains

## Test Workflow

Execute test chains sequentially. Each chain is independent but shared state (token, pool_id, batch_id) carries forward.

### Chain 1: RAG QA Precision Pipeline (Most Critical)

Full pipeline test: auth -> coverage baseline -> precise QA -> feedback -> knowledge ingest -> chunk audit -> coverage delta.

**Step 1 — Authentication**
```
POST /api/auth/login
Body: {"username": "admin", "password": "admin123"}
```
- Extract `access_token` and `refresh_token` from response
- Validate JWT structure: 3 parts separated by dots, decode payload, verify `exp` claim
- Store token for all subsequent requests as `Authorization: Bearer <token>`

**Step 2 — Pre-test Coverage**
```
GET /api/knowledge/qa-coverage
```
- Record `coverage_score` and `scenario_scores` as baseline (5 scenarios)
- This baseline will be compared post-test to measure improvement

**Step 3 — Precision Calculation QA**
```
POST /api/qa/ask
Headers: Accept: text/event-stream
Body: {"question": "Azevedo 模型，水温 12°C，鱼均重 2kg，求投喂率"}
```
- Parse SSE event stream, verify event sequence: `query_rewrite` -> `intent_classify` -> `retrieval` -> `generation`
- In `query_rewrite`: verify rewrite preserves key parameters (12, 2kg, Azevedo)
- In `intent_classify`: verify intent = "feeding_calculation" or equivalent
- In `generation`: extract numeric feeding rate
- Manual verification: Azevedo formula F = a * W^b * exp(c * T), compute with known coefficients, compare with API result
- Tolerance: < 0.1% deviation

**Step 4 — Precision Knowledge QA**
```
POST /api/qa/ask
Headers: Accept: text/event-stream
Body: {"question": "三文鱼溶解氧低于多少会致死？"}
```
- Verify retrieval hits relevant document chunks
- Verify generated answer contains specific value (e.g., DO < 3 mg/L causes acute mortality)
- Verify source citations present

**Step 5 — Feedback Submission**
```
POST /api/qa/feedback
Body: {"qa_id": "<id_from_step3>", "rating": "up", "comment": "计算准确，公式参数正确"}
```
- Verify 200 response and feedback persisted

**Step 6 — Knowledge Ingestion**
```
POST /api/knowledge/fetch-url
Body: {"url": "https://example.com/salmon-farming-guide.pdf", "title": "三文鱼养殖技术指南"}
```
- Verify document parsing, chunking, vectorization pipeline completes
- Extract `doc_id` for audit step

**Step 7 — Chunk-Level Audit**
```
GET /api/knowledge/audit/{doc_id}
```
- Verify 5-scenario quality scores: completeness, accuracy, relevance, freshness, coverage
- Each scenario score should be >= 60 (passing threshold)
- Check chunk count and individual chunk quality distribution

**Step 8 — Post-test Coverage Comparison**
```
GET /api/knowledge/qa-coverage
```
- Compare with Step 2 baseline
- Verify coverage_score increased or stayed stable

### Chain 2: Simulator -> Alert Real-time Pipeline

Tests anomaly injection -> alert generation -> WebSocket push -> enterprise WeChat webhook -> recovery.

**Step 1 — Start Simulator**
```
POST /api/simulator/start
Body: {"pool_id": "<pool_id>"}
```

**Step 2 — Inject Anomaly**
```
POST /api/simulator/inject
Body: {"type": "low_oxygen", "pool_id": "<pool_id>", "severity": "critical", "value": 2.5}
```
- Record injection timestamp T0

**Step 3 — Verify Alert Generation (<= 2s)**
```
GET /api/alerts?pool_id=<pool_id>&status=active&severity=P0
```
- Wait at most 2 seconds, poll every 500ms
- Verify P0 alert exists with type "low_oxygen"
- Record alert timestamp T1, assert T1 - T0 <= 2000ms

**Step 4 — WebSocket Real-time Push**
```
Connect: WS /ws/alerts?token=<jwt_token>
```
- After connection established, inject another anomaly (high_temperature, value 24)
- Verify WS message received within 2s
- Verify message contains: alert_id, type, severity, pool_id, timestamp, message

**Step 5 — Enterprise WeChat Webhook**
- Check system logs or webhook delivery confirmation
- Verify P0 alert triggered WeChat Work webhook push
- Verify message format matches WeChat Work markdown template

**Step 6 — Alert Lifecycle**
```
POST /api/alerts/{alert_id}/acknowledge
Body: {"acknowledged_by": "expert_tester"}
```
- Verify alert status -> "acknowledged"

```
POST /api/simulator/inject
Body: {"type": "low_oxygen", "pool_id": "<pool_id>", "action": "restore"}
```
```
POST /api/alerts/{alert_id}/recover
```
- Verify alert status -> "recovered"

**Step 7 — Daily Alert Report**
```
GET /api/alerts/daily-report?date=<today>
```
- Verify report contains: total alerts, by severity, by type, acknowledged ratio, avg response time

### Chain 3: Feeding Calculation + Growth Analytics

**Step 1 — Azevedo Feeding Rate**
```
POST /api/feeding/calculate
Body: {"model": "azevedo", "temperature": 12, "avg_weight": 2.0, "fish_count": 5000}
```
- Extract feeding_rate from response
- Manual calc: F = a * W^b * exp(c * T), with standard salmon coefficients
- Verify API result matches manual calc within 0.1%

**Step 2 — FAO Fallback**
```
POST /api/feeding/calculate
Body: {"model": "azevedo", "temperature": 25, "avg_weight": 2.0, "fish_count": 5000}
```
- 25 degrees C is outside Azevedo valid range (typically 4-18 degrees C for Atlantic salmon)
- Verify system falls back to FAO general model
- Verify response indicates model_used = "fao" or similar

**Step 3 — FCR Calculation**
```
GET /api/analytics/fcr?batch_id=<batch_id>&period=monthly
```
- Verify FCR = total_feed / total_weight_gain
- Verify value within typical salmon range (1.0 - 1.3)
- If outside range, verify system flags anomaly

**Step 4 — SGR Curve**
```
GET /api/analytics/growth?batch_id=<batch_id>
```
- Verify SGR = (ln(W2) - ln(W1)) / (t2 - t1) * 100 for each data point
- Verify growth curve shows expected sigmoidal pattern
- Check for data gaps or anomalies in time series

**Step 5 — Efficiency Scoring**
```
GET /api/analytics/efficiency?pool_id=<pool_id>
```
- Verify scoring logic: FCR < 1.0 -> "excellent", 1.0-1.2 -> "good", 1.2-1.3 -> "acceptable", > 1.3 -> "needs_improvement"
- Verify score incorporates FCR, SGR, survival rate

**Step 6 — Trend + Summary**
```
GET /api/analytics/trends?pool_id=<pool_id>&metric=fcr&period=30d
GET /api/analytics/summary?pool_id=<pool_id>
```
- Verify trend data points are correctly spaced
- Verify summary includes: avg FCR, avg SGR, total feed, total biomass, survival rate

### Chain 4: Pool + Batch Management

**Step 1 — Pool CRUD**
```
POST /api/pools
Body: {"name": "Expert-Test-Pool-A1", "capacity": 5000, "location": "Indoor-Workshop-1", "type": "recirculating"}
```
- Extract pool_id
```
GET /api/pools  -> verify new pool in list
PUT /api/pools/{pool_id}  Body: {"capacity": 6000}  -> verify update
DELETE /api/pools/{pool_id}  -> verify deletion
```

**Step 2 — Batch Lifecycle**
```
POST /api/batches
Body: {"pool_id": "<pool_id>", "species": "atlantic_salmon", "initial_count": 5000, "initial_avg_weight": 0.1, "start_date": "<today>"}
```
- Extract batch_id
```
GET /api/batches/{batch_id}/summary  -> verify initial state
POST /api/batches/{batch_id}/harvest-lock  -> lock for harvest
GET /api/batches/{batch_id}/summary  -> verify harvest calculation: initial biomass, final biomass, survival rate, FCR
```

### Chain 5: Environment Monitoring

**Step 1 — Current Data**
```
GET /api/environment/current?pool_id=<pool_id>
```
- Verify response contains: dissolved_oxygen, temperature, pH, ammonia_nitrogen
- Verify values within plausible ranges (DO: 6-10 mg/L, temp: 8-16 degrees C, pH: 6.5-8.0, NH3: 0-0.05 mg/L)

**Step 2 — Historical Time-Series**
```
GET /api/environment/history?pool_id=<pool_id>&start=2026-07-01T00:00:00Z&end=2026-08-01T00:00:00Z&metric=dissolved_oxygen&interval=1h
```
- Verify TimescaleDB time-series continuity: no gaps > 2 intervals
- Verify sampling interval matches requested interval
- Verify data points count matches expected (~744 hourly points for 31 days)

**Step 3 — Manual Data Entry**
```
POST /api/environment/record
Body: {"pool_id": "<pool_id>", "dissolved_oxygen": 7.5, "temperature": 12.3, "pH": 7.2, "ammonia_nitrogen": 0.02, "recorded_at": "<now>"}
```
- Verify 201 response
- Query history to verify new record appears

### Auxiliary Module Tests

**Auth (7 endpoints):** register new user, verify role assignment, test token refresh with near-expiry token, verify role-based access control (admin vs operator vs viewer)

**Crawl (9 endpoints):** start full-site crawl -> pause -> resume -> stop, verify state transitions; single-page fetch via `/api/crawl/fetch-url`; preset site crawl

**Agent (2 endpoints):** `GET /api/agent/decisions` -> verify Curator filter records and Scorer filter records; `GET /api/agent/stats` -> verify decision statistics

**Dashboard (18 pages):** verify each page loads, data renders, charts display, interactions work (filter, sort, paginate); user management CRUD + permission matrix

## Validation Criteria

| Dimension | Criteria |
|-----------|----------|
| Calculation precision | Azevedo formula result deviation < 0.1% |
| Alert latency | Anomaly injection to alert creation <= 2s |
| WebSocket push | WS message delivery <= 2s |
| SSE event stream | Event order correct (rewrite -> intent -> retrieval -> generation), no dropped events |
| FCR range | Salmon typical FCR 1.0 - 1.3, flagged if outside |
| SGR formula | SGR = (ln(W2) - ln(W1)) / days * 100, verified per data point |
| Coverage delta | Post-test coverage >= pre-test coverage |
| Audit quality | All 5 scenario scores >= 60 |
| Time-series | No gaps > 2 intervals in historical data |
| FAO fallback | Azevedo out-of-range triggers FAO model automatically |

## Test Report

After all chains complete, generate a structured report:

```
=== Expert Test Report ===
Date: <timestamp>
Base URL: <url>

Summary:
  Total: X | Pass: X | Fail: X | Skip: X

Chain Results:
  1. RAG QA Precision:     PASS/FAIL (X/X cases)
  2. Simulator->Alert:     PASS/FAIL (X/X cases)
  3. Feeding+Analytics:    PASS/FAIL (X/X cases)
  4. Pool+Batch:           PASS/FAIL (X/X cases)
  5. Environment:          PASS/FAIL (X/X cases)

Performance:
  API response P50: Xms | P95: Xms | P99: Xms
  Alert latency: Xms (target <= 2000ms)
  WS push latency: Xms (target <= 2000ms)

Coverage Delta:
  Pre-test:  X% | Post-test: Y% | Delta: +Z%

Failed Cases:
  [list each failure with endpoint, request, expected, actual, diff]

Key Findings:
  [notable issues, formula deviations, performance concerns]
```
