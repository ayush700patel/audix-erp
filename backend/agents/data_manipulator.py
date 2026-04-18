"""
Data Manipulation Engine — Execute real database operations from NLP commands
Handles: remove duplicates, mark paid, bulk updates, data modifications
"""
import json
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
import models


class DataManipulator:
    """Execute real database mutations based on NLP intent"""
    
    def __init__(self, db: Session, user_id: int):
        self.db = db
        self.user_id = user_id
    
    def _log_audit(self, action: str, entity_type: str, entity_id: int, details: dict):
        """Log operation to audit trail"""
        entry = models.AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            user_id=self.user_id,
            details=json.dumps(details)
        )
        self.db.add(entry)
        self.db.commit()
    
    def remove_duplicates(self, target: str, duplicates: list) -> dict:
        """Remove duplicate records based on NLP detection"""
        removed_count = 0
        failed_count = 0
        removed_ids = []
        
        for dup in duplicates:
            try:
                if dup["type"] == "fee_record":
                    record = self.db.query(models.FeeRecord).filter(
                        models.FeeRecord.id == dup["id"]
                    ).first()
                    if record:
                        student_name = record.student.name if record.student else "Unknown"
                        self._log_audit(
                            "fee_record_deleted",
                            "FeeRecord",
                            dup["id"],
                            {"reason": dup["reason"], "student": student_name, "semester": record.semester}
                        )
                        self.db.delete(record)
                        removed_count += 1
                        removed_ids.append(dup["id"])
                
                elif dup["type"] == "transaction":
                    txn = self.db.query(models.Transaction).filter(
                        models.Transaction.id == dup["id"]
                    ).first()
                    if txn:
                        self._log_audit(
                            "transaction_deleted",
                            "Transaction",
                            dup["id"],
                            {"reason": dup["reason"], "amount": txn.amount, "transaction_id": txn.transaction_id}
                        )
                        self.db.delete(txn)
                        removed_count += 1
                        removed_ids.append(dup["id"])
            
            except Exception as e:
                failed_count += 1
        
        self.db.commit()
        
        return {
            "success": removed_count > 0,
            "removed": removed_count,
            "failed": failed_count,
            "removed_ids": removed_ids,
            "message": f"✅ Removed {removed_count} duplicate records" if removed_count > 0 else "No duplicates removed"
        }
    
    def mark_fees_paid(self, student_id: str, amount: float = None, receipt_number: str = None) -> dict:
        """Mark student fees as paid"""
        student = self.db.query(models.Student).filter(
            models.Student.student_id == student_id
        ).first()
        
        if not student:
            return {"error": f"Student {student_id} not found", "success": False}
        
        fee_records = self.db.query(models.FeeRecord).filter(
            models.FeeRecord.student_id == student.id,
            models.FeeRecord.status != "paid"
        ).all()
        
        if not fee_records:
            return {"message": f"No unpaid fees for {student_id}", "success": False}
        
        marked_count = 0
        for fee in fee_records:
            if amount is None or fee.due_amount == amount:
                fee.status = "paid"
                fee.paid_amount = fee.total_fee
                fee.payment_date = datetime.now()
                fee.receipt_number = receipt_number or f"RCP-{student_id}-{datetime.now().timestamp():.0f}"
                
                self._log_audit(
                    "fee_marked_paid",
                    "FeeRecord",
                    fee.id,
                    {"student_id": student_id, "amount": fee.total_fee, "receipt": fee.receipt_number}
                )
                marked_count += 1
        
        self.db.commit()
        
        return {
            "success": marked_count > 0,
            "marked": marked_count,
            "student_id": student_id,
            "message": f"✅ Marked {marked_count} fee record(s) as paid for {student.name}"
        }
    
    def bulk_update_transactions(self, transaction_ids: list, updates: dict) -> dict:
        """Bulk update multiple transactions"""
        updated_count = 0
        
        for txn_id in transaction_ids:
            txn = self.db.query(models.Transaction).filter(
                models.Transaction.id == txn_id
            ).first()
            
            if not txn:
                continue
            
            if "status" in updates:
                txn.status = updates["status"]
            if "is_flagged" in updates:
                txn.is_flagged = updates["is_flagged"]
            if "flag_reason" in updates:
                txn.flag_reason = updates["flag_reason"]
            
            self._log_audit(
                "transaction_updated",
                "Transaction",
                txn_id,
                {"updates": updates}
            )
            updated_count += 1
        
        self.db.commit()
        
        return {
            "success": updated_count > 0,
            "updated": updated_count,
            "message": f"✅ Updated {updated_count} transaction(s)"
        }
    
    def filter_and_get_data(self, entity_type: str, filters: dict) -> dict:
        """Filter data based on criteria"""
        if entity_type == "students":
            query = self.db.query(models.Student)
            
            if "unpaid_only" in filters and filters["unpaid_only"]:
                query = query.join(models.FeeRecord).filter(
                    models.FeeRecord.status != "paid"
                )
            
            if "department" in filters:
                dept = self.db.query(models.Department).filter(
                    models.Department.code == filters["department"]
                ).first()
                if dept:
                    query = query.filter(models.Student.department_id == dept.id)
            
            results = query.all()
            return {
                "count": len(results),
                "data": [{"id": s.id, "student_id": s.student_id, "name": s.name} for s in results]
            }
        
        elif entity_type == "transactions":
            query = self.db.query(models.Transaction)
            
            if "status" in filters:
                query = query.filter(models.Transaction.status == filters["status"])
            
            if "min_amount" in filters:
                query = query.filter(models.Transaction.amount >= filters["min_amount"])
            
            if "max_amount" in filters:
                query = query.filter(models.Transaction.amount <= filters["max_amount"])
            
            results = query.all()
            return {
                "count": len(results),
                "data": [{"id": t.id, "transaction_id": t.transaction_id, "amount": t.amount, "status": t.status} for t in results]
            }
        
        return {"error": f"Unknown entity type: {entity_type}"}
