"""
Financial Computation Router
POST /api/finance/gst/calculate    - GST breakdown
POST /api/finance/budget/check     - Check if department can spend
GET  /api/finance/budget/ledger    - All department budget ledger
GET  /api/finance/insights         - Predictive revenue insight
GET  /api/finance/gst/summary      - GST collected breakdown
POST /api/finance/late-fee         - Calculate late fee
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from database import get_db
import models, auth
from financial_engine import (
    calculate_gst, get_gst_rate_for_category,
    BudgetEngine, predict_next_month_revenue, calculate_late_fee
)

router = APIRouter(prefix="/api/finance", tags=["finance"])

class GSTRequest(BaseModel):
    base_amount: float
    gst_rate: float = 18.0
    is_interstate: bool = False
    category: Optional[str] = None

class BudgetCheckRequest(BaseModel):
    department_id: int
    amount: float

class LateFeeRequest(BaseModel):
    student_id: str
    semester: Optional[str] = None

@router.post("/gst/calculate")
def calc_gst(req: GSTRequest, current_user: models.User = Depends(auth.get_current_user)):
    rate = get_gst_rate_for_category(req.category) if req.category else req.gst_rate
    result = calculate_gst(req.base_amount, rate, req.is_interstate)
    return result

@router.post("/budget/check")
def check_budget(req: BudgetCheckRequest, db: Session = Depends(get_db),
                 current_user: models.User = Depends(auth.get_current_user)):
    engine = BudgetEngine(db)
    return engine.check_budget(req.department_id, req.amount)

@router.get("/budget/ledger")
def budget_ledger(db: Session = Depends(get_db),
                  current_user: models.User = Depends(auth.get_current_user)):
    depts = db.query(models.Department).all()
    return [{
        "id": d.id, "code": d.code, "name": d.name,
        "budget": d.budget, "spent": d.spent,
        "remaining": d.budget - d.spent,
        "utilization": round(d.spent / d.budget * 100, 1) if d.budget > 0 else 0,
        "alert_threshold": d.alert_threshold_pct,
        "over_threshold": (d.spent / d.budget * 100) >= d.alert_threshold_pct if d.budget > 0 else False
    } for d in depts]

@router.get("/insights")
def insights(db: Session = Depends(get_db),
             current_user: models.User = Depends(auth.get_current_user)):
    prediction = predict_next_month_revenue(db)
    # Fee collection rate
    records = db.query(models.FeeRecord).all()
    total_fee = sum(r.total_fee for r in records)
    total_paid = sum(r.paid_amount for r in records)
    rate = round(total_paid / total_fee * 100, 1) if total_fee > 0 else 0
    # Flagged transactions
    flagged = db.query(models.Transaction).filter(models.Transaction.is_flagged == True).count()
    return {
        "prediction": prediction,
        "collection_rate": rate,
        "total_fee": total_fee,
        "total_paid": total_paid,
        "outstanding": total_fee - total_paid,
        "flagged_transactions": flagged,
    }

@router.get("/gst/summary")
def gst_summary(db: Session = Depends(get_db),
                current_user: models.User = Depends(auth.get_current_user)):
    txns = db.query(models.Transaction).filter(models.Transaction.tax_amount > 0).all()
    total_cgst = sum(t.cgst or 0 for t in txns)
    total_sgst = sum(t.sgst or 0 for t in txns)
    total_igst = sum(t.igst or 0 for t in txns)
    total_tax = total_cgst + total_sgst + total_igst
    by_type = {}
    for t in txns:
        tt = t.tax_type or "UNKNOWN"
        by_type[tt] = by_type.get(tt, 0) + (t.tax_amount or 0)
    return {
        "total_cgst": round(total_cgst, 2), "total_sgst": round(total_sgst, 2),
        "total_igst": round(total_igst, 2), "total_tax": round(total_tax, 2),
        "by_tax_type": by_type, "transaction_count": len(txns)
    }

@router.post("/late-fee")
def calc_late_fee(req: LateFeeRequest, db: Session = Depends(get_db),
                  current_user: models.User = Depends(auth.get_current_user)):
    student = db.query(models.Student).filter(
        models.Student.student_id == req.student_id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    q = db.query(models.FeeRecord).filter(
        models.FeeRecord.student_id == student.id, models.FeeRecord.status != "paid")
    if req.semester:
        q = q.filter(models.FeeRecord.semester == req.semester)
    records = q.all()
    results = []
    for r in records:
        late = calculate_late_fee(r.due_date, r.total_fee) if r.due_date else 0
        results.append({
            "semester": r.semester, "due_amount": r.due_amount,
            "late_fee": late, "total_payable": r.due_amount + late
        })
    return {"student_id": req.student_id, "records": results,
            "total_late_fee": sum(x["late_fee"] for x in results)}
