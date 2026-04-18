# AUDIX ERP — Complete API Reference

**Comprehensive guide to all REST API endpoints, request/response formats, and integration examples.**

---

## Base Configuration

```
Base URL: http://localhost:8000
API Version: v1 (implicit)
Content-Type: application/json (except file uploads)
Authentication: Bearer Token (JWT) in Authorization header
```

### Standard Response Format

**Success**:
```json
{
  "status": "success|pending|error",
  "data": { ... },
  "message": "Optional message",
  "timestamp": "2026-03-24T11:30:00Z"
}
```

**Error**:
```json
{
  "detail": "Error description",
  "error_code": "UNAUTHORIZED|NOT_FOUND|VALIDATION_ERROR|etc"
}
```

---

## 🔐 Authentication Endpoints

### POST /api/auth/login
Authenticates user and returns JWT token.

**Request**:
```bash
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=finance@audix.edu&password=finance123"
```

**Body**:
```
username: string (email)
password: string
```

**Response** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user": {
    "id": 2,
    "name": "Finance Officer",
    "email": "finance@audix.edu",
    "role": "finance_officer",
    "department": "Finance"
  }
}
```

**Status Codes**:
- `200 OK`: Login successful
- `401 Unauthorized`: Invalid credentials
- `422 Unprocessable Entity`: Missing fields

---

### POST /api/auth/logout
Clears session (optional, mainly client-side).

**Request**:
```bash
curl -X POST "http://localhost:8000/api/auth/logout" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
{
  "message": "Logged out successfully"
}
```

---

## 💬 Chat & AI Endpoints

### POST /api/chat/
Sends query to AI chatbot and receives formatted response.

**Request**:
```bash
curl -X POST "http://localhost:8000/api/chat/" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Show unpaid students",
    "session_id": "session-12345"
  }'
```

**Body**:
```json
{
  "message": "string (required) - Natural language query",
  "session_id": "string (optional) - Conversation session ID"
}
```

**Response** (200 OK):
```json
{
  "response": "**Unpaid Students — 8 found**...",
  "agent": "retriever_agent",
  "citations": [
    {
      "source": "Fee Payment Policy",
      "ref": "Section 3.2",
      "snippet": "Outstanding fees..."
    }
  ],
  "actions": [
    {
      "label": "📥 Download Report",
      "action": "download_report",
      "params": { "type": "unpaid_students" }
    }
  ],
  "workflow_steps": [
    "Query unpaid fee_records",
    "JOIN students",
    "Format markdown table",
    "Return with actions"
  ],
  "data": {
    "count": 8,
    "total_due": 450000
  }
}
```

**Agent Types**:
- `retriever_agent`: Data query
- `mutation_agent`: Write operation
- `drafting_agent`: Report generation
- `procurement_agent`: Purchase request
- `verifier_agent`: Compliance check
- `controller_agent`: Intent classifier

---

### GET /api/chat/history/{session_id}
Retrieves chat history for a session.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/chat/history/session-12345" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
[
  {
    "role": "user",
    "content": "Show unpaid students",
    "agent": null,
    "timestamp": "2026-03-24T11:00:00Z"
  },
  {
    "role": "assistant",
    "content": "**Unpaid Students — 8 found**...",
    "agent": "retriever_agent",
    "citations": [...],
    "actions": [...],
    "workflow_steps": [...],
    "timestamp": "2026-03-24T11:00:05Z"
  }
]
```

---

### DELETE /api/chat/history/{session_id}
Clears chat history for a session.

**Request**:
```bash
curl -X DELETE "http://localhost:8000/api/chat/history/session-12345" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
{
  "message": "History cleared",
  "session_id": "session-12345"
}
```

---

## 📄 Document Endpoints

### POST /api/documents/upload
Uploads document for OCR processing and ERP sync.

**Request**:
```bash
curl -X POST "http://localhost:8000/api/documents/upload" \
  -H "Authorization: Bearer {token}" \
  -F "file=@receipt.pdf" \
  -F "auto_sync=true"
```

**Form Data**:
```
file: binary (required) - PDF, JPEG, PNG, or CSV
auto_sync: boolean (optional, default=true) - Auto-sync to ERP after processing
```

**Response** (200 OK):
```json
{
  "id": 1,
  "filename": "c41bf2c1-38e3-4c7c-aaf4-5eef90eaf33d.pdf",
  "original": "receipt.pdf",
  "status": "processing"
}
```

**Status Codes**:
- `200 OK`: Upload successful, processing started
- `400 Bad Request`: Invalid file type
- `413 Payload Too Large`: File > 50MB
- `401 Unauthorized`: Invalid token

---

### GET /api/documents/
Lists all uploaded documents.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/documents/?skip=0&limit=50" \
  -H "Authorization: Bearer {token}"
```

**Query Params**:
- `skip`: integer (optional, default=0) - Pagination offset
- `limit`: integer (optional, default=50) - Records per page

**Response** (200 OK):
```json
[
  {
    "id": 1,
    "filename": "c41bf2c1-38e3-4c7c-aaf4-5eef90eaf33d.pdf",
    "original_filename": "receipt.pdf",
    "file_type": "pdf",
    "status": "extracted",
    "amount_extracted": 50000.0,
    "erp_synced": true,
    "created_at": "2026-03-24T10:00:00Z"
  }
]
```

---

### GET /api/documents/{id}
Retrieves details of a specific document.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/documents/1" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
{
  "id": 1,
  "filename": "c41bf2c1-38e3-4c7c-aaf4-5eef90eaf33d.pdf",
  "original_filename": "receipt.pdf",
  "file_type": "pdf",
  "status": "extracted",
  "extracted_data": {
    "student_id": "VIT22BCS1001",
    "amount": 50000,
    "date": "2026-03-20",
    "transaction_id": "TXN-CSV-12AB34CD"
  },
  "amount_extracted": 50000.0,
  "transaction_id_extracted": "TXN-CSV-12AB34CD",
  "erp_synced": true,
  "created_at": "2026-03-24T10:00:00Z"
}
```

---

### POST /api/documents/{id}/sync
Manually syncs extracted document data to ERP.

**Request**:
```bash
curl -X POST "http://localhost:8000/api/documents/1/sync" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
{
  "message": "Document synced to ERP",
  "transaction_id": "TXN-CSV-12AB34CD",
  "student_id": "VIT22BCS1001",
  "amount": 50000
}
```

---

## 💰 Transaction Endpoints

### GET /api/transactions/
Lists all transactions with optional filtering.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/transactions/?status=approved&student_id=5&limit=50" \
  -H "Authorization: Bearer {token}"
```

**Query Params**:
```
status: string (optional) - pending|approved|flagged|rejected
student_id: integer (optional)
department_id: integer (optional)
start_date: ISO date (optional) - 2026-03-01
end_date: ISO date (optional)
skip: integer (default=0)
limit: integer (default=50)
```

**Response** (200 OK):
```json
[
  {
    "id": 1,
    "transaction_id": "TXN-ABC12345",
    "amount": 59000.0,
    "base_amount": 50000.0,
    "tax_amount": 9000.0,
    "cgst": 4500.0,
    "sgst": 4500.0,
    "igst": 0.0,
    "gst_rate": 18.0,
    "tax_type": "CGST + SGST",
    "transaction_type": "fee_payment",
    "status": "approved",
    "description": "Spring 2026 fee",
    "is_flagged": false,
    "created_at": "2026-03-24T09:15:00Z"
  }
]
```

---

### GET /api/transactions/{id}
Retrieves a specific transaction.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/transactions/1" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
{
  "id": 1,
  "transaction_id": "TXN-ABC12345",
  "amount": 59000.0,
  "base_amount": 50000.0,
  "tax_amount": 9000.0,
  "cgst": 4500.0,
  "sgst": 4500.0,
  "igst": 0.0,
  "gst_rate": 18.0,
  "transaction_type": "fee_payment",
  "status": "approved",
  "student_id": 5,
  "department_id": 2,
  "created_at": "2026-03-24T09:15:00Z",
  "created_by": 2,
  "approved_by": 3
}
```

---

### POST /api/transactions/create
Creates a new transaction with tax calculations.

**Request**:
```bash
curl -X POST "http://localhost:8000/api/transactions/create" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 50000,
    "transaction_type": "fee_payment",
    "description": "Spring 2026 fee",
    "student_id": 5,
    "gst_rate": 18
  }'
```

**Body**:
```json
{
  "amount": 50000,                    // Base amount (required)
  "transaction_type": "fee_payment",  // fee_payment|procurement|vendor_payment
  "description": "Spring 2026 fee",
  "student_id": 5,                    // Optional
  "department_id": 2,                 // Optional
  "vendor_id": 3,                     // Optional
  "gst_rate": 18                      // Optional (auto-detected by type)
}
```

**Response** (201 Created):
```json
{
  "id": 42,
  "transaction_id": "TXN-XYZ98765",
  "amount": 59000.0,
  "base_amount": 50000.0,
  "tax_amount": 9000.0,
  "cgst": 4500.0,
  "sgst": 4500.0,
  "igst": 0.0,
  "gst_rate": 18.0,
  "transaction_type": "fee_payment",
  "status": "pending",
  "description": "Spring 2026 fee",
  "created_at": "2026-03-24T11:00:00Z"
}
```

---

### PATCH /api/transactions/{id}/approve
Approves a pending transaction.

**Request**:
```bash
curl -X PATCH "http://localhost:8000/api/transactions/42/approve" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
{
  "id": 42,
  "transaction_id": "TXN-XYZ98765",
  "status": "approved",
  "approved_by": 2,
  "message": "Transaction approved successfully"
}
```

**Status Codes**:
- `200 OK`: Approved
- `403 Forbidden`: Insufficient permissions (auditors can't approve)
- `404 Not Found`: Transaction not found
- `409 Conflict`: Already approved

---

### PATCH /api/transactions/{id}/flag
Flags a transaction for review.

**Request**:
```bash
curl -X PATCH "http://localhost:8000/api/transactions/42/flag" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{ "reason": "Duplicate within 48h" }'
```

**Body**:
```json
{
  "reason": "Explanation for flag"
}
```

**Response** (200 OK):
```json
{
  "id": 42,
  "is_flagged": true,
  "flag_reason": "Duplicate within 48h",
  "message": "Transaction flagged for review"
}
```

---

## 📊 Report Endpoints

### POST /api/reports/generate
Generates report and returns content or file.

**Request**:
```bash
curl -X POST "http://localhost:8000/api/reports/generate" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "report_type": "fee_collection",
    "output_format": "json",
    "department": "CSE",
    "limit": 50
  }'
```

**Body**:
```json
{
  "report_type": "fee_collection|budget|unpaid_students|gst_summary|audit|fraud_risk|procurement|recent_transactions",
  "output_format": "json|csv|xlsx",
  "department": "CSE",  // Optional
  "limit": 50           // Optional
}
```

**Response** (200 OK):

For `output_format: "json"`:
```json
{
  "report_id": 1,
  "content": "# Fee Collection Report\n\n| Student ID | ...",
  "report_type": "fee_collection",
  "agent": "drafting_agent"
}
```

For `output_format: "csv"` or `"xlsx"`:
```
[Binary file content]
Header: Content-Type: text/csv or application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
```

---

### GET /api/reports/download
Direct download of report in specified format.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/reports/download?report_type=gst_summary&fmt=xlsx&department=CSE" \
  -H "Authorization: Bearer {token}" \
  -o report.xlsx
```

**Query Params**:
```
report_type: string (default="fee_collection")
fmt: string (default="csv") - csv|xlsx|json|txt
department: string (optional)
limit: integer (optional)
```

**Response** (200 OK):
```
[Binary file]
Content-Disposition: attachment; filename=gst_summary_20260324.xlsx
Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
```

---

### GET /api/reports/{id}/download
Download existing cached report.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/reports/1/download?fmt=csv" \
  -H "Authorization: Bearer {token}"
```

**Query Params**:
```
fmt: string (default="csv") - csv|xlsx|json|txt
```

**Response** (200 OK):
```
[Binary file or text content]
```

---

### GET /api/reports/
Lists recent reports.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/reports/?skip=0&limit=20" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
[
  {
    "id": 1,
    "title": "Fee Collection Report — March 2026",
    "type": "fee_collection",
    "generated_by": 2,
    "created_at": "2026-03-24T11:00:00Z"
  }
]
```

---

## 💳 Fee Record Endpoints

### GET /api/fee_records/
Lists fee records for students.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/fee_records/?student_id=5&status=unpaid" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
[
  {
    "id": 1,
    "student_id": 5,
    "semester": "Spring 2026",
    "total_fee": 150000.0,
    "paid_amount": 50000.0,
    "due_amount": 100000.0,
    "status": "partial",
    "receipt_number": "REC-20260324-ABC123",
    "late_fee": 0.0,
    "created_at": "2026-03-01T00:00:00Z"
  }
]
```

---

### PATCH /api/fee_records/{id}/mark_paid
Marks fee record as paid and creates transaction.

**Request**:
```bash
curl -X PATCH "http://localhost:8000/api/fee_records/1/mark_paid" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{ "amount": 100000 }'
```

**Body**:
```json
{
  "amount": 100000  // Amount being paid (optional, defaults to due_amount)
}
```

**Response** (200 OK):
```json
{
  "id": 1,
  "student_id": 5,
  "status": "paid",
  "paid_amount": 150000.0,
  "due_amount": 0.0,
  "receipt_number": "REC-20260324-ABC456",
  "transaction_id": "TXN-FEE12345",
  "message": "Fee marked as paid"
}
```

---

## 👥 Student Endpoints

### GET /api/students/
Lists all students.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/students/?department_id=1&limit=50" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
[
  {
    "id": 5,
    "student_id": "VIT22BCS1001",
    "name": "Arun Kumar",
    "department_id": 1,
    "year": 3,
    "email": "arun@student.edu",
    "phone": "+91-9876543210",
    "gpa": 8.5,
    "family_income": 500000.0,
    "created_at": "2026-01-15T00:00:00Z"
  }
]
```

---

### GET /api/students/{id}
Retrieves student details including fee records.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/students/5" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
{
  "id": 5,
  "student_id": "VIT22BCS1001",
  "name": "Arun Kumar",
  "department_id": 1,
  "fee_records": [
    {
      "semester": "Spring 2026",
      "total_fee": 150000.0,
      "paid_amount": 50000.0,
      "due_amount": 100000.0,
      "status": "partial"
    }
  ]
}
```

---

## 🛒 Procurement Endpoints

### POST /api/procurement/requests/create
Creates purchase request.

**Request**:
```bash
curl -X POST "http://localhost:8000/api/procurement/requests/create" \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Purchase 50 Oscilloscopes",
    "quantity": 50,
    "unit_cost": 10000,
    "vendor_id": 3,
    "gst_rate": 18
  }'
```

**Response** (201 Created):
```json
{
  "id": 1,
  "pr_number": "PR-202603-ABC123",
  "title": "Purchase 50 Oscilloscopes",
  "total_cost": 500000.0,
  "gst_amount": 90000.0,
  "total_with_gst": 590000.0,
  "status": "submitted",
  "policy_compliant": true
}
```

---

### GET /api/procurement/requests/
Lists procurement requests.

**Request**:
```bash
curl -X GET "http://localhost:8000/api/procurement/requests/?status=submitted" \
  -H "Authorization: Bearer {token}"
```

**Response** (200 OK):
```json
[
  {
    "id": 1,
    "pr_number": "PR-202603-ABC123",
    "title": "Purchase 50 Oscilloscopes",
    "total_cost": 500000.0,
    "gst_amount": 90000.0,
    "total_with_gst": 590000.0,
    "status": "submitted",
    "policy_compliant": true,
    "created_at": "2026-03-24T11:00:00Z"
  }
]
```

---

## ⚠️ Error Codes

| Code | Meaning | Example |
|------|---------|---------|
| `400 Bad Request` | Invalid request format | Missing required field |
| `401 Unauthorized` | Invalid/expired token | Token not provided |
| `403 Forbidden` | Insufficient permissions | Auditor trying to approve |
| `404 Not Found` | Resource doesn't exist | Student ID not found |
| `409 Conflict` | State conflict | Approving already-approved txn |
| `422 Unprocessable Entity` | Validation failed | Invalid email format |
| `429 Too Many Requests` | Rate limited | Too many requests |
| `500 Internal Server Error` | Server error | Database connection failed |

---

## 🔗 Integration Examples

### Python Integration
```python
import requests

API_BASE = "http://localhost:8000"
TOKEN = "your_jwt_token"

headers = {"Authorization": f"Bearer {TOKEN}"}

# Get unpaid students
response = requests.get(f"{API_BASE}/api/fee_records/?status=unpaid", headers=headers)
unpaid = response.json()

# Create transaction
txn = requests.post(f"{API_BASE}/api/transactions/create", 
    headers=headers,
    json={
        "amount": 50000,
        "transaction_type": "fee_payment",
        "description": "Spring fee"
    }
).json()
```

### JavaScript Integration
```javascript
const API_BASE = "http://localhost:8000";
const token = localStorage.getItem("audix_token");

async function getReports() {
  const res = await fetch(`${API_BASE}/api/reports/`, {
    headers: { Authorization: `Bearer ${token}` }
  });
  return res.json();
}

async function downloadReport(id, format = "csv") {
  const url = `${API_BASE}/api/reports/${id}/download?fmt=${format}`;
  window.location.href = url;
}
```

### cURL Examples
```bash
# Login
TOKEN=$(curl -s -X POST "http://localhost:8000/api/auth/login" \
  -d "username=admin@audix.edu&password=admin123" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  | jq -r '.access_token')

# Show unpaid students via chatbot
curl -X POST "http://localhost:8000/api/chat/" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Show unpaid students", "session_id": "default"}' \
  | jq '.'
```

---

**Last Updated**: March 24, 2026
**API Version**: 1.0
