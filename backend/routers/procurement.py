from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db
import models, auth, json
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
from agents.intelligence_agent import IntelligenceAgent

router = APIRouter(prefix="/api/procurement", tags=["procurement"])

class PRCreateRequest(BaseModel):
    title: str
    description: Optional[str] = None
    quantity: int
    unit_cost: float
    vendor_id: Optional[int] = None
    department_id: int
    gst_amount: Optional[float] = 0

class PRChatRequest(BaseModel):
    message: str

@router.post("/requests/create")
def create_pr(req: PRCreateRequest, db: Session = Depends(get_db),
              current_user: models.User = Depends(auth.get_current_user)):
    """Create procurement request (Office staff and above only)"""
    # RBAC: Only admin and finance_officer can create PRs
    if current_user.role not in ["admin", "finance_officer"]:
        raise HTTPException(status_code=403, 
                          detail="Only office staff (Finance Officer/Admin) can create procurement requests")
    
    # Calculate GST
    gst_rate = 0.18 if req.gst_amount == 0 else (req.gst_amount / 100)
    gst_amount = req.unit_cost * req.quantity * gst_rate
    total_with_gst = (req.unit_cost * req.quantity) + gst_amount
    
    # Check department budget
    dept = db.query(models.Department).filter(models.Department.id == req.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")
    
    if (dept.spent + total_with_gst) > dept.budget:
        raise HTTPException(status_code=400, detail="Insufficient department budget")
    
    # Create PR
    pr = models.ProcurementRequest(
        pr_number=f"PR-{datetime.now().strftime('%Y%m')}-{models.ProcurementRequest.id}",
        title=req.title,
        description=req.description,
        quantity=req.quantity,
        unit_cost=float(req.unit_cost),
        total_cost=float(req.unit_cost * req.quantity),
        gst_amount=float(gst_amount),
        total_with_gst=float(total_with_gst),
        department_id=req.department_id,
        vendor_id=req.vendor_id,
        status="submitted",
        requested_by=current_user.id,
        created_at=datetime.utcnow()
    )
    db.add(pr)
    
    # Log audit trail
    db.add(models.AuditLog(
        action="procurement_request_created",
        entity_type="procurement_request",
        user_id=current_user.id,
        details=json.dumps({
            "pr_number": pr.pr_number,
            "amount": total_with_gst,
            "vendor_id": req.vendor_id,
            "department_id": req.department_id
        })
    ))
    
    db.commit()
    return serialize_pr(pr)


@router.post("/chat")
def procurement_chat(req: PRChatRequest, db: Session = Depends(get_db),
                     current_user: models.User = Depends(auth.get_current_user)):
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from agents.controller import ProcurementAgent
    agent = ProcurementAgent(db)
    result = agent.process_request(req.message, current_user.id)
    return result

@router.get("/requests")
def list_prs(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    prs = db.query(models.ProcurementRequest).order_by(models.ProcurementRequest.created_at.desc()).limit(50).all()
    return [serialize_pr(p) for p in prs]

@router.get("/requests/{pr_id}")
def get_pr(pr_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    pr = db.query(models.ProcurementRequest).filter(models.ProcurementRequest.id == pr_id).first()
    if not pr:
        raise HTTPException(404, "PR not found")
    return serialize_pr(pr)

@router.patch("/requests/{pr_id}/approve")
def approve_pr(pr_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Approve procurement request (Admin/Head only)"""
    # RBAC: Only admin and department heads can approve PRs
    if current_user.role not in ["admin", "head"]:
        raise HTTPException(status_code=403, 
                          detail="Only Admin or Finance Head can approve procurement requests")
    
    pr = db.query(models.ProcurementRequest).filter(models.ProcurementRequest.id == pr_id).first()
    if not pr:
        raise HTTPException(404, "PR not found")
    
    # Check if PR is still pending
    if pr.status != "submitted":
        raise HTTPException(400, f"PR cannot be approved from '{pr.status}' status")
    
    pr.status = "approved"
    pr.approved_by = current_user.id
    pr.updated_at = datetime.utcnow()
    
    # Update department spent amount
    dept = db.query(models.Department).filter(models.Department.id == pr.department_id).first()
    if dept:
        dept.spent += pr.total_with_gst
    
    # Log audit trail
    db.add(models.AuditLog(
        action="procurement_request_approved",
        entity_type="procurement_request",
        entity_id=pr.id,
        user_id=current_user.id,
        details=json.dumps({
            "pr_number": pr.pr_number,
            "amount": pr.total_with_gst,
            "approved_by": current_user.name
        })
    ))
    
    db.commit()
    return {"message": "✅ PR Approved", "pr_number": pr.pr_number, "status": pr.status}

@router.get("/vendors")
def list_vendors(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    vendors = db.query(models.Vendor).all()
    return [{"id": v.id, "vendor_code": v.vendor_code, "name": v.name,
             "category": v.category, "is_verified": v.is_verified, "rating": v.rating,
             "total_payments": v.total_payments, "transaction_count": v.transaction_count} for v in vendors]

@router.get("/stats")
def pr_stats(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    total = db.query(models.ProcurementRequest).count()
    approved = db.query(models.ProcurementRequest).filter(models.ProcurementRequest.status == "approved").count()
    total_value = db.query(func.sum(models.ProcurementRequest.total_cost)).scalar() or 0
    return {"total": total, "approved": approved, "pending": total - approved, "total_value": total_value}


@router.get("/ai-insights")
def ai_insights(
    query: str = "",
    amount: float = 0,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    AI-powered procurement insights:
    - vendor_suggestions: top 3 vendors matching the query keyword
    - spend_forecast: last 6 months spend + predicted next month
    - compliance_flags: policy notes for the given amount
    - budget_info: department budget utilization
    """
    intel = IntelligenceAgent(db)
    
    # 1. Vendor Suggestions (Enhanced with Reliability)
    keywords = query.lower().split() if query else []
    all_vendors = db.query(models.Vendor).filter(
        models.Vendor.is_blacklisted == False
    ).all()

    def vendor_enhanced_score(v):
        rel = intel.get_vendor_reliability(v.id)
        name_words = v.name.lower().split() + (v.category or "").lower().split()
        matches = sum(1 for kw in keywords if any(kw in w for w in name_words))
        return matches * 20 + rel["reliability_score"]

    scored = sorted(all_vendors, key=vendor_enhanced_score, reverse=True)[:3]
    vendor_suggestions = []
    for v in scored:
        rel = intel.get_vendor_reliability(v.id)
        vendor_suggestions.append({
            "id": v.id,
            "name": v.name,
            "category": v.category,
            "rating": v.rating,
            "reliability_score": rel["reliability_score"],
            "risk_level": rel["risk_level"],
            "gst_rate": _gst_rate_for(v.category),
        })

    # 2. Spend Forecast (Intelligence Agent Linear Trend)
    dept = db.query(models.Department).first() # Default
    spend_forecast = []
    if dept:
        # Get last 6 months historical
        for i in range(5, -1, -1):
            date = datetime.utcnow() - timedelta(days=i*30)
            month = date.strftime("%b %Y")
            val = db.query(func.sum(models.ProcurementRequest.total_cost)).filter(
                models.ProcurementRequest.department_id == dept.id,
                models.ProcurementRequest.created_at >= date.replace(day=1, hour=0, minute=0, second=0),
                models.ProcurementRequest.created_at < (date.replace(day=1) + timedelta(days=32)).replace(day=1)
            ).scalar() or 0
            spend_forecast.append({"month": month, "spend": float(val)})
        
        pred = intel.predict_budget_overrun(dept.id)
        spend_forecast.append({"month": "AI Predicted", "spend": pred["next_month_projected"], "predicted": True})

    # 3. Compliance Flags (Budget Based)
    compliance_flags = []
    if amount > 750000:
        compliance_flags.append({"level": "critical", "msg": "⛔ Exceeds ₹7.5L — Board-level approval required"})
    elif amount > 200000:
        compliance_flags.append({"level": "warning", "msg": "🟡 High Value Purchase — Finance Officer review triggered"})
    
    if dept:
        pred = intel.predict_budget_overrun(dept.id)
        if (dept.spent + amount) > dept.budget:
            compliance_flags.append({"level": "critical", "msg": "🚫 BUDGET EXCEEDED — Purchase will overdraw department funds"})
        elif (dept.spent + amount) > dept.budget * 0.85:
            compliance_flags.append({"level": "error", "msg": f"⚠️ Budget Warning — Utilization will reach {round(((dept.spent+amount)/dept.budget)*100)}%"})

    # 4. Budget Info
    budget_info = None
    if dept:
        utilization = (dept.spent / dept.budget) * 100
        budget_info = {
            "name": dept.name,
            "budget": float(dept.budget),
            "spent": float(dept.spent),
            "remaining": float(dept.budget - dept.spent),
            "utilization_pct": round(utilization, 1),
            "will_exceed": (dept.spent + amount) > dept.budget,
        }

    return {
        "vendor_suggestions": vendor_suggestions,
        "spend_forecast": spend_forecast,
        "compliance_flags": compliance_flags,
        "budget_info": budget_info,
    }


def _gst_rate_for(category: str) -> float:
    cat = (category or "").lower()
    if any(k in cat for k in ["electronics", "computer", "laptop", "equipment", "lab"]):
        return 18.0
    if any(k in cat for k in ["furniture", "chair", "table", "office"]):
        return 12.0
    if any(k in cat for k in ["stationery", "book", "print"]):
        return 5.0
    if "service" in cat:
        return 18.0
    return 12.0


def serialize_pr(p):
    return {
        "id": p.id, "pr_number": p.pr_number, "title": p.title,
        "description": p.description, "quantity": p.quantity,
        "unit_cost": p.unit_cost, "total_cost": p.total_cost,
        "gst_amount": p.gst_amount, "total_with_gst": p.total_with_gst,
        "status": p.status, "policy_compliant": p.policy_compliant,
        "department_id": p.department_id, "vendor_id": p.vendor_id,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }
