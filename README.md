# 🏛️ AUDIX ERP — AI-Driven Financial Automation Platform

**Audix** is an intelligent ERP system designed for educational institutions to automate financial data entry, reporting, and compliance auditing through document processing and conversational AI.

---

## 🎯 Core Features

### 1. **Intelligent Document Pipeline**
- **Automated OCR**: Extracts financial data from scanned receipts, invoices, and fee slips
- **CSV Bulk Import**: Processes multi-row spreadsheets with auto-column detection
- **ERP Sync**: One-click synchronization from documents to live database
- **Format Support**: PDF, JPEG, PNG, CSV

### 2. **AI-Powered Chatbot**
- **Natural Language Queries**: Ask for "Show unpaid students", "Budget status for CSE", etc.
- **Real-time Mutations**: Mark fees as paid, approve transactions, create procurement requests
- **Tax-Aware Responses**: Automatic CGST/SGST/IGST calculations
- **Multi-agent Routing**: Intent-based dispatcher routes to specialized agents (Retriever, Mutation, Drafting, etc.)

### 3. **Professional Financial Reporting**
- **Multiple Formats**: CSV, Excel (.xlsx), JSON, Plain Text
- **Tax Breakdown Columns**: Base Amount | CGST | SGST | IGST | Total
- **Report Types**:
  - Fee Collection Report
  - Budget Utilization Report
  - Unpaid Students Summary
  - GST Detailed Summary
  - Audit Trail Report
  - Fraud Risk Report
  - Procurement Summary

### 4. **Granular Access Control (RBAC)**
| Role | Permissions |
|------|------------|
| **Admin** | Full system access, user management, policy configuration |
| **Finance Officer** | Query + Mutate (approve payments, create transactions), Export reports |
| **Auditor** | Read-only access to audit trails and flagged transactions |
| **Student** | View only their own fee records |

### 5. **Compliance & Fraud Detection**
- Automatic flagging of transactions above ₹5L (Committee approval required)
- Suspicious transaction detection (unusual amounts, off-hours, round numbers)
- Duplicate transaction prevention (same vendor, same amount within 48 hours)
- Comprehensive audit logging of all system actions

---

## 🗂️ Project Structure

```
erp/
├── backend/
│   ├── main.py                 # FastAPI entry point
│   ├── models.py               # SQLAlchemy ORM models
│   ├── database.py             # SQLite configuration
│   ├── auth.py                 # JWT authentication & RBAC
│   ├── financial_engine.py     # GST, budget, fraud detection
│   ├── rag.py                  # Vector-based policy retrieval
│   ├── seed.py                 # Demo data generator
│   ├── agents/
│   │   ├── controller.py       # Intent classifier & dispatcher
│   │   └── __init__.py
│   ├── document_pipeline/
│   │   ├── processor.py        # OCR, CSV, entity extraction
│   │   └── __init__.py
│   ├── routers/
│   │   ├── auth_router.py
│   │   ├── chat.py             # Chatbot endpoint
│   │   ├── documents.py        # Upload & processing
│   │   ├── transactions.py     # Ledger queries
│   │   ├── financial.py        # Financial calculations
│   │   ├── reports.py          # Export endpoints
│   │   ├── procurement.py
│   │   ├── dashboard.py
│   │   └── alerts.py
│   └── uploads/                 # Processed document storage
├── frontend/
│   ├── index.html              # Login page
│   ├── dashboard.html          # KPI dashboard
│   ├── chat.html               # Chatbot interface
│   ├── documents.html          # Document manager
│   ├── transactions.html       # Ledger viewer
│   ├── reports.html            # Report generator
│   ├── procurement.html        # PR management
│   ├── audit.html              # Audit trail viewer
│   ├── js/
│   │   └── api.js              # API client
│   └── styles/
│       └── main.css            # Glassmorphism theme
└── README.md                   # This file
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 16+ (optional, frontend uses vanilla JS)
- pip (Python package manager)

### Installation

1. **Clone & Navigate**
```bash
cd "C:\Users\lawku\OneDrive\Desktop\ayush folder\tutil60\website\erp>"
```

2. **Create Virtual Environment**
```bash
python -m venv venv
source venv/Scripts/activate  # On Windows
```

3. **Install Backend Dependencies**
```bash
pip install fastapi uvicorn sqlalchemy python-multipart python-jose passlib bcrypt pydantic pandas openpyxl pytesseract pdfplumber
```

4. **Run Backend Server**
```bash
python backend/main.py
# Server starts at http://localhost:8000
```

5. **Access Frontend**
```
Open: http://localhost:3000 (or serve frontend/ with any static server)
```

### Demo Data
```bash
python backend/seed.py  # Populates demo students, transactions, vendors
```

---

## 📊 Data Models

### User
```python
{
  "id": 1,
  "name": "Arun Kumar",
  "email": "arun@audix.edu",
  "role": "finance_officer",  # admin | finance_officer | auditor | student
  "department": "Finance",
  "is_active": True,
  "created_at": "2026-03-24T10:30:00Z"
}
```

### Transaction (Core Financial Record)
```python
{
  "id": 1,
  "transaction_id": "TXN-ABC12345",
  "amount": 50000.0,              # Final amount (with tax)
  "base_amount": 42373.0,         # Pre-tax amount
  "tax_amount": 7627.0,
  "tax_type": "CGST + SGST",
  "cgst": 3813.5,
  "sgst": 3813.5,
  "igst": 0.0,
  "gst_rate": 18.0,
  "transaction_type": "fee_payment",  # procurement | vendor_payment
  "status": "approved",            # pending | approved | flagged | rejected
  "description": "Fee for Spring 2026",
  "student_id": 5,
  "department_id": 2,
  "vendor_id": 3,
  "is_flagged": False,
  "flag_reason": null,
  "created_at": "2026-03-24T09:15:00Z"
}
```

### FeeRecord (Student Payment Tracking)
```python
{
  "id": 1,
  "student_id": 5,
  "semester": "Spring 2026",
  "total_fee": 150000.0,
  "paid_amount": 50000.0,
  "due_amount": 100000.0,
  "status": "partial",            # unpaid | partial | paid
  "receipt_number": "REC-20260324-ABC123",
  "late_fee": 5000.0,
  "payment_date": "2026-03-20T00:00:00Z",
  "created_at": "2026-03-01T00:00:00Z"
}
```

### Document (OCR & CSV Storage)
```python
{
  "id": 1,
  "original_filename": "fee_receipt_mar2026.pdf",
  "filename": "c41bf2c1-38e3-4c7c-aaf4-5eef90eaf33d.pdf",
  "file_type": "pdf",
  "status": "extracted",          # uploaded | processing | extracted | erp_synced
  "extracted_data": {
    "student_id": "VIT22BCS1001",
    "amount": 50000,
    "date": "2026-03-20",
    "transaction_id": "TXN-CSV-12AB34CD"
  },
  "erp_synced": True,
  "amount_extracted": 50000.0,
  "transaction_id_extracted": "TXN-CSV-12AB34CD",
  "created_at": "2026-03-24T10:00:00Z"
}
```

### Report (Cached Output)
```python
{
  "id": 1,
  "title": "Fee Collection Report — March 2026",
  "report_type": "fee_collection",
  "generated_by": 1,              # User ID
  "agent_used": "drafting_agent",
  "content": "# Fee Collection Report\n\n| Student ID | Name | ... |",
  "created_at": "2026-03-24T11:00:00Z"
}
```

---

## 🤖 AI Agent System

### Architecture: Multi-Agent Intent Routing

```
User Query
    ↓
[ControllerAgent] — Intent Classification
    ↓
    ├── "Show unpaid students" → [RetrieverAgent]
    ├── "Mark fee paid for VIT22BCS1001" → [MutationAgent]
    ├── "Generate GST report" → [DraftingAgent]
    ├── "Raise PR for laptops" → [ProcurementAgent]
    └── "Verify transaction" → [VerifierAgent]
    ↓
Real Database Query/Mutation
    ↓
Formatted Response + Actions + Citations
```

### Supported Intents

| Query Type | Example | Agent | Output |
|-----------|---------|-------|--------|
| **Data Retrieval** | "Show unpaid students" | Retriever | Markdown table + download button |
| **Fee Payment** | "Mark fee paid for VIT22BCS1001" | Mutation | Receipt number + transaction ID |
| **Approvals** | "Pending approvals above ₹1 lakh" | Retriever | Flagged transactions with approve buttons |
| **Reports** | "Generate GST summary report" | Drafting | Markdown report + CSV/Excel export |
| **Procurement** | "Buy 50 oscilloscopes for ₹5 lakhs" | Procurement | PR created + policy check result |
| **Tax Calculation** | "Calculate GST on ₹1,00,000 at 18%" | Verifier | Tax breakdown (CGST, SGST, IGST) |
| **Budget Status** | "Budget status for CSE" | Retriever | Department-wise utilization % |
| **Fraud Detection** | "Show flagged transactions" | Retriever | Suspicious transactions list |

---

## 📚 Chatbot Query Examples

### Basic Queries
```
"Show unpaid students"
→ Returns: List of students with outstanding fees + total due amount

"Budget status for CSE"
→ Returns: Budget allocated, spent, remaining, utilization %

"Last 10 transactions"
→ Returns: Recent transaction list with IDs, amounts, status

"Pending approvals above ₹1 lakh"
→ Returns: Transactions awaiting approval with approve buttons
```

### Financial Operations
```
"Mark fee paid for VIT22BCS1001 ₹50000"
→ Action: Updates FeeRecord, creates Transaction, generates receipt

"Approve transaction TXN-ABC12345"
→ Action: Changes transaction status from pending to approved

"Create fee payment of ₹20000 for VIT22BCS1002"
→ Action: Insert new transaction with auto-GST calculation
```

### Reports & Downloads
```
"Generate GST summary report"
→ Creates report showing CGST, SGST, IGST breakdown by transaction
→ Download options: CSV, Excel, JSON

"Download unpaid students report as Excel"
→ Exports: Student ID, Name, Semester, Due Amount, Status

"Show recent transactions with tax breakdown"
→ Returns markdown table + download buttons
```

### Procurement
```
"Raise PR for 20 laptops, ₹10 lakhs total"
→ Action: Creates PR, detects vendor, calculates GST
→ Response: PR number, GST amount, policy compliance status

"Buy 5 oscilloscopes from approved vendors"
→ Action: Matches vendor, checks budget, creates PR
```

---

## 💾 CSV/Excel Export Features

### Download Formats

**CSV**: Tab-separated values, preserves rupee symbol
```
Student ID,Name,Semester,Total Fee,CGST,SGST,IGST,Paid Amount,Due Amount,Status
VIT22BCS1001,Arun Kumar,Spring 2026,150000,6750,6750,0,50000,100000,partial
```

**Excel (.xlsx)**: Professional formatting
- Header row with dark blue background + white text
- Auto-sized columns
- Numeric data formatted with thousand separators
- Tax columns clearly separated

**JSON**: Structured data for integrations
```json
{
  "report_type": "fee_collection",
  "generated_at": "2026-03-24T11:00:00Z",
  "records": [
    { "student_id": "VIT22BCS1001", "total_fee": 150000, "paid": 50000, ... }
  ]
}
```

---

## 🔒 Security & RBAC

### Authentication Flow
1. User enters email + password on `/index.html`
2. Backend validates against User table (bcrypt hashing)
3. JWT token issued (valid 24 hours)
4. Token stored in `localStorage` as `audix_token`
5. All API calls include: `Authorization: Bearer <token>`

### Role-Based Access Control

**Finance Officer** (Default)
```
✅ Query any data
✅ Approve transactions
✅ Mark fees as paid
✅ Create transactions
✅ Generate reports
✅ Download exports
❌ Delete records
❌ Modify policies
```

**Auditor**
```
✅ View all transactions
✅ View audit logs
✅ View flagged transactions
✅ Generate audit reports
❌ Approve/modify transactions
❌ Mark fees paid
❌ Create new records
```

**Admin**
```
✅ All permissions
✅ User management
✅ Policy configuration
✅ System settings
```

---

## 🧮 Tax & Financial Features

### GST Calculation Logic

**CGST + SGST** (Intrastate transactions):
- Base Amount: ₹100,000
- GST Rate: 18%
- CGST (9%): ₹9,000
- SGST (9%): ₹9,000
- **Total Tax**: ₹18,000
- **Invoice Total**: ₹118,000

**IGST** (Interstate transactions):
- IGST (18%): ₹18,000
- **Invoice Total**: ₹118,000

### Fraud Detection Rules

| Rule | Trigger | Action |
|------|---------|--------|
| **Amount Threshold** | Amount > ₹5L | Flag for Committee approval |
| **Duplicate Detection** | Same amount + vendor within 48h | Flag as duplicate |
| **Suspicious Patterns** | Off-hours (11 PM - 6 AM) | Flag + manual review |
| **Round Numbers** | Amount like ₹1,00,000 exactly | Low priority flag |
| **Vendor Mismatch** | Unverified vendor | Flag with flag_reason |

### Budget Controls

```python
# Department-level budget enforcement
if transaction_amount > department.remaining_budget:
    raise BudgetExceeded("Insufficient budget for this transaction")

# Alert when utilization exceeds threshold
if (department.spent / department.budget * 100) > 85:
    create_alert("Budget utilization above 85%")
```

---

## 📋 API Endpoints Reference

### Authentication
```
POST /api/auth/login
  Body: { "username": "email", "password": "pwd" }
  Response: { "access_token": "...", "user": {...} }

POST /api/auth/logout
  Response: { "message": "Logged out" }
```

### Chat (AI)
```
POST /api/chat/
  Body: { "message": "Show unpaid students", "session_id": "..." }
  Response: {
    "response": "Markdown formatted response",
    "agent": "retriever_agent",
    "actions": [ { "label": "Download", "action": "download_report", ... } ],
    "workflow_steps": [ "SQL query", "Format response" ]
  }

GET /api/chat/history/{session_id}
  Response: [ { "role": "user|assistant", "content": "...", "agent": "..." } ]
```

### Documents
```
POST /api/documents/upload
  Form: { "file": <binary>, "auto_sync": true }
  Response: { "id": 1, "filename": "...", "status": "processing" }

GET /api/documents/
  Response: [ { "id": 1, "original_filename": "...", "status": "extracted" } ]

GET /api/documents/{id}
  Response: { "id": 1, "extracted_data": {...} }
```

### Transactions
```
GET /api/transactions?limit=50
  Response: [ { "transaction_id": "TXN-...", "amount": 50000, ... } ]

GET /api/transactions/{id}
  Response: { "id": 1, "transaction_id": "...", ... }

PATCH /api/transactions/{id}/approve
  Response: { "message": "Approved", "status": "approved" }

POST /api/transactions/create
  Body: { "amount": 50000, "type": "fee_payment", "description": "..." }
  Response: { "transaction_id": "TXN-...", "amount": 50000, ... }
```

### Reports
```
POST /api/reports/generate
  Body: { "report_type": "fee_collection", "output_format": "csv" }
  Response: <CSV blob> or { "report_id": 1, "content": "..." }

GET /api/reports/download?report_type=gst_summary&fmt=xlsx
  Response: <Excel file>

GET /api/reports/{id}/download?fmt=csv
  Response: <CSV file>

GET /api/reports/
  Response: [ { "id": 1, "title": "...", "type": "...", "created_at": "..." } ]
```

---

## 🐛 Troubleshooting

### Issue: "CSV not showing in folder after download"
**Cause**: Browser auto-download destination or file header encoding issue.
**Solution**:
1. Check browser Downloads folder
2. Verify CSV export endpoint is setting proper `Content-Disposition` header
3. Try downloading as Excel (.xlsx) instead

**Code Check**:
```python
# Verify in routers/reports.py
headers={"Content-Disposition": f"attachment; filename={fname}.csv"}
```

### Issue: "Chatbot not understanding 'last ten transactions'"
**Cause**: Text-to-number conversion not implemented.
**Solution**: Updated `text_to_number()` function in `controller.py` handles "ten", "five", etc.

**Test**:
```
Ask: "Show last 10 transactions"
Expected: Returns 10 most recent transactions with download option
```

### Issue: "Tax columns not appearing in downloaded CSV"
**Cause**: Report generation not including CGST/SGST/IGST columns.
**Solution**: All reports now include tax breakdown:

```python
# Fee Collection Report now includes:
| ... | Base Fee | CGST | SGST | IGST | Total | ...
```

### Issue: "Download button in chatbot not working"
**Cause**: Incorrect URL parameters or missing authorization header.
**Solution**: 
1. Check DevTools → Network tab for 401 errors
2. Verify JWT token is being sent: `Authorization: Bearer <token>`
3. Recreate token by logging out and logging back in

---

## 📖 Development Guide

### Adding a New Report Type

1. **Add method in `DraftingAgent`** (`backend/agents/controller.py`):
```python
def _my_custom_report(self):
    data = self.db.query(models.MyTable).all()
    rows = []
    for record in data:
        rows.append(f"| {record.field1} | {record.field2} | ... |")
    
    return (f"# My Custom Report\n\n"
            f"| Header 1 | Header 2 | ... |\n"
            f"|----------|----------|-----|\n" + "\n".join(rows))
```

2. **Add intent case in `ControllerAgent.handle()`**:
```python
elif intent == "my_report":
    result = self.drafter.generate_report("my_custom_report", filters)
```

3. **Add keywords to `INTENT_MAP`**:
```python
(["my report", "custom report"], "my_report"),
```

### Adding a New CSV Column

All CSV exports use `markdown_to_csv()` function in `routers/reports.py`. Simply include the column in your markdown table:

```python
f"| Transaction ID | Amount | CGST | SGST | IGST | Total |\n"
```

The function automatically extracts all columns and preserves formatting.

---

## 📞 Support & Contact

- **Tech Stack Questions**: See `/backend` code comments
- **API Issues**: Check `routers/` directory for endpoint implementations
- **UI Issues**: Check `frontend/styles/main.css` and `js/api.js`
- **Database Issues**: Run `backend/seed.py` to reset with demo data

---

**Last Updated**: March 24, 2026
**Version**: 2.0 (Multi-Agent + Tax Integration + Enhanced Exports)
