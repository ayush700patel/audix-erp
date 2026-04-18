"""
Audix RAG Knowledge Base
Simple keyword-based retrieval over embedded policy/financial documents.
No external LLM/vector DB needed - uses SQLite full-text pattern matching.
"""
import re
from sqlalchemy.orm import Session
import models

POLICY_DOCUMENTS = [
    {
        "title": "Procurement Policy — Purchase Thresholds",
        "doc_type": "policy",
        "source": "Finance Office Manual, Section 4",
        "keywords": "procurement,purchase,threshold,approval,vendor,limit",
        "content": """
AUDIX ERP PROCUREMENT POLICY (POL-001)
Purchase Threshold Guidelines:
- Up to Rs.50,000: Department Head approval required
- Rs.50,001 to Rs.2,00,000: Finance Officer approval required  
- Rs.2,00,001 to Rs.5,00,000: Finance Director approval required
- Above Rs.5,00,000: Finance Committee + Management approval required
Vendor must be empanelled for contracts above Rs.1,00,000.
All purchases must include valid GST invoice.
        """
    },
    {
        "title": "Fee Payment Policy — Scholarships & Waivers",
        "doc_type": "policy",
        "source": "Academic Finance Manual, Section 7",
        "keywords": "fee,scholarship,waiver,merit,income,financial aid,student",
        "content": """
AUDIX ERP FEE POLICY (POL-002)
Fee Payment and Scholarship Guidelines:
- Tuition fees are due on the 15th of July (Odd semester) and January (Even semester).
- Late payment penalty: 1.5% per month on outstanding amount.
- Merit scholarship: Students with GPA >= 7.5 and family income < Rs.2,50,000/year eligible.
- Economic assistance: Students with family income < Rs.1,00,000 may apply for full waiver.
- All fee waivers require department head and finance officer approval.
        """
    },
    {
        "title": "Vendor Empanelment & GST Compliance Policy",
        "doc_type": "policy",
        "source": "Accounts Department Policy Manual v3.2",
        "keywords": "vendor,gstin,gst,empanelment,blacklist,invoice,tax,compliance",
        "content": """
AUDIX ERP VENDOR POLICY (POL-003)
Vendor Registration and GST Compliance:
- All vendors must possess valid GSTIN (GST Identification Number).
- Vendors must have minimum 2 years in business with clean track record.
- GST rates applicable: 18% (IT/Equipment/Services), 12% (Stationery), 5% (Food), 0% (Books/Education).
- CGST + SGST (intra-state) or IGST (inter-state) as applicable.
- Vendor payments delayed beyond 30 days attract 6% interest under MSME Act.
- Blacklisted vendors cannot receive purchase orders.
        """
    },
    {
        "title": "Budget Allocation Policy — Departmental Finance",
        "doc_type": "policy",
        "source": "Finance Committee Circular 2024-25",
        "keywords": "budget,allocation,department,overspend,utilization,alert,fiscal",
        "content": """
AUDIX ERP BUDGET POLICY (POL-004)
Departmental Budget Allocation:
- Annual budgets are allocated in April and reviewed quarterly.
- Departments must not exceed allocated budget without prior approval.
- Alert is generated when spending reaches 85% of allocated budget.
- Budget transfers between departments require Finance Director approval.
- Unspent budgets above 20% at year-end are reviewed and may be reduced next year.
- Emergency purchases exceeding budget: requires VC/Registrar approval.
        """
    },
    {
        "title": "Audit & Compliance Policy — Transaction Controls",
        "doc_type": "policy",
        "source": "Internal Audit Department Manual",
        "keywords": "audit,compliance,fraud,duplicate,suspicious,reconciliation,control",
        "content": """
AUDIX ERP AUDIT POLICY (POL-005)
Audit and Compliance Controls:
- All transactions above Rs.1,00,000 subject to secondary review.
- Duplicate transaction detection: same amount + same vendor within 48 hours flagged automatically.
- Suspicious transactions (unusual amounts, off-hours, round numbers) flagged for audit.
- Monthly reconciliation between ERP ledger and bank statements mandatory.
- Annual external audit by chartered accountant required.
- All ERP mutations logged with user ID, timestamp, and agent decision trail.
        """
    },
    {
        "title": "Fee Receipt — Sample (VIT22BCS1001, Sem 2024 Even)",
        "doc_type": "receipt",
        "source": "Fee Collection System",
        "keywords": "receipt,fee,payment,VIT22BCS1001,tuition,hostel",
        "content": """
FEE RECEIPT | VIT Vellore
Receipt No: REC-2024-001001 | Date: 15-01-2024
Student ID: VIT22BCS1001 | Name: Rahul Kumar
Tuition Fee: Rs.85,000 | Hostel: Rs.45,000 | Lab: Rs.5,000
Total: Rs.1,35,000 | Mode: Online NEFT | Transaction: TXN-VIT-20240115-001
Status: PAID | Semester: 2024 Even
        """
    },
    {
        "title": "Invoice — LabCo India — Lab Equipment",
        "doc_type": "invoice",
        "source": "Vendor Invoice System",
        "keywords": "invoice,LabCo,equipment,lab,GST,CGST,SGST,chairs",
        "content": """
TAX INVOICE | LabCo India Pvt Ltd | GSTIN: 33AABCL1234A1Z5
Invoice No: LAB-INV-2024-0045 | Date: 20-02-2024
To: VIT Vellore | Dept: Mechanical Engineering
Item: Laboratory Chairs (Ergonomic) x20 | Unit: Rs.4,000 | Base: Rs.80,000
CGST @9%: Rs.7,200 | SGST @9%: Rs.7,200 | Total GST: Rs.14,400
Invoice Total: Rs.94,400 | Payment Due: 20-03-2024
        """
    },
    {
        "title": "Invoice — CompuWorld Systems — IT Equipment",
        "doc_type": "invoice",
        "source": "Vendor Invoice System",
        "keywords": "invoice,CompuWorld,laptop,IT,hardware,GST,computer",
        "content": """
TAX INVOICE | CompuWorld Systems | GSTIN: 33AABCC9876A1Z2
Invoice No: CW-INV-2024-0112 | Date: 10-03-2024
To: VIT Vellore | Dept: Computer Science Engineering
Item: Dell Laptop 14 Core i7 x10 | Unit: Rs.75,000 | Base: Rs.7,50,000
CGST @9%: Rs.67,500 | SGST @9%: Rs.67,500 | Total GST: Rs.1,35,000
Invoice Total: Rs.8,85,000 | Payment Due: 10-04-2024
Note: This order requires Finance Committee approval per POL-001.
        """
    },
    {
        "title": "Financial Statement — FY 2024-25 Q2",
        "doc_type": "financial_statement",
        "source": "Finance & Accounts Department",
        "keywords": "financial,statement,quarterly,revenue,expenditure,surplus,deficit",
        "content": """
QUARTERLY FINANCIAL STATEMENT | VIT Vellore | Q2 FY2024-25
Revenue:
  Fee Collection: Rs.4,20,00,000
  Grants & Aid: Rs.35,00,000
  Other Income: Rs.12,00,000
  Total Revenue: Rs.4,67,00,000
Expenditure:
  Salaries: Rs.2,10,00,000
  Infrastructure: Rs.85,00,000
  Equipment: Rs.45,00,000
  Operations: Rs.62,00,000
  Total Expenditure: Rs.4,02,00,000
Net Surplus: Rs.65,00,000 | Budget Utilization: 76.2%
        """
    },
    {
        "title": "Scholarship Disbursement Record — Batch 2022",
        "doc_type": "financial_statement",
        "source": "Student Services Finance Cell",
        "keywords": "scholarship,merit,financial aid,disbursement,student,GPA",
        "content": """
SCHOLARSHIP DISBURSEMENT RECORD | Batch 2022 | AY 2024-25
Merit Scholarships Awarded: 12 students | Total: Rs.6,00,000
Economic Assistance Waivers: 8 students | Total: Rs.8,50,000
State Government Scholarships: 25 students | Total: Rs.12,50,000
Total Aid Disbursed: Rs.27,00,000
Eligibility verified by: Dr. Rajesh Kumar (CSE Head) | Approved: Finance Officer
        """
    },
    {
        "title": "Budget Allocation — FY 2024-25 (All Departments)",
        "doc_type": "financial_statement",
        "source": "Finance Committee Circular",
        "keywords": "budget,allocation,department,CSE,ECE,MECH,civil,MBA",
        "content": """
BUDGET ALLOCATION FY 2024-25
CSE Department: Rs.50,00,000 allocated | Infrastructure + Equipment
ECE Department: Rs.40,00,000 allocated | Lab upgrades + Components
Mechanical: Rs.35,00,000 allocated | Workshop + Heavy Equipment
Civil: Rs.30,00,000 allocated | Survey Equipment + Structural Lab
MBA School: Rs.25,00,000 allocated | Library + Seminars
Finance Office: Rs.15,00,000 allocated | Operations + Compliance
        """
    },
    {
        "title": "Recurring Vendor Payments Ledger — Q3 2024",
        "doc_type": "ledger",
        "source": "Accounts Department",
        "keywords": "vendor,payment,ledger,recurring,monthly,maintenance",
        "content": """
VENDOR PAYMENT LEDGER | Q3 2024-25
CampusClean (Housekeeping): Rs.2,50,000/month x3 = Rs.7,50,000
EduPrint (Printing): Rs.85,000/month x3 = Rs.2,55,000
Security Services: Rs.1,20,000/month x3 = Rs.3,60,000
Canteen Services: Rs.3,50,000/month x3 = Rs.10,50,000
Total Vendor Payments Q3: Rs.24,15,000
        """
    },
    {
        "title": "ERP Usage & Compliance Manual",
        "doc_type": "manual",
        "source": "IT Department",
        "keywords": "ERP,system,usage,login,role,access,RBAC,audit,chat,document",
        "content": """
AUDIX ERP USER MANUAL
Roles and Access:
- Admin: Full system access including user management and configuration
- Finance Officer: Approve transactions, view all reports, manage budgets
- Department Head: View own department data, raise PRs, view budgets
- Auditor: Read-only access to all data, audit trail, generate reports
- Student: View own fee records and receipts only
Chat Commands:
- 'Show unpaid students' - lists all students with pending fees
- 'Generate audit report' - triggers Drafting Agent
- 'Mark fee as paid for [Student ID]' - updates fee record
- 'Raise PR for X items from Y vendor for Rs.Z' - creates procurement request
        """
    },
    {
        "title": "Anti-Fraud Guidelines — Suspicious Transaction Patterns",
        "doc_type": "policy",
        "source": "Internal Audit Department",
        "keywords": "fraud,suspicious,duplicate,round,after-hours,risk,flagged,anomaly",
        "content": """
ANTI-FRAUD POLICY (POL-006)
Fraud Indicators and Monitoring:
1. Unusual amounts: Transactions > 2 standard deviations above average for that type
2. Repeated vendor: Same vendor receiving > 3 payments within 7 days
3. Round numbers: Large transactions in multiples of Rs.50,000 require verification
4. After-hours: Large transactions (> Rs.5L) processed after 10 PM flagged
5. Duplicate invoices: Same invoice number or same amount+vendor within 48 hours
All flagged transactions require Finance Officer manual review before processing.
Risk scores: 0-29 (Low), 30-49 (Medium), 50+ (High - auto-blocked for review).
        """
    },
    {
        "title": "GST Computation Examples — Education Sector",
        "doc_type": "policy",
        "source": "Finance Office — Tax Compliance Cell",
        "keywords": "GST,CGST,SGST,IGST,tax,computation,rate,education,18%,12%",
        "content": """
GST COMPUTATION GUIDE FOR EDUCATION ERP
Applicable Rates:
- IT Hardware & Lab Equipment: 18% (CGST 9% + SGST 9%)
- Furniture: 18% (CGST 9% + SGST 9%)
- Stationery & Supplies: 12% (CGST 6% + SGST 6%)
- Food & Canteen: 5% (CGST 2.5% + SGST 2.5%)
- Books & Education Materials: 0% (Exempt)
- Professional Services: 18%
Example: Lab Equipment Rs.1,00,000 base
  CGST @9% = Rs.9,000 | SGST @9% = Rs.9,000 | Total = Rs.1,18,000
Inter-state purchases: IGST @18% instead of CGST+SGST.
Input Tax Credit available on registered purchases.
        """
    },
]

class RAGRetriever:
    """Retrieves relevant knowledge documents using keyword matching"""

    def __init__(self, db: Session):
        self.db = db

    def search(self, query: str, top_k: int = 3) -> list:
        query_words = set(re.findall(r'\b\w{3,}\b', query.lower()))
        docs = self.db.query(models.KnowledgeDocument).filter(
            models.KnowledgeDocument.is_active == True).all()
        scored = []
        for doc in docs:
            kw_set = set((doc.keywords or "").lower().split(","))
            kw_set.update(set(re.findall(r'\b\w{3,}\b', doc.content.lower())))
            score = len(query_words & kw_set)
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [doc for _, doc in scored[:top_k]]

    def get_citations(self, query: str) -> list:
        docs = self.search(query)
        return [{"source": d.title, "type": d.doc_type, "ref": d.source} for d in docs]

    def get_context(self, query: str) -> str:
        docs = self.search(query)
        if not docs:
            return ""
        parts = [f"[{d.title}]: {d.content[:300].strip()}" for d in docs]
        return "\n\n".join(parts)


def seed_knowledge_base(db: Session):
    """Seed knowledge documents if not already present"""
    if db.query(models.KnowledgeDocument).count() > 0:
        return
    for doc_data in POLICY_DOCUMENTS:
        doc = models.KnowledgeDocument(**doc_data)
        db.add(doc)
    db.commit()
    print("[RAG] Knowledge base seeded with", len(POLICY_DOCUMENTS), "documents")
