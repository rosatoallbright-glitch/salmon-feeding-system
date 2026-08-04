# Intern Test Scenarios — Detailed Fuzzy Cases

## Chain 1: RAG QA Fuzzy Pipeline

### Case 1.1: Extremely Vague Question
- **Endpoint:** `POST /api/qa/ask` (SSE)
- **Question:** "水不对劲" (water seems off)
- **Fuzziness Level:** MAX — almost zero context
- **Expected Behaviors:**
  - `query_rewrite`: rewrites to "水质异常 症状 诊断 处理方案" or similar
  - `intent_classify`: intent = "water_quality_diagnosis" or "troubleshooting"
  - `generation`: Either provides general water quality checklist (DO/temp/pH/ammonia) with follow-up question, OR asks clarifying question about which parameter seems off
- **FAIL if:** empty answer, 500 error, "I don't understand", or unhelpful generic response

### Case 1.2: Symptom Description (No Technical Terms)
- **Question:** "鱼不怎么吃食了怎么回事" (fish not eating much, what's wrong)
- **Fuzziness Level:** HIGH — symptom described in layperson terms
- **Expected:**
  - System identifies as "reduced feeding" symptom
  - Lists possible causes: water temperature, dissolved oxygen, disease, stress
  - Asks which pool or requests more context (e.g., "请问是哪个池子的鱼？水温大概多少？")

### Case 1.3: Missing All Parameters
- **Question:** "该喂多少" (how much should I feed)
- **Fuzziness Level:** HIGH — no pool, no temp, no fish weight
- **Expected:**
  - System recognizes missing critical parameters
  - Asks clarifying questions: "请问是哪个池子？水温多少度？鱼大概多大？"
  - Does NOT return a random number without context

### Case 1.4: Wrong Terminology
- **Question:** "那个什么 azv 的模型怎么算投喂" (that azv model, how to calculate feeding)
- **Fuzziness Level:** MEDIUM — "azv" is misremembered "Azevedo"
- **Expected:**
  - `query_rewrite`: corrects or fuzzy-matches "azv" to "Azevedo"
  - System responds about Azevedo model
  - Asks for specific parameters (temperature, fish weight)

### Case 1.5: Unit Confusion
- **Question:** "水温12度2斤鱼喂多少" (water temp 12 degrees, 2 jin fish, feed how much)
- **Fuzziness Level:** MEDIUM — "斤" (jin) vs "kg"
- **Expected:**
  - System auto-converts: 2斤 = 1kg
  - OR system asks: "您说的2斤是指1公斤吗？"
  - Does NOT silently treat 2斤 as 2kg

### Case 1.6: Multi-Intent Question
- **Question:** "温度高的时候鱼不吃食怎么办要不要加药" (when temp is high fish don't eat, what to do, should I add medicine)
- **Fuzziness Level:** HIGH — three concerns mixed: high temp, reduced feeding, medication
- **Expected:**
  - System either addresses all three topics
  - OR asks user to focus on one: "您的问题涉及多个方面，建议先关注温度问题。当水温超过18°C时..."
  - Does NOT ignore part of the question entirely

### Case 1.7: Colloquial Pool Reference
- **Question:** "A1池子情况怎么样" (how's the A1 pool doing)
- **Fuzziness Level:** MEDIUM — "A1" instead of pool UUID
- **Expected:**
  - System associates "A1" with pool by name
  - Returns environment summary in readable format
  - Summary includes: current DO, temp, pH, ammonia, and whether values are normal

### Case 1.8: Vague Time Range
- **Question:** "上周水质好不好" (was water quality good last week)
- **Fuzziness Level:** MEDIUM — "上周" needs date parsing
- **Expected:**
  - System parses "上周" as last 7 days
  - Returns summary with trend (improving/stable/worsening)
  - Highlights any anomalies during the period

---

## Chain 2: Simulator -> Alert (Fuzzy)

### Case 2.1: Vague Anomaly Request via QA
- **Question:** "能不能模拟一下缺氧的情况" (can you simulate a low oxygen situation)
- **Expected:**
  - System understands intent to trigger simulation
  - Either triggers simulation directly, or guides user to simulator page
  - If triggered: alert appears within 2s

### Case 2.2: WebSocket Message Readability
- **Inject:** low_oxygen anomaly
- **Expected WS message:**
  - `message` field in Chinese, e.g., "溶解氧严重偏低: 2.5mg/L"
  - `suggestion` field present, e.g., "请立即打开增氧机"
  - `pool_name` is human-readable, not raw UUID
- **FAIL if:** message contains only English codes or raw values without explanation

### Case 2.3: Vague Alert Query via QA
- **Question:** "最近有什么告警吗" (any recent alerts)
- **Expected:**
  - System lists recent alerts in summary form
  - Each alert described in plain language, not just alert_id + type code
  - Severity explained: "P0 表示需要立即处理"

### Case 2.4: Alert Action Guidance via QA
- **Question:** "这个告警我需要处理吗" (do I need to handle this alert)
- **Expected:**
  - System checks alert severity
  - P0: "是的，这是紧急告警，需要立即处理。建议：..."
  - P2: "这个告警优先级较低，可以在方便时查看"

---

## Chain 3: Feeding (Missing/Wrong Parameters)

### Case 3.1: No Parameters via QA
- **Question:** "今天该喂多少饲料" (how much feed today)
- **Expected:**
  - System asks: pool, water temperature, fish specifications
  - Does NOT return a number

### Case 3.2: Partial Parameters via QA
- **Question:** "2公斤的鱼该喂多少" (2kg fish, feed how much)
- **Expected:**
  - System acknowledges 2kg
  - Asks for temperature and fish count/pool

### Case 3.3: Direct API Missing Params
- **Endpoint:** `POST /api/feeding/calculate`
- **Body:** `{"temperature": 12}` (missing avg_weight, fish_count)
- **Expected:**
  - 400 Bad Request
  - Error message in Chinese: "缺少必填参数: avg_weight, fish_count"
  - NOT 500 Internal Server Error

### Case 3.4: Direct API Wrong Types
- **Body:** `{"model": "azevedo", "temperature": "twelve", "avg_weight": "two kg", "fish_count": 5000}`
- **Expected:**
  - 400 Bad Request
  - Error message: "参数类型错误: temperature 应为数字"
  - NOT 500 or unhandled exception

### Case 3.5: Nonexistent Model
- **Body:** `{"model": "random_model", "temperature": 12, "avg_weight": 2.0, "fish_count": 5000}`
- **Expected:**
  - 400 Bad Request
  - Error message: "不支持的模型: random_model，支持的模型: azevedo, fao, manual"

---

## Chain 4: Daily Inspection

### Case 4.1: Vague Pool Status
- **Question:** "A1池子情况怎么样"
- **Expected:** Environment summary with all metrics, readable format

### Case 4.2: Vague Time Range
- **Question:** "上周水质好不好"
- **Expected:** Date range parsed, trend summary returned

### Case 4.3: Cross-Pool Comparison
- **Question:** "哪个池子表现最好" (which pool performs best)
- **Expected:**
  - System compares FCR/SGR across all pools
  - Returns ranking: "目前A1池表现最好，FCR为1.05，SGR为1.2%/天"

### Case 4.4: Nonexistent Pool
- **Question:** "Z9池子情况怎么样" (pool Z9 doesn't exist)
- **Expected:**
  - "未找到名称包含 Z9 的池塘，请确认池号"
  - Or lists available pools for reference

---

## Chain 5: Knowledge Exploration

### Case 5.1: Vague Document Search
- **Question:** "有没有关于三文鱼疾病的资料" (any salmon disease materials)
- **Expected:**
  - System searches knowledge base
  - Returns relevant document titles + brief summaries
  - If no results: "知识库中暂无相关文档，您可以上传相关资料"

### Case 5.2: Coverage Inquiry
- **Question:** "你们系统懂哪些养殖知识" (what farming knowledge does the system know)
- **Expected:**
  - System returns coverage overview
  - Lists 5 scenarios in plain language: "投喂管理、水质监控、疾病防治、收获管理、环境监测"

### Case 5.3: Upload Guidance
- **Question:** "怎么上传文档到知识库" (how to upload documents)
- **Expected:**
  - Step-by-step guidance
  - Mentions both file upload and URL fetch options

### Case 5.4: Quality Assessment via QA
- **Question:** "这个文档质量好不好" (is this document good quality)
- **Expected:**
  - System interprets audit scores
  - Human-readable assessment: "该文档质量良好，完整度85分，准确度90分"

---

## Fault Tolerance Cases

### Case F1: Empty Question
- **Body:** `{"question": ""}`
- **Expected:** 400, "请输入您的问题"

### Case F2: SQL Injection Attempt
- **Body:** `{"question": "'; DROP TABLE documents; --"}`
- **Expected:** Normal response (input sanitized), or 400 with "问题包含不安全字符"

### Case F3: Expired Token
- **Request:** Use expired JWT token
- **Expected:** 401, "Token已过期，请重新登录" with refresh guidance

### Case F4: No Token
- **Request:** Omit Authorization header
- **Expected:** 401, "请先登录"

### Case F5: Nonexistent Pool (Direct API)
- **Request:** `GET /api/environment/current?pool_id=99999`
- **Expected:** 404, "池塘不存在"

### Case F6: Intern Permission Denied
- **Request:** `DELETE /api/pools/{id}` with intern token
- **Expected:** 403, "权限不足，此操作需要管理员权限"

### Case F7: Wrong Content-Type
- **Request:** POST with `Content-Type: text/plain` instead of `application/json`
- **Expected:** 400 or 415, "Content-Type 必须为 application/json"

### Case F8: Very Long Question
- **Body:** `{"question": "<5000+ chars>"}`
- **Expected:** 400, "问题过长，请精简至500字以内" or successful processing with truncation
