"""
app/reviewer.py
Core review logic: checklist-based static analysis of FastAPI code.
"""

import re
import ast
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ChecklistItem:
    category: str
    rule: str
    status: str  # "PASS" | "FAIL" | "WARN" | "INFO"
    detail: str
    severity: str  # "critical" | "high" | "medium" | "low"
    line_hint: Optional[int] = None


@dataclass
class ReviewReport:
    filename: str
    checklist: list[ChecklistItem] = field(default_factory=list)
    bug_risks: list[str] = field(default_factory=list)
    style_suggestions: list[str] = field(default_factory=list)
    architecture_notes: list[str] = field(default_factory=list)
    score: int = 0
    grade: str = "F"

    def compute_score(self):
        """Compute a score out of 100 based on checklist results."""
        weights = {"critical": 20, "high": 10, "medium": 5, "low": 2}
        total_possible = sum(weights[item.severity] for item in self.checklist)
        passed = sum(
            weights[item.severity]
            for item in self.checklist
            if item.status == "PASS"
        )
        if total_possible == 0:
            self.score = 100
        else:
            self.score = int((passed / total_possible) * 100)

        if self.score >= 90:
            self.grade = "A"
        elif self.score >= 75:
            self.grade = "B"
        elif self.score >= 60:
            self.grade = "C"
        elif self.score >= 40:
            self.grade = "D"
        else:
            self.grade = "F"


class FastAPIReviewer:
    """Static analysis reviewer for FastAPI code files."""

    def review(self, filename: str, code: str) -> ReviewReport:
        report = ReviewReport(filename=filename)
        lines = code.splitlines()

        # Run all checks
        report.checklist += self._check_route_design(code, lines)
        report.checklist += self._check_validation(code, lines)
        report.checklist += self._check_auth(code, lines)
        report.checklist += self._check_error_handling(code, lines)
        report.checklist += self._check_response_models(code, lines)
        report.checklist += self._check_security(code, lines)

        report.bug_risks = self._extract_bug_risks(report.checklist, code)
        report.style_suggestions = self._style_suggestions(code, lines)
        report.architecture_notes = self._architecture_notes(code)

        report.compute_score()
        return report

    # ─── Route Design ───────────────────────────────────────────────
    def _check_route_design(self, code: str, lines: list[str]) -> list[ChecklistItem]:
        items = []

        # Check for HTTP method appropriateness (DELETE should have path param)
        delete_no_param = re.findall(r'@app\.delete\(["\']/\w+["\']\)', code)
        items.append(ChecklistItem(
            category="Route Design",
            rule="DELETE routes should target a specific resource via path parameter",
            status="FAIL" if delete_no_param else "PASS",
            detail=f"Found DELETE routes without path params: {delete_no_param}" if delete_no_param else "DELETE routes correctly use path parameters.",
            severity="medium",
        ))

        # Check for versioning
        has_versioning = bool(re.search(r'/v\d+/', code) or re.search(r'APIRouter.*prefix.*v\d', code))
        items.append(ChecklistItem(
            category="Route Design",
            rule="API versioning should be used (e.g. /v1/)",
            status="PASS" if has_versioning else "WARN",
            detail="API versioning detected." if has_versioning else "No versioning prefix found. Consider /v1/... routes.",
            severity="low",
        ))

        # Check for plural nouns in resource routes
        singular_routes = re.findall(r'@app\.\w+\(["\']/([a-z]+)["\']\)', code)
        bad_singular = [r for r in singular_routes if not r.endswith('s') and r not in ('login', 'logout', 'health', 'me')]
        items.append(ChecklistItem(
            category="Route Design",
            rule="Resource routes should use plural nouns (e.g. /users, not /user)",
            status="FAIL" if bad_singular else "PASS",
            detail=f"Singular resource names found: {bad_singular}" if bad_singular else "Resource naming follows REST conventions.",
            severity="low",
        ))

        # Check for use of APIRouter for modular structure
        has_router = "APIRouter" in code
        items.append(ChecklistItem(
            category="Route Design",
            rule="Use APIRouter for modular route organization",
            status="PASS" if has_router else "WARN",
            detail="APIRouter detected — good modular structure." if has_router else "All routes are defined on the main app. Use APIRouter for scalability.",
            severity="medium",
        ))

        return items

    # ─── Validation ─────────────────────────────────────────────────
    def _check_validation(self, code: str, lines: list[str]) -> list[ChecklistItem]:
        items = []

        # Check for dict body params (no Pydantic)
        raw_dict_body = re.findall(r'def \w+\(.*?:\s*dict.*?\)', code, re.DOTALL)
        items.append(ChecklistItem(
            category="Validation",
            rule="Request bodies should use Pydantic models, not raw dict",
            status="FAIL" if raw_dict_body else "PASS",
            detail=f"Raw dict body found in {len(raw_dict_body)} endpoint(s). Use BaseModel instead." if raw_dict_body else "Pydantic models used for request bodies.",
            severity="high",
        ))

        # Check for type annotations on path params
        path_params_no_type = re.findall(r'def \w+\((?!.*:)(\w+)\)', code)
        unannotated = [p for p in path_params_no_type if p not in ('self',)]
        items.append(ChecklistItem(
            category="Validation",
            rule="All path/query parameters should have type annotations",
            status="FAIL" if unannotated else "PASS",
            detail=f"Unannotated parameters: {unannotated}" if unannotated else "All parameters are type-annotated.",
            severity="high",
        ))

        # Check for Pydantic BaseModel usage
        has_pydantic = "BaseModel" in code or "from pydantic" in code
        items.append(ChecklistItem(
            category="Validation",
            rule="Pydantic should be imported and used for data validation",
            status="PASS" if has_pydantic else "FAIL",
            detail="Pydantic BaseModel is used." if has_pydantic else "No Pydantic usage found. Define models for input/output validation.",
            severity="critical",
        ))

        return items

    # ─── Auth ────────────────────────────────────────────────────────
    def _check_auth(self, code: str, lines: list[str]) -> list[ChecklistItem]:
        items = []

        # Check for any auth dependency
        has_auth = any(kw in code for kw in ["Depends", "OAuth2", "HTTPBearer", "APIKey", "security"])
        items.append(ChecklistItem(
            category="Auth",
            rule="Authentication dependencies (OAuth2, APIKey, Bearer) should be present",
            status="PASS" if has_auth else "FAIL",
            detail="Auth dependencies found." if has_auth else "No authentication mechanism detected. Add OAuth2PasswordBearer or APIKey.",
            severity="critical",
        ))

        # Check admin routes have protection
        admin_routes = re.findall(r'@app\.\w+\(.*admin.*\)', code)
        admin_unprotected = []
        for route in admin_routes:
            idx = code.index(route)
            nearby = code[idx:idx+200]
            if "Depends" not in nearby:
                admin_unprotected.append(route)
        items.append(ChecklistItem(
            category="Auth",
            rule="Admin routes must be protected with auth dependencies",
            status="FAIL" if admin_unprotected else "PASS",
            detail=f"Unprotected admin routes found: {len(admin_unprotected)}" if admin_unprotected else "Admin routes are protected.",
            severity="critical",
        ))

        # Password in query params
        pw_in_query = bool(re.search(r'def \w+\(.*password.*:.*str', code))
        items.append(ChecklistItem(
            category="Auth",
            rule="Passwords must NOT be passed as query/path parameters",
            status="FAIL" if pw_in_query else "PASS",
            detail="Password found as a function parameter (likely query param). Use request body with HTTPS only." if pw_in_query else "No password in query/path params.",
            severity="critical",
        ))

        # Hardcoded tokens/secrets
        hardcoded = bool(re.search(r'(token|secret|key|password)\s*=\s*["\'][^"\']{4,}["\']', code, re.IGNORECASE))
        items.append(ChecklistItem(
            category="Auth",
            rule="No hardcoded secrets, tokens, or credentials in code",
            status="FAIL" if hardcoded else "PASS",
            detail="Hardcoded secret/token detected! Move to environment variables (.env)." if hardcoded else "No hardcoded credentials found.",
            severity="critical",
        ))

        return items

    # ─── Error Handling ──────────────────────────────────────────────
    def _check_error_handling(self, code: str, lines: list[str]) -> list[ChecklistItem]:
        items = []

        has_http_exception = "HTTPException" in code
        items.append(ChecklistItem(
            category="Error Handling",
            rule="HTTPException should be used for HTTP error responses",
            status="PASS" if has_http_exception else "FAIL",
            detail="HTTPException is used." if has_http_exception else "No HTTPException found. Return proper HTTP error codes instead of plain dicts.",
            severity="high",
        ))

        has_exception_handler = "@app.exception_handler" in code
        items.append(ChecklistItem(
            category="Error Handling",
            rule="Global exception handlers should be registered",
            status="PASS" if has_exception_handler else "WARN",
            detail="Global exception handler registered." if has_exception_handler else "No @app.exception_handler found. Add global handlers for unhandled exceptions.",
            severity="medium",
        ))

        # Direct dict access without try/except
        unsafe_dict_access = re.findall(r'\w+\["[^"]+"\]', code)
        items.append(ChecklistItem(
            category="Error Handling",
            rule="Dict key access should be wrapped in try/except or use .get()",
            status="WARN" if unsafe_dict_access else "PASS",
            detail=f"Found {len(unsafe_dict_access)} direct dict[] access(es). Use .get() or try/except to avoid KeyError." if unsafe_dict_access else "No unsafe dict access found.",
            severity="medium",
        ))

        return items

    # ─── Response Models ─────────────────────────────────────────────
    def _check_response_models(self, code: str, lines: list[str]) -> list[ChecklistItem]:
        items = []

        routes = re.findall(r'@app\.\w+\(', code)
        response_model_routes = re.findall(r'@app\.\w+\(.*response_model', code)

        items.append(ChecklistItem(
            category="Response Models",
            rule="Endpoints should define response_model for output validation",
            status="PASS" if len(response_model_routes) >= len(routes) * 0.5 else "WARN",
            detail=f"{len(response_model_routes)}/{len(routes)} endpoints have response_model." if routes else "No routes found.",
            severity="medium",
        ))

        has_status_codes = bool(re.search(r'status_code\s*=\s*\d{3}', code) or "status" in code)
        items.append(ChecklistItem(
            category="Response Models",
            rule="Endpoints should specify explicit HTTP status codes",
            status="PASS" if has_status_codes else "WARN",
            detail="Explicit status codes found." if has_status_codes else "No explicit status_code on route decorators. Use status_code=201 for POST, etc.",
            severity="low",
        ))

        return items

    # ─── Security ────────────────────────────────────────────────────
    def _check_security(self, code: str, lines: list[str]) -> list[ChecklistItem]:
        items = []

        # CORS
        has_cors = "CORSMiddleware" in code
        items.append(ChecklistItem(
            category="Security",
            rule="CORS middleware should be configured",
            status="PASS" if has_cors else "INFO",
            detail="CORSMiddleware detected." if has_cors else "No CORS configuration found. Add CORSMiddleware with explicit allow_origins.",
            severity="low",
        ))

        # allow_origins wildcard
        wildcard_cors = bool(re.search(r'allow_origins.*\*', code))
        items.append(ChecklistItem(
            category="Security",
            rule="CORS allow_origins should not be wildcard (*) in production",
            status="FAIL" if wildcard_cors else "PASS",
            detail="Wildcard CORS origin found! Restrict to known domains in production." if wildcard_cors else "CORS origins are not using wildcard.",
            severity="high",
        ))

        # Exposed sensitive data in responses
        sensitive_in_response = bool(re.search(r'(password|secret|key|token).*return|return.*\{.*"(password|secret)"', code, re.IGNORECASE))
        items.append(ChecklistItem(
            category="Security",
            rule="Sensitive fields (password, secret, key) must not be returned in responses",
            status="FAIL" if sensitive_in_response else "PASS",
            detail="Sensitive data may be returned in responses!" if sensitive_in_response else "No sensitive fields detected in return statements.",
            severity="critical",
        ))

        return items

    # ─── Bug Risks ───────────────────────────────────────────────────
    def _extract_bug_risks(self, checklist: list[ChecklistItem], code: str) -> list[str]:
        risks = []
        for item in checklist:
            if item.status == "FAIL" and item.severity in ("critical", "high"):
                risks.append(f"[{item.severity.upper()}] {item.category}: {item.rule} — {item.detail}")

        # Extra heuristics
        if "data[" in code:
            risks.append("[HIGH] Direct dict key access (data['key']) may raise KeyError at runtime.")
        if re.search(r'except\s*:', code):
            risks.append("[MEDIUM] Bare except clause found — catches all exceptions including system errors.")
        if "print(" in code:
            risks.append("[LOW] print() statements found — use logging module instead.")

        return risks

    # ─── Style ───────────────────────────────────────────────────────
    def _style_suggestions(self, code: str, lines: list[str]) -> list[str]:
        suggestions = []
        if not re.search(r'"""[\s\S]*?"""', code):
            suggestions.append("Add docstrings to your endpoints for auto-generated OpenAPI docs.")
        if "tags=" not in code:
            suggestions.append("Use tags= on routes (e.g. tags=['users']) to group Swagger docs.")
        if len([l for l in lines if l.strip()]) > 100:
            suggestions.append("File is long — consider splitting into multiple routers (auth.py, users.py, etc.).")
        if not re.search(r'# .*', code):
            suggestions.append("Add inline comments to explain non-obvious logic.")
        if "lifespan" not in code and "startup" not in code:
            suggestions.append("Use FastAPI lifespan context manager for startup/shutdown events.")
        return suggestions

    # ─── Architecture ────────────────────────────────────────────────
    def _architecture_notes(self, code: str) -> list[str]:
        notes = []
        if "import" not in code or code.count("import") < 3:
            notes.append("Consider a layered architecture: routes → services → repositories.")
        if "session" not in code.lower() and "db" not in code.lower():
            notes.append("No database session handling detected. Use dependency injection for DB sessions.")
        if "middleware" not in code.lower():
            notes.append("Add middleware for logging, timing, or request tracing.")
        if "settings" not in code.lower() and "environ" not in code.lower():
            notes.append("Use pydantic-settings (BaseSettings) for environment config management.")
        return notes