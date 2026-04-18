"""
Enhanced Audit Logger with Detailed Action Tracking
Provides comprehensive audit trail with descriptions of what changed
"""
import json
from datetime import datetime
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
import models


class DetailedAuditLogger:
    """Enhanced audit logging with action descriptions and change tracking"""
    
    ACTION_DESCRIPTIONS = {
        "view": {
            "Transaction": "Viewed transaction #{entity_id}",
            "FeeRecord": "Viewed fee record #{entity_id}",
            "User": "Viewed user #{entity_id}",
            "AuditLog": "Viewed audit trail",
        },
        "create": {
            "Transaction": "Created new transaction: {old_value} → {new_value}",
            "FeeRecord": "Created fee record for {details}",
            "ProcurementRequest": "Created PR #{entity_id}: {details}",
            "Document": "Uploaded document: {details}",
        },
        "update": {
            "Transaction": "Updated transaction status: {old_value} → {new_value}",
            "FeeRecord": "Modified fee record: {old_value} → {new_value}",
            "User": "Updated user info: {details}",
        },
        "approve": {
            "Transaction": "Approved transaction: {details}",
            "ProcurementRequest": "Approved PR #{entity_id}",
        },
        "reject": {
            "Transaction": "Rejected transaction #{entity_id}: {reason}",
            "ProcurementRequest": "Rejected PR: {reason}",
        },
        "flag": {
            "Transaction": "Flagged transaction #{entity_id}: {reason}",
        },
        "delete": {
            "Document": "Deleted document: {details}",
            "ProcurementRequest": "Archived PR #{entity_id}",
        },
        "sync": {
            "Document": "Synced document to ERP: {details}",
        },
        "export": {
            "Report": "Generated {details} report",
        },
        "batch_update": {
            "FeeRecord": "Batch updated {count} fee records: {details}",
        }
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_action(self,
                   action: str,
                   entity_type: str,
                   user_id: int,
                   entity_id: Optional[int] = None,
                   old_value: Optional[str] = None,
                   new_value: Optional[str] = None,
                   reason: Optional[str] = None,
                   details: Optional[Dict[str, Any]] = None,
                   ip_address: Optional[str] = None) -> models.AuditLog:
        """
        Log detailed action to audit trail
        
        Args:
            action: What action was performed (create, update, approve, delete, etc.)
            entity_type: What was affected (Transaction, FeeRecord, etc.)
            user_id: Who performed it
            entity_id: ID of affected entity
            old_value: Previous value (for updates)
            new_value: Current value (for updates)
            reason: Why it was done
            details: Additional JSON details
            ip_address: Source IP
        
        Returns:
            Created AuditLog entry
        """
        
        # Generate human-readable description
        description = self._generate_description(action, entity_type, old_value, new_value, reason, details)
        
        # Determine success based on presence of error
        status = "completed" if not details or details.get("error") is None else "failed"
        error_msg = details.get("error") if details else None
        
        audit_log = models.AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_value=old_value,
            new_value=new_value,
            description=description,
            reason=reason,
            ip_address=ip_address,
            agent_id="manual_operation",
            details=json.dumps(details) if details else None,
            status=status,
            error_message=error_msg,
            timestamp=datetime.utcnow()
        )
        
        self.db.add(audit_log)
        self.db.commit()
        
        # Trigger notifications if needed
        self._trigger_notifications(audit_log)
        
        return audit_log
    
    def _generate_description(self, action: str, entity_type: str,
                            old_value: Optional[str] = None,
                            new_value: Optional[str] = None,
                            reason: Optional[str] = None,
                            details: Optional[Dict] = None) -> str:
        """Generate human-readable description based on action details"""
        
        template = self.ACTION_DESCRIPTIONS.get(action, {}).get(entity_type, f"{action} {entity_type}")
        
        # Format template with variables
        desc_vars = {
            "entity_id": "ID",
            "old_value": old_value or "N/A",
            "new_value": new_value or "N/A",
            "reason": reason or "No reason specified",
            "details": json.dumps(details) if details else "No details",
            "count": details.get("count") if details else 0
        }
        
        try:
            return template.format(**desc_vars)
        except KeyError:
            return f"{action}: {entity_type}"
    
    def _trigger_notifications(self, audit_log: models.AuditLog):
        """Create notifications for important audit events"""
        
        # High-value transaction flagged
        if audit_log.action == "flag" and audit_log.entity_type == "Transaction":
            notification = models.NotificationLog(
                user_id=audit_log.user_id,
                notification_type="fraud_alert",
                subject=f"High-Value Transaction Flagged",
                message=audit_log.description,
                triggered_by_audit_id=audit_log.id
            )
            self.db.add(notification)
        
        # PR approval needed
        if audit_log.action == "create" and audit_log.entity_type == "ProcurementRequest":
            # Notify heads/admins
            heads = self.db.query(models.User).filter(
                models.User.role.in_(["head", "admin"])
            ).all()
            
            for head in heads:
                notification = models.NotificationLog(
                    user_id=head.id,
                    notification_type="approval_needed",
                    subject=f"New Procurement Request Awaiting Approval",
                    message=audit_log.description,
                    triggered_by_audit_id=audit_log.id
                )
                self.db.add(notification)
        
        # High-value transaction approval
        if audit_log.action == "approve" and audit_log.entity_type == "Transaction":
            notification = models.NotificationLog(
                user_id=audit_log.user_id,
                notification_type="transaction_approved",
                subject=f"Transaction Approved",
                message=f"High-value transaction {audit_log.entity_id} has been approved",
                triggered_by_audit_id=audit_log.id
            )
            self.db.add(notification)
        
        self.db.commit()
    
    def get_audit_trail(self, entity_type: Optional[str] = None,
                       entity_id: Optional[int] = None,
                       action_filter: Optional[str] = None,
                       limit: int = 50) -> list:
        """Retrieve audit trail with filtering"""
        
        query = self.db.query(models.AuditLog)
        
        if entity_type:
            query = query.filter(models.AuditLog.entity_type == entity_type)
        
        if entity_id:
            query = query.filter(models.AuditLog.entity_id == entity_id)
        
        if action_filter:
            query = query.filter(models.AuditLog.action == action_filter)
        
        return query.order_by(models.AuditLog.timestamp.desc()).limit(limit).all()
    
    def get_action_summary(self, audit_log: models.AuditLog) -> Dict[str, Any]:
        """Get comprehensive summary of an action for display"""
        
        details = json.loads(audit_log.details) if audit_log.details else {}
        
        user = self.db.query(models.User).filter(models.User.id == audit_log.user_id).first()
        
        return {
            "id": audit_log.id,
            "action": audit_log.action,
            "entity_type": audit_log.entity_type,
            "entity_id": audit_log.entity_id,
            "user_name": user.name if user else "System",
            "user_role": user.role if user else "N/A",
            "description": audit_log.description,
            "reason": audit_log.reason,
            "old_value": audit_log.old_value,
            "new_value": audit_log.new_value,
            "timestamp": audit_log.timestamp.isoformat(),
            "ip_address": audit_log.ip_address,
            "status": audit_log.status,
            "details": details,
            # Formatted display
            "display_text": self._format_for_display(audit_log),
            "icon": self._get_action_icon(audit_log.action),
            "color": self._get_action_color(audit_log.action),
        }
    
    def _format_for_display(self, audit_log: models.AuditLog) -> str:
        """Format audit log for UI display"""
        user = self.db.query(models.User).filter(models.User.id == audit_log.user_id).first()
        user_name = user.name if user else "System"
        
        base = f"{user_name} {audit_log.action}d {audit_log.entity_type}"
        
        if audit_log.entity_id:
            base += f" #{audit_log.entity_id}"
        
        if audit_log.old_value and audit_log.new_value:
            base += f": {audit_log.old_value} → {audit_log.new_value}"
        
        if audit_log.reason:
            base += f"\nReason: {audit_log.reason}"
        
        return base
    
    def _get_action_icon(self, action: str) -> str:
        """Get icon for action type"""
        icons = {
            "create": "➕",
            "update": "✏️",
            "delete": "🗑️",
            "approve": "✅",
            "reject": "❌",
            "flag": "🚩",
            "view": "👁️",
            "sync": "🔄",
            "export": "📊",
        }
        return icons.get(action, "📝")
    
    def _get_action_color(self, action: str) -> str:
        """Get color for action type (for UI)"""
        colors = {
            "create": "blue",
            "update": "orange",
            "delete": "red",
            "approve": "green",
            "reject": "red",
            "flag": "red",
            "view": "gray",
            "sync": "purple",
            "export": "blue",
        }
        return colors.get(action, "gray")
    
    def generate_audit_summary_report(self, start_date=None, end_date=None,
                                     user_id=None, entity_type=None) -> Dict[str, Any]:
        """Generate comprehensive audit summary report"""
        
        query = self.db.query(models.AuditLog)
        
        if start_date:
            query = query.filter(models.AuditLog.timestamp >= start_date)
        if end_date:
            query = query.filter(models.AuditLog.timestamp <= end_date)
        if user_id:
            query = query.filter(models.AuditLog.user_id == user_id)
        if entity_type:
            query = query.filter(models.AuditLog.entity_type == entity_type)
        
        logs = query.all()
        
        # Aggregate statistics
        action_counts = {}
        entity_counts = {}
        user_activity = {}
        
        for log in logs:
            action_counts[log.action] = action_counts.get(log.action, 0) + 1
            entity_counts[log.entity_type] = entity_counts.get(log.entity_type, 0) + 1
            
            user = self.db.query(models.User).filter(models.User.id == log.user_id).first()
            user_name = user.name if user else f"User {log.user_id}"
            user_activity[user_name] = user_activity.get(user_name, 0) + 1
        
        return {
            "total_actions": len(logs),
            "action_breakdown": action_counts,
            "entity_breakdown": entity_counts,
            "user_activity": user_activity,
            "recent_actions": [self.get_action_summary(log) for log in logs[:20]],
            "period": {
                "start": start_date.isoformat() if start_date else "N/A",
                "end": end_date.isoformat() if end_date else "N/A",
            }
        }
