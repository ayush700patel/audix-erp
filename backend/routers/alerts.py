from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
import models, auth, json
from agents.intelligence_agent import IntelligenceAgent
from agents.audit_generator import DuplicateAnalyzer

router = APIRouter(prefix="/api/alerts", tags=["alerts"])

@router.get("")
def list_alerts(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    alerts = db.query(models.Alert).order_by(models.Alert.created_at.desc()).limit(50).all()
    return [{
        "id": a.id,
        "type": a.alert_type,
        "severity": a.severity,
        "title": a.title,
        "message": a.message,
        "entity_type": a.entity_type,
        "entity_id": a.entity_id,
        "created_at": a.created_at.isoformat()
    } for a in alerts]

@router.post("/generate")
def generate_alerts(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    intel = IntelligenceAgent(db)
    res = intel.generate_smart_alerts()
    return res

@router.get("/anomalies")
def get_anomalies(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    intel = IntelligenceAgent(db)
    return intel.detect_anomalies()

@router.get("/duplicates")
def detect_duplicates(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Detect duplicate fee records and transactions"""
    analyzer = DuplicateAnalyzer(db)
    fee_dups = analyzer.analyze_fee_duplicates()
    txn_dups = analyzer.analyze_transaction_duplicates()
    return {
        "fee_duplicates": fee_dups,
        "transaction_duplicates": txn_dups,
        "total_issues": fee_dups["total_duplicates"] + txn_dups["duplicate_pairs"]
    }

@router.get("/audit-trail")
def get_audit_trail(skip: int = 0, limit: int = 50, entity_type: str = None, 
                    db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Get comprehensive audit trail with detailed change descriptions"""
    query = db.query(models.AuditLog)
    
    if entity_type:
        query = query.filter(models.AuditLog.entity_type == entity_type)
    
    logs = query.order_by(models.AuditLog.timestamp.desc()).offset(skip).limit(limit).all()
    
    result = []
    for log in logs:
        # Get user who made the change
        user = db.query(models.User).filter(models.User.id == log.user_id).first() if log.user_id else None
        
        # Parse details
        details = {}
        if log.details:
            try:
                details = json.loads(log.details)
            except:
                pass
        
        # Generate human-readable description
        description = _generate_audit_description(log, details, user, db)
        
        result.append({
            "id": log.id,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role
            } if user else None,
            "agent": log.agent_id,
            "details": details,
            "description": description,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            "changes": details.get("changes") if isinstance(details, dict) else None
        })
    
    return result

def _generate_audit_description(log: models.AuditLog, details: dict, user: models.User, db: Session) -> str:
    """Generate human-readable description of audit log entry"""
    user_name = user.name if user else "System"
    timestamp_str = log.timestamp.strftime("%d %b %Y, %I:%M %p") if log.timestamp else "Unknown time"
    
    # Build description based on action
    if log.action == "field_update_add":
        field = details.get("field", "unknown field")
        amount = details.get("amount", 0)
        return f"{user_name} added ₹{amount:,.0f} to {field} ({timestamp_str})"
    
    elif log.action == "field_update_subtract":
        field = details.get("field", "unknown field")
        amount = details.get("amount", 0)
        return f"{user_name} subtracted ₹{amount:,.0f} from {field} ({timestamp_str})"
    
    elif log.action == "transaction_created":
        amount = details.get("amount", 0)
        txn_type = details.get("type", "Transaction")
        return f"{user_name} created {txn_type} for ₹{amount:,.0f} ({timestamp_str})"
    
    elif log.action == "transaction_approved":
        amount = details.get("amount", 0)
        return f"{user_name} approved transaction for ₹{amount:,.0f} ({timestamp_str})"
    
    elif log.action == "transaction_flagged":
        reason = details.get("reason", "Suspicious activity detected")
        return f"{user_name} flagged transaction: {reason} ({timestamp_str})"
    
    elif log.action == "fee_marked_paid":
        student_id = details.get("student_id", "Unknown")
        amount = details.get("amount", 0)
        return f"{user_name} marked fee paid for {student_id} (₹{amount:,.0f}) ({timestamp_str})"
    
    elif log.action == "document_synced":
        doc_type = details.get("document_type", "Document")
        return f"{user_name} synced {doc_type} to ERP ({timestamp_str})"
    
    elif log.action == "query_unpaid_students":
        count = details.get("count", 0)
        total = details.get("total_due", 0)
        return f"{user_name} queried unpaid students: {count} records, ₹{total:,.0f} total ({timestamp_str})"
    
    elif log.action == "procurement_request_created":
        pr_num = details.get("pr_number", "PR-???")
        amount = details.get("amount", 0)
        return f"{user_name} created procurement request {pr_num} for ₹{amount:,.0f} ({timestamp_str})"
    
    elif log.action == "duplicate_removed":
        count = details.get("count", 1)
        return f"{user_name} removed {count} duplicate record(s) ({timestamp_str})"
    
    else:
        return f"{user_name} performed '{log.action}' on {log.entity_type} ID:{log.entity_id} ({timestamp_str})"

@router.get("/audit-trail/changes/{entity_type}/{entity_id}")
def get_entity_changes(entity_type: str, entity_id: int, 
                       db: Session = Depends(get_db), 
                       current_user: models.User = Depends(auth.get_current_user)):
    """Get detailed change history for a specific entity"""
    logs = db.query(models.AuditLog).filter(
        models.AuditLog.entity_type == entity_type,
        models.AuditLog.entity_id == entity_id
    ).order_by(models.AuditLog.timestamp.desc()).all()
    
    changes = []
    for log in logs:
        user = db.query(models.User).filter(models.User.id == log.user_id).first() if log.user_id else None
        details = {}
        if log.details:
            try:
                details = json.loads(log.details)
            except:
                pass
        
        # Extract field changes
        if "old_value" in details and "new_value" in details:
            change_item = {
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
                "user": user.name if user else "System",
                "action": log.action,
                "field": details.get("field", "unknown"),
                "old_value": details.get("old_value"),
                "new_value": details.get("new_value"),
                "change_description": f"Changed from {details.get('old_value')} to {details.get('new_value')}"
            }
            changes.append(change_item)
    
    return {
        "entity_type": entity_type,
        "entity_id": entity_id,
        "total_changes": len(changes),
        "changes": changes
    }

    from agents.audit_generator import AuditDescriptionGenerator
    
    query = db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc())
    
    if entity_type:
        query = query.filter(models.AuditLog.entity_type == entity_type)
    
    logs = query.offset(skip).limit(limit).all()
    
    result = []
    for log in logs:
        description = AuditDescriptionGenerator.describe_action(
            log.action, log.entity_type, log.entity_id,
            dict(eval(log.details)) if log.details else {}
        )
        result.append({
            "id": log.id,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "description": description,
            "user_id": log.user_id,
            "agent_id": log.agent_id,
            "timestamp": log.timestamp.isoformat() if log.timestamp else None
        })
    
    return result
