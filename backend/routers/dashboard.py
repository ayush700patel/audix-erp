from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
from database import get_db
import models, auth
from ml_forecast import SpendForecastModel

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

@router.get("/kpis")
def get_kpis(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    # Fee collection
    total_fees = db.query(func.sum(models.FeeRecord.total_fee)).scalar() or 0
    paid_fees = db.query(func.sum(models.FeeRecord.paid_amount)).scalar() or 0
    collection_rate = (paid_fees / total_fees * 100) if total_fees > 0 else 0

    # Transactions
    total_txns = db.query(models.Transaction).count()
    pending_txns = db.query(models.Transaction).filter(models.Transaction.status == "pending").count()
    flagged_txns = db.query(models.Transaction).filter(models.Transaction.status == "flagged").count()

    # Documents
    total_docs = db.query(models.Document).count()
    synced_docs = db.query(models.Document).filter(models.Document.erp_synced == True).count()

    # Budget
    total_budget = db.query(func.sum(models.Department.budget)).scalar() or 0
    total_spent = db.query(func.sum(models.Department.spent)).scalar() or 0
    budget_util = (total_spent / total_budget * 100) if total_budget > 0 else 0

    # Procurement
    total_prs = db.query(models.ProcurementRequest).count()
    approved_prs = db.query(models.ProcurementRequest).filter(
        models.ProcurementRequest.status == "approved").count()

    return {
        "fee_collection": {"total": total_fees, "collected": paid_fees, "rate": round(collection_rate, 1)},
        "transactions": {"total": total_txns, "pending": pending_txns, "flagged": flagged_txns},
        "documents": {"total": total_docs, "synced": synced_docs},
        "budget": {"total": total_budget, "spent": total_spent, "utilization": round(budget_util, 1)},
        "procurement": {"total": total_prs, "approved": approved_prs},
    }

@router.get("/departments")
def department_summary(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    depts = db.query(models.Department).all()
    result = []
    for d in depts:
        util = (d.spent / d.budget * 100) if d.budget > 0 else 0
        result.append({
            "id": d.id, "code": d.code, "name": d.name,
            "budget": d.budget, "spent": d.spent, "remaining": d.budget - d.spent,
            "utilization": round(util, 1)
        })
    return result

@router.get("/recent_transactions")
def recent_transactions(limit: int = 10, db: Session = Depends(get_db),
                        current_user: models.User = Depends(auth.get_current_user)):
    txns = db.query(models.Transaction).order_by(models.Transaction.created_at.desc()).limit(limit).all()
    return [{"id": t.id, "transaction_id": t.transaction_id, "amount": t.amount,
             "type": t.transaction_type, "status": t.status,
             "date": t.transaction_date.isoformat() if t.transaction_date else None} for t in txns]

@router.get("/audit_trail")
def audit_trail(limit: int = 20, db: Session = Depends(get_db),
                current_user: models.User = Depends(auth.get_current_user)):
    logs = db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc()).limit(limit).all()
    return [{"id": l.id, "action": l.action, "entity_type": l.entity_type,
             "entity_id": l.entity_id, "agent": l.agent_id,
             "timestamp": l.timestamp.isoformat() if l.timestamp else None} for l in logs]

@router.get("/fee_trend")
def fee_trend(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    records = db.query(models.FeeRecord).all()
    semesters = {}
    for r in records:
        sem = r.semester or "Unknown"
        if sem not in semesters:
            semesters[sem] = {"semester": sem, "total": 0, "paid": 0}
        semesters[sem]["total"] += r.total_fee
        semesters[sem]["paid"] += r.paid_amount
    return list(semesters.values())

@router.get("/spend_forecast/{department_id}")
def spend_forecast(department_id: int, db: Session = Depends(get_db),
                   current_user: models.User = Depends(auth.get_current_user)):
    """Get AI-powered spend forecast and budget predictions for a department"""
    # Check if user has access to this department (admin/finance officer only)
    if current_user.role not in ["admin", "finance_officer"] and current_user.department != db.query(models.Department).filter(models.Department.id == department_id).first().code:
        raise HTTPException(status_code=403, detail="Access denied")
    
    model = SpendForecastModel(db)
    return model.get_spend_forecast_report(department_id)

@router.get("/ai_spend_forecast")
def ai_spend_forecast(db: Session = Depends(get_db),
                      current_user: models.User = Depends(auth.get_current_user)):
    """Get all spend forecasts for all departments (admin only)"""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only admins can view all forecasts")
    
    model = SpendForecastModel(db)
    depts = db.query(models.Department).all()
    
    forecasts = []
    for dept in depts:
        forecast = model.get_spend_forecast_report(dept.id)
        forecasts.append(forecast)
    
    return {
        "generated_at": datetime.now().isoformat(),
        "total_departments": len(forecasts),
        "forecasts": forecasts,
        "summary": {
            "high_risk_count": sum(1 for f in forecasts if f.get("budget_utilization_forecast", {}).get("alert_level") == "red"),
            "warning_count": sum(1 for f in forecasts if f.get("budget_utilization_forecast", {}).get("alert_level") == "yellow"),
            "healthy_count": sum(1 for f in forecasts if f.get("budget_utilization_forecast", {}).get("alert_level") == "green")
        }
    }

