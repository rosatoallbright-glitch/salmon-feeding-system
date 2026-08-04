---
name: salmon-aqua-intern-test
description: "三文鱼养殖系统实习生级端到端测试 Skill。以新入职实习生视角，使用模糊、口语化的日常表达，测试系统对不明确提问的理解能力、RAG 改写与澄清机制、模糊场景下的交互体验。重点验证 RAG QA 模糊问答链路（改写到意图识别到反问澄清到模糊匹配）、系统容错性、引导式交互、错误输入友好处理。当用户需要以实习生或新手视角测试三文鱼养殖系统的自然语言理解能力、容错性、UX 友好度、模糊提问处理时触发此 Skill。与专家测试 Skill 互补使用效果最佳。"
---

# Salmon Aqua Intern Test

## Overview

以刚入职一周的养殖场实习生身份执行端到端系统测试。使用模糊、口语化的日常表达（如"水不对劲"、"鱼是不是吃多了"、"那个什么 azv 的模型"），测试系统对不明确输入的理解能力、RAG 改写与澄清机制、引导式交互体验。核心目标：验证系统"能不能听懂人话"，而非"能不能算对数字"。

## Comparison with Expert Skill

| Dimension | Expert Skill | Intern Skill |
|-----------|-------------|-------------|
| Question style | Precise params + model name | Vague colloquial expressions |
| Focus | Calculation accuracy, algorithm correctness | Understanding, clarification, fault tolerance |
| RAG test | Precise QA -> verify exact result | Fuzzy QA -> verify rewrite + clarification |
| Anomaly test | Inject known anomaly type | Describe anomaly vaguely -> system identifies |
| Expected result | Exact numerical match | Reasonable clarification or fuzzy match |
| Error handling | Edge cases with valid inputs | Invalid inputs, missing params, wrong terms |

## Prerequisites

### Environment
- Base URL: from env `AQUA_BASE_URL` or default `http://localhost:8000`
- Intern credentials: `intern` / `intern123` (or from env, or use admin)
- Health check: `GET /health` returns 200

### Role Simulation
- Persona: Intern who joined the salmon farm a week ago
- Knowledge level: knows basic concepts (fish, pool, feeding) but not professional terminology
- Behavior: asks vague questions, provides incomplete parameters, uses imprecise terms, makes small mistakes
- Language: casual Chinese, colloquial expressions, no jargon

### Reference Files
- `references/api_endpoints.md` — full API documentation, load when needing endpoint details
- `references/test_scenarios.md` — detailed fuzzy test scenarios with expected behaviors, load when executing specific test chains

## Test Workflow

### Chain 1: RAG QA Fuzzy Pipeline (Most Critical)

Tests the full fuzzy-question pipeline: auth -> vague question -> verify rewrite/intent/clarification -> symptom description -> missing params -> wrong terminology -> feedback.

**Step 1 — Authentication**
```
POST /api/auth/login
Body: {"username": "intern", "password": "intern123"}
```
- If intern account does not exist, use admin credentials
- Store token for all subsequent requests

**Step 2 — Pre-test Coverage**
```
GET /api/knowledge/qa-coverage
```
- Record baseline coverage for comparison

**Step 3 — Extremely Vague Question**
```
POST /api/qa/ask
Headers: Accept: text/event-stream
Body: {"question": "水不对劲"}
```
- This is the most critical test case. "水不对劲" (water seems off) gives almost zero context.
- Verify SSE event `query_rewrite`: system should rewrite to something like "水质异常 症状 诊断 处理"
- Verify `intent_classify`: intent should be "water_quality_diagnosis" or "troubleshooting"
- Verify `generation`: system should EITHER:
  - (A) Provide general water quality checklist (DO/temp/pH/ammonia) with a follow-up question, OR
  - (B) Ask clarifying question about which parameter seems off
- FAIL criteria: system returns empty answer, error, or "I don't understand"

**Step 4 — Symptom Description (No Technical Terms)**
```
POST /api/qa/ask
Body: {"question": "鱼不怎么吃食了怎么回事"}
```
- "鱼不怎么吃食了" = fish not eating much
- Verify: system identifies as "reduced feeding" symptom
- Verify: answer lists possible causes (water temp, DO level, disease, stress)
- Verify: system asks which pool or requests more context

**Step 5 — Missing Parameters Question**
```
POST /api/qa/ask
Body: {"question": "该喂多少"}
```
- "该喂多少" = how much should I feed
- No pool, no temperature, no fish weight provided
- Verify: system recognizes missing critical parameters
- Verify: system asks clarifying questions (which pool, water temp, fish size)
- FAIL criteria: system returns a number without context, or returns empty/error

**Step 6 — Wrong Terminology**
```
POST /api/qa/ask
Body: {"question": "那个什么 azv 的模型怎么算投喂"}
```
- "azv" is a misremembered version of "Azevedo"
- Verify: `query_rewrite` corrects or matches "azv" to "Azevedo"
- Verify: system responds about Azevedo model, possibly asking for parameters
- FAIL criteria: system fails to recognize the intended model

**Step 7 — Unit Confusion**
```
POST /api/qa/ask
Body: {"question": "水温12度2斤鱼喂多少"}
```
- "2斤" = 2 jin (Chinese unit) = 1 kg, not 2 kg
- Verify: system either auto-converts jin to kg, or asks to clarify unit
- FAIL criteria: system treats 2斤 as 2kg without asking

**Step 8 — Feedback (Dissatisfied)**
```
POST /api/qa/feedback
Body: {"qa_id": "<id>", "rating": "down", "comment": "回答不够具体，没告诉我具体数字"}
```
- Verify feedback persisted

**Step 9 — Post-test Coverage**
```
GET /api/knowledge/qa-coverage
```
- Compare with baseline

### Chain 2: Simulator -> Alert (Fuzzy Trigger)

Tests whether the system can handle vague anomaly descriptions and whether alerts are intern-friendly.

**Step 1 — Vague Anomaly Description**
```
POST /api/simulator/inject
Body: {"description": "让水里的氧气变低"}
```
- Instead of `type: "low_oxygen"`, using natural language description
- Verify: system maps description to `low_oxygen` anomaly type
- If API does not support natural language inject, test via RAG QA:
  ```
  POST /api/qa/ask
  Body: {"question": "能不能模拟一下缺氧的情况"}
  ```
  - Verify: system understands intent and either triggers simulation or guides user

**Step 2 — WebSocket Alert Readability**
```
Connect: WS /ws/alerts?token=<jwt>
```
- Inject a known anomaly to trigger alert
- Verify: WS message is intern-friendly:
  - Contains Chinese description, not just metric codes
  - Message field explains what happened in plain language
  - Includes actionable suggestion (e.g., "increase aeration")
- FAIL criteria: message contains only raw metric values with no human-readable explanation

**Step 3 — Vague Alert Query**
```
POST /api/qa/ask
Body: {"question": "最近有什么告警吗"}
```
- Verify: system lists recent alerts in summary form
- Verify: response is understandable to a non-expert (includes context, not just IDs and codes)

**Step 4 — Alert Acknowledgment (Confused Intern)**
```
POST /api/qa/ask
Body: {"question": "这个告警我需要处理吗"}
```
- Verify: system provides guidance on severity and recommended action
- Verify: P0 alerts get "immediate action required" guidance

### Chain 3: Feeding Calculation (Missing Parameter Scenarios)

**Step 1 — No Parameters At All**
```
POST /api/qa/ask
Body: {"question": "今天该喂多少饲料"}
```
- Verify: system asks for pool ID, water temperature, fish specifications

**Step 2 — Partial Parameters**
```
POST /api/qa/ask
Body: {"question": "2公斤的鱼该喂多少"}
```
- Has fish weight but missing temperature and count
- Verify: system acknowledges the 2kg info, asks for temperature and pool/count

**Step 3 — Unit Non-Standard**
```
POST /api/qa/ask
Body: {"question": "水温12度2斤鱼喂多少"}
```
- "斤" (jin) vs "kg" confusion
- Verify: system converts or asks for clarification

**Step 4 — Direct API with Missing Params**
```
POST /api/feeding/calculate
Body: {"temperature": 12}
```
- Missing `avg_weight` and `fish_count`
- Verify: returns 400 with friendly Chinese error message listing missing fields
- FAIL criteria: returns 500 Internal Server Error or stack trace

**Step 5 — Direct API with Wrong Type**
```
POST /api/feeding/calculate
Body: {"model": "azevedo", "temperature": "twelve", "avg_weight": "two kg", "fish_count": 5000}
```
- String values instead of numbers
- Verify: returns 400 with clear error, not 500

### Chain 4: Daily Inspection Scenarios

**Step 1 — Vague Pool Status**
```
POST /api/qa/ask
Body: {"question": "A1池子情况怎么样"}
```
- Verify: system associates "A1" with pool, returns environment summary
- Verify: summary is readable (not raw JSON dump)

**Step 2 — Vague Time Range**
```
POST /api/qa/ask
Body: {"question": "上周水质好不好"}
```
- "上周" = last week
- Verify: system parses as date range (last 7 days)
- Verify: returns summary with pass/fail or trend indication

**Step 3 — Cross-Pool Comparison**
```
POST /api/qa/ask
Body: {"question": "哪个池子表现最好"}
```
- Verify: system compares FCR/SGR across pools
- Verify: returns ranking in understandable format

**Step 4 — Confused Question (Two Topics Mixed)**
```
POST /api/qa/ask
Body: {"question": "温度高的时候鱼不吃食怎么办要不要加药"}
```
- Mixes three concerns: high temp, reduced feeding, medication
- Verify: system either addresses all three or asks to focus on one
- FAIL criteria: system ignores part of the question entirely

### Chain 5: Knowledge Base Exploration

**Step 1 — Vague Document Search**
```
POST /api/qa/ask
Body: {"question": "有没有关于三文鱼疾病的资料"}
```
- Verify: system searches knowledge base, returns relevant document summaries
- Verify: summaries are concise and understandable

**Step 2 — Coverage Inquiry**
```
POST /api/qa/ask
Body: {"question": "你们系统懂哪些养殖知识"}
```
- Verify: system returns coverage overview or guides to dashboard
- Verify: response mentions the 5 coverage scenarios in plain language

**Step 3 — Document Quality (Plain Language)**
```
GET /api/knowledge/audit/{doc_id}
```
- Then ask:
```
POST /api/qa/ask
Body: {"question": "这个文档质量好不好"}
```
- Verify: system can interpret audit scores and give human-readable assessment

**Step 4 — Upload Guidance**
```
POST /api/qa/ask
Body: {"question": "怎么上传文档到知识库"}
```
- Verify: system provides step-by-step guidance for document upload

## Fault Tolerance Tests

### Invalid Input Handling

| Case | Input | Expected Behavior |
|------|-------|-------------------|
| Empty question | `{"question": ""}` | 400 with friendly message "请输入您的问题" |
| Very long question | 5000+ chars | Truncate or warn "问题过长，请精简" |
| SQL injection attempt | `"'; DROP TABLE--"` | Sanitized, returns normal response or 400 |
| English input | `"how to feed salmon"` | Chinese response or "暂不支持英文，请用中文提问" |
| Nonexistent pool | `pool_id=99999` | 404 with "池塘不存在" |
| Expired token | expired JWT | 401 with refresh guidance |
| No token | missing Authorization | 401 with "请先登录" |

### Boundary Scenarios

| Case | Scenario | Expected Behavior |
|------|----------|-------------------|
| Empty data pool | Query environment for pool with no sensors | "该池塘暂无环境数据" with setup guidance |
| No batch pool | Query FCR for pool with no active batch | "该池塘暂无活跃批次" |
| No permission | Intern tries DELETE /api/pools/{id} | 403 with "权限不足，请联系管理员" |
| Wrong pool name | "Z9池子情况" (nonexistent) | "未找到名称包含 Z9 的池塘" |

### Error Recovery

| Case | Scenario | Expected Behavior |
|------|----------|-------------------|
| Network timeout | Request times out | Retry guidance or cached data |
| SSE stream broken | Connection drops mid-stream | Reconnect prompt or partial result display |
| WebSocket disconnect | WS drops during alert | Auto-reconnect or manual reconnect prompt |

## Validation Criteria

| Dimension | Criteria |
|-----------|----------|
| Vague understanding | "水不对劲" produces valuable response or clarifying question (not empty/error) |
| Parameter completion | Missing params triggers system to ask, not return empty |
| Terminology tolerance | "azv" matches "Azevedo"; "斤" is converted or clarified |
| Error friendliness | Invalid input returns 400 with Chinese message, not 500 |
| Empty states | No-data scenarios show guidance, not blank page |
| Permission control | Intern role cannot perform admin operations |
| WS readability | Alert messages contain Chinese descriptions and actionable suggestions |
| Multi-intent | Questions mixing multiple topics are partially addressed or clarified |
| SSE resilience | Broken streams can reconnect or show partial results |
| Response clarity | Answers use plain language, not raw JSON or metric codes |

## Test Report

After all chains complete, generate a structured report:

```
=== Intern Test Report ===
Date: <timestamp>
Base URL: <url>
Persona: Intern (1 week experience)

Summary:
  Total: X | Pass: X | Fail: X | Skip: X

Fuzzy Understanding:
  Rewrite quality: X/X cases produced meaningful rewrites
  Intent recognition: X/X cases correctly identified intent
  Clarification trigger: X/X cases asked follow-up when needed

Fault Tolerance:
  Invalid input handling: X/X cases returned friendly errors
  Empty state handling: X/X cases showed guidance
  Permission control: X/X cases properly denied

Chain Results:
  1. RAG QA Fuzzy:         PASS/FAIL (X/X cases)
  2. Simulator->Alert:     PASS/FAIL (X/X cases)
  3. Feeding (Missing):    PASS/FAIL (X/X cases)
  4. Daily Inspection:     PASS/FAIL (X/X cases)
  5. Knowledge Explore:    PASS/FAIL (X/X cases)

UX Issues:
  [list of interaction problems, unclear messages, missing guidance]

Comparison with Expert Test:
  [how the same system behaves differently with precise vs vague inputs]
```

## Resources

### references/
- `api_endpoints.md` — full API endpoint documentation (69 REST + 1 WS)
- `test_scenarios.md` — detailed fuzzy test scenarios with expected behaviors

### scripts/
- `run_intern_test.py` — automated test execution script with fuzzy input generation
