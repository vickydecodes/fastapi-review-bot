"""
app/main.py
FastAPI backend for the API Review Bot.
Exposes REST endpoints consumed by the Streamlit UI.
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Optional
import os
import tempfile

from app.reviewer import FastAPIReviewer, ReviewReport
from app.report_generator import generate_pdf_report

app = FastAPI(
    title="FastAPI API Review Bot",
    description="AI-powered code review assistant for FastAPI applications",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501"],  # Streamlit dev origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

reviewer = FastAPIReviewer()


_rag_engine = None

def get_rag_engine():
    global _rag_engine
    if _rag_engine is None:
        from app.rag_engine import RAGEngine
        _rag_engine = RAGEngine()
    return _rag_engine


# ── Pydantic Models ──────────────────────────────────────────────────────────

class CodeReviewRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1)


class ChecklistItemResponse(BaseModel):
    category: str
    rule: str
    status: str
    detail: str
    severity: str
    line_hint: Optional[int] = None


class ReviewResponse(BaseModel):
    filename: str
    score: int
    grade: str
    checklist: list[ChecklistItemResponse]
    bug_risks: list[str]
    style_suggestions: list[str]
    architecture_notes: list[str]
    summary: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    code_context: Optional[str] = Field(default="", max_length=50000)


class ChatResponse(BaseModel):
    answer: str


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "FastAPI API Review Bot", "version": "1.0.0"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}


@app.post(
    "/review/code",
    response_model=ReviewResponse,
    status_code=status.HTTP_200_OK,
    tags=["Review"],
    summary="Review FastAPI code from text input",
)
def review_code(request: CodeReviewRequest):
    """
    Perform a static analysis review of FastAPI code.
    Returns checklist results, bug risks, style suggestions, and a score.
    """
    try:
        report: ReviewReport = reviewer.review(request.filename, request.code)
        return _report_to_response(report)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Review failed: {str(e)}"
        )


@app.post(
    "/review/upload",
    response_model=ReviewResponse,
    status_code=status.HTTP_200_OK,
    tags=["Review"],
    summary="Review FastAPI code from uploaded .py file",
)
async def review_upload(file: UploadFile = File(...)):
    """
    Upload a .py file for review.
    Only .py files are accepted.
    """
    if not file.filename.endswith(".py"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Only .py files are accepted."
        )

    content = await file.read()
    try:
        code = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="File encoding must be UTF-8."
        )

    try:
        report: ReviewReport = reviewer.review(file.filename, code)
        return _report_to_response(report)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Review failed: {str(e)}"
        )


@app.post(
    "/review/report",
    tags=["Review"],
    summary="Generate and download a PDF review report",
)
def download_report(request: CodeReviewRequest):
    """
    Generate a PDF review report for the given code.
    Returns the PDF file as a download.
    """
    try:
        report: ReviewReport = reviewer.review(request.filename, request.code)
        pdf_path = generate_pdf_report(report)
        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename=os.path.basename(pdf_path),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Report generation failed: {str(e)}"
        )


@app.post(
    "/chat",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    tags=["Chat"],
    summary="Ask the AI review bot a question",
)
def chat(request: ChatRequest):
    """
    Chat with the RAG-powered review bot.
    Ask questions about FastAPI best practices or the uploaded code.
    Requires ANTHROPIC_API_KEY env var to be set.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ANTHROPIC_API_KEY not configured. Chat feature unavailable."
        )

    try:
        from app.rag_engine import RAGEngine
        engine = get_rag_engine()
        if request.code_context:
            engine.add_code_to_store("user_code.py", request.code_context)
        answer = engine.ask(request.question, request.code_context)
        return ChatResponse(answer=answer)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Chat failed: {str(e)}"
        )


# ── Exception Handlers ───────────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred.", "error": str(exc)},
    )


# ── Helpers ──────────────────────────────────────────────────────────────────

def _report_to_response(report: ReviewReport) -> ReviewResponse:
    passed = len([c for c in report.checklist if c.status == "PASS"])
    failed = len([c for c in report.checklist if c.status == "FAIL"])
    summary = (
        f"'{report.filename}' scored {report.score}/100 (Grade {report.grade}). "
        f"{passed} checks passed, {failed} failed. "
        f"{len(report.bug_risks)} bug risks found."
    )
    return ReviewResponse(
        filename=report.filename,
        score=report.score,
        grade=report.grade,
        checklist=[ChecklistItemResponse(**vars(item)) for item in report.checklist],
        bug_risks=report.bug_risks,
        style_suggestions=report.style_suggestions,
        architecture_notes=report.architecture_notes,
        summary=summary,
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)