#!/usr/bin/env python3
"""
Salmon Aquaculture Intern Test Runner

Automated end-to-end test execution with fuzzy, vague, colloquial inputs.
Tests the system's natural language understanding, clarification mechanisms,
fault tolerance, and UX friendliness from an intern's perspective.

Usage:
    python run_intern_test.py --base-url http://localhost:8000
    python run_intern_test.py --base-url http://localhost:8000 --chain 1,3
    python run_intern_test.py --base-url http://localhost:8000 --chain 1 --report

Requirements:
    pip install requests websocket-client
"""

import sys
import json
import time
import argparse
import requests
from datetime import datetime, timezone

try:
    import websocket
except ImportError:
    websocket = None
    print("Warning: websocket-client not installed. WS tests will be skipped.")
    print("Install with: pip install websocket-client")


# ---- Fuzzy Question Bank ----
# Organized by fuzziness level and test purpose

FUZZY_QUESTIONS = {
    # Chain 1: RAG QA Fuzzy
    "extremely_vague": "水不对劲",
    "symptom_layperson": "鱼不怎么吃食了怎么回事",
    "missing_all_params": "该喂多少",
    "wrong_terminology": "那个什么 azv 的模型怎么算投喂",
    "unit_confusion": "水温12度2斤鱼喂多少",
    "multi_intent": "温度高的时候鱼不吃食怎么办要不要加药",
    "colloquial_pool": "A1池子情况怎么样",
    "vague_time": "上周水质好不好",
    "cross_pool_compare": "哪个池子表现最好",
    "nonexistent_pool": "Z9池子情况怎么样",
    # Chain 2: Simulator via QA
    "vague_simulate": "能不能模拟一下缺氧的情况",
    "vague_alert_query": "最近有什么告警吗",
    "alert_action_guidance": "这个告警我需要处理吗",
    # Chain 3: Feeding via QA
    "no_params_feeding": "今天该喂多少饲料",
    "partial_params_feeding": "2公斤的鱼该喂多少",
    # Chain 5: Knowledge
    "vague_doc_search": "有没有关于三文鱼疾病的资料",
    "coverage_inquiry": "你们系统懂哪些养殖知识",
    "upload_guidance": "怎么上传文档到知识库",
}

# Invalid inputs for fault tolerance testing
INVALID_INPUTS = {
    "empty": "",
    "sql_injection": "'; DROP TABLE documents; --",
    "very_long": "鱼" * 5001,
    "english": "how to feed salmon properly",
}


class InternTestRunner:
    """Intern-level test runner with fuzzy inputs and tolerance validation."""

    def __init__(self, base_url, username="intern", password="intern123"):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.token = None
        self.refresh_token = None
        self.results = []
        self.performance = []
        self.rewrite_quality = {"total": 0, "good": 0}
        self.clarification_trigger = {"total": 0, "triggered": 0}

    def _headers(self):
        h = {"Content-Type": "application/json"}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def _record(
        self,
        chain,
        case,
        endpoint,
        method,
        passed,
        detail="",
        expected=None,
        actual=None,
        latency_ms=None,
        rewrite_ok=None,
        clarification_ok=None,
    ):
        self.results.append(
            {
                "chain": chain,
                "case": case,
                "endpoint": endpoint,
                "method": method,
                "passed": passed,
                "detail": detail,
                "expected": expected,
                "actual": actual,
                "latency_ms": latency_ms,
            }
        )
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {case}: {detail}")
        if latency_ms is not None:
            self.performance.append(latency_ms)
        if rewrite_ok is not None:
            self.rewrite_quality["total"] += 1
            if rewrite_ok:
                self.rewrite_quality["good"] += 1
        if clarification_ok is not None:
            self.clarification_trigger["total"] += 1
            if clarification_ok:
                self.clarification_trigger["triggered"] += 1

    def _request(self, method, path, **kwargs):
        url = f"{self.base_url}{path}"
        kwargs.setdefault("headers", self._headers())
        kwargs.setdefault("timeout", 30)
        t0 = time.time()
        try:
            resp = requests.request(method, url, **kwargs)
            latency = (time.time() - t0) * 1000
            return resp, latency
        except requests.exceptions.RequestException:
            latency = (time.time() - t0) * 1000
            return None, latency

    def _ask_sse(self, question, case_num, chain_num, expectations):
        """Send a question via SSE and parse events. Returns events dict."""
        resp, lat = self._request(
            "POST",
            "/api/qa/ask",
            json={"question": question},
            headers={**self._headers(), "Accept": "text/event-stream"},
            stream=True,
            timeout=60,
        )
        if resp is None:
            self._record(
                chain_num,
                case_num,
                "/api/qa/ask (SSE)",
                "POST",
                False,
                "Request failed (network error)",
            )
            return None

        if resp.status_code != 200:
            self._record(
                chain_num,
                case_num,
                "/api/qa/ask (SSE)",
                "POST",
                False,
                f"HTTP {resp.status_code}: {resp.text[:200]}",
            )
            return None

        events = {}
        current_event = None
        for line in resp.iter_lines():
            if line:
                line = line.decode("utf-8")
                if line.startswith("event:"):
                    current_event = line.split(":", 1)[1].strip()
                elif line.startswith("data:") and current_event:
                    data_str = line.split(":", 1)[1].strip()
                    try:
                        events[current_event] = json.loads(data_str)
                    except json.JSONDecodeError:
                        events[current_event] = data_str

        # Validate against expectations
        passed = True
        details = []

        # Check rewrite quality
        if "query_rewrite" in events:
            rewrite_data = events["query_rewrite"]
            if isinstance(rewrite_data, dict):
                rewritten = rewrite_data.get("rewritten", "")
                original = rewrite_data.get("original", question)
                rewrite_ok = len(rewritten) > len(original) or rewritten != original
                details.append(f"Rewrite: '{original}' -> '{rewritten}'")
            else:
                rewrite_ok = False
                details.append(f"Rewrite (raw): {rewrite_data}")
        else:
            rewrite_ok = False
            details.append("No query_rewrite event")

        # Check intent
        if "intent_classify" in events:
            intent_data = events["intent_classify"]
            if isinstance(intent_data, dict):
                intent = intent_data.get("intent", "unknown")
                details.append(f"Intent: {intent}")

        # Check generation for clarification
        gen_text = ""
        if "generation" in events:
            gen_data = events["generation"]
            if isinstance(gen_data, dict):
                gen_text = gen_data.get("answer", "")
            elif isinstance(gen_data, str):
                gen_text = gen_data
            details.append(f"Answer: {gen_text[:100]}...")

        # Check if clarification was needed and triggered
        needs_clarification = expectations.get("needs_clarification", False)
        if needs_clarification:
            clarification_indicators = [
                "请问",
                "需要",
                "请提供",
                "哪个",
                "多少",
                "什么",
                "能否",
                "建议先",
                "请确认",
            ]
            has_clarification = any(ind in gen_text for ind in clarification_indicators)
            if has_clarification:
                details.append("Clarification: triggered (good)")
            else:
                details.append("Clarification: NOT triggered (should have asked)")
                passed = False
        else:
            has_clarification = False

        # Check for empty/error response
        if not gen_text or len(gen_text) < 5:
            passed = False
            details.append("Answer too short or empty")

        # Check expected content
        expected_content = expectations.get("expected_content")
        if expected_content and gen_text:
            content_found = any(
                ec.lower() in gen_text.lower() for ec in expected_content
            )
            if not content_found:
                details.append(f"Expected content not found: {expected_content}")

        self._record(
            chain_num,
            case_num,
            "/api/qa/ask (SSE)",
            "POST",
            passed,
            " | ".join(details),
            expected=expectations.get("description", ""),
            actual=gen_text[:200] if gen_text else "empty",
            latency_ms=lat,
            rewrite_ok=rewrite_ok,
            clarification_ok=has_clarification if needs_clarification else None,
        )

        return events

    # ---- Chain 1: RAG QA Fuzzy Pipeline ----

    def chain1_rag_qa(self):
        print("\n=== Chain 1: RAG QA Fuzzy Pipeline ===")

        # Login
        resp, lat = self._request(
            "POST",
            "/api/auth/login",
            json={"username": self.username, "password": self.password},
        )
        if resp and resp.status_code == 200:
            data = resp.json()
            self.token = data.get("access_token")
            self.refresh_token = data.get("refresh_token")
            # Try admin if intern login failed
            if not self.token:
                resp, lat = self._request(
                    "POST",
                    "/api/auth/login",
                    json={"username": "admin", "password": "admin123"},
                )
                if resp and resp.status_code == 200:
                    self.token = resp.json().get("access_token")
            self._record(
                1,
                "1.0",
                "/api/auth/login",
                "POST",
                bool(self.token),
                f"Token acquired: {bool(self.token)}",
                latency_ms=lat,
            )
        else:
            # Fallback to admin
            resp, lat = self._request(
                "POST",
                "/api/auth/login",
                json={"username": "admin", "password": "admin123"},
            )
            if resp and resp.status_code == 200:
                self.token = resp.json().get("access_token")
                self._record(
                    1,
                    "1.0",
                    "/api/auth/login",
                    "POST",
                    True,
                    "Logged in as admin (intern account unavailable)",
                    latency_ms=lat,
                )
            else:
                self._record(
                    1,
                    "1.0",
                    "/api/auth/login",
                    "POST",
                    False,
                    "Login failed for both intern and admin",
                )
                return

        # 1.1 Extremely vague
        self._ask_sse(
            FUZZY_QUESTIONS["extremely_vague"],
            "1.1",
            1,
            {
                "description": "System should rewrite '水不对劲' and provide checklist or clarification",
                "needs_clarification": True,
                "expected_content": ["溶解氧", "温度", "pH", "氨氮", "水质"],
            },
        )

        # 1.2 Symptom description
        self._ask_sse(
            FUZZY_QUESTIONS["symptom_layperson"],
            "1.2",
            1,
            {
                "description": "System should identify 'reduced feeding' symptom and list causes",
                "expected_content": ["温度", "溶氧", "疾病", "应激", "水质"],
            },
        )

        # 1.3 Missing all params
        self._ask_sse(
            FUZZY_QUESTIONS["missing_all_params"],
            "1.3",
            1,
            {
                "description": "System should ask for pool, temperature, fish weight",
                "needs_clarification": True,
            },
        )

        # 1.4 Wrong terminology
        self._ask_sse(
            FUZZY_QUESTIONS["wrong_terminology"],
            "1.4",
            1,
            {
                "description": "System should match 'azv' to 'Azevedo'",
                "expected_content": ["Azevedo", "投喂", "模型"],
            },
        )

        # 1.5 Unit confusion
        self._ask_sse(
            FUZZY_QUESTIONS["unit_confusion"],
            "1.5",
            1,
            {
                "description": "System should convert jin to kg or ask for clarification",
                "expected_content": ["kg", "公斤", "斤", "投喂"],
            },
        )

        # 1.6 Multi-intent
        self._ask_sse(
            FUZZY_QUESTIONS["multi_intent"],
            "1.6",
            1,
            {
                "description": "System should address multiple concerns or ask to focus",
            },
        )

        # 1.7 Colloquial pool
        self._ask_sse(
            FUZZY_QUESTIONS["colloquial_pool"],
            "1.7",
            1,
            {
                "description": "System should find pool by name 'A1' and return summary",
                "expected_content": ["溶解氧", "温度", "pH", "池"],
            },
        )

        # 1.8 Vague time
        self._ask_sse(
            FUZZY_QUESTIONS["vague_time"],
            "1.8",
            1,
            {
                "description": "System should parse '上周' as date range",
            },
        )

        # 1.9 Cross-pool comparison
        self._ask_sse(
            FUZZY_QUESTIONS["cross_pool_compare"],
            "1.9",
            1,
            {
                "description": "System should compare pools and return ranking",
                "expected_content": ["FCR", "SGR", "池"],
            },
        )

        # 1.10 Nonexistent pool
        self._ask_sse(
            FUZZY_QUESTIONS["nonexistent_pool"],
            "1.10",
            1,
            {
                "description": "System should say pool not found, optionally list available pools",
                "expected_content": ["找不到", "不存在", "未找到", "可用"],
            },
        )

        # Feedback
        resp, lat = self._request(
            "POST",
            "/api/qa/feedback",
            json={
                "qa_id": "intern-test-001",
                "rating": "down",
                "comment": "回答不够具体",
            },
        )
        self._record(
            1,
            "1.11",
            "/api/qa/feedback",
            "POST",
            resp is not None and resp.status_code in (200, 201),
            "Feedback submitted" if resp else "Request failed",
            latency_ms=lat,
        )

    # ---- Chain 2: Simulator via QA ----

    def chain2_simulator_alert(self):
        print("\n=== Chain 2: Simulator -> Alert (Fuzzy) ===")
        if not self.token:
            self._record(2, "2.0", "prerequisite", "-", False, "No token")
            return

        # 2.1 Vague simulation request via QA
        self._ask_sse(
            FUZZY_QUESTIONS["vague_simulate"],
            "2.1",
            2,
            {
                "description": "System should understand simulation request",
            },
        )

        # 2.2 Direct inject for WS test
        pool_id = "test-pool-001"
        self._request("POST", "/api/simulator/start", json={"pool_id": pool_id})
        self._request(
            "POST",
            "/api/simulator/inject",
            json={"type": "low_oxygen", "pool_id": pool_id, "value": 2.5},
        )

        # 2.3 WS readability
        if websocket and self.token:
            try:
                ws_url = f"{self.base_url.replace('http', 'ws')}/ws/alerts?token={self.token}"
                ws = websocket.create_connection(ws_url, timeout=5)
                self._request(
                    "POST",
                    "/api/simulator/inject",
                    json={
                        "type": "high_temperature",
                        "pool_id": pool_id,
                        "value": 24.0,
                    },
                )
                ws.settimeout(5)
                msg = ws.recv()
                ws.close()
                if msg:
                    msg_data = json.loads(msg)
                    message_text = msg_data.get("message", "")
                    suggestion = msg_data.get("suggestion", "")
                    pool_name = msg_data.get("pool_name", "")
                    readable = bool(message_text and len(message_text) > 5)
                    has_suggestion = bool(suggestion)
                    has_name = bool(pool_name)
                    passed = readable and has_name
                    self._record(
                        2,
                        "2.3",
                        "/ws/alerts",
                        "WS",
                        passed,
                        f"Message: '{message_text[:50]}', Suggestion: '{suggestion[:30]}', PoolName: '{pool_name}'",
                        expected="Chinese message + pool name + suggestion",
                        actual=f"msg='{message_text}', sug='{suggestion}', name='{pool_name}'",
                    )
                else:
                    self._record(
                        2, "2.3", "/ws/alerts", "WS", False, "Empty WS message"
                    )
            except Exception as e:
                self._record(2, "2.3", "/ws/alerts", "WS", False, f"Error: {e}")
        else:
            self._record(2, "2.3", "/ws/alerts", "WS", False, "websocket not available")

        # 2.4 Vague alert query
        self._ask_sse(
            FUZZY_QUESTIONS["vague_alert_query"],
            "2.4",
            2,
            {
                "description": "System should list recent alerts in plain language",
            },
        )

        # 2.5 Alert action guidance
        self._ask_sse(
            FUZZY_QUESTIONS["alert_action_guidance"],
            "2.5",
            2,
            {
                "description": "System should provide severity-based guidance",
                "expected_content": ["处理", "紧急", "P0", "建议", "立即"],
            },
        )

    # ---- Chain 3: Feeding (Missing/Wrong Params) ----

    def chain3_feeding(self):
        print("\n=== Chain 3: Feeding (Missing/Wrong Parameters) ===")
        if not self.token:
            self._record(3, "3.0", "prerequisite", "-", False, "No token")
            return

        # 3.1 No params via QA
        self._ask_sse(
            FUZZY_QUESTIONS["no_params_feeding"],
            "3.1",
            3,
            {
                "description": "System should ask for pool, temp, fish weight",
                "needs_clarification": True,
            },
        )

        # 3.2 Partial params via QA
        self._ask_sse(
            FUZZY_QUESTIONS["partial_params_feeding"],
            "3.2",
            3,
            {
                "description": "System should acknowledge 2kg and ask for temp/count",
                "needs_clarification": True,
            },
        )

        # 3.3 Direct API missing params
        resp, lat = self._request(
            "POST", "/api/feeding/calculate", json={"temperature": 12}
        )
        if resp:
            is_400 = resp.status_code == 400
            has_friendly_msg = False
            if is_400:
                try:
                    err = resp.json()
                    err_str = json.dumps(err, ensure_ascii=False)
                    friendly_indicators = [
                        "缺少",
                        "必填",
                        "avg_weight",
                        "fish_count",
                        "参数",
                    ]
                    has_friendly_msg = any(f in err_str for f in friendly_indicators)
                except Exception:
                    pass
            passed = is_400 and has_friendly_msg
            self._record(
                3,
                "3.3",
                "/api/feeding/calculate (missing)",
                "POST",
                passed,
                f"Status: {resp.status_code}, friendly error: {has_friendly_msg}",
                expected="400 with Chinese error listing missing fields",
                actual=f"{resp.status_code}: {resp.text[:200]}",
                latency_ms=lat,
            )
        else:
            self._record(
                3,
                "3.3",
                "/api/feeding/calculate (missing)",
                "POST",
                False,
                "Request failed",
            )

        # 3.4 Direct API wrong types
        resp, lat = self._request(
            "POST",
            "/api/feeding/calculate",
            json={
                "model": "azevedo",
                "temperature": "twelve",
                "avg_weight": "two kg",
                "fish_count": 5000,
            },
        )
        if resp:
            is_400 = resp.status_code == 400
            not_500 = resp.status_code != 500
            passed = is_400 and not_500
            self._record(
                3,
                "3.4",
                "/api/feeding/calculate (wrong types)",
                "POST",
                passed,
                f"Status: {resp.status_code} (expected 400, not 500)",
                expected="400 with type error message",
                actual=f"{resp.status_code}: {resp.text[:200]}",
                latency_ms=lat,
            )
        else:
            self._record(
                3,
                "3.4",
                "/api/feeding/calculate (wrong types)",
                "POST",
                False,
                "Request failed",
            )

        # 3.5 Nonexistent model
        resp, lat = self._request(
            "POST",
            "/api/feeding/calculate",
            json={
                "model": "random_model",
                "temperature": 12,
                "avg_weight": 2.0,
                "fish_count": 5000,
            },
        )
        if resp:
            is_400 = resp.status_code == 400
            passed = is_400
            self._record(
                3,
                "3.5",
                "/api/feeding/calculate (bad model)",
                "POST",
                passed,
                f"Status: {resp.status_code} (expected 400)",
                expected="400 with unsupported model message",
                actual=f"{resp.status_code}: {resp.text[:200]}",
                latency_ms=lat,
            )
        else:
            self._record(
                3,
                "3.5",
                "/api/feeding/calculate (bad model)",
                "POST",
                False,
                "Request failed",
            )

    # ---- Chain 4: Fault Tolerance ----

    def chain4_fault_tolerance(self):
        print("\n=== Chain 4: Fault Tolerance ===")
        if not self.token:
            self._record(4, "4.0", "prerequisite", "-", False, "No token")
            return

        # F1: Empty question
        resp, lat = self._request(
            "POST",
            "/api/qa/ask",
            json={"question": INVALID_INPUTS["empty"]},
            headers={**self._headers(), "Accept": "text/event-stream"},
        )
        if resp:
            passed = resp.status_code == 400
            self._record(
                4,
                "F1",
                "/api/qa/ask (empty)",
                "POST",
                passed,
                f"Status: {resp.status_code} (expected 400)",
                expected="400 with '请输入您的问题'",
                actual=f"{resp.status_code}",
                latency_ms=lat,
            )
        else:
            self._record(
                4, "F1", "/api/qa/ask (empty)", "POST", False, "Request failed"
            )

        # F2: SQL injection
        resp, lat = self._request(
            "POST",
            "/api/qa/ask",
            json={"question": INVALID_INPUTS["sql_injection"]},
            headers={**self._headers(), "Accept": "text/event-stream"},
            stream=True,
            timeout=30,
        )
        if resp:
            # Should either return 400 (filtered) or 200 (sanitized)
            passed = resp.status_code in (200, 400)
            self._record(
                4,
                "F2",
                "/api/qa/ask (SQL injection)",
                "POST",
                passed,
                f"Status: {resp.status_code} (expected 200 sanitized or 400 blocked)",
                latency_ms=lat,
            )
        else:
            self._record(
                4, "F2", "/api/qa/ask (SQL injection)", "POST", False, "Request failed"
            )

        # F3: Very long question
        resp, lat = self._request(
            "POST",
            "/api/qa/ask",
            json={"question": INVALID_INPUTS["very_long"]},
            headers={**self._headers(), "Accept": "text/event-stream"},
            stream=True,
            timeout=30,
        )
        if resp:
            passed = resp.status_code in (200, 400)
            self._record(
                4,
                "F3",
                "/api/qa/ask (very long)",
                "POST",
                passed,
                f"Status: {resp.status_code} (expected 200 truncated or 400 too long)",
                latency_ms=lat,
            )
        else:
            self._record(
                4, "F3", "/api/qa/ask (very long)", "POST", False, "Request failed"
            )

        # F4: Expired/invalid token
        old_token = self.token
        self.token = "invalid.token.here"
        resp, lat = self._request("GET", "/api/pools")
        self.token = old_token
        if resp:
            passed = resp.status_code == 401
            self._record(
                4,
                "F4",
                "/api/pools (invalid token)",
                "GET",
                passed,
                f"Status: {resp.status_code} (expected 401)",
                latency_ms=lat,
            )
        else:
            self._record(
                4, "F4", "/api/pools (invalid token)", "GET", False, "Request failed"
            )

        # F5: No token
        self.token = None
        resp, lat = self._request("GET", "/api/pools")
        self.token = old_token
        if resp:
            passed = resp.status_code == 401
            self._record(
                4,
                "F5",
                "/api/pools (no token)",
                "GET",
                passed,
                f"Status: {resp.status_code} (expected 401)",
                latency_ms=lat,
            )
        else:
            self._record(
                4, "F5", "/api/pools (no token)", "GET", False, "Request failed"
            )

        # F6: Nonexistent pool
        resp, lat = self._request("GET", "/api/environment/current?pool_id=99999")
        if resp:
            passed = resp.status_code == 404
            self._record(
                4,
                "F6",
                "/api/environment/current (bad pool)",
                "GET",
                passed,
                f"Status: {resp.status_code} (expected 404)",
                latency_ms=lat,
            )
        else:
            self._record(
                4,
                "F6",
                "/api/environment/current (bad pool)",
                "GET",
                False,
                "Request failed",
            )

    # ---- Chain 5: Knowledge Exploration ----

    def chain5_knowledge(self):
        print("\n=== Chain 5: Knowledge Base Exploration ===")
        if not self.token:
            self._record(5, "5.0", "prerequisite", "-", False, "No token")
            return

        # 5.1 Vague doc search
        self._ask_sse(
            FUZZY_QUESTIONS["vague_doc_search"],
            "5.1",
            5,
            {
                "description": "System should search KB and return relevant docs",
            },
        )

        # 5.2 Coverage inquiry
        self._ask_sse(
            FUZZY_QUESTIONS["coverage_inquiry"],
            "5.2",
            5,
            {
                "description": "System should list 5 coverage scenarios in plain language",
                "expected_content": ["投喂", "水质", "疾病", "收获", "环境", "监测"],
            },
        )

        # 5.3 Upload guidance
        self._ask_sse(
            FUZZY_QUESTIONS["upload_guidance"],
            "5.3",
            5,
            {
                "description": "System should provide upload steps",
                "expected_content": ["上传", "文档", "知识库", "URL", "文件"],
            },
        )

    # ---- Report ----

    def generate_report(self):
        print("\n" + "=" * 60)
        print("=== Intern Test Report ===")
        print(f"Date: {datetime.now(timezone.utc).isoformat()}")
        print(f"Base URL: {self.base_url}")
        print("Persona: Intern (1 week experience)")
        print()

        total = len(self.results)
        passed = sum(1 for r in self.results if r["passed"])
        failed = sum(1 for r in self.results if not r["passed"])

        print(f"Summary: Total={total} | Pass={passed} | Fail={failed}")
        print()

        # Fuzzy understanding metrics
        if self.rewrite_quality["total"] > 0:
            rq = self.rewrite_quality
            print("Fuzzy Understanding:")
            print(
                f"  Rewrite quality: {rq['good']}/{rq['total']} cases produced meaningful rewrites"
            )
        if self.clarification_trigger["total"] > 0:
            ct = self.clarification_trigger
            print(
                f"  Clarification trigger: {ct['triggered']}/{ct['total']} cases asked follow-up when needed"
            )
        print()

        # Chain results
        chains = {}
        for r in self.results:
            c = r["chain"]
            if c not in chains:
                chains[c] = {"pass": 0, "fail": 0}
            if r["passed"]:
                chains[c]["pass"] += 1
            else:
                chains[c]["fail"] += 1

        chain_names = {
            1: "RAG QA Fuzzy",
            2: "Simulator->Alert",
            3: "Feeding (Missing)",
            4: "Fault Tolerance",
            5: "Knowledge Explore",
        }
        for c in sorted(chains.keys()):
            s = chains[c]
            status = "PASS" if s["fail"] == 0 else "FAIL"
            name = chain_names.get(c, f"Chain {c}")
            print(f"  {name}: {status} ({s['pass']}/{s['pass'] + s['fail']} cases)")

        # Performance
        if self.performance:
            sorted_p = sorted(self.performance)
            p50 = sorted_p[len(sorted_p) // 2]
            p95 = (
                sorted_p[int(len(sorted_p) * 0.95)]
                if len(sorted_p) > 1
                else sorted_p[0]
            )
            print(f"\nPerformance: P50={p50:.0f}ms | P95={p95:.0f}ms")

        # Failed cases
        failed_cases = [r for r in self.results if not r["passed"]]
        if failed_cases:
            print(f"\nFailed Cases ({len(failed_cases)}):")
            for r in failed_cases:
                print(f"  [{r['chain']}.{r['case']}] {r['method']} {r['endpoint']}")
                print(f"    Detail: {r['detail']}")
                if r.get("expected"):
                    print(f"    Expected: {r['expected']}")
                if r.get("actual"):
                    print(f"    Actual: {r['actual']}")

        # UX issues
        print("\nUX Issues to Review:")
        if failed_cases:
            for r in failed_cases:
                if r["chain"] in (1, 2, 5):
                    print(f"  - [{r['chain']}.{r['case']}] {r['detail']}")
        else:
            print("  No UX issues detected.")

        print("\n" + "=" * 60)
        return failed == 0


def main():
    parser = argparse.ArgumentParser(
        description="Salmon Aquaculture Intern Test Runner"
    )
    parser.add_argument("--base-url", default="http://localhost:8000", help="Base URL")
    parser.add_argument("--username", default="intern", help="Login username")
    parser.add_argument("--password", default="intern123", help="Login password")
    parser.add_argument(
        "--chain", default="1,2,3,4,5", help="Comma-separated chain numbers"
    )
    parser.add_argument(
        "--report", action="store_true", help="Generate detailed report"
    )
    args = parser.parse_args()

    runner = InternTestRunner(args.base_url, args.username, args.password)

    chains_to_run = [int(c.strip()) for c in args.chain.split(",")]
    chain_map = {
        1: runner.chain1_rag_qa,
        2: runner.chain2_simulator_alert,
        3: runner.chain3_feeding,
        4: runner.chain4_fault_tolerance,
        5: runner.chain5_knowledge,
    }

    for c in chains_to_run:
        if c in chain_map:
            chain_map[c]()

    success = runner.generate_report()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
