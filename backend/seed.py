"""
Seed script: populates Audix ERP with realistic demo data
"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, engine
import models
from auth import get_password_hash
from datetime import datetime, timedelta
import random
import uuid

models.Base.metadata.create_all(bind=engine)
db = SessionLocal()

def seed():
    print("[SEED] Seeding Audix ERP demo data...")

    # ── Users ──────────────────────────────────────────────────────
    if db.query(models.User).count() == 0:
        users = [
            models.User(name="Admin User", email="admin@institution.edu", hashed_password=get_password_hash("admin123"), role="admin", department="Administration", is_active=True),
            models.User(name="Finance Officer", email="finance@institution.edu", hashed_password=get_password_hash("finance123"), role="finance_officer", department="Finance", is_active=True),
            models.User(name="Dr. Rajesh Kumar", email="cse.head@institution.edu", hashed_password=get_password_hash("dept123"), role="admin", department="Computer Science", is_active=True),
            models.User(name="Auditor Priya", email="auditor@institution.edu", hashed_password=get_password_hash("audit123"), role="auditor", department="Audit", is_active=True),
            models.User(name="Rahul Kumar", email="student@institution.edu", hashed_password=get_password_hash("student123"), role="student", department="Computer Science", is_active=True),
            models.User(name="Office Staff", email="office@institution.edu", hashed_password=get_password_hash("office123"), role="finance_officer", department="Administration", is_active=True),
            models.User(name="Dr. Harish", email="mech.head@institution.edu", hashed_password=get_password_hash("dept123"), role="admin", department="Mechanical Engineering", is_active=True),
        ]
        for u in users:
            db.add(u)
        db.commit()
        print("  [OK] Users created (7)")

    # ── Departments ────────────────────────────────────────────────
    if db.query(models.Department).count() == 0:
        depts = [
            models.Department(code="CS", name="Computer Science", budget=5000000, spent=3250000, head_id=3, alert_threshold_pct=85.0),
            models.Department(code="ECE", name="Electronics & Communication", budget=4000000, spent=2100000, alert_threshold_pct=85.0),
            models.Department(code="ME", name="Mechanical Engineering", budget=3500000, spent=1800000, head_id=7, alert_threshold_pct=80.0),
            models.Department(code="CE", name="Civil Engineering", budget=3000000, spent=2400000, alert_threshold_pct=85.0),
            models.Department(code="MBA", name="Business Administration", budget=2500000, spent=900000, alert_threshold_pct=90.0),
            models.Department(code="FIN", name="Finance & Accounts", budget=1500000, spent=800000, alert_threshold_pct=85.0),
        ]
        for d in depts:
            db.add(d)
        db.commit()
        print("  [OK] Departments created (6)")

    # ── Students ───────────────────────────────────────────────────
    if db.query(models.Student).count() == 0:
        names = ["Rahul Kumar","Priya Sharma","Arjun Nair","Divya Reddy","Karthik S",
                 "Sneha Patel","Arun Krishnamurthy","Meena Iyer","Vijay Gunasekaran","Lakshmi B",
                 "Rohan Mehta","Anjali Singh","Suresh Babu","Pooja Verma","Akash Yadav",
                 "Nithya Subramaniam","Dhruv Sharma","Kavitha R","Sanjay Kapoor","Riya Agarwal"]
        dept_ids = [1, 2, 3, 4, 5]
        for i, name in enumerate(names):
            s = models.Student(
                student_id=f"STU{'24' if i<10 else '25'}{'CS' if i<7 else 'ME'}{2001+i}",
                name=name,
                department_id=random.choice(dept_ids),
                year=random.randint(1, 4),
                email=f"{name.split()[0].lower()}{2001+i}@institution.edu"
            )
            db.add(s)
        db.commit()
        print("  [OK] Students created (20)")

    # ── Policies ───────────────────────────────────────────────────
    if db.query(models.Policy).count() == 0:
        policies = [
            models.Policy(code="POL-001", title="Procurement Threshold", description="Purchases above ₹2L require Finance Officer approval; above ₹5L require Finance Director", category="procurement", threshold_amount=200000, requires_approval_above=200000),
            models.Policy(code="POL-002", title="Scholarship Eligibility", description="Students with income <₹2.5L/year and GPA ≥7.5 qualify for merit scholarship up to ₹50,000", category="scholarship", threshold_amount=50000),
            models.Policy(code="POL-003", title="Vendor Empanelment", description="Only empanelled vendors with valid GST and 2+ years track record qualify for contracts", category="procurement"),
            models.Policy(code="POL-004", title="Budget Overrun Alert", description="Alert triggered when department spending exceeds 85% of annual budget", category="finance", threshold_amount=0.85),
            models.Policy(code="POL-005", title="Fee Late Payment", description="1.5% monthly penalty applied after 30 days past due date", category="finance"),
        ]
        for p in policies:
            db.add(p)
        db.commit()
        print("  [OK] Policies created")

    # ── Vendors (30+) ───────────────────────────────────────────────
    if db.query(models.Vendor).count() == 0:
        vendors_data = [
            # Lab Equipment
            ("VEN-001", "LabCo India Pvt Ltd", "Lab Equipment", "sales@labco.in", "9876543210", "Mumbai, Maharashtra", "33AABCL1234A1Z5", True, 4.5),
            ("VEN-002", "Scientific Instruments Inc", "Lab Equipment", "info@sciinst.com", "9876543211", "Bangalore, Karnataka", "33AABCS1111A1Z5", True, 4.7),
            ("VEN-003", "Advanced Lab Solutions", "Lab Equipment", "contact@advlab.in", "9876543212", "Delhi, India", "33AABCA2222A1Z5", True, 4.3),
            # IT & Hardware
            ("VEN-004", "CompuWorld Systems", "IT Hardware", "business@compuworld.in", "9876543213", "Hyderabad, Telangana", "33AABCC9876A1Z2", True, 4.7),
            ("VEN-005", "TechWorld Solutions", "IT Hardware", "sales@techworld.in", "9876543214", "Bangalore, Karnataka", "33AABCT3333A1Z5", True, 4.5),
            ("VEN-006", "Digital Tech Pvt Ltd", "IT Hardware", "contact@digitaltech.co.in", "9876543215", "Pune, Maharashtra", "33AABCD4444A1Z5", True, 4.2),
            # Furniture & Office
            ("VEN-007", "TechFurn Solutions", "Furniture", "info@techfurn.com", "9876543216", "Chennai, Tamil Nadu", "33AABCT5678A1Z3", True, 4.2),
            ("VEN-008", "Office Furniture Hub", "Furniture", "sales@officefurnh.in", "9876543217", "Gurugram, Haryana", "33AABCO5555A1Z5", True, 4.0),
            ("VEN-009", "Modern Furnishings Ltd", "Furniture", "contact@modernum.com", "9876543218", "Kolkata, West Bengal", "33AABCM6666A1Z5", True, 3.9),
            # Printing & Stationery
            ("VEN-010", "EduPrint Services", "Printing & Stationery", "orders@eduprint.co.in", "9876543219", "Visakhapatnam, AP", "33AAACE2345A1Z1", True, 3.8),
            ("VEN-011", "PrintPro India", "Printing & Stationery", "sales@printpro.in", "9876543220", "Jaipur, Rajasthan", "33AABCP7777A1Z5", True, 4.1),
            ("VEN-012", "Stationary World", "Printing & Stationery", "contact@statsworld.in", "9876543221", "Lucknow, UP", "33AABCS8888A1Z5", False, 3.5),
            # Housekeeping & Maintenance
            ("VEN-013", "CampusClean Services", "Housekeeping", "support@campusclean.in", "9876543222", "Bangalore, Karnataka", None, False, 3.5),
            ("VEN-014", "Elite Maintenance Pvt Ltd", "Maintenance", "contact@elitemaint.in", "9876543223", "Hyderabad, Telangana", "33AABCE9999A1Z5", True, 4.2),
            ("VEN-015", "BuildTech Solutions", "Maintenance", "info@buildtech.co.in", "9876543224", "Ahmedabad, Gujarat", "33AABCB1010A1Z5", True, 3.9),
            # Catering & Food
            ("VEN-016", "Campus Catering Services", "Catering", "order@campuscater.in", "9876543225", "Bangalore, Karnataka", "33AABCCC1111A1Z5", True, 4.4),
            ("VEN-017", "Quality Food Services", "Catering", "contact@qualityfood.in", "9876543226", "Chennai, Tamil Nadu", "33AABCQ1212A1Z5", True, 4.3),
            ("VEN-018", "Nutrition Catering Ltd", "Catering", "sales@nutritioncat.in", "9876543227", "Pune, Maharashtra", "33AABCN1313A1Z5", True, 4.1),
            # Transportation
            ("VEN-019", "Campus Transport Solutions", "Transportation", "ops@campustrans.in", "9876543228", "Delhi, India", "33AABCCT1414A1Z5", True, 3.8),
            ("VEN-020", "Swift Logistics India", "Transportation", "contact@swiftlog.in", "9876543229", "Mumbai, Maharashtra", "33AABCS1515A1Z5", False, 3.6),
            # Safety & Security
            ("VEN-021", "SecureGuard Systems", "Safety & Security", "sales@secureguard.in", "9876543230", "Bangalore, Karnataka", "33AABCSG1616A1Z5", True, 4.5),
            ("VEN-022", "TechSecurity Solutions", "Safety & Security", "info@techsec.co.in", "9876543231", "Hyderabad, Telangana", "33AABCTS1717A1Z5", True, 4.2),
            ("VEN-023", "Safety First India", "Safety & Security", "contact@safetyfirst.in", "9876543232", "Pune, Maharashtra", "33AABCSF1818A1Z5", False, 3.7),
            # Utilities & Infrastructure
            ("VEN-024", "PowerTech Solutions", "Utilities", "sales@powertech.in", "9876543233", "Bangalore, Karnataka", "33AABCP1919A1Z5", True, 4.3),
            ("VEN-025", "Water Works India", "Utilities", "contact@waterworks.in", "9876543234", "Delhi, India", "33AABCWW2020A1Z5", True, 3.9),
            ("VEN-026", "Solar Energy Pvt Ltd", "Utilities", "info@solarenergy.in", "9876543235", "Rajasthan, India", "33AABCSE2121A1Z5", False, 4.1),
            # Educational Supplies
            ("VEN-027", "EduSupply Global", "Educational Supplies", "sales@edusupply.in", "9876543236", "Bangalore, Karnataka", "33AABCES2222A1Z5", True, 4.4),
            ("VEN-028", "Academic Resources Ltd", "Educational Supplies", "contact@acmres.co.in", "9876543237", "Delhi, India", "33AABCAR2323A1Z5", True, 4.0),
            ("VEN-029", "Learn Pro Materials", "Educational Supplies", "info@learnpro.in", "9876543238", "Mumbai, Maharashtra", "33AABCLP2424A1Z5", True, 3.8),
            # Miscellaneous Services
            ("VEN-030", "Professional Consultants", "Consulting", "contact@procons.in", "9876543239", "Bangalore, Karnataka", "33AABCPC2525A1Z5", True, 4.6),
            ("VEN-031", "Event Management Pro", "Events", "events@evntmgr.in", "9876543240", "Hyderabad, Telangana", "33AABCEP2626A1Z5", False, 4.2),
            ("VEN-032", "Furniture & Décor Studio", "Furniture", "studio@fndecor.in", "9876543241", "Bangalore, Karnataka", "33AABCFD2727A1Z5", True, 4.0),
        ]
        
        for ven_code, name, category, email, phone, address, gstin, verified, rating in vendors_data:
            v = models.Vendor(
                vendor_code=ven_code,
                name=name,
                category=category,
                contact_email=email,
                contact_phone=phone,
                address=address,
                gstin=gstin,
                is_verified=verified,
                is_blacklisted=False,
                rating=rating,
                total_payments=0.0,
                transaction_count=0
            )
            db.add(v)
        db.commit()
        print("  [OK] Vendors created (32)")

    # ── Transactions ───────────────────────────────────────────────
    if db.query(models.Transaction).count() == 0:
        students = db.query(models.Student).all()
        depts = db.query(models.Department).all()
        types = ["fee_payment", "vendor_payment", "scholarship", "procurement", "refund"]
        statuses = ["approved", "approved", "approved", "pending", "flagged"]
        for i in range(38):
            amt = round(random.uniform(5000, 250000), 2)
            t = models.Transaction(
                transaction_id=f"TXN-{datetime.now().strftime('%Y%m')}-{str(uuid.uuid4())[:6].upper()}",
                amount=amt, base_amount=amt,
                transaction_type=random.choice(types),
                status=random.choice(statuses),
                department_id=random.choice(depts).id,
                student_id=random.choice(students).id if random.random() > 0.5 else None,
                created_by=2,
                transaction_date=datetime.utcnow() - timedelta(days=random.randint(0, 90)),
                description=f"Auto-generated demo transaction #{i+1}"
            )
            db.add(t)
        # Add 2 flagged suspicious transactions for demo
        db.add(models.Transaction(
            transaction_id=f"TXN-SUSP-{str(uuid.uuid4())[:6].upper()}",
            amount=500000, base_amount=500000, transaction_type="vendor_payment",
            status="flagged", is_flagged=True,
            flag_reason="Suspicious round-number amount; Repeated vendor in 7 days",
            created_by=2, department_id=1, vendor_id=1,
            description="Flagged: suspicious amount pattern"
        ))
        db.add(models.Transaction(
            transaction_id=f"TXN-SUSP-{str(uuid.uuid4())[:6].upper()}",
            amount=750000, base_amount=750000, transaction_type="procurement",
            status="flagged", is_flagged=True,
            flag_reason="Unusual amount: > 2 std deviations above mean",
            created_by=2, department_id=2, vendor_id=4,
            description="Flagged: high-value anomaly"
        ))
        db.commit()
        print("  [OK] Transactions created (40)")

    # ── Fee Records ────────────────────────────────────────────────
    if db.query(models.FeeRecord).count() == 0:
        students = db.query(models.Student).all()
        semesters = ["2024 Odd", "2024 Even", "2025 Odd"]
        statuses = ["paid", "paid", "unpaid", "partial"]
        for s in students:
            for sem in semesters[:2]:
                total = random.choice([85000, 95000, 120000, 135000])
                status = random.choice(statuses)
                paid = total if status == "paid" else (total * 0.5 if status == "partial" else 0)
                fr = models.FeeRecord(
                    student_id=s.id, semester=sem, total_fee=float(total),
                    paid_amount=float(paid), due_amount=float(total - paid),
                    status=status,
                    receipt_number=f"REC-{str(uuid.uuid4())[:8].upper()}" if status != "unpaid" else None,
                    payment_date=datetime.utcnow() - timedelta(days=random.randint(10, 180)) if status != "unpaid" else None
                )
                db.add(fr)
        db.commit()
        print("  [OK] Fee records created")

    # ── Procurement Requests ───────────────────────────────────────
    if db.query(models.ProcurementRequest).count() == 0:
        depts = db.query(models.Department).all()
        vendors = db.query(models.Vendor).all()
        items = [
            ("Lab chairs and tables", 20, 4000, "MECH"),
            ("Dell Laptops for CSE Lab", 10, 75000, "CSE"),
            ("Oscilloscopes for ECE Lab", 5, 35000, "ECE"),
            ("Printer paper A4 (500 reams)", 500, 300, "FIN"),
            ("CCTV Security System", 1, 180000, "CSE"),
            ("Water Purifiers", 10, 8000, "CIVIL"),
        ]
        for title, qty, unit_cost, dept_code in items:
            dept = next((d for d in depts if d.code == dept_code), depts[0])
            vendor = random.choice(vendors)
            total = qty * unit_cost
            pr = models.ProcurementRequest(
                pr_number=f"PR-{datetime.now().strftime('%Y%m')}-{str(uuid.uuid4())[:6].upper()}",
                title=title, quantity=qty, unit_cost=float(unit_cost),
                total_cost=float(total), department_id=dept.id, vendor_id=vendor.id,
                status=random.choice(["submitted", "approved", "submitted"]),
                policy_compliant=total <= 500000,
                requested_by=random.randint(1, 3), description=f"Procurement for {dept.name}"
            )
            db.add(pr)
        db.commit()
        print("  [OK] Procurement requests created")

    # ── Budget Ledger ───────────────────────────────────────────────
    if db.query(models.BudgetLedger).count() == 0:
        depts = db.query(models.Department).all()
        for d in depts:
            ledger = models.BudgetLedger(
                department_id=d.id, fiscal_year="2024-25",
                allocated=d.budget, used=d.spent, remaining=d.budget - d.spent)
            db.add(ledger)
        db.commit()
        print("  [OK] Budget ledger created")

    # ── Financial Config ───────────────────────────────────────────
    if db.query(models.FinancialConfig).count() == 0:
        configs = [
            models.FinancialConfig(key="gst_default_rate", value="18.0", description="Default GST rate %"),
            models.FinancialConfig(key="late_fee_rate", value="1.5", description="Monthly late fee % per month"),
            models.FinancialConfig(key="fiscal_year", value="2024-25", description="Current fiscal year"),
            models.FinancialConfig(key="fraud_threshold_score", value="30", description="Min risk score for fraud flag"),
        ]
        for c in configs:
            db.add(c)
        db.commit()
        print("  [OK] Financial config created")

    # ── Sample Alerts ──────────────────────────────────────────────
    if db.query(models.Alert).count() == 0:
        db.add(models.Alert(alert_type="budget_threshold", severity="warning",
            title="CSE Budget Alert", message="CSE Department has utilized 65% of budget. Rs.17.5L remaining.",
            entity_type="department", entity_id=1))
        db.add(models.Alert(alert_type="fraud_suspected", severity="critical",
            title="Suspicious Transaction Detected",
            message="Transaction TXN-SUSP flagged. Risk score: 55. Round amount + after-hours.",
            entity_type="transaction", entity_id=1))
        db.commit()
        print("  [OK] Sample alerts created")

    print("\n[DONE] Seed complete! Demo credentials:")
    print("   admin@vit.edu / admin123")
    print("   finance@vit.edu / finance123")
    print("   cse.head@vit.edu / dept123")
    print("   auditor@vit.edu / audit123")
    print("   student@vit.edu / student123")

if __name__ == "__main__":
    seed()
    db.close()
