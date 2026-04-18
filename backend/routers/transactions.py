"""
Upgraded Transactions Router — adds GST, fraud detection, duplicate check
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
import models, auth
from pydantic import BaseModel
from financial_engine import calculate_gst, BudgetEngine, FraudDetector
import uuid
from datetime import datetime

router = APIRouter(prefix="/api/transactions", tags=["transactions"])

class CreateTxnRequest(BaseModel):
    amount: float
    transaction_type: str
    description: Optional[str] = ""
    department_id: Optional[int] = None
    vendor_id: Optional[int] = None
    student_id: Optional[int] = None
    gst_rate: Optional[float] = None
    is_interstate: bool = False

@router.get("/")
def list_transactions(
    status: Optional[str] = None,
    transaction_type: Optional[str] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    q = db.query(models.Transaction)
    if status:
        q = q.filter(models.Transaction.status == status)
    if transaction_type:
        q = q.filter(models.Transaction.transaction_type == transaction_type)
    return q.order_by(models.Transaction.created_at.desc()).limit(limit).all()

@router.post("/")
def create_transaction(req: CreateTxnRequest, db: Session = Depends(get_db),
                       current_user: models.User = Depends(auth.get_current_user)):
    if current_user.role in ("auditor", "student"):
        raise HTTPException(403, "Insufficient permissions")

    gst_data = calculate_gst(req.amount, req.gst_rate or 0, req.is_interstate)
    budget_engine = BudgetEngine(db)
    fraud_detector = FraudDetector(db)

    if req.department_id:
        budget_check = budget_engine.check_budget(req.department_id, req.amount)
        if not budget_check["ok"]:
            raise HTTPException(400, f"Budget insufficient: {budget_check['reason']}")

    fraud = fraud_detector.analyze_transaction(req.amount, req.vendor_id, req.transaction_type)

    txn_id = f"TXN-{str(uuid.uuid4())[:8].upper()}"
    txn = models.Transaction(
        transaction_id=txn_id,
        amount=gst_data["total"] if req.gst_rate else req.amount,
        base_amount=req.amount,
        tax_amount=gst_data["tax_amount"] if req.gst_rate else 0,
        tax_type=gst_data["tax_type"] if req.gst_rate else None,
        cgst=gst_data["cgst"], sgst=gst_data["sgst"], igst=gst_data["igst"],
        gst_rate=req.gst_rate or 0,
        transaction_type=req.transaction_type,
        status="flagged" if fraud["is_suspicious"] else "pending",
        description=req.description,
        department_id=req.department_id,
        vendor_id=req.vendor_id,
        student_id=req.student_id,
        is_flagged=fraud["is_suspicious"],
        flag_reason="; ".join(fraud["flags"]) if fraud["flags"] else None,
        created_by=current_user.id
    )
    db.add(txn)
    db.flush()

    if req.department_id:
        budget_engine.debit_budget(req.department_id, req.amount)
    if fraud["is_suspicious"]:
        fraud_detector.create_fraud_alert(txn.id, fraud["flags"], fraud["risk_score"])

    log = models.AuditLog(action="create_transaction", entity_type="transaction",
                          entity_id=txn.id, user_id=current_user.id)
    db.add(log)
    db.commit()
    db.refresh(txn)
    return {"id": txn.id, "transaction_id": txn_id, "status": txn.status,
            "amount": txn.amount, "gst_breakdown": gst_data,
            "is_flagged": txn.is_flagged, "flag_reason": txn.flag_reason}

@router.get("/stats")
def stats(db: Session = Depends(get_db),
          current_user: models.User = Depends(auth.get_current_user)):
    total = db.query(models.Transaction).count()
    approved = db.query(models.Transaction).filter(models.Transaction.status == "approved").count()
    pending = db.query(models.Transaction).filter(models.Transaction.status == "pending").count()
    flagged = db.query(models.Transaction).filter(models.Transaction.is_flagged == True).count()
    total_val = db.query(models.Transaction).with_entities(
        models.Transaction.amount).filter(models.Transaction.status == "approved").all()
    return {"total": total, "approved": approved, "pending": pending, "flagged": flagged,
            "total_value": sum(t[0] for t in total_val)}

@router.patch("/{txn_id}/approve")
def approve(txn_id: int, db: Session = Depends(get_db),
            current_user: models.User = Depends(auth.get_current_user)):
    """Approve transaction (Admin/Head only)"""
    # RBAC: Only admin can approve transactions
    if current_user.role not in ["admin"]:
        raise HTTPException(403, "Only administrators can approve transactions")
    
    txn = db.query(models.Transaction).filter(models.Transaction.id == txn_id).first()
    if not txn:
        raise HTTPException(404, "Transaction not found")
    
    if txn.status not in ["pending", "flagged"]:
        raise HTTPException(400, f"Transaction cannot be approved from '{txn.status}' status")
    
    txn.status = "approved"
    txn.approved_by = current_user.id
    
    log = models.AuditLog(
        action="transaction_approved", 
        entity_type="transaction",
        entity_id=txn.id, 
        user_id=current_user.id,
        details=f"Transaction {txn.transaction_id} (₹{txn.amount}) approved"
    )
    db.add(log)
    db.commit()
    return {"message": "✅ Transaction Approved", "transaction_id": txn.transaction_id, "amount": txn.amount}

@router.patch("/{txn_id}/flag")
def flag_transaction(txn_id: int, reason: str = "Manual flag",
                     db: Session = Depends(get_db),
                     current_user: models.User = Depends(auth.get_current_user)):
    """Flag transaction for suspicious activity (Admin/Auditor)"""
    # RBAC: Admin and Auditors can flag
    if current_user.role not in ["admin", "auditor"]:
        raise HTTPException(403, "Only administrators and auditors can flag transactions")
    
    txn = db.query(models.Transaction).filter(models.Transaction.id == txn_id).first()
    if not txn:
        raise HTTPException(404, "Transaction not found")
    
    txn.is_flagged = True
    txn.flag_reason = reason
    txn.status = "flagged"
    
    log = models.AuditLog(
        action="transaction_flagged",
        entity_type="transaction", 
        entity_id=txn.id,
        user_id=current_user.id,
        details=f"Transaction {txn.transaction_id} flagged: {reason}"
    )
    db.add(log)
    db.commit()
    return {"message": "⚠️ Transaction Flagged", "transaction_id": txn.transaction_id, "reason": reason}
