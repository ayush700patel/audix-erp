"""
Enhanced Seed Data Generator with 30+ Dummy Vendors
Creates realistic ERP data for testing and demo
"""
import random
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_
import models
from passlib.context import CryptContext
from financial_engine import calculate_gst

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class EnhancedSeed:
    
    VENDOR_DATA = [
        # IT & Software Vendors
        ("TECH001", "Dell Technologies India", "IT Equipment", "delhi.sales@dell.com", "+91-11-4000-1000", "Delhi, India", "27AAPCU5055K1Z0", 4.8, 850000),
        ("TECH002", "HP Inc India", "IT Equipment", "sales@hp-india.com", "+91-80-2222-2222", "Bangalore, India", "27AAACH0140A1Z8", 4.7, 620000),
        ("TECH003", "Lenovo India", "IT Equipment", "business@lenovo.com", "+91-120-301-8000", "Gurugram, India", "27AAJCL7878J1Z2", 4.6, 480000),
        ("TECH004", "Apple Authorized Reseller", "IT Equipment", "b2b@apple-reseller.in", "+91-22-6800-6800", "Mumbai, India", "27AAAAR5000J1Z4", 4.9, 320000),
        
        # Office Supplies
        ("OFFICE001", "Staples India", "Office Supplies", "corporate@staples.co.in", "+91-124-401-1111", "Gurugram, India", "27AABCE2345J1Z3", 4.5, 150000),
        ("OFFICE002", "OfficeYes", "Office Supplies", "b2b@officeyes.in", "+91-22-4101-5500", "Mumbai, India", "27AAECL1234K1Z9", 4.4, 125000),
        ("OFFICE003", "Flipkart B2B Supplies", "Office Supplies", "partner@flipkart.com", "+91-80-4100-4100", "Bangalore, India", "27AABCT0900K1Z0", 4.6, 200000),
        
        # Electronics & AV Equipment
        ("ELEC001", "LG Electronics India", "Electronics", "corporate@lgindia.com", "+91-11-4180-8000", "Delhi, India", "27AABCT3000J1Z5", 4.5, 350000),
        ("ELEC002", "Sony India Professional", "Electronics", "proav@sony.co.in", "+91-22-6120-1111", "Mumbai, India", "27AABCU0100J1Z1", 4.7, 420000),
        ("ELEC003", "Panasonic India", "Electronics", "b2b@panasonic.co.in", "+91-22-2821-2821", "Mumbai, India", "27AABEE2500J1Z2", 4.3, 280000),
        ("ELEC004", "ViewSonic India", "Electronics", "sales@viewsonic.in", "+91-80-4165-8000", "Bangalore, India", "27AABCU2000K1Z3", 4.4, 180000),
        
        # Furniture & Interior
        ("FURN001", "Godrej Interio", "Furniture", "corporate@godrej.com", "+91-22-6665-1111", "Mumbai, India", "27AAACR0001J1Z6", 4.8, 520000),
        ("FURN002", "Nilkamal Furniture", "Furniture", "b2b@nilkamal.com", "+91-20-2682-0000", "Pune, India", "27AAACN5555J1Z7", 4.6, 380000),
        ("FURN003", "Modular Space", "Furniture", "corporate@modularspace.in", "+91-11-4700-4700", "Delhi, India", "27AABCC6666J1Z8", 4.4, 220000),
        ("FURN004", "Century Ply", "Furniture", "corporate@centuryply.com", "+91-22-3006-3006", "Mumbai, India", "27AAACB1234J1Z9", 4.5, 300000),
        
        # Stationery & Printing
        ("PRINT001", "Balaji Printings", "Printing", "corporate@balajiprint.com", "+91-11-4156-2000", "Delhi, India", "27AABCC0001K1Z0", 4.3, 95000),
        ("PRINT002", "Shree Printing House", "Printing", "sales@shreeprint.in", "+91-44-2435-2435", "Chennai, India", "27AAACL2222K1Z1", 4.2, 78000),
        ("PRINT003", "Digital Printech", "Printing", "info@digitalprintech.in", "+91-80-4100-3333", "Bangalore, India", "27AABCM3333K1Z2", 4.4, 110000),
        
        # Cleaning & Maintenance
        ("MAINT001", "BrightXpress", "Maintenance", "corporate@brightxpress.in", "+91-11-2710-7000", "Delhi, India", "27AABCA5555K1Z3", 4.3, 45000),
        ("MAINT002", "Multicare Facilities", "Maintenance", "b2b@multicare.in", "+91-22-6120-2000", "Mumbai, India", "27AABCL6666K1Z4", 4.2, 38000),
        ("MAINT003", "SafeSpaces Solutions", "Maintenance", "corporate@safespaces.co", "+91-80-3155-3155", "Bangalore, India", "27AABCE7777K1Z5", 4.5, 65000),
        
        # Catering & Hospitality
        ("CATERING001", "GreenLeaf Catering", "Catering", "corporate@greenleaf.in", "+91-11-4156-1000", "Delhi, India", "27AABCF8888K1Z6", 4.6, 150000),
        ("CATERING002", "Elite Events Catering", "Catering", "b2b@eliteevents.in", "+91-22-2820-2820", "Mumbai, India", "27AABCH9999K1Z7", 4.4, 120000),
        ("CATERING003", "TasteBuddy Hospitality", "Catering", "corporate@tastebuddy.co", "+91-80-4143-4143", "Bangalore, India", "27AABCI0000K1Z8", 4.3, 95000),
        
        # Transportation & Logistics
        ("LOGISTICS001", "FedEx India", "Logistics", "corporate@fedex.co.in", "+91-11-4606-0606", "Delhi, India", "27AABCJ1111K1Z9", 4.7, 280000),
        ("LOGISTICS002", "Delhivery", "Logistics", "b2b@delhivery.com", "+91-11-4040-4040", "Gurugram, India", "27AABCK2222K2Z0", 4.6, 220000),
        ("LOGISTICS003", "Blue Dart Express", "Logistics", "corporate@bluedart.in", "+91-22-2505-0505", "Mumbai, India", "27AABCL3333K2Z1", 4.8, 350000),
        
        # Professional Services
        ("SERVICE001", "TCS Consulting", "Professional Services", "corporate@tcs.com", "+91-11-6662-6662", "Delhi, India", "27AABPD0000A1Z0", 4.9, 5000000),
        ("SERVICE002", "Infosys Solutions", "Professional Services", "b2b@infosys.com", "+91-80-4100-9999", "Bangalore, India", "27AABPE1111A1Z1", 4.8, 4500000),
        ("SERVICE003", "Accenture India", "Professional Services", "corporate@accenture.com", "+91-11-2154-0000", "Delhi, India", "27AABPF2222A1Z2", 4.9, 3800000),
    ]
    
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
    
    STUDENTS_PER_DEPARTMENT = 150
    
    @staticmethod
    def seed_vendors(db: Session):
        """Create vendor database"""
        print("🏢 Seeding vendors...")
        
        for vendor_code, name, category, email, phone, address, gstin, rating, total_payments in EnhancedSeed.VENDOR_DATA:
            vendor = db.query(models.Vendor).filter(models.Vendor.vendor_code == vendor_code).first()
            
            if not vendor:
                vendor = models.Vendor(
                    vendor_code=vendor_code,
                    name=name,
                    category=category,
                    contact_email=email,
                    contact_phone=phone,
                    address=address,
                    gstin=gstin,
                    is_verified=True,
                    rating=rating,
                    total_payments=total_payments,
                    transaction_count=random.randint(10, 100)
                )
                db.add(vendor)
        
        db.commit()
        print(f"✅ Seeded {len(EnhancedSeed.VENDOR_DATA)} vendors")
    
    @staticmethod
    def seed_departments(db: Session):
        """Create departments"""
        print("🏫 Seeding departments...")
        
        for code, name, budget in EnhancedSeed.DEPARTMENTS:
            dept = db.query(models.Department).filter(models.Department.code == code).first()
            
            if not dept:
                dept = models.Department(
                    code=code,
                    name=name,
                    budget=budget,
                    spent=random.uniform(budget * 0.3, budget * 0.7),
                    alert_threshold_pct=85.0
                )
                db.add(dept)
        
        db.commit()
        print(f"✅ Seeded {len(EnhancedSeed.DEPARTMENTS)} departments")
    
    @staticmethod
    def seed_users(db: Session):
        """Create users with different roles"""
        print("👥 Seeding users...")
        
        users_to_add = [
            ("admin@institution.edu", "Admin User", "admin"),
            ("finance.head@institution.edu", "Finance Head", "head"),
            ("finance.officer@institution.edu", "Finance Officer", "finance_officer"),
            ("auditor@institution.edu", "Auditor", "auditor"),
        ]
        
        for email, name, role in users_to_add:
            user = db.query(models.User).filter(models.User.email == email).first()
            
            if not user:
                user = models.User(
                    email=email,
                    name=name,
                    hashed_password=pwd_context.hash("password123"),
                    role=role,
                    department="Administration" if role != "auditor" else "Audit",
                    is_active=True
                )
                db.add(user)
        
        db.commit()
        print(f"✅ Seeded {len(users_to_add)} users")
    
    @staticmethod
    def seed_students(db: Session):
        """Create students"""
        print("👨‍🎓 Seeding students...")
        
        departments = db.query(models.Department).all()
        student_count = 0
        
        for dept in departments:
            for i in range(EnhancedSeed.STUDENTS_PER_DEPARTMENT):
                student_id = f"STU24{dept.code}{i+1:04d}"
                
                existing = db.query(models.Student).filter(
                    models.Student.student_id == student_id
                ).first()
                
                if not existing:
                    student = models.Student(
                        student_id=student_id,
                        name=f"{dept.code} Student {i+1}",
                        department_id=dept.id,
                        year=random.randint(1, 4),
                        email=f"{student_id}@institution.edu",
                        phone=f"+91-{random.randint(8000000000, 9999999999)}",
                        gpa=round(random.uniform(6.5, 9.5), 2),
                        family_income=random.uniform(200000, 3000000)
                    )
                    db.add(student)
                    student_count += 1
            
            # Commit in batches
            if student_count % 100 == 0:
                db.commit()
        
        db.commit()
        print(f"✅ Seeded {student_count} students")
    
    @staticmethod
    def seed_fee_records(db: Session):
        """Create fee records"""
        print("💰 Seeding fee records...")
        
        students = db.query(models.Student).all()
        semesters = ["Spring 2024 Even", "Spring 2024 Odd", "Fall 2024 Even", "Fall 2024 Odd"]
        
        fee_count = 0
        for student in students:
            for semester in semesters:
                existing = db.query(models.FeeRecord).filter(
                    and_(
                        models.FeeRecord.student_id == student.id,
                        models.FeeRecord.semester == semester
                    )
                ).first()
                
                if not existing:
                    total_fee = 150000.0
                    paid_amount = random.choice([0, 50000, 150000])
                    status = "paid" if paid_amount == total_fee else ("partial" if paid_amount > 0 else "unpaid")
                    
                    fee_rec = models.FeeRecord(
                        student_id=student.id,
                        semester=semester,
                        total_fee=total_fee,
                        paid_amount=paid_amount,
                        due_amount=max(0, total_fee - paid_amount),
                        status=status,
                        payment_date=datetime.now() if paid_amount > 0 else None,
                        due_date=datetime.now() + timedelta(days=30),
                        late_fee=5000 if status == "unpaid" else 0
                    )
                    db.add(fee_rec)
                    fee_count += 1
        
        db.commit()
        print(f"✅ Seeded {fee_count} fee records")
    
    @staticmethod
    def seed_transactions(db: Session):
        """Create sample transactions"""
        print("💳 Seeding transactions...")
        
        from financial_engine import calculate_gst
        
        departments = db.query(models.Department).all()
        users = db.query(models.User).filter(models.User.role == "finance_officer").all()
        vendors = db.query(models.Vendor).all()
        
        txn_count = 0
        for _ in range(100):
            dept = random.choice(departments)
            user = random.choice(users)
            vendor = random.choice(vendors)
            
            amount = random.choice([10000, 25000, 50000, 100000, 250000, 500000])
            gst_data = calculate_gst(amount, 18)
            
            txn = models.Transaction(
                transaction_id=f"TXN-{random.randint(100000, 999999)}",
                amount=gst_data['total'],
                base_amount=amount,
                tax_amount=gst_data['tax_amount'],
                tax_type=gst_data['tax_type'],
                cgst=gst_data['cgst'],
                sgst=gst_data['sgst'],
                igst=gst_data['igst'],
                gst_rate=18.0,
                transaction_type=random.choice(["vendor_payment", "procurement"]),
                status=random.choice(["pending", "approved"]),
                description=f"Payment to {vendor.name}",
                department_id=dept.id,
                vendor_id=vendor.id,
                created_by=user.id,
                is_flagged=amount > 500000
            )
            db.add(txn)
            txn_count += 1
        
        db.commit()
        print(f"✅ Seeded {txn_count} transactions")
    
    @staticmethod
    def run_all(db: Session):
        """Run all seeding functions"""
        print("\n🚀 Starting comprehensive data seeding...\n")
        
        EnhancedSeed.seed_vendors(db)
        EnhancedSeed.seed_departments(db)
        EnhancedSeed.seed_users(db)
        EnhancedSeed.seed_students(db)
        EnhancedSeed.seed_fee_records(db)
        EnhancedSeed.seed_transactions(db)
        
        print("\n✅ Database seeding complete!\n")
