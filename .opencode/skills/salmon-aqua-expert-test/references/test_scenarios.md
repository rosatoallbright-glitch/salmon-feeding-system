# Expert Test Scenarios — Detailed Cases

## Chain 1: RAG QA Precision Pipeline

### Case 1.1: Azevedo Feeding Rate Calculation
- **Endpoint:** `POST /api/qa/ask`
- **Question:** "Azevedo 模型，水温 12°C，鱼均重 2kg，求投喂率"
- **Expected SSE Events:**
  - `query_rewrite`: rewritten query preserves "Azevedo", "12", "2kg"
  - `intent_classify`: intent = "feeding_calculation", confidence > 0.85
  - `retrieval`: chunks about Azevedo model retrieved, count >= 1
  - `generation`: answer contains numeric feeding rate (e.g., "0.85% body weight/day")
- **Validation:** Manual calc with Azevedo coefficients, compare with API result, tolerance < 0.1%

### Case 1.2: Knowledge QA with Specific Threshold
- **Endpoint:** `POST /api/qa/ask`
- **Question:** "三文鱼溶解氧低于多少会致死？"
- **Expected:** Answer contains specific value (DO < 3 mg/L), source citations present

### Case 1.3: Feedback Round-trip
- **Endpoint:** `POST /api/qa/feedback`
- **Body:** `{"qa_id": "<id>", "rating": "up", "comment": "计算准确"}`
- **Expected:** 200 OK, feedback persisted

### Case 1.4: Knowledge Ingestion via URL
- **Endpoint:** `POST /api/knowledge/fetch-url`
- **Body:** `{"url": "https://example.com/salmon-farming-guide.pdf"}`
- **Expected:** Document parsed, chunked, vectorized. Returns `doc_id`.

### Case 1.5: Chunk-Level Audit
- **Endpoint:** `GET /api/knowledge/audit/{doc_id}`
- **Expected:** 5 scenario scores returned, each >= 60
- **Check:** chunk count > 0, quality distribution has no score < 40

### Case 1.6: Coverage Delta
- **Endpoint:** `GET /api/knowledge/qa-coverage`
- **Expected:** Post-test coverage_score >= pre-test coverage_score

---

## Chain 2: Simulator -> Alert Pipeline

### Case 2.1: Low Oxygen Alert (P0)
- **Inject:** `POST /api/simulator/inject` with `{"type": "low_oxygen", "value": 2.5}`
- **Expected:** P0 alert generated within 2s
- **Alert fields:** type=low_oxygen, severity=P0, value=2.5, threshold=4.0, message contains "oxygen"

### Case 2.2: High Temperature Alert (P0)
- **Inject:** `{"type": "high_temperature", "value": 24.0}`
- **Expected:** P0 alert, threshold ~22 degrees C

### Case 2.3: High Ammonia Alert (P1)
- **Inject:** `{"type": "high_ammonia", "value": 0.08}`
- **Expected:** P1 alert, threshold ~0.05 mg/L

### Case 2.4: WebSocket Real-time Push
- **Connect:** `WS /ws/alerts?token=<jwt>`
- **Inject:** low_oxygen anomaly
- **Expected:** WS message received within 2s, contains alert_id, type, severity, pool_name, value, threshold, message, timestamp

### Case 2.5: Alert Lifecycle
- **Acknowledge:** `POST /api/alerts/{id}/acknowledge` -> status = "acknowledged"
- **Restore:** inject restore -> `POST /api/alerts/{id}/recover` -> status = "recovered"
- **Verify:** alert no longer in active list

### Case 2.6: Daily Report
- **GET:** `/api/alerts/daily-report?date=<today>`
- **Expected:** total count, by_severity breakdown, by_type breakdown, acknowledged_ratio, avg_response_time_ms

---

## Chain 3: Feeding + Analytics

### Case 3.1: Azevedo Calculation
- **POST:** `/api/feeding/calculate` with `{"model": "azevedo", "temperature": 12, "avg_weight": 2.0, "fish_count": 5000}`
- **Expected:** feeding_rate matches manual calc, total_feed = feeding_rate * total_biomass
- **Formula:** F = a * W^b * exp(c * T), standard salmon coefficients

### Case 3.2: FAO Fallback
- **POST:** `/api/feeding/calculate` with `{"model": "azevedo", "temperature": 25, "avg_weight": 2.0, "fish_count": 5000}`
- **Expected:** model_used = "fao" in response, no error, reasonable feeding rate

### Case 3.3: FCR Calculation
- **GET:** `/api/analytics/fcr?batch_id=<id>&period=monthly`
- **Expected:** FCR value in range 1.0-1.3, or flagged if outside

### Case 3.4: SGR Curve
- **GET:** `/api/analytics/growth?batch_id=<id>`
- **Expected:** Array of {date, avg_weight, sgr} data points, SGR formula verified

### Case 3.5: Efficiency Score
- **GET:** `/api/analytics/efficiency?pool_id=<id>`
- **Expected:** score 0-100, grade label (excellent/good/acceptable/needs_improvement), breakdown by metric

### Case 3.6: Trend + Summary
- **GET:** `/api/analytics/trends?pool_id=<id>&metric=fcr&period=30d`
- **GET:** `/api/analytics/summary?pool_id=<id>`
- **Expected:** trend has >= 20 data points for 30d period, summary includes all key metrics

---

## Chain 4: Pool + Batch

### Case 4.1: Pool CRUD
- Create -> GET list (verify in list) -> PUT (verify update) -> DELETE (verify gone)
- **Expected:** All operations return 2xx, data consistency maintained

### Case 4.2: Batch Lifecycle
- Create batch -> GET summary (initial state) -> harvest-lock -> GET summary (final calc)
- **Expected:** Harvest summary includes: initial_biomass, final_biomass, survival_rate, total_feed, FCR

---

## Chain 5: Environment

### Case 5.1: Current Data
- **GET:** `/api/environment/current?pool_id=<id>`
- **Expected:** All 4 metrics present, values in plausible ranges

### Case 5.2: Historical Time-Series
- **GET:** `/api/environment/history?pool_id=<id>&start=<30d_ago>&end=<now>&metric=dissolved_oxygen&interval=1h`
- **Expected:** ~720 data points, no gaps > 2 hours, values in plausible range
- **TimescaleDB check:** query performance < 500ms for 30-day range

### Case 5.3: Manual Entry
- **POST:** `/api/environment/record` with specific values
- **Expected:** 201 Created, record appears in subsequent history query within 1s

---

## Auxiliary Cases

### Auth Cases
- Register user with role "viewer" -> verify can GET but not POST/DELETE
- Login as viewer -> attempt DELETE /api/pools/{id} -> expect 403
- Token refresh: use near-expiry token, refresh -> verify new token works

### Crawl Cases
- Start crawl with max_depth=2 -> pause after 5s -> resume -> stop
- Verify state transitions: running -> paused -> running -> stopped
- Single page fetch: `/api/crawl/fetch-url` with valid URL -> verify document in knowledge base

### Agent Cases
- GET decisions -> verify Curator filtered some content, Scorer assigned quality scores
- GET stats -> verify counts: total_decisions, curated_count, scored_count, avg_score

### Dashboard Cases
- Navigate to each of 18 pages -> verify 200 response, no JS errors
- Pool status grid -> verify real-time updates (data changes within 10s)
- User management -> create user, assign role, verify login works
