# AUDIX ERP - Enhanced Implementation Guide

## New Features & Enhancements

### 1. ✅ Advanced Database Schema
**Location**: `backend/models.py`

New tables added:
- **AuditLog** - Detailed action tracking with before/after values
- **ChatMessage** - Conversation history storage
- **Report** - Cached reports with metadata
- **DocumentEmbedding** - RAG embeddings for document retrieval
- **NotificationLog** - User notifications for system events
- **Policy** - System policies and compliance rules

### 2. ✅ Advanced NLP Engine
**Location**: `backend/agents/advanced_nlp.py`

Features:
- **ChatGPT-like Command Understanding**: Handles ANY type of command phrasing
- **Flexible Mutations**: "add 500 to due", "increase due by 500", etc.
- **Entity Extraction**: Fuzzy matching for students, vendors, departments
- **RBAC Integration**: Role-based command execution (prevents unauthorized mutations)
- **Semantic Intent Detection**: Template-based pattern matching

Example commands the system now understands:
```
"Add 500 to due amount for unpaid students"
"increase pending fees by 1000 for all students"
"mark fee paid for STU24CS2001"
"approve transaction TXN-123456"
"generate gst report in excel format"
"show me vendors in electronics category"
```

### 3. ✅ Detailed Audit Logging
**Location**: `backend/audit_logger.py` & `backend/routers/audit.py`

Features:
- **Comprehensive Action Tracking**: Every action logged with user, timestamp, old/new values
- **Change Descriptions**: Human-readable descriptions of what changed
- **Audit Trail Viewing**: Filter by entity type, action, user, date range
- **Audit Report Generation**: Summary reports with statistics
- **Export to CSV**: Download audit trails for compliance

API Endpoints:
```
GET /api/audit/ - View audit trail
GET /api/audit/{id} - Get details of specific action
GET /api/audit/report/summary - Generate audit summary
GET /api/audit/export/csv - Export audit trail
```

### 4. ✅ ML-Based Spend Forecasting
**Location**: `backend/ml_forecast.py`

Advanced features:
- **Multi-Method Forecasting**: Moving average, exponential smoothing, linear regression
- **Department-Level Forecasts**: Predict spending 3+ months ahead
- **Anomaly Detection**: Identify unusual spending patterns
- **Budget Burndown Analysis**: Estimate budget exhaustion date
- **Risk Scoring**: Automatic risk level assignment (low/medium/high)
- **Category-Based Forecasting**: Predict spending by vendor category
- **Actionable Recommendations**: Automatic suggestions based on trends

### 5. ✅ Enhanced Vendor Management
**Location**: `backend/enhanced_seed.py`

30+ Dummy Vendors created across categories:
- IT Equipment (Dell, HP, Lenovo, Apple)
- Office Supplies (Staples, OfficeYes, Flipkart B2B)
- Electronics (LG, Sony, Panasonic, ViewSonic)
- Furniture (Godrej, Nilkamal, Modular Space)
- Printing (Balaji, Shree, Digital Printech)
- Maintenance (BrightXpress, Multicare, SafeSpaces)
- Catering (GreenLeaf, Elite Events, TasteBuddy)
- Logistics (FedEx, Delhivery, Blue Dart)
- Professional Services (TCS, Infosys, Accenture)

Each vendor has:
- GST registration number (GSTIN)
- Verified status
- Category classification
- Contact details
- Performance rating

---

## Setup Instructions

### Prerequisites
```
Python 3.9+
SQLite (built-in with Python)
```

### 1. Create Virtual Environment
```bash
cd "c:\Users\THIRUVENGADAM\Documents\Mini Project\erp"
python -m venv venv
venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install fastapi uvicorn sqlalchemy python-multipart python-jose passlib bcrypt pydantic pandas openpyxl pytesseract pdfplumber numpy
```

### 3. Database Setup
```bash
python backend/enhanced_seed.py
```

This will:
- Create/initialize SQLite database (`backend/audix.db`)
- Seed 30+ vendors
- Create 8 departments
- Create demo users with different roles (admin, head, finance_officer, auditor)
- Generate 1200+ students
- Create sample fee records
- Populate transactions

### 4. Start Backend Server
```bash
python backend/main.py
```

Server will start at `http://localhost:8000`

### 5. Access Frontend
Open browser to `http://localhost:3000` (or serve `frontend/` with any static server)

### Test Credentials

| Email | Password | Role |
|-------|----------|------|
| admin@institution.edu | password123 | Admin |
| finance.head@institution.edu | password123 | Head |
| finance.officer@institution.edu | password123 | Finance Officer |
| auditor@institution.edu | password123 | Auditor |

---

## Advanced NLP Examples

The system now understands these commands in ANY phrasing:

### Budget/Fee Management
```
"Add 5000 rupees to due amount for all unpaid students"
"Increase pending fees by ₹1 lakh for students in CSE department"
"Mark fee paid for student STU24CS2001"
"Update due amount: add 2000 to unpaid students in spring semester"
```

### Approvals & Flags
```
"Approve transaction TXN-123456"
"Flag transaction TXN-789012 as suspicious - unusual amount"
"Reject procurement request PR-2024-001"
```

### Reporting
```
"Generate GST summary report and download as excel"
"Create fee collection report for CSE department"
"Export unpaid students list as CSV"
"Show spending forecast for next 3 months"
```

### Vendor Management
```
"Show all vendors in IT Equipment category"
"Create new procurement request for 50 laptops"
"Which vendors provide printing services?"
```

---

## API Integration Examples

### Execute NLP Command
```bash
curl -X POST "http://localhost:8000/api/chat/" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Add 500 to due amount for unpaid students",
    "session_id": "default"
  }'
```

Response:
```json
{
  "response": "✅ Updated 145 student due amounts",
  "agent": "advanced_nlp_agent",
  "action_type": "update_field",
  "workflow_steps": ["Advanced NLP: update_field", "Executed: Add 500 to due amount..."],
  "data": {"updated": 145, "amount_per_record": 500}
}
```

### View Audit Trail
```bash
curl -X GET "http://localhost:8000/api/audit/?entity_type=FeeRecord&limit=10" \
  -H "Authorization: Bearer {token}"
```

### Get Spend Forecast
```bash
curl -X GET "http://localhost:8000/api/dashboard/forecast" \
  -H "Authorization: Bearer {token}"
```

---

## UI Enhancements Needed

### 1. Audit Page (`frontend/audit.html`)
- [ ] Add "View Action Details" button next to each audit entry
- [ ] Show modal with:
  - User who performed action
  - What changed (old → new value)
  - Reason for action
  - Timestamp and IP address
- [ ] Add "Generate Audit Report" button that:
  - Generates audit summary
  - Automatically navigates to Reports page
  - Pre-selects "Audit Summary" report type

### 2. Department Selection (`frontend/dashboard.html`)
- [ ] When department is selected, filter:
  - Recent transactions by department
  - Budget information by department
  - Forecast data by department
  - Reports filtered to selected department
- [ ] Show department-specific metrics

### 3. Report Generation (`frontend/reports.html`)
- [ ] Add multi-format export buttons:
  - 📄 PDF Download
  - 📊 CSV Download
  - 📈 Excel Download
  - 📋 JSON download
- [ ] Add format selector dropdown
- [ ] Remember last selected format

### 4. Documents Page (`frontend/documents.html`)
- [ ] Switch from file-based storage to database storage
- [ ] After upload, show extracted data with:
  - Modify button (✏️)
  - Sync button (🔄)
  - Delete button (🗑️)
- [ ] "Modify via Natural Language" feature:
  - Same as chatbot — understand any command
  - "Change student ID to STU24IT2045"
  - "Update amount to 75000"

### 5. Procurement Page (`frontend/procurement.html`)
- [ ] Add vendor showcase:
  - First show vendor cards with filtering
  - Filter options: Category, Rating, Verification Status
  - Show 3-5 recommended vendors for selected product
  - Add "Suggest a product" button
  - Show all procurement options in section
  - Add ML-based "AI Recommendations"
- [ ] Restrict request creation to office staff only
- [ ] Restrict approval to heads/admins only

### 6. Professional UI Redesign
- [ ] Clean up glassmorphism theme if not working well
- [ ] Make more corporate/professional
- [ ] Add dark mode toggle
- [ ] Improve navigation
- [ ] Add loading states
- [ ] Better error messages

---

## Free LLM Integration (Optional)

### Using Ollama for Local LLM
```bash
# Install Ollama from https://ollama.ai
# Download a model
ollama pull mistral

# Start Ollama server (listens on localhost:11434)
ollama serve
```

### Integration Code
```python
# backend/llm_integration.py
import requests

class LocalLLM:
    def __init__(self, model: str = "mistral", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
    
    def query(self, prompt: str) -> str:
        response = requests.post(
            f"{self.base_url}/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False}
        )
        return response.json()["response"]
```

This would enhance the NLP system even further, but it's optional since the current system has no external dependencies.

---

## Improvements Made

### Database
✅ Added comprehensive audit logging tables
✅ Added chat message storage
✅ Added document embedding storage for RAG
✅ Added policy table for compliance

### NLP/Chatbot
✅ Advanced entity extraction with fuzzy matching
✅ Flexible command pattern recognition
✅ RBAC enforcement at command level
✅ Support for mutations, approvals, and queries
✅ Semantic intent detection

### Audit Trail
✅ Detailed action logging with before/after values
✅ Human-readable descriptions
✅ Filtering and search capabilities
✅ Report generation
✅ CSV export

### ML/Forecasting
✅ Multi-method spend forecasting
✅ Anomaly detection
✅ Budget burndown analysis
✅ Risk scoring
✅ Actionable recommendations

### Vendor Management
✅ 30+ realistic dummy vendors
✅ Category-based classification
✅ GST registration tracking
✅ Performance ratings

---

## Next Steps

1. **Test Advanced NLP** with various command phrasings
2. **Implement UI Changes** for audit viewing and report generation
3. **Add Vendor Filtering** on procurement page
4. **Enable Role-Based Restrictions** (office staff for requests, heads for approval)
5. **Implement Document Database Storage** instead of file system
6. **Test Spend Forecasting** with historical data
7. **Add Department Filtering** across all pages
8. **Setup Free LLM** (optional) for enhanced understanding

---

## Common Issues & Solutions

### Issue: "Database not found"
**Solution**: Run `python backend/enhanced_seed.py` to initialize

### Issue: "Port 8000 already in use"
**Solution**: Use `python backend/main.py --port 8001`

### Issue: "Authentication failed"
**Solution**: Make sure to provide valid JWT token in Authorization header

### Issue: "Permission denied for mutation"
**Solution**: Ensure user role is "finance_officer", "head", or "admin"

---

## Support

For issues, check:
1. Terminal output for error messages
2. Database integrity with `sqlite3 backend/audix.db ".tables"`
3. API responses in browser DevTools → Network tab
4. Audit logs for what actions were performed

Latest update: April 1, 2026
