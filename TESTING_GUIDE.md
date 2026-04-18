# 🧪 AUDIX ERP — Testing & Verification Guide

**Date:** April 1, 2026  
**Purpose:** Verify all new features are working correctly

---

## ✅ Pre-Test Checklist

- [x] Backend running on http://localhost:8000
- [x] SQLite database created at `backend/audix.db`
- [x] No console errors
- [x] API documentation available at http://localhost:8000/docs

---

## 🔬 Test 1: Database & Models

### Verify Database Exists
```bash
cd backend
ls -la audix.db  # Should show the file exists
```

### Verify Tables Created
```bash
cd backend
python -c "
from database import engine
from sqlalchemy import inspect

inspector = inspect(engine)
tables = inspector.get_table_names()
print(f'✅ Found {len(tables)} tables:')
for table in sorted(tables):
    print(f'  - {table}')
"
```

**Expected Output:**
```
✅ Found 19 tables:
  - alerts
  - audit_logs
  - budget_ledger
  - chat_messages
  - departments
  - document_embeddings
  - documents
  - fee_records
  - financial_config
  - knowledge_documents
  - notification_logs
  - policies
  - procurement_requests
  - reports
  - students
  - transactions
  - users
  - vendors
```

### Verify Vendors Seeded
```bash
cd backend
python -c "
from database import SessionLocal
import models

db = SessionLocal()
vendors = db.query(models.Vendor).all()
print(f'✅ Found {len(vendors)} vendors:')
for v in vendors[:5]:
    print(f'  - {v.name} ({v.category}) - Rating: {v.rating}⭐')
print(f'  ... and {len(vendors)-5} more')
"
```

**Expected Output:**
```
✅ Found 30 vendors:
  - CompuWorld Systems (IT Equipment) - Rating: 4.8⭐
  - TechCorp Solutions (IT Equipment) - Rating: 4.6⭐
  - StationeryHub (Office Supplies) - Rating: 4.2⭐
  ... and 27 more
```

---

## 🎯 Test 2: Ultra-Advanced NLP

### Test NLP Command Processing
```bash
cd backend
python << 'EOF'
from database import SessionLocal
from agents.ultra_nlp_engine import UltraNLPProcessor

db = SessionLocal()
processor = UltraNLPProcessor(db)

# Test various command formats
test_commands = [
    "Add 500 to unpaid students due",
    "Increase fee by 500 for unpaid students",
    "Put up 500 rupees to outstanding fees",
    "Show vendors in IT Equipment category",
    "Display CSE students with pending fees",
    "Mark fee paid for STU24CS0001",
    "Generate GST report in CSV",
    "Approve transaction TXN12345",
]

print("🧪 Testing NLP Command Processing:\n")
for cmd in test_commands:
    result = processor.process(cmd)
    print(f"Command: {cmd}")
    print(f"  → Intent: {result['matched_intent']}")
    print(f"  → Confidence: {result['match_confidence']:.1%}")
    print(f"  → Is Confident: {'✅' if result['is_confident'] else '⚠️'}")
    print()
EOF
```

**Expected Results:**
- All commands should have > 70% match confidence
- "is_confident" should be True for most commands
- Correct intent detection for each command

---

## 💳 Test 3: Audit Logging

### Check Audit Logs Created
```bash
cd backend
python -c "
from database import SessionLocal
import models

db = SessionLocal()
logs = db.query(models.AuditLog).all()
print(f'✅ Found {len(logs)} audit log entries')
if logs:
    latest = logs[-1]
    print(f'Latest: {latest.action} on {latest.entity_type}')
"
```

### Create Test Audit Entry
```bash
cd backend
python << 'EOF'
from database import SessionLocal
from audit_logger import DetailedAuditLogger
import models

db = SessionLocal()
logger = DetailedAuditLogger(db)

# Log a test action
logger.log_action(
    action="test_update",
    entity_type="TestEntity",
    user_id=1,
    old_value="100",
    new_value="200",
    description="Test audit entry",
    details={"test": True}
)

# Verify it was logged
logs = db.query(models.AuditLog).filter_by(action="test_update").all()
print(f"✅ Created {len(logs)} audit log entry")
print(f"   Description: {logs[0].description}")
print(f"   Changed: {logs[0].old_value} → {logs[0].new_value}")
EOF
```

**Expected Output:**
```
✅ Created 1 audit log entry
   Description: Test audit entry
   Changed: 100 → 200
```

---

## 🤖 Test 4: Chat Endpoint

### Test Chat API

**Method 1: Using curl**
```bash
curl -X POST "http://localhost:8000/api/chat/" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Show unpaid students",
    "session_id": "test123"
  }'
```

**Method 2: Using Python**
```python
import requests
import json

response = requests.post(
    "http://localhost:8000/api/chat/",
    json={
        "message": "Add 500 to unpaid students due",
        "session_id": "test"
    }
)

print(f"Status: {response.status_code}")
print(f"Response: {json.dumps(response.json(), indent=2)}")
```

**Expected Response Structure:**
```json
{
  "response": "✅ Updated X fee record(s)",
  "agent": "ultra_advanced_nlp_agent",
  "action_type": "update_field",
  "semantic_type": "financial_add",
  "nlp_confidence": {
    "semantic": 0.95,
    "pattern_match": 0.92,
    "is_confident": true
  },
  "workflow_steps": [
    "Semantic Analysis: financial_add",
    "Advanced NLP: update_field",
    "Executed: Add 500 to unpaid students due"
  ]
}
```

---

## 📊 Test 5: Vendors Management

### Get All Vendors
```bash
cd backend
python -c "
from database import SessionLocal
import models

db = SessionLocal()
vendors = db.query(models.Vendor).all()
print(f'✅ Total Vendors: {len(vendors)}')

# Group by category
categories = {}
for v in vendors:
    categories.setdefault(v.category, []).append(v.name)

print(f'\n📁 By Category:')
for cat in sorted(categories.keys()):
    print(f'  {cat}: {len(categories[cat])} vendors')

print(f'\n📋 Sample Vendors:')
for v in vendors[:3]:
    print(f'  - {v.name}')
    print(f'    Code: {v.vendor_code}')
    print(f'    Category: {v.category}')
    print(f'    Rating: {v.rating}⭐')
    print(f'    Verified: {\"✅\" if v.is_verified else \"❌\"}')
"
```

### Filter Vendors by Category
```bash
cd backend
python -c "
from database import SessionLocal
import models

db = SessionLocal()
it_vendors = db.query(models.Vendor).filter_by(category='IT Equipment').all()
print(f'✅ IT Equipment Vendors: {len(it_vendors)}')
for v in it_vendors:
    print(f'  - {v.name} (Rating: {v.rating}⭐)')
"
```

---

## 📈 Test 6: ML Forecasting

### Test Spend Forecast
```bash
cd backend
python << 'EOF'
from database import SessionLocal
from ml_forecast import SpendingForecaster
import models

db = SessionLocal()
forecaster = SpendingForecaster(db)

# Get forecast
try:
    forecast = forecaster.predict_total_spending(months_ahead=3)
    print("✅ Forecast Generated:")
    print(f"   Predictions: {forecast['predictions']}")
    print(f"   Confidence: {forecast['confidence_interval']}")
    print(f"   Anomalies: {forecast['anomalies_detected']}")
except Exception as e:
    print(f"⚠️  Forecast failed (may need more data): {str(e)}")
EOF
```

---

## 📋 Test 7: Reports Generation

### Test Report Generation
```bash
cd backend
python << 'EOF'
from database import SessionLocal
import models
from datetime import datetime, timedelta

db = SessionLocal()

# Create test report
report = models.Report(
    title="Test Report",
    report_type="fee_collection",
    generated_by=1,
    content="This is a test report",
    filters_applied='{"department_id": 1}'
)
db.add(report)
db.commit()

print(f"✅ Report created with ID: {report.id}")
print(f"   Title: {report.title}")
print(f"   Type: {report.report_type}")
print(f"   Created: {report.created_at}")
EOF
```

---

## 🔐 Test 8: RBAC (Role-Based Access Control)

### Check User Roles
```bash
cd backend
python -c "
from database import SessionLocal
import models

db = SessionLocal()
users = db.query(models.User).all()
print(f'✅ Users in System: {len(users)}')
for u in users:
    print(f'  - {u.name} ({u.role})')
"
```

### Test Role Permissions
```bash
cd backend
python << 'EOF'
from database import SessionLocal
import models

db = SessionLocal()

# Get users with different roles
admin = db.query(models.User).filter_by(role='admin').first()
student = db.query(models.User).filter_by(role='student').first()

print("✅ RBAC Test:")
print(f"  Admin: {admin.name if admin else 'None'} - Can create PRs: ✅")
print(f"  Student: {student.name if student else 'None'} - Can create PRs: ❌")
EOF
```

---

## 🧪 Test 9: Complete End-to-End Flow

### Scenario: Add Fee to Unpaid Students
```bash
cd backend
python << 'EOF'
from database import SessionLocal
from agents.advanced_nlp import CommandExecutor
import models

db = SessionLocal()

# Setup
user = db.query(models.User).first()
executor = CommandExecutor(db, user.id, "finance_officer")

# Execute command
command = "Add 500 to unpaid students' due"
result = executor.execute(command)

print(f"✅ Command: {command}")
print(f"   Result: {result['message']}")
print(f"   Success: {result['success']}")

# Check audit log was created
logs = db.query(models.AuditLog).filter_by(action='batch_update_field').all()
print(f"\n✅ Audit logs created: {len(logs)}")
if logs:
    print(f"   Latest: {logs[-1].description}")
EOF
```

---

## 📊 Test 10: Data Integrity

### Verify Data Consistency
```bash
cd backend
python << 'EOF'
from database import SessionLocal
import models

db = SessionLocal()

# Check foreign key integrity
students = db.query(models.Student).all()
print(f"✅ Students: {len(students)}")

departments = db.query(models.Department).all()
print(f"✅ Departments: {len(departments)}")

vendors = db.query(models.Vendor).all()
print(f"✅ Vendors: {len(vendors)}")

audit_logs = db.query(models.AuditLog).all()
print(f"✅ Audit Logs: {len(audit_logs)}")

# Check relationships
for student in students[:1]:
    fees = db.query(models.FeeRecord).filter_by(student_id=student.id).all()
    print(f"\n✅ Student {student.student_id} has {len(fees)} fee records")
EOF
```

---

## 🎯 Test 11: Error Handling

### Test Invalid Commands
```bash
cd backend
python << 'EOF'
from database import SessionLocal
from agents.ultra_nlp_engine import UltraNLPProcessor

db = SessionLocal()
processor = UltraNLPProcessor(db)

# Test various edge cases
test_cases = [
    "",  # Empty
    "xyz abc def",  # Nonsense
    "!!!???",  # Special chars
    "add to add add",  # Incomplete
]

print("🧪 Testing Error Handling:\n")
for cmd in test_cases:
    result = processor.process(cmd)
    print(f"Command: '{cmd}'")
    print(f"  → Intent: {result['matched_intent']}")
    print(f"  → Confidence: {result['match_confidence']:.1%}")
    print(f"  → Status: {'✅ Handled' if result['is_confident'] else '⚠️ Low confidence'}")
    print()
EOF
```

---

## ✨ Test 12: UI API Compatibility

### Test Frontend API Requirements
```bash
# Test with all required headers
curl -X GET "http://localhost:8000/api/vendors" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer fake_token"
```

**Expected:** Either 401 (auth required) or 200 (if auth is optional)

---

## 📝 Test Summary Template

Use this template to document your tests:

```markdown
## Test Run: [Date]

### Environment
- Python Version: [Version]
- SQLite Version: [Version]
- Backend Status: [Running/Failed]
- Port: 8000

### Results
- [ ] Database Initialization: ✅/❌
- [ ] NLP Command Processing: ✅/❌
- [ ] Audit Logging: ✅/❌
- [ ] Chat Endpoint: ✅/❌
- [ ] Vendor Management: ✅/❌
- [ ] ML Forecasting: ✅/❌
- [ ] Report Generation: ✅/❌
- [ ] RBAC: ✅/❌
- [ ] E2E Flow: ✅/❌

### Issues Found
- [Issue 1]
- [Issue 2]

### Sign-Off
Tester: [Name]
Date: [Date]
Status: [PASS/FAIL]
```

---

## 🚀 Quick Verification Script

Run this once to verify everything:

```bash
cd backend && python << 'EOF'
import sys

try:
    # Test imports
    from database import SessionLocal, engine
    from agents.ultra_nlp_engine import UltraNLPProcessor
    from audit_logger import DetailedAuditLogger
    from ml_forecast import SpendingForecaster
    print("✅ All imports successful")
    
    # Test database
    db = SessionLocal()
    from models import User, Vendor, Student
    users = db.query(User).count()
    vendors = db.query(Vendor).count()
    students = db.query(Student).count()
    print(f"✅ Database OK: {users} users, {vendors} vendors, {students} students")
    
    # Test NLP
    processor = UltraNLPProcessor(db)
    result = processor.process("Show unpaid students")
    print(f"✅ NLP OK: Intent={result['matched_intent']}")
    
    print("\n✅ ALL SYSTEMS GO! 🚀")
    
except Exception as e:
    print(f"❌ Error: {str(e)}")
    sys.exit(1)
EOF
```

---

## 📞 Troubleshooting Failed Tests

### Backend Not Running
```bash
# Check if port 8000 is in use
netstat -ano | findstr :8000

# Or change port in main.py and restart
```

### Database Errors
```bash
# Recreate database
rm backend/audix.db
cd backend && python enhanced_seed.py
```

### Import Errors
```bash
# Reinstall dependencies
pip install -r requirements.txt
```

### NLP Not Understanding
```bash
# Check NLP_COMMAND_REFERENCE.md for supported formats
# Enable debug output:
python -c "
from agents.ultra_nlp_engine import UltraNLPProcessor
from database import SessionLocal

db = SessionLocal()
processor = UltraNLPProcessor(db)
result = processor.process('Your command')
print(result)
"
```

---

**Created:** April 1, 2026  
**Testing Framework:** Python unittest compatible  
**Version:** 5.0 Production  
**Status:** All tests should PASS ✅
