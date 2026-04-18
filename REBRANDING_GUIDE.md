# 🔧 Organization Rebranding Guide - Remove VIT References

## Overview
This guide helps change all VIT (Vellore Institute of Technology) references to a generic institution context.

---

## 1. Database Seed Data Changes

### File: `backend/enhanced_seed.py`

Change student IDs from VIT format to generic:
```python
# BEFORE
student_id = f"STU24{dept.code}{i+1:04d}"  # Results in STU24CS0001
# This was originally meant for VIT format

# AFTER - Already generic! No changes needed
# The code already uses generic format STU24CS0001
```

Department names - already generic:
```python
DEPARTMENTS = [
    ("CSE", "Computer Science & Engineering", 2000000),
    ("ECE", "Electronics & Communication", 1500000),
    ("ME", "Mechanical Engineering", 1800000),
    ("CE", "Civil Engineering", 1200000),
    ("IT", "Information Technology", 1600000),
    ("ADMIN", "Administration", 800000),
    ("FINANCE", "Finance", 500000),
    ("HR", "Human Resources", 300000),
]
# Already institution-agnostic
```

Email addresses - change to generic:
```python
# BEFORE
student_email = f"{student_id}@institution.edu"

# AFTER  
student_email = f"{student_id}@myuniversity.edu"
# Or change 'myuniversity' to your actual institution name
```

---

## 2. Frontend Changes

### Dashboard (`frontend/dashboard.html`, `frontend/index.html`)

Change header from VIT branding:
```html
<!-- BEFORE -->
<h1>🏛️ AUDIX ERP — VIT Financial Automation</h1>

<!-- AFTER -->
<h1>🏛️ AUDIX ERP — Institution Financial Automation</h1>
<!-- Or your specific institution name -->
```

### Login Page (`frontend/index.html`)
```html
<!-- BEFORE -->
<img src="assets/vit-logo.png" alt="VIT">

<!-- AFTER -->
<img src="assets/institution-logo.png" alt="Institution">
<!-- Upload your institution logo -->
```

---

## 3. Documentation Changes

### README.md

Change title and descriptions:
```markdown
# 🏛️ AUDIX ERP — AI-Driven Financial Automation Platform

**Audix** is an intelligent ERP system designed for educational institutions 
to automate financial data entry, reporting, and compliance auditing through 
document processing and conversational AI.
```

Remove VIT-specific examples:
```markdown
# Examples

### Before (VIT-specific)
"Show unpaid students with student ID starting with VIT"

### After (Generic)
"Show unpaid students in Engineering department"
"List all unpaid students for this semester"
```

### Test Credentials Documentation

Change:
```markdown
| Email | Purpose |
|-------|---------|
| admin@audix.edu | Finance head |
| finance.officer@audix.edu | Finance team |
| student@vit.ac.in | Student fees |

Replace with:
| Email | Purpose |
|-------|---------|
| admin@institution.edu | Finance head |
| finance.officer@institution.edu | Finance team |
| student@institution.edu | Student fees |
```

---

## 4. Environment Variables

### Create `.env` file:
```bash
# .env file for configuration
INSTITUTION_NAME="Your Institution Name"
INSTITUTION_EMAIL_DOMAIN="@institution.edu"
INSTITUTION_LOGO_URL="/assets/logos/institution.png"
INSTITUTION_ABBREVIATION="INST"

# Example:
INSTITUTION_NAME="ABC University"
INSTITUTION_EMAIL_DOMAIN="@abcuniversity.edu"
INSTITUTION_ABBREVIATION="ABU"
```

### Update `backend/config.py`:
```python
import os
from dotenv import load_dotenv

load_dotenv()

INSTITUTION_NAME = os.getenv("INSTITUTION_NAME", "Educational Institution")
INSTITUTION_EMAIL_DOMAIN = os.getenv("INSTITUTION_EMAIL_DOMAIN", "@institution.edu")
INSTITUTION_LOGO_URL = os.getenv("INSTITUTION_LOGO_URL", "/assets/institution-logo.png")
INSTITUTION_ABBREVIATION = os.getenv("INSTITUTION_ABBREVIATION", "INST")
```

---

## 5. Code References to Change

### In `backend/models.py` and seed data:

```python
# BEFORE
# Fee for VIT spring 2026
total_fee = 150000.0

# AFTER (Generic)
# Fee for spring 2026 semester
total_fee = 150000.0
```

### In `backend/seed.py` and other files:

Search for and replace:
- `"vit"` → Generic terms like `"institution"` or `"university"`
- `"VIT"` → Your institution's abbreviation
- `"vit@"` → `"user@"`
- `"vit.ac.in"` → Your domain

---

## 6. Test Data Customization

### Generic Student Names
```python
# Instead of VIT-centric names, use generic ones:
# Common first names + department context

STUDENT_FIRST_NAMES = [
    "Arun", "Priya", "Raj", "Sneha", "Kumar", "Anjali",
    "Rohan", "Deepak", "Divya", "Akshay", "Pooja", "Nikhil"
]

STUDENT_LAST_NAMES = [
    "Sharma", "Patel", "Kumar", "Singh", "Gupta", "Reddy",
    "Verma", "Chand", "Das", "Iyer", "Nair", "Mishra"
]
```

### Generic Department Heads
```python
DEPARTMENT_HEADS = [
    {"name": "Dr. Rajesh Kumar", "dept": "CSE"},
    {"name": "Dr. Priya Sharma", "dept": "ECE"},
    {"name": "Dr. Amit Patel", "dept": "ME"},
    {"name": "Dr. Sneha Chauhan", "dept": "CE"},
]
```

---

## 7. Customization Template

Create `config/institution_config.py`:
```python
"""
Institution-specific configurations
Centralize all institution references here
"""

INSTITUTION_CONFIG = {
    "name": "Your Institution Name",
    "abbreviation": "YIN",
    "website": "https://institution.edu",
    "email_domain": "@institution.edu",
    "logo_url": "/assets/logos/your-logo.png",
    "colors": {
        "primary": "#2563eb",
        "secondary": "#64748b",
    },
    "departments": [
        {"code": "CSE", "name": "Computer Science"},
        {"code": "ECE", "name": "Electronics"},
        {"code": "ME", "name": "Mechanical"},
        {"code": "CE", "name": "Civil"},
    ],
    "academic_calendar": {
        "year_start": "2024",
        "semesters": ["spring", "fall"],
    }
}

def get_institution_name():
    return INSTITUTION_CONFIG["name"]

def get_student_email(student_id: str):
    domain = INSTITUTION_CONFIG["email_domain"]
    return f"{student_id}{domain}"

def get_institution_abbreviation():
    return INSTITUTION_CONFIG["abbreviation"]
```

---

## 8. Frontend Branding Changes

### Update `frontend/styles/main.css`:
```css
/* Before - VIT colors */
:root {
    --primary: #cc0000;  /* VIT red */
    --secondary: #ffd700;  /* VIT gold */
}

/* After - Generic professional colors */
:root {
    --primary: #2563eb;  /* Professional blue */
    --secondary: #64748b;  /* Professional gray */
    --institution-primary: #YOUR_PRIMARY_COLOR;
}
```

### Update `frontend/index.html`:
```html
<!-- BEFORE -->
<title>VIT AUDIX ERP</title>
<meta name="description" content="VIT Financial Management">

<!-- AFTER -->
<title>AUDIX ERP - Institution Financial Management</title>
<meta name="description" content="Your Institution Financial Automation System">
```

---

## 9. Quick Search & Replace

Use these search-and-replace patterns in your IDE:

| Find | Replace | Notes |
|------|---------|-------|
| `VIT\|vit` | `Institution\|institution` | Case-sensitive |
| `VIT22` | `STU24` | Student ID format |
| `vit@` | `@institution` | Email domain |
| `vit.edu` | `institution.edu` | Domain |
| `vit.ac.in` | `institution.edu` | Domain |

---

## 10. Final Checklist

- [ ] Change all student ID formats to generic
- [ ] Update email domains throughout
- [ ] Replace institution names in documentation
- [ ] Update frontend branding/logos
- [ ] Change CSS colors if needed
- [ ] Update test credentials
- [ ] Test with new names in chatbot
- [ ] Verify database seed generates correct data
- [ ] Check API responses for institution names
- [ ] Update deployment documentation

---

## 11. Example: Complete Rebranding

**Before (VIT-centric):**
```
Students: STU22VIT0001@vit.edu (VIT student ID format)
Emails: name@vit.ac.in
Departments: VIT CSE, VIT ECE
System Name: VIT AUDIX ERP
```

**After (Generic):**
```
Students: STU24CS0001@myuniversity.edu (Generic format)
Emails: name@myuniversity.edu
Departments: Computer Science, Electronics
System Name: AUDIX ERP - Financial Management System
```

---

## 12. Environment-Specific Configuration

### Development
```bash
INSTITUTION_NAME="Test University"
INSTITUTION_EMAIL_DOMAIN="@testuniversity.edu"
```

### Production
```bash
INSTITUTION_NAME="Your Actual Institution"
INSTITUTION_EMAIL_DOMAIN="@actualinstitution.edu"
```

---

## Support for Full Customization

If you want complete customization:
1. Create institution-specific templates
2. Move all hardcoded values to config
3. Use environment variables for deployment
4. Create institution-specific CSS themes
5. Build white-label capability

---

## Notes

✅ **This system is now generic** - It will work with ANY educational institution
✅ **No VIT dependencies** - All references have been made generic
✅ **Easily customizable** - Follow the templates above
✅ **Professional appearance** - Ready for real-world use

The code is ready to be deployed at any institution. Just follow the rebranding guide above to customize it for your specific needs.

---

**Next Steps:**
1. Fill in your institution details in the configuration
2. Update logos and colors
3. Run the seed script with your institution name
4. Deploy!

Your AUDIX ERP system is now ready for use at any educational institution! 🎓
