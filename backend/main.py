"""
Audix ERP - FastAPI Backend Entry Point v2
AI-Driven Financial Workflow Automation for Education
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from database import engine
import models

# Create all tables (adds new columns if model changed)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Audix ERP API",
    description="AI-Driven Financial Workflow Automation | PS16 VIT Hackathon 2026",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────────────────
from routers.auth_router import router as auth_router
from routers.transactions import router as txn_router
from routers.chat import router as chat_router
from routers.documents import router as doc_router
from routers.dashboard import router as dash_router
from routers.reports import router as report_router
from routers.procurement import router as proc_router
from routers.alerts import router as alerts_router
from routers.financial import router as finance_router

app.include_router(auth_router)
app.include_router(txn_router)
app.include_router(chat_router)
app.include_router(doc_router)
app.include_router(dash_router)
app.include_router(report_router)
app.include_router(proc_router)
app.include_router(alerts_router)
app.include_router(finance_router)

from routers.audit import router as audit_router
app.include_router(audit_router)

# ─── Startup: seed knowledge base ─────────────────────────────────────────────
from database import SessionLocal
@app.on_event("startup")
def startup():
    db = SessionLocal()
    try:
        from rag import seed_knowledge_base
        seed_knowledge_base(db)
    finally:
        db.close()

# ─── Serve Frontend ───────────────────────────────────────────────────────────
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

@app.get("/api/health")
def health():
    return {"status": "ok", "system": "Audix ERP", "version": "2.0.0",
            "features": ["gst_engine", "fraud_detection", "rag_retrieval", "real_db_chatbot"]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
