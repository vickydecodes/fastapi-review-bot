"""
streamlit_app.py
Streamlit UI for FastAPI API Review Bot (PRJ-038).
Run: streamlit run streamlit_app.py
"""

import streamlit as st
import requests
import json
import os
from datetime import datetime
import tempfile

# ── Config ────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="FastAPI Review Bot | PRJ-038",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_BASE = os.environ.get("REVIEW_API_URL", "http://localhost:8000")

# ── Custom CSS ─────────────────────────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Space+Grotesk:wght@300;400;600;700&display=swap');

:root {
    --bg: #0f172a;
    --surface: #1e293b;
    --border: #334155;
    --accent: #6366f1;
    --accent-dim: #4f46e5;
    --text: #f8fafc;
    --muted: #94a3b8;
    --pass: #22c55e;
    --fail: #ef4444;
    --warn: #f59e0b;
    --info: #3b82f6;
    --critical: #dc2626;
    --high: #f97316;
    --medium: #eab308;
    --low: #22c55e;
}

html, body, [class*="css"] {
    font-family: 'Space Grotesk', sans-serif;
    background-color: var(--bg);
    color: var(--text);
}

.stApp { background-color: var(--bg); }

/* Header */
.hero {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 28px 32px;
    margin-bottom: 24px;
    position: relative;
    overflow: hidden;
}
.hero::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -10%;
    width: 300px;
    height: 300px;
    background: radial-gradient(circle, rgba(99,102,241,0.15) 0%, transparent 70%);
    pointer-events: none;
}
.hero h1 {
    font-size: 2rem;
    font-weight: 700;
    color: var(--text);
    margin: 0 0 4px 0;
    letter-spacing: -0.5px;
}
.hero h1 span { color: var(--accent); }
.hero p { color: var(--muted); font-size: 0.95rem; margin: 0; }
.hero .badge {
    display: inline-block;
    background: rgba(99,102,241,0.15);
    border: 1px solid rgba(99,102,241,0.3);
    color: var(--accent);
    font-size: 0.7rem;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 20px;
    letter-spacing: 1px;
    margin-bottom: 10px;
}

/* Score card */
.score-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 24px;
    text-align: center;
}
.score-num {
    font-size: 4rem;
    font-weight: 700;
    line-height: 1;
    margin-bottom: 4px;
}
.grade-A { color: var(--pass); }
.grade-B { color: var(--accent); }
.grade-C { color: var(--warn); }
.grade-D { color: var(--high); }
.grade-F { color: var(--fail); }

/* Checklist items */
.check-item {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 8px;
    border-left: 3px solid var(--border);
    background: var(--surface);
    margin-bottom: 8px;
}
.check-item.PASS { border-left-color: var(--pass); }
.check-item.FAIL { border-left-color: var(--fail); }
.check-item.WARN { border-left-color: var(--warn); }
.check-item.INFO { border-left-color: var(--info); }

.status-badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.65rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 4px;
    white-space: nowrap;
}
.PASS .status-badge { background: rgba(34,197,94,0.2); color: var(--pass); }
.FAIL .status-badge { background: rgba(239,68,68,0.2); color: var(--fail); }
.WARN .status-badge { background: rgba(245,158,11,0.2); color: var(--warn); }
.INFO .status-badge { background: rgba(59,130,246,0.2); color: var(--info); }

.sev-badge {
    font-size: 0.6rem;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 4px;
    white-space: nowrap;
    letter-spacing: 0.5px;
}
.sev-critical { background: rgba(220,38,38,0.2); color: var(--critical); }
.sev-high { background: rgba(249,115,22,0.2); color: var(--high); }
.sev-medium { background: rgba(234,179,8,0.2); color: var(--medium); }
.sev-low { background: rgba(34,197,94,0.2); color: var(--low); }

.check-rule { font-weight: 600; font-size: 0.85rem; color: var(--text); }
.check-detail { font-size: 0.78rem; color: var(--muted); margin-top: 2px; }

/* Risk / suggestion items */
.risk-item {
    background: rgba(239,68,68,0.08);
    border: 1px solid rgba(239,68,68,0.2);
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 0.82rem;
    color: #fca5a5;
    margin-bottom: 6px;
}
.suggest-item {
    background: rgba(59,130,246,0.08);
    border: 1px solid rgba(59,130,246,0.2);
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 0.82rem;
    color: #93c5fd;
    margin-bottom: 6px;
}

/* Chat */
.chat-msg-user {
    background: rgba(99,102,241,0.15);
    border: 1px solid rgba(99,102,241,0.3);
    border-radius: 12px 12px 2px 12px;
    padding: 12px 16px;
    margin: 8px 0;
    font-size: 0.88rem;
    max-width: 85%;
    margin-left: auto;
}
.chat-msg-bot {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px 12px 12px 2px;
    padding: 12px 16px;
    margin: 8px 0;
    font-size: 0.88rem;
    max-width: 85%;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0f172a;
    border-right: 1px solid var(--border);
}

/* Buttons */
.stButton > button {
    background: var(--accent);
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
    font-family: 'Space Grotesk', sans-serif;
    transition: all 0.2s;
}
.stButton > button:hover {
    background: var(--accent-dim);
    transform: translateY(-1px);
}

/* Metrics */
.stat-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    margin: 16px 0;
}
.stat-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px;
    text-align: center;
}
.stat-num { font-size: 1.8rem; font-weight: 700; }
.stat-label { font-size: 0.72rem; color: var(--muted); margin-top: 2px; letter-spacing: 0.5px; }

code { font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; }
</style>
""", unsafe_allow_html=True)


# ── State ─────────────────────────────────────────────────────────────────────

if "review_result" not in st.session_state:
    st.session_state.review_result = None
if "current_code" not in st.session_state:
    st.session_state.current_code = ""
if "current_filename" not in st.session_state:
    st.session_state.current_filename = ""
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# ── Sidebar ───────────────────────────────────────────────────────────────────

# ── Sidebar ───────────────────────────────────────────────────────────────────

@st.cache_data(ttl=10)
def check_health():
    try:
        resp = requests.get(f"{API_BASE}/health", timeout=5)
        return resp.status_code == 200
    except Exception:
        return False


# Then use it to disable the review button:


with st.sidebar:
    st.markdown("""
    <div style="padding: 8px 0 20px 0;">
        <div style="font-size: 1.2rem; font-weight: 700; color: #6366f1;">🔍 Review Bot</div>
        <div style="font-size: 0.72rem; color: #64748b; letter-spacing: 1px; margin-top: 2px;">PRJ-038 · FastAPI</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("**Navigation**")
    page = st.radio("", ["📤 Upload & Review", "💬 AI Chat",
                    "📋 Checklist Guide"], label_visibility="collapsed")

    st.markdown("---")
    st.markdown("**API Status**")
    if check_health():
        st.success("Backend online")
    else:
        st.warning("Backend offline")
        st.caption("Start: `uvicorn app.main:app`")

    st.markdown("---")
    st.markdown("**Quick Stats**")
    if st.session_state.review_result:
        result = st.session_state.review_result   # ← renamed to 'result'
        st.metric("Score", f"{result['score']}/100")
        st.metric("Grade", result['grade'])
        st.metric("Bugs Found", len(result['bug_risks']))


# ── Header ────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="hero">
    <div class="badge">PRJ-038 · AI CODE REVIEW</div>
    <h1>FastAPI <span>API Review</span> Bot</h1>
    <p>Automated static analysis for route design · validation · auth flow · error handling · security</p>
</div>
""", unsafe_allow_html=True)

code_to_review = ""


backend_up = check_health()

if not backend_up:
    st.error(
        "⚠️ Backend is offline. Start it with `uvicorn app.main:app --reload`", icon="🔴")

    # Then use it to disable the review button:
    review_btn = st.button(
        "🔍 Run Review",
        type="primary",
        use_container_width=True,
        disabled=not code_to_review or not backend_up  # ← blocks click when offline
    )

# ── Page: Upload & Review ──────────────────────────────────────────────────────

if "Upload" in page:
    col_input, col_result = st.columns([1, 1], gap="large")

    with col_input:
        st.markdown("#### Input")

        input_method = st.tabs(["📁 Upload File", "📝 Paste Code"])

        filename_to_review = ""

        with input_method[0]:
            uploaded = st.file_uploader(
                "Upload a .py FastAPI file", type=["py"])
            if uploaded:
                code_to_review = uploaded.read().decode("utf-8")
                filename_to_review = uploaded.name
                st.code(
                    code_to_review[:800] + ("..." if len(code_to_review) > 800 else ""), language="python")

        with input_method[1]:
            filename_to_review = st.text_input(
                "Filename", value="main.py", placeholder="routes.py")
            code_to_review = st.text_area(
                "Paste FastAPI code here",
                height=280,
                placeholder="from fastapi import FastAPI\n\napp = FastAPI()\n\n@app.get('/users')\ndef get_users():\n    ..."
            )

        # Load sample
        if st.button("Load Sample (Buggy Code)", use_container_width=True):
            sample_path = "sample_code/sample_api.py"
            if os.path.exists(sample_path):
                with open(sample_path) as f:
                    st.session_state._sample_code = f.read()
                    st.session_state._sample_filename = "sample_api.py"
                st.rerun()

        if hasattr(st.session_state, "_sample_code") and not code_to_review:
            code_to_review = st.session_state._sample_code
            filename_to_review = st.session_state._sample_filename

        st.markdown("")
        review_btn = st.button("🔍 Run Review", type="primary",
                               use_container_width=True, disabled=not code_to_review)

        if review_btn and code_to_review:
            with st.spinner("Analysing code..."):
                try:
                    resp = requests.post(
                        f"{API_BASE}/review/code",
                        json={"filename": filename_to_review or "main.py",
                              "code": code_to_review},
                        timeout=30,
                    )
                    if resp.status_code == 200:
                        st.session_state.review_result = resp.json()
                        st.session_state.current_code = code_to_review
                        st.session_state.current_filename = filename_to_review
                        st.success("Review complete!")
                    else:
                        st.error(
                            f"Error {resp.status_code}: {resp.json().get('detail', 'Unknown error')}")
                except requests.exceptions.ConnectionError:
                    st.error(
                        "Cannot connect to backend. Run `uvicorn app.main:app --reload`")

    with col_result:
        if st.session_state.review_result:
            r = st.session_state.review_result

            # Score
            grade = r["grade"]
            st.markdown(f"""
            <div class="score-card">
                <div class="score-num grade-{grade}">{grade}</div>
                <div style="font-size:2rem;font-weight:600;color:#f8fafc;margin:4px 0">{r['score']}<span style="font-size:1rem;color:#94a3b8">/100</span></div>
                <div style="color:#94a3b8;font-size:0.8rem">{r['filename']}</div>
            </div>
            """, unsafe_allow_html=True)

            # Stats
            checklist = r["checklist"]
            passed = len([c for c in checklist if c["status"] == "PASS"])
            failed = len([c for c in checklist if c["status"] == "FAIL"])
            warned = len([c for c in checklist if c["status"] == "WARN"])
            st.markdown(f"""
            <div class="stat-grid">
                <div class="stat-card"><div class="stat-num" style="color:#22c55e">{passed}</div><div class="stat-label">PASSED</div></div>
                <div class="stat-card"><div class="stat-num" style="color:#ef4444">{failed}</div><div class="stat-label">FAILED</div></div>
                <div class="stat-card"><div class="stat-num" style="color:#f59e0b">{warned}</div><div class="stat-label">WARNINGS</div></div>
                <div class="stat-card"><div class="stat-num" style="color:#ef4444">{len(r['bug_risks'])}</div><div class="stat-label">BUG RISKS</div></div>
            </div>
            """, unsafe_allow_html=True)

            # Checklist
            st.markdown("#### Checklist")
            categories = {}
            for item in checklist:
                categories.setdefault(item["category"], []).append(item)

            for cat, items in categories.items():
                with st.expander(f"**{cat}** ({len(items)} checks)", expanded=(cat in ["Auth", "Validation"])):
                    for item in items:
                        st.markdown(f"""
                        <div class="check-item {item['status']}">
                            <div>
                                <span class="status-badge">{item['status']}</span>&nbsp;
                                <span class="sev-badge sev-{item['severity']}">{item['severity'].upper()}</span>
                            </div>
                            <div>
                                <div class="check-rule">{item['rule']}</div>
                                <div class="check-detail">{item['detail']}</div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

            # Bug risks
            if r["bug_risks"]:
                st.markdown("#### 🐛 Bug Risk Notes")
                for risk in r["bug_risks"]:
                    st.markdown(
                        f'<div class="risk-item">⚠ {risk}</div>', unsafe_allow_html=True)

            # Suggestions
            all_suggestions = r["style_suggestions"] + r["architecture_notes"]
            if all_suggestions:
                st.markdown("#### 💡 Suggestions")
                for s in all_suggestions:
                    st.markdown(
                        f'<div class="suggest-item">→ {s}</div>', unsafe_allow_html=True)

            # Download report
            st.markdown("#### 📥 Download Report")
            if st.button("Generate PDF Report", use_container_width=True):
                with st.spinner("Generating PDF..."):
                    try:
                        resp = requests.post(
                            f"{API_BASE}/review/report",
                            json={"filename": r["filename"],
                                  "code": st.session_state.current_code},
                            timeout=30,
                        )
                        if resp.status_code == 200:
                            st.download_button(
                                "⬇ Download PDF",
                                data=resp.content,
                                file_name=f"review_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                                mime="application/pdf",
                                use_container_width=True,
                            )
                        else:
                            st.error("PDF generation failed.")
                    except Exception as e:
                        st.error(f"Error: {e}")
        else:
            st.markdown("""
            <div style="background:#1e293b;border:1px dashed #334155;border-radius:12px;padding:48px 24px;text-align:center;color:#475569;">
                <div style="font-size:2.5rem;margin-bottom:12px;">🔍</div>
                <div style="font-weight:600;font-size:1rem;color:#94a3b8;">No review yet</div>
                <div style="font-size:0.82rem;margin-top:6px;">Upload a .py file or paste code and click Run Review</div>
            </div>
            """, unsafe_allow_html=True)


# ── Page: AI Chat ──────────────────────────────────────────────────────────────

elif "Chat" in page:
    st.markdown("#### 💬 Chat with the Review Bot")

    if not st.session_state.current_code:
        st.info("Tip: Run a review first so the bot has context about your code.")

    # Chat history display
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(
                    f'<div class="chat-msg-user">👤 {msg["content"]}</div>', unsafe_allow_html=True)
            else:
                st.markdown(
                    f'<div class="chat-msg-bot">🤖 {msg["content"]}</div>', unsafe_allow_html=True)

    # Input
    with st.form("chat_form", clear_on_submit=True):
        question = st.text_input("Ask anything about FastAPI or your code...",
                                 placeholder="Why is my auth route insecure?")
        col1, col2 = st.columns([4, 1])
        with col2:
            send = st.form_submit_button("Send →", use_container_width=True)

    # Quick prompts
    st.markdown("**Quick prompts:**")
    prompts = [
        "What are the critical security issues in my code?",
        "How do I add OAuth2 authentication to FastAPI?",
        "How should I structure my FastAPI project for production?",
        "What Pydantic models should I create for validation?",
    ]
    cols = st.columns(2)
    for i, prompt in enumerate(prompts):
        if cols[i % 2].button(prompt, key=f"qp_{i}", use_container_width=True):
            question = prompt
            send = True

    if send and question:
        st.session_state.chat_history.append(
            {"role": "user", "content": question})
        with st.spinner("Thinking..."):
            try:
                resp = requests.post(
                    f"{API_BASE}/chat",
                    json={"question": question,
                          "code_context": st.session_state.current_code[:3000]},
                    timeout=30,
                )
                if resp.status_code == 200:
                    answer = resp.json()["answer"]
                elif resp.status_code == 503:
                    answer = "⚠ AI chat requires ANTHROPIC_API_KEY. Set it in your .env file. In the meantime, use the checklist review for static analysis."
                else:
                    answer = f"Error: {resp.json().get('detail', 'Unknown error')}"
            except Exception as e:
                answer = f"Could not reach backend: {e}"
            st.session_state.chat_history.append(
                {"role": "assistant", "content": answer})
        st.rerun()

    if st.button("🗑 Clear chat", use_container_width=False):
        st.session_state.chat_history = []
        st.rerun()


# ── Page: Checklist Guide ──────────────────────────────────────────────────────

elif "Checklist" in page:
    st.markdown("#### 📋 Review Checklist Reference")
    st.markdown("All rules checked by the bot, organized by category.")

    checklist_data = {
        "🗺 Route Design": [
            ("medium", "DELETE routes should target a specific resource via path parameter"),
            ("low", "API versioning should be used (e.g. /v1/)"),
            ("low", "Resource routes should use plural nouns (e.g. /users, not /user)"),
            ("medium", "Use APIRouter for modular route organization"),
        ],
        "✅ Validation": [
            ("critical", "Pydantic should be imported and used for data validation"),
            ("high", "Request bodies should use Pydantic models, not raw dict"),
            ("high", "All path/query parameters should have type annotations"),
        ],
        "🔐 Auth": [
            ("critical", "Authentication dependencies (OAuth2, APIKey, Bearer) should be present"),
            ("critical", "Admin routes must be protected with auth dependencies"),
            ("critical", "Passwords must NOT be passed as query/path parameters"),
            ("critical", "No hardcoded secrets, tokens, or credentials in code"),
        ],
        "🚨 Error Handling": [
            ("high", "HTTPException should be used for HTTP error responses"),
            ("medium", "Global exception handlers should be registered"),
            ("medium", "Dict key access should be wrapped in try/except or use .get()"),
        ],
        "📦 Response Models": [
            ("medium", "Endpoints should define response_model for output validation"),
            ("low", "Endpoints should specify explicit HTTP status codes"),
        ],
        "🛡 Security": [
            ("critical", "Sensitive fields (password, secret, key) must not be returned in responses"),
            ("high", "CORS allow_origins should not be wildcard (*) in production"),
            ("low", "CORS middleware should be configured"),
        ],
    }

    for category, rules in checklist_data.items():
        st.markdown(f"**{category}**")
        for sev, rule in rules:
            st.markdown(
                f'<div class="check-item"><span class="sev-badge sev-{sev}">{sev.upper()}</span>&nbsp;<span style="font-size:0.85rem">{rule}</span></div>', unsafe_allow_html=True)
        st.markdown("")


# ── Footer ────────────────────────────────────────────────────────────────────

st.markdown("""
<div style="text-align:center;padding:20px 0 8px 0;color:#475569;font-size:0.72rem;border-top:1px solid #1e293b;margin-top:24px;">
    FastAPI API Review Bot · PRJ-038 · Harisha S · AIDS Dept
</div>
""", unsafe_allow_html=True)
