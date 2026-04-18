# AUDIX ERP — Installation & Setup Guide

**Complete step-by-step guide to get Audix ERP running on your machine.**

---

## Prerequisites

### System Requirements
- **OS**: Windows 10+, macOS 10.15+, or Linux (Ubuntu 18+)
- **Python**: 3.9 or higher
- **RAM**: 4GB minimum (8GB recommended)
- **Disk Space**: 2GB free space
- **Browser**: Chrome, Firefox, Safari, or Edge (latest versions)

### Verify Installation
```bash
python --version          # Should show 3.9+
pip --version            # Should show version info
```

---

## Step 1: Clone Repository

```bash
# Navigate to desired location
cd "c:\Users\YOURNAME\Documents"

# Clone or extract the project
git clone https://github.com/audix/erp.git
# OR
# Extract ZIP file to erp/

cd erp
```

---

## Step 2: Set Up Python Virtual Environment

### Windows
```bash
python -m venv venv
venv\Scripts\activate
```

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
```

**Verify activation**: Terminal prompt should show `(venv)` prefix.

---

## Step 3: Install Dependencies

### Core Backend Packages
```bash
pip install fastapi==0.104.1
pip install uvicorn==0.24.0
pip install sqlalchemy==2.0.23
pip install python-multipart==0.0.6
pip install python-jose==3.3.0
pip install passlib==1.7.4
pip install bcrypt==4.1.1
pip install pydantic==2.5.0
```

### Document Processing
```bash
pip install pandas==2.1.3
pip install openpyxl==3.1.2
pip install pytesseract==0.3.10
pip install pdfplumber==0.10.3
pip install python-magic-bin==0.4.14
```

### Optional: Install All at Once
Create `requirements.txt`:
```
fastapi==0.104.1
uvicorn==0.24.0
sqlalchemy==2.0.23
python-multipart==0.0.6
python-jose==3.3.0
passlib==1.7.4
bcrypt==4.1.1
pydantic==2.5.0
pandas==2.1.3
openpyxl==3.1.2
pytesseract==0.3.10
pdfplumber==0.10.3
```

Then:
```bash
pip install -r requirements.txt
```

---

## Step 4: Database Initialization

### Automatic (Recommended)
```bash
cd backend
python seed.py
```

**What this does**:
- Creates SQLite database (`audix.db`)
- Populates demo data:
  - 5 departments (CSE, ECE, Mechanical, Civil, MBA)
  - 20 students with fee records
  - 10 sample transactions
  - 5 vendors
  - Admin user credentials

### Manual Database Setup
```bash
python -c "from database import Base, engine; Base.metadata.create_all(bind=engine)"
```

**Demo Credentials** (after seeding):
```
Email: admin@audix.edu
Password: admin123

Email: finance@audix.edu
Password: finance123

Email: auditor@audix.edu
Password: auditor123
```

---

## Step 5: Start Backend Server

### From Project Root
```bash
python backend/main.py
```

**Expected Output**:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Verify API is Running
Open in browser:
```
http://localhost:8000/docs
```

You should see **Swagger UI** with all API endpoints.

---

## Step 6: Access Frontend

### Option A: Direct File Access
```bash
# Navigate to frontend folder and open in browser
File → Open File → c:\...\erp\frontend\index.html
```

### Option B: Local HTTP Server (Recommended)
```bash
# From frontend directory
python -m http.server 3000
# OR
python -m SimpleHTTPServer 3000  # Python 2

# Then open: http://localhost:3000
```

### Option C: Using Node.js (if installed)
```bash
npx http-server frontend -p 3000
```

---

## Step 7: Log In

1. Open Frontend: `http://localhost:3000` (or file path)
2. Click "Login"
3. Enter credentials:
   - **Email**: `finance@audix.edu`
   - **Password**: `finance123`
4. Click **Sign In**

**Expected**: Redirects to Dashboard with KPI cards visible.

---

## Configuration Tweaks

### Change Backend Port
**File**: `backend/main.py`
```python
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)  # Change 8001
```

### Change Database Location
**File**: `backend/database.py`
```python
# From:
DATABASE_URL = "sqlite:///./audix.db"

# To:
DATABASE_URL = "sqlite:///c:/custom/path/audix.db"
```

### Change Frontend API Endpoint
**File**: `frontend/js/api.js`
```javascript
// From:
const API_BASE = 'http://localhost:8000';

// To:
const API_BASE = 'http://192.168.1.100:8000';  // For network access
```

---

## Database Management

### Backup Database
```bash
# Copy to safe location
cp backend/audix.db backend/audix_backup_$(date +%Y%m%d).db
```

### Reset Database (Clear All Data)
```bash
# Remove old database
rm backend/audix.db

# Recreate with fresh demo data
python backend/seed.py
```

### Export Database as CSV
```bash
sqlite3 backend/audix.db ".mode csv" "SELECT * FROM transactions;" > transactions.csv
```

---

## Troubleshooting Installation

### Error: "Python not found"
```
Solution: Add Python to PATH
Windows: Control Panel → Environment Variables → Add Python folder to PATH
macOS/Linux: brew install python3
```

### Error: "pip command not found"
```
Solution: Try:
python -m pip install ...
# Instead of:
pip install ...
```

### Error: "Module not found: sqlalchemy"
```
Solution: Ensure virtual environment is activated
Windows: venv\Scripts\activate
macOS/Linux: source venv/bin/activate
```

### Error: "Port 8000 already in use"
```
Solution: Use different port
python backend/main.py --port 8001

Or kill existing process:
Windows: netstat -ano | findstr :8000
Linux/Mac: lsof -i :8000
```

### Error: "Database locked"
```
Solution: Another process is using database
1. Restart backend server
2. Or remove .db-journal file: rm backend/audix.db-journal
```

### Error: "CORS error when accessing API"
```
Solution: CORS is pre-configured in main.py
If still failing, check backend/main.py:
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    ...
)
```

---

## Performance Optimization

### Enable Production Mode
**File**: `backend/main.py`
```python
# Change:
if __name__ == "__main__":
    uvicorn.run(app, reload=True)  # Development

# To:
if __name__ == "__main__":
    uvicorn.run(app, workers=4)  # Production
```

### Use PostgreSQL for Production
**File**: `backend/database.py`
```python
# From SQLite:
DATABASE_URL = "sqlite:///./audix.db"

# To PostgreSQL:
DATABASE_URL = "postgresql://user:password@localhost/audix_db"

# Install dependency:
# pip install psycopg2-binary
```

### Enable Query Caching
Consider adding Redis for session caching (advanced setup).

---

## Development Workflow

### Running Tests
```bash
# Add test files to backend/tests/
pytest backend/tests/ -v
```

### Hot Reload (Auto-restart on code changes)
Backend already enables `reload=True` for development.

### Debugging
```bash
# Add to any Python file:
import pdb; pdb.set_trace()

# Then restart server and trigger endpoint
```

### View Logs
```bash
# Linux/Mac:
tail -f backend.log

# Windows:
Get-Content backend.log -Wait
```

---

## Deployment (Advanced)

### Deploy on Heroku
```bash
# 1. Create Procfile
echo "web: uvicorn backend.main:app --host 0.0.0.0 --port \$PORT" > Procfile

# 2. Create runtime.txt
echo "python-3.11.0" > runtime.txt

# 3. Add PostgreSQL addon
heroku addons:create heroku-postgresql:hobby-dev

# 4. Deploy
git push heroku main
```

### Deploy on AWS EC2
```bash
# 1. Launch EC2 instance (Ubuntu 22.04)
# 2. SSH into instance
# 3. Clone repo and follow installation steps above
# 4. Run with Gunicorn + Nginx
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 backend.main:app
```

---

## Support

If you encounter issues:

1. **Check logs**: Look for error messages in terminal
2. **Verify ports**: Ensure 8000 and 3000 are not blocked by firewall
3. **Test API**: Open `http://localhost:8000/docs` and try endpoints
4. **Reset database**: `python backend/seed.py`
5. **Check requirements**: Verify all packages installed with `pip freeze`

---

**Last Updated**: March 24, 2026
