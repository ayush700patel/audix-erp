# Frontend Enhancement Guide - AUDIX ERP Professional UI

## Overview
This guide provides step-by-step instructions to enhance the frontend UI from glassmorphism demo style to a professional, corporate-grade interface with all advanced features implemented.

---

## 1. Dashboard Enhancements (`frontend/dashboard.html`)

### Current Issues
- Department filter doesn't affect displayed data
- Spending forecast not shown
- No department-specific metrics

### Enhancement 1.1: Department Selector
```html
<!-- Add to dashboard header -->
<div class="filter-section">
    <label>Select Department:</label>
    <select id="departmentFilter" class="form-control">
        <option value="">All Departments</option>
        <option value="CSE">Computer Science</option>
        <option value="ECE">Electronics & Communication</option>
        <option value="ME">Mechanical Engineering</option>
        <option value="CE">Civil Engineering</option>
        <option value="IT">Information Technology</option>
        <option value="ADMIN">Administration</option>
        <option value="FINANCE">Finance</option>
        <option value="HR">Human Resources</option>
    </select>
</div>
```

### Enhancement 1.2: Add JavaScript to Filter Data
```javascript
document.getElementById('departmentFilter').addEventListener('change', async (e) => {
    const dept = e.target.value;
    
    // Fetch department-specific forecast
    if (dept) {
        const response = await fetch(`/api/dashboard/forecast?dept_code=${dept}`, {
            headers: {'Authorization': `Bearer ${localStorage.getItem('audix_token')}`}
        });
        const forecast = await response.json();
        updateForecastChart(forecast);
    }
    
    // Fetch department budget status
    const budgetResponse = await fetch(`/api/financial/budget-status?dept=${dept}`, {
        headers: {'Authorization': `Bearer ${localStorage.getItem('audix_token')}`}
    });
    const budget = await budgetResponse.json();
    updateBudgetMetrics(budget);
});
```

### Enhancement 1.3: Add Spending Forecast Card
```html
<div class="metric-card forecast-card">
    <h3>📈 Spend Forecast (3 Months)</h3>
    <canvas id="forecastChart"></canvas>
    <div class="forecast-metrics">
        <p>Next Month Predicted: <strong id="nextMonthForecast">₹0</strong></p>
        <p>Confidence Level: <strong id="confidenceLevel">0%</strong></p>
        <p>Risk Level: <span id="riskLevel" class="badge">Unknown</span></p>
    </div>
    <div class="recommendations">
        <h4>Recommendations:</h4>
        <ul id="forecastRecs"></ul>
    </div>
</div>
```

---

## 2. Audit Page Enhancements (`frontend/audit.html`)

### Current Issues
- No action details viewing
- Audit report doesn't auto-navigate to Reports
- Limited filtering options

### Enhancement 2.1: Add Action Details Modal
```html
<!-- Add to audit.html -->
<div id="actionDetailModal" class="modal">
    <div class="modal-content">
        <span class="close">&times;</span>
        <h2>📋 Action Details</h2>
        
        <div class="detail-section">
            <h4>User & Timestamp</h4>
            <p>User: <strong id="detailUser"></strong> (<span id="detailRole"></span>)</p>
            <p>Time: <strong id="detailTime"></strong></p>
            <p>IP Address: <strong id="detailIP"></strong></p>
        </div>
        
        <div class="detail-section">
            <h4>Action Details</h4>
            <p>Action: <strong id="detailAction"></strong></p>
            <p>Entity Type: <strong id="detailEntityType"></strong></p>
            <p>Entity ID: <strong id="detailEntityID"></strong></p>
        </div>
        
        <div class="detail-section">
            <h4>Changes Made</h4>
            <p>Old Value: <code id="detailOldValue"></code></p>
            <p>New Value: <code id="detailNewValue"></code></p>
        </div>
        
        <div class="detail-section" id="reasonSection" style="display:none;">
            <h4>Reason</h4>
            <p id="detailReason"></p>
        </div>
        
        <div class="detail-section" id="descriptionSection" style="display:none;">
            <h4>Description</h4>
            <p id="detailDescription"></p>
        </div>
        
        <button class="btn" id="exportAuditAction">📥 Export Action</button>
    </div>
</div>
```

### Enhancement 2.2: Add View Button to Audit Table
```javascript
// In audit table rendering
function createAuditTableRow(auditLog) {
    return `
        <tr class="audit-row" data-audit-id="${auditLog.id}">
            <td>${getActionIcon(auditLog.action)} ${auditLog.action}</td>
            <td>${auditLog.entity_type} #${auditLog.entity_id}</td>
            <td>${auditLog.user_name}</td>
            <td>${new Date(auditLog.timestamp).toLocaleString()}</td>
            <td>
                <button class="btn-small view-btn" onclick="viewAuditDetail(${auditLog.id})">
                    👁️ View
                </button>
                <button class="btn-small copy-btn" onclick="copyToClipboard('${auditLog.description}')">
                    📋 Copy
                </button>
            </td>
        </tr>
    `;
}

function getActionIcon(action) {
    const icons = {
        'create': '➕',
        'update': '✏️',
        'delete': '🗑️',
        'approve': '✅',
        'reject': '❌',
        'flag': '🚩',
        'view': '👁️',
        'sync': '🔄',
        'export': '📊',
    };
    return icons[action] || '📝';
}

async function viewAuditDetail(auditId) {
    const response = await fetch(`/api/audit/${auditId}`, {
        headers: {'Authorization': `Bearer ${localStorage.getItem('audix_token')}`}
    });
    const detail = await response.json();
    
    // Populate modal
    document.getElementById('detailUser').textContent = detail.user_name;
    document.getElementById('detailRole').textContent = detail.user_role;
    document.getElementById('detailTime').textContent = new Date(detail.timestamp).toLocaleString();
    document.getElementById('detailIP').textContent = detail.ip_address || 'N/A';
    document.getElementById('detailAction').textContent = detail.action;
    document.getElementById('detailEntityType').textContent = detail.entity_type;
    document.getElementById('detailEntityID').textContent = detail.entity_id || 'N/A';
    document.getElementById('detailOldValue').textContent = detail.old_value || 'N/A';
    document.getElementById('detailNewValue').textContent = detail.new_value || 'N/A';
    
    if (detail.reason) {
        document.getElementById('detailReason').textContent = detail.reason;
        document.getElementById('reasonSection').style.display = 'block';
    }
    
    if (detail.description) {
        document.getElementById('detailDescription').textContent = detail.description;
        document.getElementById('descriptionSection').style.display = 'block';
    }
    
    // Show modal
    document.getElementById('actionDetailModal').style.display = 'block';
}
```

### Enhancement 2.3: Add Generate Audit Report Button
```html
<!-- Add to audit.html header -->
<div class="audit-actions">
    <button class="btn btn-primary" id="generateAuditReportBtn">
        📑 Generate Audit Report
    </button>
    <button class="btn btn-secondary" id="exportAuditCSVBtn">
        📥 Export as CSV
    </button>
</div>
```

```javascript
document.getElementById('generateAuditReportBtn').addEventListener('click', async () => {
    // Generate audit report
    const response = await fetch('/api/audit/report/summary?days=30', {
        headers: {'Authorization': `Bearer ${localStorage.getItem('audix_token')}`}
    });
    const report = await response.json();
    
    // Store report in session storage
    sessionStorage.setItem('auditReport', JSON.stringify(report));
    
    // Navigate to reports page
    window.location.href = 'reports.html?type=audit_summary';
});
```

---

## 3. Reports Page Enhancements (`frontend/reports.html`)

### Current Issues
- Limited export format options
- Department filter not applied
- No format selector

### Enhancement 3.1: Add Format Selector
```html
<!-- Add to report generation section -->
<div class="format-section">
    <h3>📥 Output Format</h3>
    <div class="format-buttons">
        <button class="format-btn active" data-format="pdf">📄 PDF</button>
        <button class="format-btn" data-format="csv">📊 CSV</button>
        <button class="format-btn" data-format="xlsx">📈 Excel</button>
        <button class="format-btn" data-format="json">💾 JSON</button>
    </div>
</div>

<div id="formatPreview">
    <h4>📋 Preview</h4>
    <div id="previewContainer"></div>
    <button class="btn btn-primary" id="downloadBtn">download</button>
</div>
```

### Enhancement 3.2: Implement Multi-Format Export
```javascript
class ReportExporter {
    static async exportReport(reportType, format, filters = {}) {
        const response = await fetch(`/api/reports/generate`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('audix_token')}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                report_type: reportType,
                output_format: format,
                filters: filters
            })
        });
        
        const data = await response.json();
        
        switch(format) {
            case 'pdf':
                this.downloadPDF(data.content, `${reportType}.pdf`);
                break;
            case 'csv':
                this.downloadCSV(data.content, `${reportType}.csv`);
                break;
            case 'xlsx':
                this.downloadExcel(data.content, `${reportType}.xlsx`);
                break;
            case 'json':
                this.downloadJSON(data.content, `${reportType}.json`);
                break;
        }
    }
    
    static downloadCSV(content, filename) {
        const blob = new Blob([content], { type: 'text/csv;charset=utf-8;' });
        this.downloadBlob(blob, filename);
    }
    
    static downloadJSON(content, filename) {
        const blob = new Blob([JSON.stringify(content, null, 2)], { type: 'application/json' });
        this.downloadBlob(blob, filename);
    }
    
    static downloadBlob(blob, filename) {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        link.click();
        URL.revokeObjectURL(url);
    }
}

// Add event listeners
document.querySelectorAll('.format-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        document.querySelectorAll('.format-btn').forEach(b => b.classList.remove('active'));
        e.target.classList.add('active');
        currentFormat = e.target.dataset.format;
        updatePreview();
    });
});

document.getElementById('downloadBtn').addEventListener('click', () => {
    ReportExporter.exportReport(currentReportType, currentFormat, currentFilters);
});
```

---

## 4. Documents Page Enhancements (`frontend/documents.html`)

### Current Issues
- Files stored on filesystem instead of database
- No database-backed extraction
- No natural language modification capability

### Enhancement 4.1: Database-Backed Document Storage
```javascript
async function uploadDocument(file) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('auto_sync', true);
    
    const response = await fetch('/api/documents/upload', {
        method: 'POST',
        headers: {'Authorization': `Bearer ${localStorage.getItem('audix_token')}`},
        body: formData
    });
    
    const document = await response.json();
    
    // Show extracted data
    displayExtractedData(document);
}

function displayExtractedData(document) {
    const extractedDataHTML = `
        <div class="extracted-data">
            <h3>📋 Extracted Data</h3>
            <div class="data-fields">
                <div class="field">
                    <label>Student ID:</label>
                    <input type="text" id="studentId" value="${document.student_id_extracted || ''}">
                </div>
                <div class="field">
                    <label>Amount:</label>
                    <input type="number" id="amount" value="${document.amount_extracted || 0}">
                </div>
                <div class="field">
                    <label>Date:</label>
                    <input type="date" id="date" value="${document.date_extracted || ''}">
                </div>
                <div class="field">
                    <label>Transaction ID:</label>
                    <input type="text" id="transactionId" value="${document.transaction_id_extracted || ''}">
                </div>
            </div>
            
            <div class="action-buttons">
                <button class="btn" onclick="modifyExtractedData(${document.id})">
                    ✏️ Modify via Natural Language
                </button>
                <button class="btn" onclick="syncToDatabase(${document.id})">
                    🔄 Sync to Database
                </button>
                <button class="btn btn-danger" onclick="deleteDocument(${document.id})">
                    🗑️ Delete
                </button>
            </div>
        </div>
    `;
    
    document.getElementById('extractedDataContainer').innerHTML = extractedDataHTML;
}
```

### Enhancement 4.2: Natural Language Document Modification
```javascript
async function modifyExtractedData(documentId) {
    const modal = document.getElementById('nlpModifyModal');
    modal.style.display = 'block';
    
    document.getElementById('nlpModifyBtn').onclick = async () => {
        const nlpCommand = document.getElementById('nlpModifyInput').value;
        
        if (!nlpCommand.trim()) return;
        
        // Send to chatbot for understanding
        const chatResponse = await fetch('/api/chat/', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('audix_token')}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: `Document #${documentId}: ${nlpCommand}`,
                session_id: 'document_modification'
            })
        });
        
        const result = await chatResponse.json();
        
        // Apply modifications
        if (result.data && result.data.modifications) {
            for (const [field, value] of Object.entries(result.data.modifications)) {
                document.getElementById(field).value = value;
            }
        }
        
        showNotification(result.response, 'success');
        modal.style.display = 'none';
    };
}

async function syncToDatabase(documentId) {
    const data = {
        student_id: document.getElementById('studentId').value,
        amount: parseFloat(document.getElementById('amount').value),
        date: document.getElementById('date').value,
        transaction_id: document.getElementById('transactionId').value
    };
    
    const response = await fetch(`/api/documents/${documentId}/sync`, {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${localStorage.getItem('audix_token')}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
    });
    
    if (response.ok) {
        showNotification('✅ Document synced to database', 'success');
    }
}
```

---

## 5. Procurement Page Enhancements (`frontend/procurement.html`)

### Current Issues
- No vendor showcase with filtering
- No AI recommendations
- No role-based restrictions
- Limited vendor information

### Enhancement 5.1: Vendor Showcase Section
```html
<!-- Add to procurement.html top section -->
<div class="vendor-showcase">
    <h2>🏢 Vendor Marketplace</h2>
    
    <div class="vendor-filters">
        <input type="text" id="vendorSearch" placeholder="Search vendors...">
        <select id="categoryFilter">
            <option value="">All Categories</option>
            <option value="IT Equipment">IT Equipment</option>
            <option value="Office Supplies">Office Supplies</option>
            <option value="Electronics">Electronics</option>
            <option value="Furniture">Furniture</option>
            <option value="Printing">Printing</option>
            <option value="Maintenance">Maintenance</option>
            <option value="Catering">Catering</option>
            <option value="Logistics">Logistics</option>
            <option value="Professional Services">Professional Services</option>
        </select>
        <select id="ratingFilter">
            <option value="">All Ratings</option>
            <option value="4.5">⭐ 4.5+</option>
            <option value="4.0">⭐ 4.0+</option>
            <option value="3.5">⭐ 3.5+</option>
        </select>
    </div>
    
    <div class="vendor-grid" id="vendorGrid"></div>
</div>
```

### Enhancement 5.2: Vendor Card Component
```javascript
function createVendorCard(vendor) {
    return `
        <div class="vendor-card">
            <div class="vendor-header">
                <h3>${vendor.name}</h3>
                <span class="badge badge-${vendor.is_verified ? 'success' : 'warning'}">
                    ${vendor.is_verified ? '✅ Verified' : '⚠️ Pending'}
                </span>
            </div>
            
            <div class="vendor-info">
                <p><strong>Category:</strong> ${vendor.category}</p>
                <p><strong>Rating:</strong> ⭐${vendor.rating.toFixed(1)}</p>
                <p><strong>GSTIN:</strong> ${vendor.gstin || 'N/A'}</p>
                <p><strong>Contact:</strong> ${vendor.contact_email}</p>
                <p><strong>Phone:</strong> ${vendor.contact_phone}</p>
            </div>
            
            <div class="vendor-stats">
                <div class="stat">
                    <span class="label">Total Transactions</span>
                    <span class="value">${vendor.transaction_count}</span>
                </div>
                <div class="stat">
                    <span class="label">Total Paid</span>
                    <span class="value">₹${(vendor.total_payments / 100000).toFixed(1)}L</span>
                </div>
            </div>
            
            <button class="btn btn-primary" onclick="selectVendor(${vendor.id}, '${vendor.name}')">
                ✓ Select Vendor
            </button>
        </div>
    `;
}

async function loadVendors() {
    const category = document.getElementById('categoryFilter').value;
    const query = document.getElementById('vendorSearch').value;
    
    const params = new URLSearchParams();
    if (category) params.append('category', category);
    if (query) params.append('search', query);
    
    const response = await fetch(`/api/vendors/?${params}`, {
        headers: {'Authorization': `Bearer ${localStorage.getItem('audix_token')}`}
    });
    
    const vendors = await response.json();
    
    const html = vendors.map(v => createVendorCard(v)).join('');
    document.getElementById('vendorGrid').innerHTML = html;
}

document.getElementById('categoryFilter').addEventListener('change', loadVendors);
document.getElementById('vendorSearch').addEventListener('input', loadVendors);
```

### Enhancement 5.3: Ask Vendor Recommendations
```html
<!-- Add to procurement page -->
<div class="supplier-recommendation">
    <h2>🤖 AI Vendor Recommendations</h2>
    <div class="recommendation-section">
        <input type="text" id="productInput" placeholder="What do you need? (e.g., '50 laptops', 'office furniture')">
        <button class="btn btn-primary" onclick="getRecommendations()">Get Recommendations</button>
    </div>
    <div id="recommendationResults"></div>
</div>
```

```javascript
async function getRecommendations() {
    const product = document.getElementById('productInput').value;
    
    const chatResponse = await fetch('/api/chat/', {
        method: 'POST',
        headers: {
            'Authorization': `Bearer ${localStorage.getItem('audix_token')}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            message: `Suggest vendors for: ${product}`,
            session_id: 'vendor_recommendations'
        })
    });
    
    const result = await chatResponse.json();
    document.getElementById('recommendationResults').innerHTML = `<div>${result.response}</div>`;
}
```

### Enhancement 5.4: Role-Based Restrictions
```javascript
async function checkProcurementAccess() {
    const response = await fetch('/api/auth/me', {
        headers: {'Authorization': `Bearer ${localStorage.getItem('audix_token')}`}
    });
    
    const user = await response.json();
    
    if (user.role === 'finance_officer' || user.role === 'admin') {
        document.getElementById('createPRBtn').style.display = 'block';
    }
    
    if (user.role === 'head' || user.role === 'admin') {
        document.getElementById('approvePRBtn').style.display = 'block';
    }
    
    if (user.role === 'auditor') {
        document.getElementById('createPRBtn').style.display = 'none';
        document.getElementById('approvePRBtn').style.display = 'none';
        document.getElementById('viewOnlyMsg').style.display = 'block';
    }
}

// Call on page load
document.addEventListener('DOMContentLoaded', checkProcurementAccess);
```

---

## 6. Professional CSS Improvements (`frontend/styles/main.css`)

```css
/* Modern color scheme */
:root {
    --primary: #2563eb;
    --secondary: #64748b;
    --success: #10b981;
    --warning: #f59e0b;
    --danger: #ef4444;
    --light: #f8fafc;
    --dark: #1e293b;
    --border: #e2e8f0;
    --shadow: 0 2px 8px rgba(0,0,0,0.1);
    --shadow-lg: 0 10px 25px rgba(0,0,0,0.1);
}

/* Remove glassmorphism, use flat design */
.card {
    background: white;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 24px;
    box-shadow: var(--shadow);
    transition: all 0.3s ease;
}

.card:hover {
    box-shadow: var(--shadow-lg);
    transform: translateY(-2px);
}

/* Better typography */
h1, h2, h3 {
    font-weight: 600;
    color: var(--dark);
}

/* Professional buttons */
.btn {
    padding: 10px 20px;
    border: none;
    border-radius: 6px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.2s ease;
}

.btn-primary {
    background: var(--primary);
    color: white;
}

.btn-primary:hover {
    background: #1d4ed8;
    transform: scale(1.02);
}

.btn-secondary {
    background: var(--secondary);
    color: white;
}

/* Dark mode */
@media (prefers-color-scheme: dark) {
    :root {
        --light: #1e293b;
        --dark: #f8fafc;
    }
    
    body {
        background: #0f172a;
        color: var(--dark);
    }
    
    .card {
        background: #1e293b;
        border-color: #334155;
    }
}

/* Responsive tables */
table {
    width: 100%;
    border-collapse: collapse;
}

th {
    background: var(--light);
    padding: 12px;
    text-align: left;
    font-weight: 600;
    color: var(--secondary);
    border-bottom: 2px solid var(--border);
}

td {
    padding: 12px;
    border-bottom: 1px solid var(--border);
}

/* Modal styling */
.modal {
    display: none;
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(0, 0, 0, 0.5);
    z-index: 1000;
}

.modal-content {
    background: white;
    margin: 10% auto;
    padding: 24px;
    border-radius: 8px;
    width: 90%;
    max-width: 600px;
    box-shadow: var(--shadow-lg);
}

/* Professional vendor cards */
.vendor-card {
    background: white;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    transition: all 0.3s ease;
}

.vendor-card:hover {
    box-shadow: var(--shadow-lg);
    transform: translateY(-4px);
}

/* Grid layout for mobile responsiveness */
@media (max-width: 768px) {
    .vendor-grid {
        grid-template-columns: 1fr;
    }
    
    .modal-content {
        width: 95%;
        margin: 50% auto;
    }
}
```

---

## 7. Testing Checklist

### NLP Command Testing
- [ ] "Add 500 to due amount for unpaid students" - Updates all unpaid students
- [ ] "Mark fee paid for STU24CS2001" - Marks specific student
- [ ] "Generate GST report in Excel" - Exports correctly
- [ ] "Show vendors in IT Equipment category" - Filters correctly

### Audit Log Testing
- [ ] View audit details modal opens correctly
- [ ] Old/new values displayed correctly
- [ ] Generate report navigates to Reports page
- [ ] Export as CSV works

### Report Generation Testing
- [ ] Department filter works
- [ ] All export formats available (PDF, CSV, Excel, JSON)
- [ ] Preview updates when format changes

### Document Management Testing
- [ ] Upload stores in database
- [ ] Extract data displays correctly
- [ ] Natural language modification recognizes commands
- [ ] Sync button saves to database

### Procurement Testing
- [ ] 30+ vendors display correctly
- [ ] Category filtering works
- [ ] Rating filter works
- [ ] Vendor recommendations work
- [ ] Role-based buttons visible/hidden correctly

---

## 8. CSS Framework Integration (Optional)

If you want more advanced UI, consider adding:
```html
<!-- Add to frontend header -->
<!-- Bootstrap 5 -->
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">

<!-- For charts -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<!-- For data tables -->
<script src="https://cdn.datatables.net/1.13.6/js/jquery.dataTables.min.js"></script>
```

---

## 9. Deployment Considerations

- [ ] Enable CORS for production domains
- [ ] Set secure cookies for JWT tokens
- [ ] Enable HTTPS in production
- [ ] Add rate limiting to API endpoints
- [ ] Implement request validation
- [ ] Add logging and monitoring
- [ ] Set up automated backups

---

This guide provides all the technical details needed to implement the enhanced UI with professional styling, advanced features, and full functionality.
