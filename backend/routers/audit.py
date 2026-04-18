"""
Audit Trail Router  — /api/audit
GET /api/audit/logs        ← what audit.js calls (flat list with actor_name fields)
GET /api/audit/            ← original structured response
GET /api/audit/export      ← CSV export (binary Response)
GET /api/audit/{audit_id}  ← single record detail
"""
import io, csv as csv_module
from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from database import get_db
import models, auth
from typing import Optional
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/audit", tags=["audit"])


def _serialise(log: models.AuditLog, db: Session) -> dict:
    """Convert an AuditLog row to the flat dict that audit.js expects."""
    user = db.query(models.User).filter(models.User.id == log.user_id).first() if log.user_id else None
    ts = log.timestamp or log.created_at if hasattr(log, "created_at") else None
    # Gracefully handle both column name variants
    ts = getattr(log, "timestamp", None) or getattr(log, "created_at", None)
    entity_type = getattr(log, "entity_type", None) or getattr(log, "resource_type", None) or "system"
    entity_id   = getattr(log, "entity_id",   None) or getattr(log, "resource_id",   None)
    before_val  = getattr(log, "old_value",    None) or getattr(log, "before_value",  None)
    after_val   = getattr(log, "new_value",    None) or getattr(log, "after_value",   None)
    description = getattr(log, "description",  None) or ""
    status      = getattr(log, "status",       None) or "completed"
    return {
        "id":            log.id,
        "action":        log.action or "unknown",
        "actor_id":      log.user_id,
        "actor_name":    user.name if user else "System",
        "actor_role":    user.role if user else "system",
        "resource_type": entity_type,
        "resource_id":   entity_id,
        "description":   description,
        "before_value":  before_val,
        "after_value":   after_val,
        "change_summary": getattr(log, "change_summary", None),
        "ip_address":    getattr(log, "ip_address", None),
        "reason":        getattr(log, "reason", None),
        "status":        status,
        "created_at":    ts.isoformat() if ts else datetime.utcnow().isoformat(),
    }


# ── /api/audit/logs  ─────────────────────────────────────────────────────────
# This is what audit.js calls — returns a flat JSON array
@router.get("/logs")
def get_audit_logs(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
    skip: int = Query(0),
    limit: int = Query(100, le=500),
    start_date: Optional[str] = Query(None),
    end_date:   Optional[str] = Query(None),
    actor_id:   Optional[str] = Query(None),
    action:     Optional[str] = Query(None),
    resource_type: Optional[str] = Query(None),
):
    """Flat list of audit logs — consumed by audit.js"""
    query = db.query(models.AuditLog)

    if start_date:
        try:
            query = query.filter(models.AuditLog.timestamp >= datetime.fromisoformat(start_date))
        except Exception:
            pass
    if end_date:
        try:
            query = query.filter(models.AuditLog.timestamp <= datetime.fromisoformat(end_date))
        except Exception:
            pass
    if action:
        query = query.filter(models.AuditLog.action.ilike(f"%{action}%"))

    ts_col = models.AuditLog.timestamp if hasattr(models.AuditLog, "timestamp") else models.AuditLog.created_at

    logs = query.order_by(ts_col.desc()).offset(skip).limit(limit).all()
    return JSONResponse(content=[_serialise(log, db) for log in logs])


# ── /api/audit/  ─────────────────────────────────────────────────────────────
@router.get("/")
def get_audit_trail(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
    limit: int = Query(50, le=500),
    offset: int = Query(0),
):
    total = db.query(models.AuditLog).count()
    ts_col = models.AuditLog.timestamp if hasattr(models.AuditLog, "timestamp") else models.AuditLog.created_at
    logs = db.query(models.AuditLog).order_by(ts_col.desc()).offset(offset).limit(limit).all()
    return JSONResponse(content={"total": total, "limit": limit, "offset": offset,
            "data": [_serialise(log, db) for log in logs]})


# ── /api/audit/export  ─────────────────────────────────────────────────────────
@router.get("/export")
def export_audit_csv(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
    days: int = Query(30),
):
    """Export audit trail as a real CSV binary Response."""
    start_date = datetime.utcnow() - timedelta(days=days)
    ts_col = models.AuditLog.timestamp if hasattr(models.AuditLog, "timestamp") else models.AuditLog.created_at
    logs = db.query(models.AuditLog).filter(ts_col >= start_date).order_by(ts_col.desc()).all()

    buf = io.StringIO()
    w = csv_module.writer(buf, lineterminator="\r\n")
    w.writerow(["Timestamp", "User", "Role", "Action", "Resource Type",
                "Resource ID", "Before", "After", "Description", "Status"])
    for log in logs:
        row = _serialise(log, db)
        w.writerow([
            row["created_at"], row["actor_name"], row["actor_role"],
            row["action"], row["resource_type"], row["resource_id"] or "",
            row["before_value"] or "", row["after_value"] or "",
            row["description"], row["status"],
        ])

    fname = f"audit_trail_{datetime.utcnow().strftime('%Y%m%d_%H%M')}.csv"
    return Response(
        content=buf.getvalue().encode("utf-8-sig"),  # utf-8-sig = Excel-friendly BOM
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


# ── /api/audit/{id}  ─────────────────────────────────────────────────────────
@router.get("/{audit_id}")
def get_audit_detail(
    audit_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    log = db.query(models.AuditLog).filter(models.AuditLog.id == audit_id).first()
    if not log:
        from fastapi import HTTPException
        raise HTTPException(404, "Audit log not found")
    return _serialise(log, db)
