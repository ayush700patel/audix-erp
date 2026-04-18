# AUDIX ERP — AI Chatbot Complete Usage Guide

**Learn how to interact with Audix's intelligent chatbot for financial queries, transactions, and reporting.**

---

## 🎯 Chatbot Overview

The Audix Chatbot uses **multi-agent AI** to understand natural language queries and execute database operations in real-time. 

**Key Capabilities**:
- ✅ Query data (unpaid students, transactions, budget status)
- ✅ Perform actions (mark paid, approve, create transactions)
- ✅ Generate reports (CSV/Excel with tax breakdowns)
- ✅ Tax calculations (automatic CGST/SGST/IGST)
- ✅ Policy compliance checking
- ✅ Fraud flagging and alerts

---

## 📖 How It Works

### Intent Classification Flow

```
Your Query
    ↓
[Pattern Matching] → Detect intent
    ↓
[Specialized Agent] → Process query
    ↓
[Database Operation] → Execute mutation/query
    ↓
[Formatted Response] → Return results with actions
```

### Supported Intents

| Intent | Keywords | Agent | Response Type |
|--------|----------|-------|---------------|
| **Unpaid Students** | "unpaid", "defaulter", "outstanding" | Retriever | Table + download |
| **Pending Approvals** | "pending", "awaiting", "not approved" | Retriever | List + approve buttons |
| **Recent Transactions** | "last 10", "recent", "transaction history" | Retriever | Table + export |
| **Budget Status** | "budget", "spending", "utilization" | Retriever | Department breakdown |
| **Mark Fee Paid** | "mark fee", "pay fee", "clear fee" | Mutation | Receipt + transaction ID |
| **Generate Report** | "report", "download", "export" | Drafting | Exportable document |
| **Tax Calculation** | "GST", "tax", "calculate" | Verifier | Tax breakdown |
| **Fraud Detection** | "suspicious", "flagged", "anomaly" | Retriever | Risk list |

---

## 🔍 Data Retrieval Queries

### Example 1: Show Unpaid Students

**Input**:
```
"Show unpaid students"
```

**Output**:
```
**Unpaid Students — 8 found** (Total due: ₹4,50,000)

| Student ID | Name | Semester | Due Amount | Status |
|-----------|------|---------|-----------|--------|
| VIT22BCS1001 | Arun Kumar | Spring 2026 | ₹1,00,000 | partial |
| VIT22ECE2003 | Priya Singh | Spring 2026 | ₹1,50,000 | unpaid |
| VIT22MECH45 | Ravi Kumar | Fall 2025 | ₹1,50,000 | unpaid |
...

[Download Report] [Send Reminders]
```

**Actions Available**:
- 📥 Download as CSV/Excel
- 📧 Send email reminders
- 👥 View individual student details

---

### Example 2: Pending Approvals Above Amount

**Input**:
```
"Show pending approvals above ₹1 lakh"
```

**Output**:
```
**Pending Approvals — 3 transactions** (Total: ₹3,50,000)

| Transaction ID | Amount | Type | Date |
|--------------|--------|------|------|
| TXN-ABC12345 | ₹1,50,000 | vendor_payment | 24 Mar |
| TXN-DEF67890 | ₹1,00,000 | procurement | 23 Mar |
| TXN-GHI11111 | ₹1,00,000 | fee_payment | 22 Mar |

[✅ Approve All] [📊 Download List]
```

**Note**: Transactions above ₹5L require Finance Committee approval (auto-flagged).

---

### Example 3: Budget Status for Department

**Input**:
```
"Budget status for CSE"
```

**Output**:
```
**Budget Status by Department**

| Code | Name | Budget | Spent | Remaining | Utilization |
|------|------|--------|-------|-----------|-------------|
| CSE | Computer Science | ₹50,00,000 | ₹42,50,000 | ₹7,50,000 | 85% ⚠️ |
| ECE | Electronics | ₹40,00,000 | ₹32,00,000 | ₹8,00,000 | 80% |
| MECH | Mechanical | ₹35,00,000 | ₹21,00,000 | ₹14,00,000 | 60% |

[📊 Budget Report] [Alert: CSE at 85% threshold]
```

---

### Example 4: Recent Transactions with Tax Details

**Input**:
```
"Show last 10 transactions"
```

**Output**:
```
**Recent Transactions — showing last 10**

| Txn ID | Amount | Base | CGST | SGST | IGST | Total | Status |
|--------|--------|------|------|------|------|-------|--------|
| TXN-ABC12345 | ₹59,000 | ₹50,000 | ₹4,500 | ₹4,500 | ₹0 | ₹59,000 | approved |
| TXN-DEF67890 | ₹100,000 | ₹100,000 | ₹0 | ₹0 | ₹18,000 | ₹118,000 | pending |
...

[📥 Download List] [View Workflow] [SQL Query Executed]
```

**Workflow Steps Shown**:
- SQL: transactions LIMIT 10
- JOIN students
- Format markdown table
- Cache as Report

---

## ✏️ Financial Actions

### Example 5: Mark Fee as Paid

**Input**:
```
"Mark fee paid for VIT22BCS1001 ₹50000"
```

**Processing**:
1. ✅ Find student by ID
2. ✅ Update FeeRecord (paid_amount, due_amount, status)
3. ✅ Create Transaction record
4. ✅ Generate receipt number
5. ✅ Log audit entry

**Output**:
```
✅ **Fee Marked as Paid**

• Student: Arun Kumar (VIT22BCS1001)
• Amount Paid: ₹50,000
• Receipt: REC-20260324-ABC123
• Status: partial
• Transaction: TXN-ABC12345

[📄 Download Receipt]
```

**Behind the Scenes**:
- FeeRecord updated (original: due ₹1,00,000 → now due ₹50,000)
- Transaction created with auto-calculated tax (if applicable)
- Audit log: "mark_fee_paid | Student: VIT22BCS1001 | Amount: 50000"

---

### Example 6: Approve Transaction

**Input**:
```
"Approve transaction TXN-ABC12345"

OR (via button click in chat)
[✅ Approve TXN-ABC12345]
```

**Output**:
```
✅ **Transaction Approved**

• ID: TXN-ABC12345
• Amount: ₹50,000
• Type: fee_payment
• Status: approved → approved (already was)
```

---

### Example 7: Create New Fee Payment Transaction

**Input**:
```
"Create fee payment of ₹75000 for student VIT22BCS2005"
```

**Processing**:
1. Parse student ID
2. Extract amount: ₹75,000
3. Auto-detect tax rate (18% for student fees)
4. Calculate GST (if applicable)
5. Check budget allocation
6. Create transaction record
7. Generate transaction ID

**Output**:
```
✅ **Transaction Created**

• Transaction ID: TXN-XYZ98765
• Amount: ₹75,000 (Base)
• Tax Amount: ₹0 (Student fees GST-exempt)
• **Total**: ₹75,000
• Status: approved
• Workflow: Parser → Tax Check → Budget Verify → Insert → Generate ID
```

---

## 📊 Report Generation

### Example 8: Generate GST Summary Report

**Input**:
```
"Generate GST summary report"

OR

"Create tax report and download as Excel"
```

**Processing**:
1. Query all transactions with `tax_amount > 0`
2. Sum CGST, SGST, IGST separately
3. Group by transaction type
4. Format markdown table
5. Cache report in Database
6. Generate download link

**Output**:
```
**GST Detailed Summary Report**
Generated: 24 Mar 2026 11:30 AM

| Tax Component | Amount |
|-------------|--------|
| Total CGST | ₹1,25,000 |
| Total SGST | ₹1,25,000 |
| Total IGST | ₹45,000 |
| **Grand Total Tax** | **₹2,95,000** |

## Transaction-wise Tax Breakdown
| Txn ID | Type | Base Amount | CGST | SGST | IGST | Total Amount | Date |
|--------|------|-------------|------|------|------|--------------|------|
| TXN-ABC12345 | vendor_payment | ₹50,000 | ₹4,500 | ₹4,500 | ₹0 | ₹59,000 | 24 Mar |
| TXN-DEF67890 | procurement | ₹100,000 | ₹0 | ₹0 | ₹18,000 | ₹118,000 | 23 Mar |
...

[📊 Download CSV] [📗 Download Excel] [📋 View JSON]
```

---

### Example 9: Fee Collection Report by Department

**Input**:
```
"Fee collection report for CSE department"

OR

"Show fee status for CSE as downloadable report"
```

**Output**:
```
# Fee Collection Report
Generated: 24 Mar 2026 11:00 AM
Dept: CSE

| Metric | Value |
|--------|-------|
| Total Records | 15 |
| Total Fees | ₹22,50,000 |
| Collected | ₹15,00,000 |
| Outstanding | ₹7,50,000 |
| Collection Rate | 66.7% |

## Student-wise Breakdown
| Student ID | Name | Semester | Base Fee | CGST | SGST | IGST | Paid | Due | Status |
|-----------|------|---------|----------|------|------|------|------|-----|--------|
| VIT22CSE001 | Arun Kumar | Spring 2026 | ₹1,50,000 | ₹0 | ₹0 | ₹0 | ₹50,000 | ₹1,00,000 | partial |
...

[📊 Download CSV] [📗 Download Excel] [Print]
```

---

## 🛒 Procurement Queries

### Example 10: Create Procurement Request

**Input**:
```
"Raise PR for 50 oscilloscopes costing ₹5 lakhs"

OR

"Buy 20 laptops from approved vendors, budget ₹10 lakhs"
```

**Processing**:
1. Parse quantity: 50 items
2. Parse amount: ₹5,00,000
3. Search for matching vendor
4. Detect category (equipment)
5. Calculate GST (18%)
6. Check budget allocation
7. Verify policy compliance (amount < ₹5L OK)
8. Create PR record

**Output**:
```
**Procurement Request Created**

• PR: PR-202603-ABC123 | Status: **submitted**
• Qty: 50 | Base: ₹5,00,000
• GST @18%: ₹90,000 (CGST ₹45,000 + SGST ₹45,000)
• **Total with GST: ₹5,90,000**
• Vendor: XYZ Equipment Suppliers
• Budget: ✅ OK (Department: ₹8,50,000 available)
• Policy: ✅ Compliant (Below ₹5L threshold)

[✅ Approve PR]
```

**Note**: Requests above ₹5L auto-flagged for Finance Committee approval.

---

## 🧮 Tax Calculations

### Example 11: Calculate GST on Amount

**Input**:
```
"Calculate GST on ₹1,00,000 at 18%"

OR

"What's the total price for ₹50,000 with GST?"
```

**Output**:
```
**GST Calculation**

• Base Amount: ₹1,00,000
• GST Rate: 18%
• CGST (9%): ₹9,000
• SGST (9%): ₹9,000
• **Total Tax: ₹18,000**
• **Invoice Total: ₹1,18,000**
```

**For Interstate (IGST)**:
```
**GST Calculation (IGST)**

• Base Amount: ₹1,00,000
• GST Rate: 18%
• **IGST (18%): ₹18,000**
• **Invoice Total: ₹1,18,000**
```

---

## 🚨 Fraud Detection & Alerts

### Example 12: Show Flagged Transactions

**Input**:
```
"Show flagged transactions"

OR

"What suspicious activities detected?"
```

**Output**:
```
🚨 **Flagged Transactions — 4 found**

| Transaction ID | Amount | Flag Reason |
|--------------|--------|-------------|
| TXN-FLAG001 | ₹9,00,000 | Exceeds ₹5L threshold |
| TXN-FLAG002 | ₹1,00,000 | Duplicate (same vendor, 48h) |
| TXN-FLAG003 | ₹50,000 | Off-hours transaction (2:30 AM) |
| TXN-FLAG004 | ₹5,00,000 | Round number pattern |

[🔍 Review All] [Audit Trail]
```

**Flags Explained**:
- **Amount > ₹5L**: Committee approval required
- **Duplicate**: Same amount + vendor within 48 hours
- **Off-hours**: Transactions outside 6 AM - 11 PM
- **Round Numbers**: Exact amounts like ₹1,00,000 (lower priority)

---

## 📥 Download Options

### Supported Formats

After any query that generates a report, you'll see download buttons:

```
[📊 Download CSV]  [📗 Download Excel]  [📋 JSON]  [📝 Text]
```

### CSV Format
```
Student ID,Name,Semester,Total Fee,CGST,SGST,IGST,Paid Amount,Due Amount,Status
VIT22BCS1001,Arun Kumar,Spring 2026,150000,0,0,0,50000,100000,partial
```

### Excel Format
- Professional formatting with colors
- Auto-sized columns
- Numeric formatting (thousand separators)
- Tax columns clearly labeled

### JSON Format
```json
{
  "report_type": "fee_collection",
  "generated_at": "2026-03-24T11:00:00Z",
  "metadata": {
    "total_records": 15,
    "total_due": 750000
  },
  "records": [
    {
      "student_id": "VIT22BCS1001",
      "name": "Arun Kumar",
      "total_fee": 150000,
      "paid": 50000,
      "due": 100000
    }
  ]
}
```

---

## 🎓 Advanced Query Tricks

### Combining Filters

```
"Show unpaid students in CSE with outstanding fees above ₹1 lakh"
→ Parses: dept="CSE", status="unpaid", amount_threshold=100000

"Pending approvals above ₹2 lakhs from CSE department"
→ Parses: above=200000, dept="CSE", status="pending"
```

### Time-Based Queries

```
"Fees paid in last 7 days"
→ Query: transactions WHERE created_at >= TODAY - 7 DAYS

"Recent payments this month"
→ Query: transactions WHERE MONTH(created_at) = CURRENT_MONTH

"Paid today"
→ Query: transactions WHERE DATE(created_at) = TODAY
```

### Numeric Handling

**Text Numbers Supported**:
```
"Last ten transactions" → Converts to "Last 10 transactions"
"Fee of five lakh rupees" → Converts to ₹500,000
"Calculate tax on fifty thousand" → ₹50,000
```

---

## ❌ Common Mistakes & Fixes

### Mistake 1: Ambiguous Query
```
❌ "Show me something about fees"
✅ "Show unpaid students" or "Show fee collection report"
```

### Mistake 2: Missing Student ID Format
```
❌ "Mark fee paid for student 1001"
✅ "Mark fee paid for VIT22BCS1001"
```

### Mistake 3: Wrong Amount Format
```
❌ "Create transaction 50000 rupees"
✅ "Create transaction of ₹50,000" or "Create transaction of 50000"
```

### Mistake 4: Unclear Action
```
❌ "Download the thing"
✅ "Download unpaid students report as CSV"
```

---

## 🔐 Security Notes

- **All queries logged**: Every chatbot interaction is audited
- **RBAC enforced**: Auditors cannot perform mutations
- **Token required**: JWT token must be valid (refreshed on login)
- **Rate limiting**: Coming soon (prevents abuse)

---

## 📊 Full Query Examples List

### Retrieval Queries
```
"Show unpaid students"
"Pending approvals above ₹1 lakh"
"Last 10 transactions"
"Budget status for CSE"
"Flagged transactions"
"Vendor information"
"Recent payments in last 7 days"
```

### Mutation Queries
```
"Mark fee paid for VIT22BCS1001 ₹50000"
"Approve transaction TXN-ABC12345"
"Create fee payment of ₹20000 for VIT22BCS1002"
"Raise PR for 20 laptops, ₹10 lakhs"
```

### Report Queries
```
"Generate GST summary report"
"Create fee collection report for CSE"
"Download unpaid students as Excel"
"Budget utilization report"
"Fraud risk report"
```

### Calculation Queries
```
"Calculate GST on ₹1,00,000 at 18%"
"What's the total with tax for ₹50,000?"
"Tax breakdown for procurement"
```

---

## 📞 Support

**If a query doesn't work**:
1. Try a more specific query (include department, student ID, amount)
2. Use exact format for student IDs (VIT22COURSE#### format)
3. Try different phrasing ("unpaid" vs "defaulter" vs "outstanding")
4. Check if you have permission for the action (auditors can't mutate)
5. Refresh page and log in again if token expired

---

**Last Updated**: March 24, 2026
**Version**: 2.0 (Enhanced intent matching + tax integration)
