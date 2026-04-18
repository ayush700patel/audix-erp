# 🏛️ AUDIX ERP — AI-Driven Financial Workflow Automation Platform

**Audix** is an intelligent Enterprise Resource Planning (ERP) system designed for educational institutions to automate financial data entry, reporting, and compliance auditing through advanced document processing, natural language understanding, and conversational AI.

**Project**: PS16 VIT Hackathon 2026 | **Version**: 2.0.0

---

## 📋 Table of Contents
1. [Project Overview](#project-overview)
2. [Tech Stack](#-tech-stack)
3. [Architecture](#-architecture)
4. [Project Structure](#-project-structure)
5. [Core Features](#-core-features)
6. [Database Schema](#-database-schema)
7. [API Endpoints](#-api-endpoints)
8. [Installation & Setup](#-installation--setup)
9. [How to Run](#-how-to-run)
10. [Key Components Explained](#-key-components-explained)
11. [System Workflows](#-system-workflows)

---

## 🎯 Project Overview

**Audix ERP** is built to solve critical challenges in educational institution finance management:

- **Manual Data Entry**: Eliminates tedious manual entry of financial documents
- **Error-Prone Calculations**: Automates tax calculations and financial computations
- **Compliance Gaps**: Ensures audit trails and regulatory compliance
- **Slow Reporting**: Generates reports instantly in multiple formats
- **Limited Accessibility**: Provides conversational AI interface for non-technical users

**Key Use Cases:**
- Fee collection tracking and automated reminders
- Budget allocation and spending forecasts
- Vendor payment automation and GST compliance
- Procurement request processing
- Fraud detection and anomaly flagging
- Real-time financial dashboard analytics

---

## 🛠️ Tech Stack

### **Backend**
| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Framework** | FastAPI | High-performance REST API server |
| **Database** | SQLite | Lightweight RDBMS for data persistence |
| **ORM** | SQLAlchemy | Database abstraction and model management |
| **NLP Engine** | Groq API (LLaMA 3) | Advanced language understanding |
| **RAG System** | FAISS + Embeddings | Document retrieval & knowledge base |
| **AI Models** | Scikit-learn, NumPy, Pandas | ML predictions & data processing |
| **Authentication** | JWT + bcrypt | Secure user authentication & authorization |
| **Middleware** | CORS | Cross-origin request handling |

### **Frontend**
| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Markup** | HTML5 | Semantic page structure |
| **Styling** | CSS3 | Modern responsive design |
| **Interactivity** | Vanilla JavaScript | DOM manipulation & API calls |
| **HTTP Client** | Fetch API | Asynchronous server communication |
| **Format Support** | PDF, JPEG, PNG, CSV | Multi-format document handling |

### **Python Dependencies**
```
fastapi==0.104.1          # Web framework
sqlalchemy==2.0.23        # ORM
pydantic==2.5.0           # Data validation
python-multipart==0.0.6   # File upload handling
bcrypt==4.1.1             # Password hashing
pyjwt==2.8.1              # JWT tokens
pillow==10.1.0            # Image processing
pdf2image==1.16.3         # PDF extraction
pytesseract==0.3.10       # OCR engine
groq==0.4.3               # LLM API client
faiss-cpu==1.7.4          # Vector search
scikit-learn==1.3.2       # ML models
numpy==1.26.2             # Numerical computing
pandas==2.1.3             # Data manipulation
```

---

## 🏗️ Architecture

### **High-Level Architecture Diagram**

```
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND LAYER                           │
│  (HTML/CSS/JS) - Dashboard, Chat, Documents, Reports       │
└────────────────────────┬────────────────────────────────────┘
                        │ HTTP/REST
┌────────────────────────▼────────────────────────────────────┐
│                    API GATEWAY LAYER                         │
│         FastAPI Server (Port 8000, CORS Enabled)           │
└────────────────────────┬────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
┌───────▼────┐  ┌──────▼──────┐  ┌────▼──────────┐
│   AUTH      │  │   ROUTERS   │  │   MIDDLEWARE  │
│  - JWT      │  │  - Chat     │  │  - CORS       │
│  - Roles    │  │  - Documents│  │  - Exception  │
│  - Tokens   │  │  - Reports  │  │  - Logging    │
└──────┬──────┘  │  - Financial│  └────┬──────────┘
       │         │  - Audit    │       │
       │         └──────┬──────┘       │
       │                │              │
       └────────────────┼──────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
┌───────▼────────┐ ┌───▼──────────┐ ┌──▼────────────┐
│   AGENTS       │ │   ENGINES    │ │   UTILITIES   │
│ - NLP Engine   │ │ - Financial  │ │ - Logger      │
│ - RAG System   │ │ - Forecast   │ │ - Validator   │
│ - Controllers  │ │ - Fraud      │ │ - Formatter   │
│ - Data Manip   │ │ - GST        │ │ - Security    │
└────────┬───────┘ └───┬──────────┘ └──┬────────────┘
         │             │              │
         └─────────────┼──────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
┌───────▼────┐  ┌──────▼──────┐  ┌──▼──────────┐
│  DATABASE  │  │   CACHE/    │  │   FILE      │
│ (SQLite)   │  │   EMBEDDINGS│  │   STORAGE   │
│ - Tables   │  │ (FAISS Index)│  │ - Uploads   │
│ - Indexes  │  │ - RAG Store │  │ - Documents │
└────────────┘  └─────────────┘  └─────────────┘
```

### **Request Processing Flow**

```
Client Request (HTTP)
    │
    ▼ (Router Identification)
┌─────────────────────────────┐
│  FastAPI Router Selection   │
│  (auth, chat, documents,    │
│   financial, audit, etc.)   │
└──────────────┬──────────────┘
               │
               ▼ (Authentication Check)
    ┌──────────────────────────┐
    │  JWT Token Validation    │
    │  & Role Authorization    │
    └──────────┬───────────────┘
               │
               ▼ (Request Processing)
    ┌──────────────────────────┐
    │  Agent/Engine Selection  │
    │  - NLP Engine (Chat)     │
    │  - Financial Engine ($$) │
    │  - RAG Engine (Docs)     │
    │  - ML Forecast (Trends)  │
    └──────────┬───────────────┘
               │
               ▼ (Data Manipulation)
    ┌──────────────────────────┐
    │  Database Operations     │
    │  via SQLAlchemy ORM      │
    └──────────┬───────────────┘
               │
               ▼ (Logging & Response)
    ┌──────────────────────────┐
    │  Audit Log Creation      │
    │  Response Formatting     │
    │  Return to Client        │
    └──────────────────────────┘
```

---

## 📁 Project Structure

### **Root Directory**: `c:\Users\THIRUVENGADAM\Documents\Mini Project\erp\`

```
erp/
├── backend/                           # 🎯 CORE APPLICATION LOGIC
│   ├── main.py                       # FastAPI app entry point, router registration
│   ├── database.py                   # SQLAlchemy setup, database connection
│   ├── models.py                     # SQLAlchemy ORM models for all tables
│   ├── auth.py                       # JWT token generation, password hashing
│   ├── audix.db                      # SQLite database file (auto-created)
│   │
│   ├── routers/                      # 🔌 API ENDPOINTS (REST APIs)
│   │   ├── auth_router.py           # POST /auth/login, /auth/register, /auth/verify
│   │   ├── chat.py                  # POST /chat/message (conversational AI)
│   │   ├── documents.py             # POST /documents/upload, /documents/analyze
│   │   ├── transactions.py          # GET /transactions, POST /transactions
│   │   ├── financial.py             # GET /financial/gst, /financial/forecast
│   │   ├── procurement.py           # GET /procurement, POST /procurement/request
│   │   ├── reports.py               # GET /reports/{type} (fee, budget, audit, etc.)
│   │   ├── dashboard.py             # GET /dashboard/summary, /dashboard/stats
│   │   ├── audit.py                 # GET /audit/trail, /audit/report
│   │   ├── alerts.py                # GET /alerts, POST /alerts/acknowledge
│   │   └── vendors.py               # GET /vendors, GET /vendors/{id}
│   │
│   ├── agents/                       # 🤖 INTELLIGENT AGENTS (NLP & Decision Making)
│   │   ├── nlp_engine.py            # Core NLP: intent recognition, entity extraction
│   │   ├── advanced_nlp.py          # Enhanced: fuzzy matching, semantic understanding
│   │   ├── ultra_nlp_engine.py      # Advanced command parser with templates
│   │   ├── intelligence_agent.py    # Main orchestrator for command routing
│   │   ├── controller.py            # Request handler with error recovery
│   │   ├── nlp_controller.py        # NLP pipeline management
│   │   ├── data_manipulator.py      # Transaction creation, fee updates
│   │   ├── duplicate_remover.py     # Dedup transactions within 48 hours
│   │   ├── audit_generator.py       # Automatic audit report generation
│   │   └── smart_navigator.py       # Context-aware response routing
│   │
│   ├── engines/                      # ⚙️ CORE BUSINESS LOGIC ENGINES
│   │   ├── financial_engine.py      # GST calculations, tax breakdowns
│   │   ├── ml_forecast.py           # ML-based spending predictions
│   │   ├── fraud_detection.py       # Anomaly & risk scoring
│   │   ├── groq_llm.py              # Groq LLaMA 3 API integration
│   │   └── llm_engine.py            # LLM orchestration & response generation
│   │
│   ├── document_pipeline/            # 📄 DOCUMENT PROCESSING
│   │   ├── processor.py             # OCR, CSV parsing, format detection
│   │   └── __init__.py
│   │
│   ├── rag.py                        # 📚 RETRIEVAL AUGMENTED GENERATION
│   │                                 # - Knowledge base vectorization
│   │                                 # - Document embeddings & retrieval
│   │                                 # - Context injection for AI responses
│   │
│   ├── audit_logger.py              # 📝 AUDIT TRAIL LOGGING
│   │                                 # - Track all user actions
│   │                                 # - Before/after values
│   │                                 # - User attribution, timestamps
│   │
│   ├── seed.py                       # 🌱 DATABASE INITIALIZATION
│   │                                 # - Sample users, students
│   │                                 # - Demo departments, transactions
│   │
│   ├── enhanced_seed.py             # 🌱 ENHANCED SEEDING
│   │                                 # - 30+ realistic vendors
│   │                                 # - GSTIN registration numbers
│   │                                 # - Category classification
│   │
│   ├── uploads/                      # 📁 FILE STORAGE
│   │   ├── *.csv                    # Uploaded CSV files
│   │   └── *.pdf                    # Uploaded PDF/image files
│   │
│   └── test_api.py                  # 🧪 API Testing Scripts
│
├── frontend/                          # 🎨 USER INTERFACE (HTML/CSS/JS)
│   ├── index.html                   # Login page with role selection
│   ├── dashboard.html               # Financial overview, spending trends
│   ├── chat.html                    # AI Chatbot interface
│   ├── documents.html               # Document upload & processing
│   ├── transactions.html            # Transaction list & filtering
│   ├── reports.html                 # Report generation & export
│   ├── procurement.html             # Procurement requests management
│   ├── vendors.html                 # Vendor directory & performance
│   ├── audit.html                   # Audit trail viewer
│   │
│   ├── styles/                       # 🎨 STYLING
│   │   └── main.css                 # Modern responsive design system
│   │
│   └── js/                           # 🔧 FRONTEND LOGIC
│       ├── api.js                   # API client functions
│       ├── auth.js                  # Authentication handling
│       ├── chat.js                  # Chat UI & message management
│       ├── audit.js                 # Audit trail viewer
│       ├── procurement.js           # Procurement form handling
│       └── dashboard.js             # Analytics & charts
│
├── assets/                           # 🖼️ MEDIA FILES
│   └── (images, logos, icons)
│
├── Documentation/                    # 📚 PROJECT DOCUMENTATION
│   ├── README.md                    # (Existing overview)
│   ├── SETUP_GUIDE.md               # Installation instructions
│   ├── IMPLEMENTATION_GUIDE.md      # Feature documentation
│   ├── API_REFERENCE.md             # Complete API documentation
│   ├── CHATBOT_GUIDE.md             # Chatbot usage guide
│   ├── NLP_FEATURES.md              # NLP capabilities
│   ├── DEVELOPER_GUIDE.md           # Dev environment setup
│   ├── TESTING_GUIDE.md             # Testing procedures
│   └── LOGIN_CREDENTIALS.md         # Test user accounts
│
└── Configuration Files/              # ⚙️ CONFIG & SCRIPTS
    ├── quickstart.py                # One-command startup
    ├── seed.py                      # Demo data generation
    ├── verify_system.py             # Health check script
    └── requirements.txt             # Python dependencies
```

### **Folder Descriptions**

#### **`backend/` — Core Application**
Contains all server-side logic:
- **API Routers**: FastAPI endpoints for different modules
- **Agents**: AI decision-making components
- **Engines**: Business logic for calculations and forecasting
- **Database**: SQLAlchemy models and connections
- **Authentication**: JWT token management
- **Audit**: Comprehensive logging system

#### **`backend/routers/` — REST API Endpoints**
Each file implements a specific API module:
- **auth_router.py**: User login, token generation, role validation
- **chat.py**: Conversational AI chatbot endpoint
- **documents.py**: File upload, OCR processing, format detection
- **transactions.py**: Create, update, list financial transactions
- **financial.py**: GST calculations, tax breakdowns, forecasting
- **procurement.py**: Purchase request creation and approval workflow
- **reports.py**: Generate reports in CSV/Excel/JSON formats
- **dashboard.py**: Real-time analytics and KPIs
- **audit.py**: Audit trail viewing and export
- **vendors.py**: Vendor management and performance tracking

#### **`backend/agents/` — Intelligent AI Agents**
NLP and decision-making components:
- **nlp_engine.py**: Core NLP — intent recognition (Query/Mutation/Report)
- **advanced_nlp.py**: Enhanced NLP — fuzzy matching for entities
- **ultra_nlp_engine.py**: Advanced template-based command parser
- **intelligence_agent.py**: Main orchestrator routing commands to agents
- **controller.py**: Request handling with error recovery
- **data_manipulator.py**: Execute transaction mutations in DB
- **audit_generator.py**: Generate audit reports automatically
- **duplicate_remover.py**: Prevent duplicate transactions

#### **`backend/engines/` — Business Logic**
Core calculation and prediction engines:
- **financial_engine.py**: GST/tax calculations, rate determination
- **ml_forecast.py**: Spending predictions, trend analysis
- **fraud_detection.py**: Anomaly scoring, suspicious pattern flagging
- **groq_llm.py**: Integration with Groq LLaMA 3 API
- **llm_engine.py**: LLM orchestration, response generation

#### **`backend/document_pipeline/` — Document Processing**
Handles file uploads and extraction:
- **processor.py**: OCR (Tesseract), CSV parsing, format detection
- Supports: PDF, JPEG, PNG, CSV, Excel

#### **`frontend/` — User Interface**
HTML/CSS/JavaScript interactive web application:
- **Pages**: Dashboard, Chat, Documents, Transactions, Reports, Procurement, Vendors, Audit
- **Styling**: Modern responsive CSS with dark mode and animations
- **API Integration**: Fetch-based async communication with backend

---

## ✨ Core Features

### **1. 🤖 AI-Powered Chatbot**
| Feature | Description |
|---------|-------------|
| **Natural Language** | Understand conversational commands like "show unpaid students" |
| **Multi-Agent Routing** | Routes to Query/Mutation/Report/Navigation agents |
| **Real-time Mutations** | Execute commands: approve transactions, mark fees as paid |
| **Tax-Aware Responses** | Auto-calculate CGST/SGST/IGST in responses |
| **Context Awareness** | Maintain conversation history and user context |
| **Error Recovery** | Graceful handling of invalid queries |

**Example Commands:**
```
"Show unpaid students"
"Mark fee paid for STU24CS001"
"Generate GST detailed report"
"Increase due by 500 for IT department"
"Show budget utilization for CSE"
"Approve transaction TXN-12345"
```

### **2. 📄 Intelligent Document Pipeline**
| Feature | Description |
|---------|-------------|
| **OCR Recognition** | Extract data from scanned receipts/invoices (Tesseract) |
| **CSV Bulk Import** | Auto-detect columns, validate data, bulk insert |
| **Format Support** | PDF, JPEG, PNG, CSV, Excel |
| **Validation** | Check for duplicates, missing fields, data anomalies |
| **Database Sync** | One-click sync to live database |
| **Processing Queue** | Async processing with status tracking |

**Supported Document Types:**
- Receipts & Invoices
- Fee Slips
- Expense Claims
- Bank Statements
- Vendor Lists (CSV)

### **3. 📊 Financial Reporting**
| Report Type | Columns | Format |
|------------|---------|--------|
| **Fee Collection** | Student, Semester, Total, Paid, Due, Status | CSV, Excel, JSON |
| **Budget Utilization** | Department, Allocated, Spent, %, Status | CSV, Excel |
| **GST Detailed** | Transaction, Base, CGST, SGST, IGST, Total | CSV, Excel |
| **Audit Trail** | User, Action, Entity, Timestamp, Changes | CSV, Excel |
| **Fraud Risk** | Transaction, Score, Reason, Status | CSV |
| **Procurement** | Request, Vendor, Amount, Status, DueDate | CSV, Excel |
| **Vendor Performance** | Vendor, Total Orders, Avg Response, Rating | CSV |

### **4. 🔐 Role-Based Access Control (RBAC)**
| Role | Permissions | Use Case |
|------|------------|----------|
| **Admin** | Full system access, user management, policy config | System administrator |
| **Finance Officer** | Query, Mutate, Export, Approve (up to ₹5L) | Finance staff |
| **Auditor** | Read-only audit trails, flagged transactions | Internal auditor |
| **Department Head** | View own department data, request procurement | Department manager |
| **Student** | View own fee records only | Fee payment tracking |

### **5. 🛡️ Fraud Detection & Compliance**
| Feature | Description |
|---------|-------------|
| **High Amount Flagging** | Transactions > ₹5L require committee approval |
| **Anomaly Detection** | ML model detects unusual patterns |
| **Duplicate Prevention** | Same vendor + amount within 48 hours flagged |
| **Off-Hours Tracking** | Flags transactions outside business hours |
| **Audit Trail** | 100% audit logging with before/after values |
| **Risk Scoring** | Auto-calculated risk level (low/medium/high) |

### **6. 📈 ML-Based Forecasting**
| Feature | Method | Output |
|---------|--------|--------|
| **Spending Forecast** | Moving avg, exponential smoothing, regression | 3+ months ahead |
| **Department Trend**| ARIMA model | Department-level predictions |
| **Category Spending** | By vendor category | Category breakdown |
| **Budget Burndown** | Time series analysis | Estimated exhaustion date |
| **Anomaly Detection** | Isolation Forest | Suspicious patterns |
| **Smart Recommendations** | Rule-based engine | Actionable suggestions |

### **7. 🎯 Tax & Financial Calculations**
| Calculation | Logic | Example |
|------------|-------|---------|
| **CGST** | 9% of base (within state) | ₹1000 → ₹90 |
| **SGST** | 9% of base (within state) | ₹1000 → ₹90 |
| **IGST** | 18% of base (interstate) | ₹1000 → ₹180 |
| **GST Detection** | Auto-detect based on vendor location | State comparison |
| **Budget Tracking** | Allocated - Spent = Available | Real-time |

---

## 🗄️ Database Schema

### **Core Tables**

#### **1. Users Table**
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name VARCHAR NOT NULL,
    email VARCHAR UNIQUE NOT NULL,
    hashed_password VARCHAR NOT NULL,
    role VARCHAR DEFAULT 'finance_officer',  -- admin, finance_officer, auditor, etc.
    department VARCHAR,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### **2. Departments Table**
```sql
CREATE TABLE departments (
    id INTEGER PRIMARY KEY,
    code VARCHAR UNIQUE NOT NULL,           -- CSE, ME, CIVIL, etc.
    name VARCHAR NOT NULL,                  -- Computer Science Engineering
    budget FLOAT DEFAULT 0.0,               -- Annual budget
    spent FLOAT DEFAULT 0.0,                -- Amount spent YTD
    head_id INTEGER FOREIGN KEY,            -- Department head user
    alert_threshold_pct FLOAT DEFAULT 85.0, -- Alert when spent > X%
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### **3. Students Table**
```sql
CREATE TABLE students (
    id INTEGER PRIMARY KEY,
    student_id VARCHAR UNIQUE NOT NULL,    -- STU24CS2001
    name VARCHAR NOT NULL,
    department_id INTEGER FOREIGN KEY,
    year INTEGER DEFAULT 1,                -- 1-4
    email VARCHAR,
    phone VARCHAR,
    gpa FLOAT,
    family_income FLOAT,                   -- For scholarship eligibility
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### **4. Transactions Table**
```sql
CREATE TABLE transactions (
    id INTEGER PRIMARY KEY,
    transaction_id VARCHAR UNIQUE NOT NULL,  -- TXN-20240315-001
    amount FLOAT NOT NULL,                   -- Final amount (post-tax)
    base_amount FLOAT,                       -- Pre-tax amount
    tax_amount FLOAT DEFAULT 0.0,
    tax_type VARCHAR,                        -- CGST, SGST, IGST, NONE
    cgst FLOAT DEFAULT 0.0,
    sgst FLOAT DEFAULT 0.0,
    igst FLOAT DEFAULT 0.0,
    gst_rate FLOAT DEFAULT 0.0,              -- e.g., 18.0
    transaction_type VARCHAR,                -- payment, procurement, fee, etc.
    status VARCHAR DEFAULT 'pending',        -- pending, approved, rejected, completed
    description TEXT,
    department_id INTEGER FOREIGN KEY,
    student_id INTEGER FOREIGN KEY,
    vendor_id INTEGER FOREIGN KEY,
    document_id INTEGER FOREIGN KEY,
    created_by INTEGER FOREIGN KEY,          -- User who created
    approved_by INTEGER FOREIGN KEY,         -- Approver user
    is_flagged BOOLEAN DEFAULT FALSE,        -- Fraud detection
    flag_reason TEXT,
    transaction_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME ON UPDATE CURRENT_TIMESTAMP
);
```

#### **5. FeeRecords Table**
```sql
CREATE TABLE fee_records (
    id INTEGER PRIMARY KEY,
    student_id INTEGER FOREIGN KEY,
    semester VARCHAR,                       -- Fall-2024, Spring-2025, etc.
    total_fee FLOAT,
    paid_amount FLOAT DEFAULT 0.0,
    due_amount FLOAT GENERATED AS (total_fee - paid_amount),
    due_date DATE,
    is_paid BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### **6. Vendors Table**
```sql
CREATE TABLE vendors (
    id INTEGER PRIMARY KEY,
    name VARCHAR NOT NULL,
    category VARCHAR,                       -- IT, Office Supplies, Electronics, etc.
    contact_email VARCHAR,
    contact_phone VARCHAR,
    gstin VARCHAR UNIQUE,                   -- GST registration number
    is_verified BOOLEAN DEFAULT FALSE,
    performance_rating FLOAT DEFAULT 3.0,   -- 0-5 stars
    total_orders INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### **7. Documents Table**
```sql
CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    filename VARCHAR NOT NULL,
    file_path VARCHAR UNIQUE,
    file_type VARCHAR,                      -- pdf, csv, jpeg, png, xlsx
    upload_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    uploaded_by INTEGER FOREIGN KEY,
    processing_status VARCHAR,               -- pending, processing, completed, failed
    extracted_data JSON,                    -- Extracted fields from OCR
    is_duplicate BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### **8. AuditLog Table**
```sql
CREATE TABLE audit_logs (
    id INTEGER PRIMARY KEY,
    user_id INTEGER FOREIGN KEY,
    action VARCHAR,                         -- CREATE, UPDATE, DELETE, APPROVE
    entity_type VARCHAR,                    -- Transaction, Student, Vendor
    entity_id INTEGER,
    old_values JSON,                        -- Before values
    new_values JSON,                        -- After values
    description TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    ip_address VARCHAR,
    user_agent TEXT
);
```

#### **9. ChatMessages Table**
```sql
CREATE TABLE chat_messages (
    id INTEGER PRIMARY KEY,
    user_id INTEGER FOREIGN KEY,
    user_message TEXT NOT NULL,
    bot_response TEXT NOT NULL,
    intent VARCHAR,                         -- Query, Mutation, Report, Navigation
    confidence FLOAT,                       -- 0-1
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### **10. DocumentEmbeddings Table**
```sql
CREATE TABLE document_embeddings (
    id INTEGER PRIMARY KEY,
    document_id INTEGER FOREIGN KEY,
    embedding BLOB,                        -- Vector embedding (binary)
    chunk_text TEXT,                       -- Text chunk for retrieval
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 🔌 API Endpoints

### **Authentication Endpoints**
```
POST   /api/auth/register          # Register new user
POST   /api/auth/login             # Login with email/password
POST   /api/auth/verify            # Verify JWT token
POST   /api/auth/logout            # Logout user
GET    /api/auth/me                # Get current user profile
```

### **Chat/Chatbot Endpoints**
```
POST   /api/chat/message           # Send message to chatbot
GET    /api/chat/history           # Get chat conversation history
POST   /api/chat/command           # Execute NLP command
```

### **Document Processing Endpoints**
```
POST   /api/documents/upload       # Upload document file
GET    /api/documents              # List uploaded documents
POST   /api/documents/analyze      # Process document (OCR/CSV)
POST   /api/documents/sync         # Sync extracted data to DB
GET    /api/documents/{id}         # Get document details
```

### **Transaction Endpoints**
```
GET    /api/transactions           # List all transactions
POST   /api/transactions           # Create new transaction
GET    /api/transactions/{id}      # Get transaction details
PUT    /api/transactions/{id}      # Update transaction
DELETE /api/transactions/{id}      # Delete transaction
POST   /api/transactions/{id}/approve  # Approve transaction
```

### **Financial Endpoints**
```
GET    /api/financial/gst          # Get GST breakdown
GET    /api/financial/forecast     # Get spending forecast
GET    /api/financial/summary      # Get financial summary
GET    /api/financial/budget       # Get budget status by department
```

### **Procurement Endpoints**
```
GET    /api/procurement            # List procurement requests
POST   /api/procurement/request    # Create new request
GET    /api/procurement/{id}       # Get request details
PUT    /api/procurement/{id}       # Update request
POST   /api/procurement/{id}/approve  # Approve request
```

### **Reports Endpoints**
```
GET    /api/reports/fee            # Fee collection report
GET    /api/reports/budget         # Budget utilization report
GET    /api/reports/gst            # GST detailed report
GET    /api/reports/audit          # Audit trail report
GET    /api/reports/fraud          # Fraud risk report
GET    /api/reports/procurement    # Procurement summary report
GET    /api/reports/{type}/export?format=csv  # Export in format
```

### **Dashboard Endpoints**
```
GET    /api/dashboard/summary      # Overview KPIs
GET    /api/dashboard/stats        # Detailed statistics
GET    /api/dashboard/trends       # Spending trends
GET    /api/dashboard/alerts       # Active alerts
```

### **Audit Endpoints**
```
GET    /api/audit                  # Get audit trail
GET    /api/audit/{id}             # Get specific audit entry
GET    /api/audit/report/summary   # Audit summary report
GET    /api/audit/export/csv       # Export audit as CSV
```

### **Vendor Endpoints**
```
GET    /api/vendors                # List all vendors
GET    /api/vendors/{id}           # Get vendor details
POST   /api/vendors                # Create vendor
PUT    /api/vendors/{id}           # Update vendor
GET    /api/vendors/{id}/performance  # Get vendor performance
```

### **Health/Status Endpoint**
```
GET    /api/health                 # System health check
```

---

## 🚀 Installation & Setup

### **Prerequisites**
- Python 3.9 or higher
- pip (Python package manager)
- Git (optional, for version control)

### **Step 1: Clone or Download Project**
```bash
cd "c:\Users\THIRUVENGADAM\Documents\Mini Project\erp"
```

### **Step 2: Create Virtual Environment**
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### **Step 3: Install Dependencies**
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install fastapi uvicorn sqlalchemy pydantic python-multipart bcrypt pyjwt pillow pdf2image pytesseract groq faiss-cpu scikit-learn numpy pandas
```

### **Step 4: Install Tesseract (for OCR)**
- **Windows**: Download from https://github.com/UB-OSG/tesseract/wiki
- **Linux**: `sudo apt-get install tesseract-ocr`
- **Mac**: `brew install tesseract`

### **Step 5: Initialize Database**
```bash
cd backend
python seed.py      # Create demo data
python verify_system.py  # Verify setup
```

---

## ▶️ How to Run

### **Option 1: Quick Start (Recommended)**
```bash
python quickstart.py
```

### **Option 2: Manual Start**
```bash
cd backend
python main.py
```

### **Step 3: Access Application**
- **Frontend**: Open browser → `http://localhost:8000`
- **API Docs**: `http://localhost:8000/docs` (Swagger UI)
- **API Alternate**: `http://localhost:8000/redoc` (ReDoc)

### **Default Test Credentials**
| Role | Email | Password |
|------|-------|----------|
| Admin | admin@audix.edu | admin123 |
| Finance Officer | finance@audix.edu | finance123 |
| Auditor | auditor@audix.edu | auditor123 |
| Student | student@audix.edu | student123 |

---

## 🔍 Key Components Explained

### **1. NLP Engine (`backend/agents/nlp_engine.py`)**
**Purpose**: Understand user intent from natural language

**Process**:
1. Receive user message (e.g., "Show unpaid students")
2. Identify intent: Query, Mutation, Report, or Navigation
3. Extract entities: Student name, department, amount, etc.
4. Route to appropriate agent

**Supported Intents**:
- **Query**: "Show me...", "Get...", "List..." → Retrieval Agent
- **Mutation**: "Mark...", "Update...", "Approve..." → Data Manipulator
- **Report**: "Generate...", "Export..." → Report Generator
- **Navigation**: "Go to...", "Open..." → Page Router

### **2. DynamicData Manipulator (`backend/agents/data_manipulator.py`)**
**Purpose**: Execute database changes safely

**Features**:
- Create transactions with auto-ID generation
- Update fee amounts with conflict detection
- Check RBAC before execution
- Log all changes to audit table

**Example Flow**:
```
User: "Mark fee paid for STU24CS2001"
  ↓
NLP Engine extracts: student_id = STU24CS2001, action = mark_paid
  ↓
Data Manipulator finds student in DB
  ↓
Creates payment transaction
  ↓
Logs to AuditLog table
  ↓
Returns success response to frontend
```

### **3. RAG System (`backend/rag.py`)**
**Purpose**: Retrieve relevant knowledge for AI responses

**How It Works**:
1. On startup, seeds knowledge base with system documentation
2. Converts documents to embeddings using FAISS
3. When chatbot gets query, retrieves top-K relevant chunks
4. Injects into LLM prompt for contextual responses

**Knowledge Base Includes**:
- FAQ about fee payments
- Vendor information
- Policy rules
- Budget guidelines
- Transaction categories

### **4. Financial Engine (`backend/engines/financial_engine.py`)**
**Purpose**: Calculate taxes and financial metrics

**Calculations**:
```python
# GST Calculation
if vendor.state == user.state:
    cgst = base_amount * 0.09
    sgst = base_amount * 0.09
    total = base_amount + cgst + sgst
else:
    igst = base_amount * 0.18
    total = base_amount + igst

# Budget Tracking
available = department.budget - department.spent
```

### **5. ML Forecasting (`backend/ml_forecast.py`)**
**Purpose**: Predict future spending trends

**Methods**:
- **Simple Moving Average**: Average of last 3 months
- **Exponential Smoothing**: Recent data weighted higher
- **Linear Regression**: Trend line fit
- **ARIMA**: Time series modeling

**Output**:
- Next 3 months forecast
- Confidence interval
- Risk level

### **6. Audit Logger (`backend/audit_logger.py`)**
**Purpose**: Track all system actions for compliance

**Logged Events**:
- User login/logout
- Transaction creation/approval
- Student fee updates
- Document uploads
- Report generation

**Log Entry**:
```json
{
    "user_id": 1,
    "action": "UPDATE",
    "entity_type": "Transaction",
    "entity_id": 123,
    "old_values": {"status": "pending"},
    "new_values": {"status": "approved"},
    "timestamp": "2025-03-15T10:30:00Z"
}
```

### **7. Document Processor (`backend/document_pipeline/processor.py`)**
**Purpose**: Extract data from various file formats

**Supported Formats**:
- **PDF**: Page detection + OCR on each page
- **Images** (JPEG/PNG): Direct OCR using Tesseract
- **CSV**: Column-header detection + validation
- **Excel**: Sheet parsing + format detection

**Process**:
```
File Upload
  ↓
Format Detection
  ↓
PDF → Tesseract OCR → Text Extraction
CSV → Row Parsing → Validation
  ↓
Field Mapping (match to DB columns)
  ↓
Duplicate Check
  ↓
Audit Log Entry
  ↓
Store in Uploads Folder
```

---

## 🔄 System Workflows

### **Workflow 1: Fee Payment Processing**
```
1. Student Fee Payment → Document Upload (slip/image)
2. Document Processor → OCR extraction
3. Validation → Check for duplicates, missing fields
4. Create FeeRecord → Update paid_amount
5. Update Student.due_amount
6. Audit Log → Record change
7. Email Notification → Payment confirmation
8. Dashboard Update → Refresh student fee status
```

### **Workflow 2: Financial Reporting**
```
1. User Request → "Generate fee report in Excel"
2. NLP Engine → Identify intent: Report, type: Fee
3. Report Router → Query fee_records table
4. Data Aggregation → Group by semester, calculate totals
5. Tax Calculation → Apply GST if applicable
6. Format Output → Convert to Excel with styling
7. Download → User receives .xlsx file
8. Audit Log → Record report generation
```

### **Workflow 3: Fraud Detection**
```
1. New Transaction Created → $600,000
2. Fraud Detection Engine → Run checks
3. Amount Check → > ₹500,000 threshold? YES
4. Flag & Alert → is_flagged = TRUE, reason noted
5. Notification → Email to auditor/admin
6. Approval Workflow → Requires committee sign-off
7. Update Status → Only approve after verification
8. Audit Trail → Full history maintained
```

### **Workflow 4: Chatbot Query Processing**
```
1. User → "Show me unpaid students in CSE"
2. WebSocket → Message received at /api/chat/message
3. NLP Pipeline:
   a. Tokenize → Split into words
   b. Intent Detection → "Query" type
   c. Entity Extraction → department: CSE, status: unpaid
4. RAG Retrieval → Get context about CSE budget
5. Query Builder → SELECT * FROM students WHERE dept_id=2 AND unpaid=TRUE
6. LLM Generation → Format response with context
7. Response → Return to frontend with data
8. Chat Log → Save to chat_messages table
```

### **Workflow 5: Vendor Procurement**
```
1. Department Head → Request: 10 laptops from Dell
2. Create ProcurementRequest → Auto-assign ID
3. Price Calculation:
   - Base: ₹50,000 × 10 = ₹500,000
   - IGST (18%): ₹90,000
   - Total: ₹590,000
4. Budget Check → Available budget? YES
5. Fraud Check → Send to approval if > ₹500,000? NO (below)
6. Vendor Check → Dell verified? YES
7. Status: Approved → Vendor notification
8. Deduct from Budget → dept.spent += 590,000
9. Audit Log → Procurement created
```

---

## 📚 Documentation Files

The project includes comprehensive documentation:

| File | Purpose |
|------|---------|
| [API_REFERENCE.md](API_REFERENCE.md) | Complete API endpoint documentation |
| [SETUP_GUIDE.md](SETUP_GUIDE.md) | Step-by-step installation guide |
| [CHATBOT_GUIDE.md](CHATBOT_GUIDE.md) | Chatbot commands and examples |
| [NLP_FEATURES.md](NLP_FEATURES.md) | NLP capabilities and commands |
| [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md) | Development environment setup |
| [TESTING_GUIDE.md](TESTING_GUIDE.md) | Testing procedures and test cases |
| [LOGIN_CREDENTIALS.md](LOGIN_CREDENTIALS.md) | Test user accounts and roles |

---

## 🎯 Quick Links

- **Main API Entry**: `backend/main.py`
- **Database Models**: `backend/models.py`
- **Authentication**: `backend/auth.py`
- **API Routers**: `backend/routers/`
- **AI Agents**: `backend/agents/`
- **Frontend Root**: `frontend/index.html`
- **Database File**: `backend/audix.db` (auto-created)

---

## 🤝 Contributing

To add new features:
1. Create new endpoint in appropriate router file
2. Add SQLAlchemy model to `models.py` if needed
3. Update audit logging in `audit_logger.py`
4. Add corresponding frontend page if UI needed
5. Document in API_REFERENCE.md

---

## 📄 License & Credits

**Project**: Audix ERP v2.0.0
**Event**: PS16 VIT Hackathon 2026
**Institution**: VIT Vellore
**Created**: March 2025

---

## ❓ Troubleshooting

### **Cannot connect to database**
```
Solution: Ensure backend/audix.db is writable
Run: python seed.py to reinitialize
```

### **OCR not working**
```
Solution: Install Tesseract OCR from official website
Windows: Run installer, add to PATH
Linux: sudo apt install tesseract-ocr
```

### **API endpoints return 401 Unauthorized**
```
Solution: Login first to get JWT token
Token stored in browser localStorage
Verify token hasn't expired (24-hour expiry)
```

### **Frontend shows blank page**
```
Solution: Check browser console for errors
Verify backend server is running (http://localhost:8000)
Clear browser cache (Ctrl+Shift+Delete)
```

---

**For more detailed information, refer to specific documentation files or contact the development team.**

