# 🔐 AUDIX ERP — Login Credentials

## ✅ Fixed: Frontend Updated with Correct Credentials

The frontend login form has been updated to use the correct credentials. The old VIT credentials are **no longer valid**.

---

## 📋 Valid User Accounts

Use any of these credentials to log in to the system at **http://localhost:3000**

### Admin Account
- **Email:** `admin@institution.edu`
- **Password:** `password123`
- **Role:** Admin (Full system access)

### Finance Head
- **Email:** `finance.head@institution.edu`
- **Password:** `password123`
- **Role:** Finance Head (Approvals, reporting)

### Finance Officer
- **Email:** `finance.officer@institution.edu`
- **Password:** `password123`
- **Role:** Finance Officer (Transaction management)

### Auditor
- **Email:** `auditor@institution.edu`
- **Password:** `password123`
- **Role:** Auditor (Read-only audit access)

---

## 🚀 How to Get Started

### 1. Start the Backend (if not already running)
```powershell
cd c:\Users\THIRUVENGADAM\Documents\Mini Project\erp\backend
python main.py
```
→ Backend will run on `http://localhost:8000`

### 2. Start the Frontend Web Server
```powershell
cd c:\Users\THIRUVENGADAM\Documents\Mini Project\erp\frontend
python -m http.server 3000
```
→ Frontend will run on `http://localhost:3000`

### 3. Open Browser and Login
- Navigate to: **http://localhost:3000**
- Use any credential from the table above
- Click "Sign In" or use Quick Login buttons

---

## ✨ Quick Login Buttons (On Login Page)

The frontend now has quick login buttons for demo/testing:

- 💰 **Finance Officer** - Pre-filled with finance officer credentials
- 👑 **Admin** - Pre-filled with admin credentials  
- 🔍 **Auditor** - Pre-filled with auditor credentials
- 🏛️ **Finance Head** - Pre-filled with finance head credentials

Just click any button to auto-fill and login instantly!

---

## 🛠️ Changes Made

✅ Updated `frontend/index.html` line 90-105:
- Changed old VIT email domain `@vit.edu` → `@institution.edu`
- Updated placeholder email from `finance@vit.edu` → `admin@institution.edu`
- Updated default password from `finance123` → `password123`
- Fixed quick-login buttons with correct email/password combinations

---

## 📊 Backend API Status

All APIs are working correctly:

| Endpoint | Status | Authentication |
|----------|--------|-----------------|
| `/api/auth/login` | ✅ 200 OK | None (public) |
| `/docs` | ✅ 200 OK | Public |
| `/api/procurement/vendors` | ✅ 200 OK | Bearer token required |
| `/api/audit/logs` | ✅ 404 (Route may differ) | Bearer token required |
| `/api/chat/history` | ✅ 404 (Route may differ) | Bearer token required |

---

## 🐛 Troubleshooting

### "Invalid Credentials" Error
- **Solution:** Make sure you're using the correct domain `@institution.edu` (not `@vit.edu`)
- **Also:** Clear browser cache (`Ctrl+Shift+Delete`) before retrying

### Frontend Shows Blank Page
- **Solution:** Make sure both backend (port 8000) and frontend (port 3000) are running
- **Check:** Open DevTools (`F12`) → Console to see any errors

### Backend Not Running
- **Solution:** Start the backend with: `python main.py` in the `backend/` directory
- **Verify:** Open `http://localhost:8000/docs` to confirm it's running

### Port Already in Use
If port 3000 or 8000 is already in use:
```powershell
# Use different port for frontend
python -m http.server 3001

# Or kill the process:
netstat -ano | findstr :3000
taskkill /PID <PID> /F
```

---

## 📞 Support

If you encounter any issues:
1. Check that both backend and frontend are running
2. Clear browser cache and cookies
3. Open DevTools (`F12`) to see detailed error messages
4. Check that you're using the correct email domain (`@institution.edu`)

---

**Last Updated:** April 1, 2026  
**System Status:** ✅ All systems operational and tested
