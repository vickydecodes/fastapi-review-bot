"""
app/report_generator.py
Generate downloadable PDF review reports using fpdf2.
"""

from fpdf import FPDF
from datetime import datetime
import os
from app.reviewer import ReviewReport



def _safe(text: str) -> str:
    """Strip non-latin-1 chars for fpdf2 Helvetica font."""
    chars = {'—': '-', '–': '-', '•': '*', '→': '->', '✓': 'OK', '✗': 'X', '⚠': '!', 'ℹ': 'i', '✔': 'OK', '✖': 'X'}
    for k, v in chars.items():
        text = text.replace(k, v)
    return text.encode('latin-1', errors='replace').decode('latin-1')

STATUS_ICONS = {"PASS": "OK", "FAIL": "X", "WARN": "!", "INFO": "i"}
STATUS_COLORS = {
    "PASS": (34, 197, 94),
    "FAIL": (239, 68, 68),
    "WARN": (245, 158, 11),
    "INFO": (59, 130, 246),
}
SEVERITY_COLORS = {
    "critical": (220, 38, 38),
    "high": (249, 115, 22),
    "medium": (234, 179, 8),
    "low": (34, 197, 94),
}


class ReviewPDFReport(FPDF):
    def __init__(self, report: ReviewReport):
        super().__init__()
        self.report = report
        self.set_auto_page_break(auto=True, margin=20)

    def header(self):
        self.set_fill_color(15, 23, 42)
        self.rect(0, 0, 210, 18, "F")
        self.set_text_color(99, 102, 241)
        self.set_font("Helvetica", "B", 11)
        self.set_y(4)
        self.cell(0, 10, "FastAPI API Review Bot  |  PRJ-038", align="C")
        self.set_text_color(148, 163, 184)
        self.set_font("Helvetica", "", 7)
        self.set_y(11)
        self.cell(0, 5, f"Generated: {datetime.now().strftime('%d %b %Y, %H:%M')}", align="C")
        self.ln(10)

    def footer(self):
        self.set_y(-12)
        self.set_text_color(148, 163, 184)
        self.set_font("Helvetica", "", 8)
        self.cell(0, 10, f"Page {self.page_no()} | FastAPI Review Bot | github.com/harisha-s", align="C")

    def _section_title(self, title: str):
        self.ln(4)
        self.set_fill_color(15, 23, 42)
        self.set_text_color(99, 102, 241)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, f"  {title}", fill=True, ln=True)
        self.ln(2)

    def _badge(self, text: str, color: tuple):
        self.set_fill_color(*color)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 8)
        self.cell(20, 6, text, fill=True, align="C")

    def build(self):
        self.add_page()
        r = self.report

        # ── Score Hero ──────────────────────────────────────────────
        self.set_fill_color(15, 23, 42)
        self.rect(10, 20, 190, 45, "F")

        self.set_font("Helvetica", "B", 36)
        grade_color = {
            "A": (34, 197, 94), "B": (99, 102, 241),
            "C": (245, 158, 11), "D": (249, 115, 22), "F": (239, 68, 68)
        }.get(r.grade, (239, 68, 68))
        self.set_text_color(*grade_color)
        self.set_xy(10, 24)
        self.cell(50, 20, r.grade, align="C")

        self.set_text_color(248, 250, 252)
        self.set_font("Helvetica", "B", 18)
        self.set_xy(60, 24)
        self.cell(140, 10, r.filename, align="L")

        self.set_font("Helvetica", "", 10)
        self.set_text_color(148, 163, 184)
        self.set_xy(60, 34)
        self.cell(140, 8, f"Score: {r.score}/100  |  {len([c for c in r.checklist if c.status == 'PASS'])} Passed  |  {len([c for c in r.checklist if c.status == 'FAIL'])} Failed  |  {len([c for c in r.checklist if c.status == 'WARN'])} Warnings", align="L")

        self.set_xy(60, 44)
        self.set_text_color(99, 102, 241)
        self.set_font("Helvetica", "B", 9)
        self.cell(140, 8, f"FastAPI API Review Bot - Automated Static Analysis Report", align="L")
        self.ln(30)

        # ── Checklist ───────────────────────────────────────────────
        self._section_title("CHECKLIST REVIEW")
        categories = {}
        for item in r.checklist:
            categories.setdefault(item.category, []).append(item)

        for cat, items in categories.items():
            self.set_font("Helvetica", "B", 9)
            self.set_text_color(148, 163, 184)
            self.cell(0, 6, f"  {cat.upper()}", ln=True)

            for item in items:
                color = STATUS_COLORS.get(item.status, (148, 163, 184))
                self.set_fill_color(*color)
                self.set_text_color(255, 255, 255)
                self.set_font("Helvetica", "B", 7)
                self.cell(16, 5, item.status, fill=True, align="C")
                self.set_fill_color(*SEVERITY_COLORS.get(item.severity, (148, 163, 184)))
                self.cell(18, 5, item.severity.upper(), fill=True, align="C")
                self.set_text_color(30, 41, 59)
                self.set_font("Helvetica", "", 8)
                self.cell(0, 5, f"  {item.rule}", ln=True)

                self.set_x(36)
                self.set_text_color(100, 116, 139)
                self.set_font("Helvetica", "I", 7)
                self.multi_cell(160, 4, item.detail)
                self.ln(1)
            self.ln(2)

        # ── Bug Risks ───────────────────────────────────────────────
        if r.bug_risks:
            self._section_title("BUG RISK NOTES")
            for risk in r.bug_risks:
                self.set_font("Helvetica", "", 8)
                self.set_text_color(239, 68, 68)
                self.set_x(14)
                self.multi_cell(175, 5, _safe(f"* {risk}"))
            self.ln(3)

        # ── Style Suggestions ────────────────────────────────────────
        if r.style_suggestions:
            self._section_title("STYLE & ARCHITECTURE SUGGESTIONS")
            for s in r.style_suggestions + r.architecture_notes:
                self.set_font("Helvetica", "", 8)
                self.set_text_color(59, 130, 246)
                self.set_x(14)
                self.multi_cell(175, 5, _safe(f"-> {s}"))
            self.ln(3)

        # ── Summary ──────────────────────────────────────────────────
        self._section_title("SUMMARY")
        total = len(r.checklist)
        passed = len([c for c in r.checklist if c.status == "PASS"])
        failed = len([c for c in r.checklist if c.status == "FAIL"])
        warned = len([c for c in r.checklist if c.status == "WARN"])
        summary = (
            f"File '{r.filename}' scored {r.score}/100 (Grade: {r.grade}). "
            f"Out of {total} checklist items: {passed} passed, {failed} failed, {warned} warnings. "
            f"{len(r.bug_risks)} critical bug risks identified. "
            f"Review and address FAIL items before deployment."
        )
        self.set_font("Helvetica", "", 9)
        self.set_text_color(30, 41, 59)
        self.set_x(14)
        self.multi_cell(175, 5, summary)

        return self


def generate_pdf_report(report: ReviewReport, output_dir: str = "reports") -> str:
    os.makedirs(output_dir, exist_ok=True)
    pdf = ReviewPDFReport(report)
    pdf.build()
    filename = f"{output_dir}/review_{report.filename.replace('.py', '').replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    pdf.output(filename)
    return filename