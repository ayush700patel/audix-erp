"""
Audix Financial Computation Engine
- GST calculation (CGST/SGST/IGST)
- Budget allocation & enforcement
- Late fee calculation
- Fraud/anomaly detection
"""
import json
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func
import models

# ─── GST Engine ───────────────────────────────────────────────────────────────

GST_RATES = {
    "lab_equipment": 18.0,
    "furniture": 18.0,
    "stationery": 12.0,
    "it_hardware": 18.0,
    "services": 18.0,
    "housekeeping": 18.0,
    "food": 5.0,
    "books": 0.0,
    "default": 18.0,
}

def calculate_gst(base_amount: float, gst_rate: float, is_interstate: bool = False) -> dict:
    """Calculate GST breakdown from base amount"""
    tax_amount = round(base_amount * gst_rate / 100, 2)
    total = round(base_amount + tax_amount, 2)
    if is_interstate:
        return {"base_amount": base_amount, "igst": tax_amount, "cgst": 0.0, "sgst": 0.0,
                "tax_amount": tax_amount, "total": total, "gst_rate": gst_rate, "tax_type": "IGST"}
    else:
        half = round(tax_amount / 2, 2)
        return {"base_amount": base_amount, "igst": 0.0, "cgst": half, "sgst": half,
                "tax_amount": tax_amount, "total": total, "gst_rate": gst_rate, "tax_type": "CGST+SGST"}

def get_gst_rate_for_category(category: str) -> float:
    cat = category.lower().replace(" ", "_") if category else "default"
    for k, v in GST_RATES.items():
        if k in cat:
            return v
    return GST_RATES["default"]

# ─── Budget Engine ────────────────────────────────────────────────────────────

class BudgetEngine:
    def __init__(self, db: Session):
        self.db = db

    def check_budget(self, dept_id: int, amount: float) -> dict:
        dept = self.db.query(models.Department).filter(models.Department.id == dept_id).first()
        if not dept:
            return {"ok": False, "reason": "Department not found"}
        remaining = dept.budget - dept.spent
        if amount > remaining:
            return {"ok": False, "reason": f"Insufficient budget. Remaining: Rs.{remaining:,.0f}, Requested: Rs.{amount:,.0f}",
                    "remaining": remaining, "requested": amount}
        threshold = dept.budget * (dept.alert_threshold_pct / 100)
        warn = (dept.spent + amount) > threshold
        return {"ok": True, "remaining": remaining, "warn_threshold": warn,
                "utilization_after": round((dept.spent + amount) / dept.budget * 100, 1)}

    def debit_budget(self, dept_id: int, amount: float, description: str = "") -> bool:
        dept = self.db.query(models.Department).filter(models.Department.id == dept_id).first()
        if not dept:
            return False
        dept.spent = round(dept.spent + amount, 2)
        # Update ledger
        ledger = self.db.query(models.BudgetLedger).filter(
            models.BudgetLedger.department_id == dept_id).first()
        if ledger:
            ledger.used = dept.spent
            ledger.remaining = dept.budget - dept.spent
        self.db.commit()
        # Check threshold alert
        utilization = dept.spent / dept.budget * 100 if dept.budget > 0 else 0
        if utilization >= dept.alert_threshold_pct:
            self._create_budget_alert(dept, utilization)
        return True

    def _create_budget_alert(self, dept, utilization: float):
        existing = self.db.query(models.Alert).filter(
            models.Alert.entity_type == "department",
            models.Alert.entity_id == dept.id,
            models.Alert.alert_type == "budget_threshold",
            models.Alert.is_resolved == False
        ).first()
        if not existing:
            alert = models.Alert(
                alert_type="budget_threshold",
                severity="warning" if utilization < 95 else "critical",
                title=f"Budget Alert: {dept.name}",
                message=f"{dept.name} has utilized {utilization:.1f}% of its budget. Remaining: Rs.{dept.budget - dept.spent:,.0f}",
                entity_type="department",
                entity_id=dept.id
            )
            self.db.add(alert)
            self.db.commit()

# ─── Fraud Detection Engine ───────────────────────────────────────────────────

class FraudDetector:
    def __init__(self, db: Session):
        self.db = db

    def analyze_transaction(self, amount: float, vendor_id: int = None,
                             transaction_type: str = "", created_by: int = None) -> dict:
        flags = []
        risk_score = 0

        # 1. Unusual amount (statistical outlier: > mean + 2*std of approved txns)
        txns = self.db.query(models.Transaction).filter(
            models.Transaction.status == "approved",
            models.Transaction.transaction_type == transaction_type
        ).all()
        if len(txns) >= 5:
            amounts = [t.amount for t in txns]
            mean = sum(amounts) / len(amounts)
            std = (sum((x - mean)**2 for x in amounts) / len(amounts)) ** 0.5
            if amount > mean + 2 * std and std > 0:
                flags.append(f"Unusual amount: Rs.{amount:,.0f} is > 2 std deviations above mean (Rs.{mean:,.0f})")
                risk_score += 30

        # 2. Repeated vendor in short window
        if vendor_id:
            recent = self.db.query(models.Transaction).filter(
                models.Transaction.vendor_id == vendor_id,
                models.Transaction.created_at >= datetime.utcnow() - timedelta(days=7)
            ).count()
            if recent >= 3:
                flags.append(f"Repeated vendor: {recent} transactions in last 7 days")
                risk_score += 20

        # 3. Round-number suspicious amounts (common in fraud)
        if amount >= 100000 and amount % 50000 == 0:
            flags.append("Suspicious round-number amount")
            risk_score += 15

        # 4. Very high amounts pending late at night
        hour = datetime.utcnow().hour
        if amount > 500000 and hour >= 22:
            flags.append("Large transaction outside business hours")
            risk_score += 25

        is_suspicious = risk_score >= 30
        return {"flags": flags, "risk_score": risk_score, "is_suspicious": is_suspicious}

    def create_fraud_alert(self, txn_id: int, flags: list, risk_score: int):
        alert = models.Alert(
            alert_type="fraud_suspected",
            severity="critical" if risk_score >= 50 else "warning",
            title="Suspicious Transaction Detected",
            message=f"Transaction #{txn_id} flagged. Risk score: {risk_score}. Flags: {'; '.join(flags)}",
            entity_type="transaction",
            entity_id=txn_id
        )
        self.db.add(alert)
        self.db.commit()

# ─── Late Fee Engine ──────────────────────────────────────────────────────────

def calculate_late_fee(due_date: datetime, total_fee: float, penalty_rate: float = 1.5) -> float:
    """Calculate late payment penalty (1.5% per month compounded)"""
    if not due_date or datetime.utcnow() <= due_date:
        return 0.0
    days_late = (datetime.utcnow() - due_date).days
    months_late = max(1, days_late // 30)
    late_fee = total_fee * (penalty_rate / 100) * months_late
    return round(late_fee, 2)

# ─── Predictive Insights ──────────────────────────────────────────────────────

def predict_next_month_revenue(db: Session) -> dict:
    """Simple prediction based on historical fee collection trend"""
    records = db.query(models.FeeRecord).all()
    if not records:
        return {"predicted_revenue": 0, "confidence": "low", "basis": "no data"}
    total_due = sum(r.due_amount for r in records if r.status != "paid")
    avg_monthly_collection = sum(r.paid_amount for r in records) / max(1, len(set(r.semester for r in records)))
    return {
        "predicted_revenue": round(avg_monthly_collection * 0.9, 2),
        "outstanding_dues": round(total_due, 2),
        "confidence": "medium",
        "basis": f"Based on {len(records)} fee records across {len(set(r.semester for r in records))} semesters"
    }
