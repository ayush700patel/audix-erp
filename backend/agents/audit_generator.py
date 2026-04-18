"""
Auto Audit Generator — Generate self-describing audit trail entries
"""
from datetime import datetime
from sqlalchemy.orm import Session
import json
import models


class AuditDescriptionGenerator:
    """Generate human-readable descriptions for audit actions"""
    
    @staticmethod
    def describe_action(action: str, entity_type: str, entity_id: int, details: dict = None, db: Session = None) -> str:
        """Generate description for audit log action"""
        details = details or {}
        descriptions = {
            "fee_record_deleted": f"Deleted duplicate fee record (ID: {entity_id}) - {details.get('reason', 'Duplicate')}. Student: {details.get('student', 'N/A')}, Semester: {details.get('semester', 'N/A')}",
            
            "transaction_deleted": f"Removed duplicate transaction (ID: {entity_id}) - {details.get('reason', 'Suspicious')}. Amount: ₹{details.get('amount', 0):,.0f}, Ref: {details.get('transaction_id', 'N/A')}",
            
            "fee_marked_paid": f"Marked fee as paid for student {details.get('student_id', 'Unknown')}. Amount: ₹{details.get('amount', 0):,.0f}, Receipt: {details.get('receipt', 'Auto-generated')}",
            
            "transaction_updated": f"Updated transaction (ID: {entity_id}) with status/flags. Changes: {json.dumps(details.get('updates', {}))}",
            
            "fee_payment_processed": f"Processed payment for {details.get('student_name', 'Unknown')}. Amount: ₹{details.get('amount', 0):,.0f}, Semester: {details.get('semester', 'N/A')}",
            
            "flag_suspicious_transaction": f"Flagged transaction {details.get('transaction_id', entity_id)} as suspicious. Reason: {details.get('reason', 'Unusual pattern')}. Amount: ₹{details.get('amount', 0):,.0f}",
            
            "document_uploaded": f"Document uploaded: {details.get('filename', 'Unknown')}. Type: {details.get('file_type', 'N/A')}",
            
            "document_synced": f"Synced document to ERP. Extracted data: Student ID {details.get('student_id', 'N/A')}, Amount: ₹{details.get('amount', 0):,.0f}",
        }
        
        return descriptions.get(action, f"Action: {action} - Entity: {entity_type} (ID: {entity_id})")


class DuplicateAnalyzer:
    """Analyze duplicate patterns in data"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def analyze_fee_duplicates(self) -> dict:
        """Analyze duplicate fee records"""
        all_records = self.db.query(models.FeeRecord).all()
        
        from collections import defaultdict
        by_student_sem = defaultdict(list)
        
        for rec in all_records:
            key = f"{rec.student_id}_{rec.semester}"
            by_student_sem[key].append(rec)
        
        duplicates = {k: v for k, v in by_student_sem.items() if len(v) > 1}
        
        total_duplicate_amount = 0
        for key, recs in duplicates.items():
            sorted_recs = sorted(recs, key=lambda r: r.created_at, reverse=True)
            # Duplicates are all except the latest
            for dup in sorted_recs[1:]:
                total_duplicate_amount += dup.total_fee
        
        return {
            "total_duplicates": len(duplicates),
            "total_duplicate_amount": total_duplicate_amount,
            "by_student_semester": len(duplicates),
            "summary": f"Found {len(duplicates)} student-semester combinations with duplicate records. Total duplicate amount: ₹{total_duplicate_amount:,.0f}"
        }
    
    def analyze_transaction_duplicates(self) -> dict:
        """Analyze duplicate transactions (same vendor, amount, within 48h)"""
        all_txns = self.db.query(models.Transaction).order_by(models.Transaction.created_at).all()
        
        duplicates = []
        checked = set()
        
        for i, txn1 in enumerate(all_txns):
            if i in checked:
                continue
            
            for j, txn2 in enumerate(all_txns[i+1:], start=i+1):
                if j in checked:
                    continue
                
                # Check if duplicates
                if (txn1.vendor_id == txn2.vendor_id and 
                    txn1.amount == txn2.amount and
                    txn1.transaction_date and txn2.transaction_date):
                    
                    time_diff = (txn2.transaction_date - txn1.transaction_date).total_seconds() / 3600
                    
                    if time_diff < 48:
                        duplicates.append({
                            "txn1_id": txn1.transaction_id,
                            "txn2_id": txn2.transaction_id,
                            "amount": txn1.amount,
                            "hours_apart": time_diff
                        })
                        checked.add(j)
        
        return {
            "duplicate_pairs": len(duplicates),
            "duplicates": duplicates,
            "summary": f"Found {len(duplicates)} potential duplicate transaction pairs"
        }
