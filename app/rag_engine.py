"""
app/rag_engine.py
LangChain + ChromaDB RAG engine for AI-powered code review chat.
Uses sentence-transformers for embeddings (no OpenAI key required).
"""

import os
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_community.llms.anthropic import Anthropic

PERSIST_DIR = "chroma_store"
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# FastAPI best practices knowledge base
FASTAPI_KNOWLEDGE = [
    """FastAPI Route Design Best Practices:
    - Use plural nouns for resource endpoints: /users not /user
    - Use HTTP methods semantically: GET for read, POST for create, PUT/PATCH for update, DELETE for delete
    - Always version your API: /v1/users
    - Use APIRouter to split routes into separate files by domain
    - Avoid verbs in route paths: /get-users is bad, /users with GET is good
    - Use path parameters for resource identity: /users/{user_id}
    - Use query parameters for filtering/pagination: /users?page=1&limit=10""",

    """FastAPI Validation with Pydantic:
    - Always use Pydantic BaseModel for request bodies
    - Never accept raw dict as request body — it bypasses validation
    - Annotate all path and query parameters with types: user_id: int, name: str
    - Use Field() for extra constraints: Field(min_length=1, max_length=100)
    - Define separate request and response models (UserCreate vs UserResponse)
    - Use validators for complex rules: @validator or @field_validator in v2
    - response_model on route decorators ensures output is validated and serialized""",

    """FastAPI Authentication Best Practices:
    - Use OAuth2PasswordBearer for token-based auth
    - Use Depends() to inject auth into endpoints: current_user = Depends(get_current_user)
    - Never put passwords in query or path parameters — use POST body
    - Never hardcode secrets — use os.environ or pydantic-settings BaseSettings
    - Store secrets in .env files and add .env to .gitignore
    - For admin routes, always require elevated permission checks
    - Use python-jose or PyJWT for JWT creation and validation
    - Hash passwords with passlib (bcrypt) — never store plaintext""",

    """FastAPI Error Handling:
    - Use HTTPException(status_code=404, detail='Not found') for HTTP errors
    - Register global handlers with @app.exception_handler(Exception)
    - Never return plain dicts for errors — always raise HTTPException
    - Use try/except around database and external service calls
    - Never use bare except: — always catch specific exceptions
    - Return consistent error shape: {detail: str} or custom ErrorResponse model
    - Use status module: from fastapi import status; status.HTTP_404_NOT_FOUND""",

    """FastAPI Security:
    - Configure CORSMiddleware with explicit origins — never use allow_origins=['*'] in prod
    - Use HTTPS in production — enforce via reverse proxy (nginx)
    - Never return sensitive fields (password, secret) in responses — exclude_unset or model config
    - Add rate limiting via slowapi or custom middleware
    - Validate and sanitize all user input, especially in query params
    - Use parameterized queries — never string-format SQL
    - Add security headers via middleware (X-Content-Type-Options, etc.)""",

    """FastAPI Architecture Patterns:
    - Layered architecture: Router → Service → Repository → Database
    - Dependency injection via Depends() for DB sessions, auth, settings
    - Use lifespan context manager for startup/shutdown: @asynccontextmanager
    - Use background tasks for async operations: BackgroundTasks
    - Use pydantic-settings (BaseSettings) for configuration management
    - Middleware for cross-cutting concerns: logging, timing, auth
    - Keep route handlers thin — business logic belongs in service layer""",
]


class RAGEngine:
    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
        self.vectorstore = None
        self._init_knowledge_base()

    def _init_knowledge_base(self):
        """Load FastAPI knowledge into Chroma vector store."""
        docs = [Document(page_content=text, metadata={"source": "fastapi_knowledge"})
                for text in FASTAPI_KNOWLEDGE]
        self.vectorstore = Chroma.from_documents(
            documents=docs,
            embedding=self.embeddings,
            persist_directory=PERSIST_DIR,
            collection_name="fastapi_knowledge"
        )

    def add_code_to_store(self, filename: str, code: str):
        """Add user-uploaded code as searchable documents."""
        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        chunks = splitter.split_text(code)
        docs = [Document(page_content=chunk, metadata={"source": filename, "type": "code"})
                for chunk in chunks]
        self.vectorstore.add_documents(docs)

    def get_context(self, query: str, k: int = 4) -> str:
        """Retrieve relevant context for a query."""
        if self.vectorstore is None:
            return ""
        results = self.vectorstore.similarity_search(query, k=k)
        return "\n\n---\n\n".join([doc.page_content for doc in results])

    def ask(self, question: str, code_context: str = "") -> str:
        """Answer a question using RAG context + code."""
        context = self.get_context(question)
        full_context = f"CODE UNDER REVIEW:\n{code_context}\n\nFASTAPI KNOWLEDGE:\n{context}" if code_context else context

        prompt = f"""You are a FastAPI code review expert. 
Answer the following question about the FastAPI code using the provided context.
Be specific, actionable, and reference line-level issues where possible.

CONTEXT:
{full_context}

QUESTION: {question}

Provide a clear, developer-friendly answer:"""

        # Use Anthropic API directly
        import anthropic
        client = anthropic.Anthropic()
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text