# 🔍 FastAPI API Review Bot

**Project Code:** PRJ-038 | **Category:** Code Review Assistants | **Domain:** Backend / GenAI

An AI-powered code review assistant that performs static analysis on FastAPI code — checking route design, validation, authentication, error handling, and security.

---

## 📸 Features

| Feature | Description |
|---------|-------------|
| 📤 File/Repo Input | Upload `.py` files or paste code directly |
| ✅ Checklist Review | 15+ rules across 6 categories with severity ratings |
| 🐛 Bug Risk Notes | Highlights critical/high-severity issues |
| 💡 Style & Architecture | Suggestions for better code structure |
| 💬 AI Chat (RAG) | Ask questions about your code via LangChain + ChromaDB |
| 📥 Downloadable Report | Auto-generated PDF review report |
| 🌐 REST API | FastAPI backend with Swagger docs |

---

## 🏗 Architecture

```
fastapi-review-bot/
├── app/
│   ├── main.py              # FastAPI REST API
│   ├── reviewer.py          # Static analysis engine (15+ rules)
│   ├── rag_engine.py        # LangChain + ChromaDB RAG for AI chat
│   └── report_generator.py  # PDF report generation (fpdf2)
├── sample_code/
│   └── sample_api.py        # Sample buggy FastAPI code for testing
├── streamlit_app.py         # Streamlit UI
├── requirements.txt
└── README.md
```

**Tech Stack:** FastAPI · LangChain · ChromaDB · Streamlit · sentence-transformers · fpdf2

---

## 🚀 Setup & Run

### 1. Install dependencies
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment variables (optional — for AI chat)
```bash
# Create .env file
echo "ANTHROPIC_API_KEY=your_key_here" > .env
```

### 3. Start the FastAPI backend
```bash
uvicorn app.main:app --reload --port 8000
```
Swagger docs available at: http://localhost:8000/docs

### 4. Start the Streamlit UI
```bash
streamlit run streamlit_app.py
```
UI available at: http://localhost:8501

---

## 📋 Review Checklist (15+ Rules)

### Route Design
- DELETE routes must target specific resources via path params
- API versioning (`/v1/`) should be used
- Resource routes must use plural nouns (`/users` not `/user`)
- Use `APIRouter` for modular route organization

### Validation
- ✨ **Critical**: Pydantic `BaseModel` must be used for all request bodies
- Never accept raw `dict` as request body
- All path/query params must have type annotations

### Authentication
- ✨ **Critical**: Auth dependencies (`OAuth2`, `APIKey`, `Depends`) must be present
- Admin routes must be protected
- Passwords must NOT be in query/path params
- No hardcoded secrets or tokens

### Error Handling
- Use `HTTPException` for HTTP errors
- Register global `@app.exception_handler`
- Avoid unsafe dict key access (`data["key"]`)

### Response Models
- Define `response_model` on route decorators
- Specify explicit HTTP `status_code`

### Security
- Configure `CORSMiddleware` with explicit origins
- Never use `allow_origins=["*"]` in production
- Never return sensitive fields (password, secret) in responses

---

## 🧪 Test Cases

### Test 1: API Health Check
```bash
curl http://localhost:8000/health
# Expected: {"status":"healthy"}
```

### Test 2: Code Review via API
```bash
curl -X POST http://localhost:8000/review/code \
  -H "Content-Type: application/json" \
  -d '{"filename":"main.py","code":"from fastapi import FastAPI\napp=FastAPI()\n@app.get(\"/users\")\ndef get(): return []"}'
```

### Test 3: File Upload
```bash
curl -X POST http://localhost:8000/review/upload \
  -F "file=@sample_code/sample_api.py"
```

### Test 4: PDF Report
```bash
curl -X POST http://localhost:8000/review/report \
  -H "Content-Type: application/json" \
  -d '{"filename":"main.py","code":"..."}' \
  --output report.pdf
```

### Test 5: Validation (wrong file type)
```bash
curl -X POST http://localhost:8000/review/upload -F "file=@README.md"
# Expected: 422 Unprocessable Entity
```

---

## 🌐 Deployment

### Option 1: Railway (recommended)
```bash
railway login
railway init
railway up
```

### Option 2: Render
- Add `render.yaml` with `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

### Option 3: Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## 📊 Evaluation Breakdown

| Component | Marks | Status |
|-----------|-------|--------|
| Implementation | 30 | ✅ Full-stack: FastAPI + Streamlit + RAG |
| Testing & Validation | 15 | ✅ Test cases documented above |
| Interview / Viva | 30 | Explain reviewer.py, rag_engine.py, report_generator.py |
| Explanation Video | 10 | 2-3 min demo of upload → review → download |
| Deployment | 5 | Deploy to Railway/Render |
| GitHub Commits | 10 | Commit each feature weekly |

---

## 👤 Student Details

- **Name:** Harisha S
- **Reg No:** 411623243015
- **Dept:** AIDS
- **Project Code:** PRJ-038