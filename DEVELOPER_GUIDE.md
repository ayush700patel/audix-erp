# AUDIX ERP — Developer Quick Reference

**Quick lookup guide for developers working with Audix codebase.**

---

## 🚀 Quick Start (30 seconds)

```bash
# 1. Activate venv
venv\Scripts\activate

# 2. Start backend
python backend/main.py

# 3. Open frontend (serve with live-server on port 3000)
# Navigate to: http://localhost:3000

# 4. Login — use any account below
```

## 🔐 Login Credentials

All accounts use password: **`password123`**

| Role | Email | Password | Can Approve? |
|------|-------|----------|-------------|
| 👑 Super Admin | `admin@institution.edu` | `password123` | ✅ Yes |
| 🏛️ Finance Head | `finance.head@institution.edu` | `password123` | ✅ Yes |
| 💰 Finance Officer | `finance.officer@institution.edu` | `password123` | ❌ No |
| 🔍 Auditor | `auditor@institution.edu` | `password123` | ❌ No |

> **Note**: Only **Admin** and **Finance Head** can approve Procurement Requests and Transactions.
> The login page auto-fills `admin@institution.edu / password123`. Use Quick Login buttons to switch roles.

---

## 📁 Key Files & What They Do

### Backend Core
| File | Purpose |
|------|---------|
| `main.py` | FastAPI entry point, CORS config, app startup |
| `models.py` | SQLAlchemy ORM models (User, Transaction, FeeRecord, etc.) |
| `database.py` | SQLite connection, session management |
| `auth.py` | JWT token generation, password hashing, RBAC |
| `financial_engine.py` | GST calculation, budget checks, fraud detection |
| `rag.py` | Vector-based policy document retrieval |
| `seed.py` | Demo data population (run this first!) |

### Agents System
| File | Purpose |
|------|---------|
| `agents/controller.py` | Intent classifier, agent dispatcher, text-to-number converter |
| `routers/chat.py` | HTTP endpoint for chatbot |
| `routers/reports.py` | Report generation, CSV/Excel export |
| `routers/documents.py` | File upload, OCR processing pipeline |
| `routers/transactions.py` | CRUD for financial ledger |

### Frontend
| File | Purpose |
|------|---------|
| `index.html` | Login page |
| `dashboard.html` | KPI home page |
| `chat.html` | Chatbot interface with action buttons |
| `reports.html` | Report generator & export UI |
| `js/api.js` | API client wrapper, token management |
| `styles/main.css` | Glassmorphism theme, CSS variables |

---

## 🔌 Common Tasks

### Add New Intent to Chatbot

**1. Add keyword pattern to `INTENT_MAP` in `agents/controller.py`**:
```python
INTENT_MAP = [
    # ... existing items ...
    (["my feature", "my action"], "my_intent"),  # ADD THIS
]
```

**2. Add handler case in `ControllerAgent.handle()`**:
```python
elif intent == "my_intent":
    # Extract params from query
    result = self.my_agent.my_method(params)
```

**3. Method should return `_ok()` format**:
```python
return self._ok(
    "Response text",
    citations=[],
    actions=[{"label": "...", "action": "..."}],
    steps=["step1", "step2"]
)
```

---

### Add New Database Model

**1. Add class to `models.py`**:
```python
class MyModel(Base):
    __tablename__ = "my_table"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    amount = Column(Float)
    created_at = Column(DateTime, server_default=func.now())
```

**2. Restart backend** - Alembic migrations not configured, so tables auto-create on startup

**3. Seed data in `seed.py`**:
```python
my_obj = models.MyModel(name="Example", amount=1000)
db.add(my_obj)
db.commit()
```

---

### Create New API Endpoint

**1. Create router in `routers/my_router.py`**:
```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
import models, auth

router = APIRouter(prefix="/api/my_endpoint", tags=["myfeature"])

@router.get("/")
def my_method(db: Session = Depends(get_db), 
              current_user: models.User = Depends(auth.get_current_user)):
    data = db.query(models.MyModel).all()
    return [{"id": d.id, "name": d.name} for d in data]
```

**2. Register router in `main.py`**:
```python
from routers import my_router
app.include_router(my_router.router)
```

**3. Test via Swagger**: Open `http://localhost:8000/docs`

---

### Fix CSV Export Issue

**Problem**: CSV not showing properly after download

**Solution - Check `routers/reports.py`**:
```python
# Ensure response headers are set correctly:
return Response(
    csv_content,
    media_type="text/csv",
    headers={"Content-Disposition": f"attachment; filename={fname}.csv"}
)
```

**Frontend** (`js/api.js`):
```javascript
if (ct.includes('text/csv')) return res.blob();  // ← Must handle blob
```

---

### Add Tax Column to Report

**In `agents/controller.py` report methods**:
```python
# OLD:
f"| Student ID | Name | Semester | Fee |\n"

# NEW (add tax columns):
f"| Student ID | Name | Semester | Base | CGST | SGST | IGST | Total |\n"

# In row template:
f"| {sid} | {name} | {sem} | ₹{base:,.0f} | ₹{cgst:,.0f} | ₹{sgst:,.0f} | ₹{igst:,.0f} | ₹{total:,.0f} |"
```

---

### Test Chatbot Intent Matching

```bash
# Send test query to chatbot API
curl -X POST "http://localhost:8000/api/chat/" \
  -H "Authorization: Bearer $(TOKEN)" \
  -H "Content-Type: application/json" \
  -d '{"message": "Show unpaid students", "session_id": "test"}'

# Should see agent name and keywords matched
```

---

## 🧪 Testing Scenarios

### Test CSV Export
```bash
# 1. Go to Reports page
# 2. Generate "Fee Collection" report
# 3. Click "Download CSV"
# 4. Check Downloads folder
# 5. Open in Excel, verify columns visible
```

### Test Chatbot Query Understanding
```
"Last 10 transactions" → Should show 10 most recent
"Show unpaid students in CSE" → Should filter by department
"Pending approvals above 1 lakh" → Should parse amount threshold
```

### Test Fraud Detection
```
# Create transaction > ₹5L
curl -X POST "http://localhost:8000/api/transactions/create" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"amount": 9999999, "transaction_type": "vendor_payment"}'

# Should be flagged with reason: "Exceeds ₹5L threshold"
```

### Test RBAC
```bash
# Login as auditor
# Try to approve transaction via chatbot
# Should get error: "Access denied. Auditor role cannot perform this action."
```

---

## 🐛 Debug Tips

### Check Request/Response
```python
# In any async function:
import json
print(json.dumps(request_body, indent=2))
print(json.dumps(response_obj, indent=2))
```

### View Database State
```bash
# Query SQLite directly
sqlite3 backend/audix.db

# Then in sqlite prompt:
sqlite> SELECT COUNT(*) FROM transactions;
sqlite> SELECT * FROM users WHERE role="auditor";
sqlite> .schema transactions  # See table structure
```

### Check Logs
```bash
# Backend logs print to console
# Look for: [ERROR], [WARNING], "FAIL"

# If stuck, restart:
# Ctrl+C to stop backend
# python backend/main.py to restart
```

### Test API Endpoint
```bash
# Using Swagger UI:
# 1. Open http://localhost:8000/docs
# 2. Find endpoint
# 3. Click "Try it out"
# 4. Fill params
# 5. Click "Execute"
```

---

## 💾 Database Operations

### Backup Database
```bash
cp backend/audix.db backend/audix_backup_$(date +%s).db
```

### Reset Database
```bash
rm backend/audix.db
python backend/seed.py
```

### Export Table to CSV
```bash
sqlite3 backend/audix.db ".mode csv" "SELECT * FROM transactions" > transactions.csv
```

### Query Database from Python
```python
from sqlalchemy import create_engine
from backend.models import Base, Transaction

engine = create_engine("sqlite:///backend/audix.db")
from sqlalchemy.orm import Session
db = Session(engine)

txns = db.query(Transaction).filter(Transaction.amount > 100000).all()
for t in txns:
    print(f"{t.transaction_id}: ₹{t.amount}")
```

---

## 🔐 Security Checklist

Before deploying:

- [ ] Change `SECRET_KEY` in `auth.py`
- [ ] Set `DATABASE_URL` to production database
- [ ] Enable HTTPS
- [ ] Rate limit endpoints (not implemented yet)
- [ ] Validate all user inputs (pydantic handles this)
- [ ] Set strong password requirements
- [ ] Configure CORS for production domain
- [ ] Enable database encryption
- [ ] Audit log all mutations ✅ (already done)

---

## 📊 Environment Variables (Future)

```bash
# Create .env file (currently hardcoded):
DATABASE_URL=sqlite:///./audix.db
API_PORT=8000
JWT_SECRET=your-secret-key
JWT_EXPIRATION=24h
FRONTEND_URL=http://localhost:3000
SMTP_HOST=smtp.gmail.com  # For email reminders
SMTP_PASSWORD=xxx
```

---

## 📚 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (JS)                            │
│  index.html → dashboard.html → chat.html → reports.html    │
│                    (api.js wrapper)                          │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP/REST
                       ↓
┌─────────────────────────────────────────────────────────────┐
│              Backend (FastAPI + SQLAlchemy)                  │
│                                                               │
│  ┌─ routers/                                                 │
│  │  ├─ auth_router.py ← JWT tokens                          │
│  │  ├─ chat.py ← Chatbot endpoint                           │
│  │  ├─ transactions.py ← Ledger CRUD                        │
│  │  ├─ documents.py ← Upload + OCR                          │
│  │  ├─ reports.py ← CSV/XLSX export                         │
│  │  └─ ...                                                   │
│  │                                                            │
│  ├─ agents/                                                  │
│  │  └─ controller.py ← Intent dispatcher                    │
│  │     ├─ RetrieverAgent → Query DB                         │
│  │     ├─ MutationAgent → Write DB                          │
│  │     ├─ DraftingAgent → Generate reports                  │
│  │     ├─ ProcurementAgent → Handle PRs                     │
│  │     └─ VerifierAgent → Compliance check                  │
│  │                                                            │
│  ├─ models.py ← SQLAlchemy ORM                              │
│  ├─ database.py ← SQLite session                            │
│  ├─ auth.py ← JWT + RBAC                                    │
│  ├─ financial_engine.py ← GST, Fraud                        │
│  └─ rag.py ← Policy retrieval                               │
│                                                               │
└──────────────────────┬──────────────────────────────────────┘
                       │ SQLAlchemy ORM
                       ↓
┌─────────────────────────────────────────────────────────────┐
│           SQLite Database (audix.db)                         │
│                                                               │
│  Tables: users, transactions, fee_records, students,        │
│  departments, vendors, documents, reports, audit_logs, alerts│
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚨 Common Errors & Fixes

| Error | Cause | Fix |
|-------|-------|-----|
| `ModuleNotFoundError: sqlalchemy` | Dependencies not installed | `pip install -r requirements.txt` |
| `Port 8000 already in use` | Another process using port | `netstat -ano \| findstr :8000` then kill |
| `sqlite3.OperationalError: no such table` | Database not initialized | `python backend/seed.py` |
| `401 Unauthorized` | Invalid JWT token | Logout and login again |
| `CSV not downloading` | Content-Type header wrong | Check `response.media_type` in routers/reports.py |
| `Chatbot not understanding query` | Intent not matched | Check keywords in `INTENT_MAP` |
| `Transaction not visible after creation` | Not committed to DB | Add `db.commit()` after `db.add()` |

---

## 🎯 Performance Tips

- **Query Optimization**: Add `.limit()` to large queries
- **Caching**: Reports cached in DB to avoid regeneration
- **Frontend**: Use lazy loading for document lists
- **Indexes**: Add indexes for frequently queried columns (student_id, transaction_id)
- **Batch Operations**: Use bulk_insert instead of loop inserts

---

## 📞 Support Info

**File Locations**:
- Backend errors: Terminal where `python backend/main.py` is running
- Frontend errors: Browser DevTools (F12) → Console tab
- Database: `backend/audix.db`
- Demo data: `backend/seed.py`

**Quick Resets**:
- Clear chat history: `DELETE FROM chat_messages;` in sqlite3
- Clear audit logs: `DELETE FROM audit_logs;`
- Force logout all users: Restart backend (tokens are in-memory)

---

**Last Updated**: March 24, 2026
**For Issues**: Check README.md, CHATBOT_GUIDE.md, and API_REFERENCE.md
