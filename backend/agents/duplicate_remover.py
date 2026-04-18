"""
Duplicate Removal Engine — Identify & Clean Duplicate Records
For Fee Report: removes duplicate student names and transactions
"""

from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
import models
import difflib
from dataclasses import dataclass

@dataclass
class DuplicateGroup:
    """Represents a group of duplicate records."""
    records: List
    record_ids: List[int]
    similarity_score: float
    reason: str
    recommended_action: str

class DuplicateDetector:
    """Detect duplicate records in fee data."""
    
    def __init__(self, db: Session):
        self.db = db
        self.name_similarity_threshold = 0.85  # 85% similarity = duplicate
    
    def find_duplicate_students(self) -> List[DuplicateGroup]:
        """
        Find students with duplicate or similar names.
        Returns groups of potential duplicates.
        """
        students = self.db.query(models.Student).all()
        if not students:
            return []
        
        duplicates = []
        checked = set()
        
        for i, student1 in enumerate(students):
            if student1.id in checked:
                continue
            
            similar_group = [student1]
            group_ids = [student1.id]
            
            for j in range(i + 1, len(students)):
                student2 = students[j]
                if student2.id in checked:
                    continue
                
                # Check name similarity
                similarity = difflib.SequenceMatcher(
                    None,
                    student1.name.lower(),
                    student2.name.lower()
                ).ratio()
                
                if similarity >= self.name_similarity_threshold:
                    similar_group.append(student2)
                    group_ids.append(student2.id)
                    checked.add(student2.id)
            
            if len(similar_group) > 1:
                duplicates.append(DuplicateGroup(
                    records=similar_group,
                    record_ids=group_ids,
                    similarity_score=similarity,
                    reason="Similar student names detected",
                    recommended_action="merge_manually"
                ))
                checked.add(student1.id)
        
        return duplicates
    
    def find_duplicate_fee_records(self, time_window_hours: int = 48) -> List[DuplicateGroup]:
        """
        Find duplicate fee transactions:
        - Same student
        - Same/similar amount
        - Within 48 hours
        """
        fee_records = self.db.query(models.FeeRecord).all()
        if not fee_records:
            return []
        
        duplicates = []
        checked = set()
        
        for i, fee1 in enumerate(fee_records):
            if fee1.id in checked:
                continue
            
            duplicate_group = [fee1]
            group_ids = [fee1.id]
            
            for j in range(i + 1, len(fee_records)):
                fee2 = fee_records[j]
                if fee2.id in checked:
                    continue
                
                # Check if same student
                if fee1.student_id != fee2.student_id:
                    continue
                
                # Check if same amount (within 1% tolerance)
                amount_diff = abs(fee1.due_amount - fee2.due_amount)
                max_amount = max(fee1.due_amount, fee2.due_amount)
                if max_amount > 0:
                    amount_variance = (amount_diff / max_amount) * 100
                else:
                    amount_variance = 0
                
                if amount_variance > 1:  # More than 1% difference
                    continue
                
                # Check if within time window
                if fee1.created_at and fee2.created_at:
                    time_diff = abs((fee1.created_at - fee2.created_at).total_seconds() / 3600)
                    if time_diff > time_window_hours:
                        continue
                
                # This is a duplicate
                duplicate_group.append(fee2)
                group_ids.append(fee2.id)
                checked.add(fee2.id)
            
            if len(duplicate_group) > 1:
                duplicates.append(DuplicateGroup(
                    records=duplicate_group,
                    record_ids=group_ids,
                    similarity_score=1.0,
                    reason=f"Same student, amount, and within {time_window_hours}h",
                    recommended_action="delete_duplicates"
                ))
                checked.add(fee1.id)
        
        return duplicates
    
    def find_suspicious_patterns(self) -> List[DuplicateGroup]:
        """
        Find suspicious patterns:
        - Multiple payments from same student in short time
        - Round number patterns
        - Unusual amounts
        """
        suspicious = []
        students = self.db.query(models.Student).all()
        
        for student in students:
            fee_records = self.db.query(models.FeeRecord).filter(
                models.FeeRecord.student_id == student.id
            ).order_by(models.FeeRecord.created_at).all()
            
            if len(fee_records) < 2:
                continue
            
            # Check for multiple payments in short time
            for i in range(len(fee_records) - 1):
                current = fee_records[i]
                next_record = fee_records[i + 1]
                
                if current.created_at and next_record.created_at:
                    time_diff = (next_record.created_at - current.created_at).total_seconds() / 3600
                    
                    if time_diff < 3:  # Less than 3 hours apart
                        suspicious.append(DuplicateGroup(
                            records=[current, next_record],
                            record_ids=[current.id, next_record.id],
                            similarity_score=1.0,
                            reason="Multiple payments within 3 hours",
                            recommended_action="review_manually"
                        ))
        
        return suspicious

class DeduplicationEngine:
    """Perform deduplication actions."""
    
    def __init__(self, db: Session, user_id: int):
        self.db = db
        self.user_id = user_id
        self.detector = DuplicateDetector(db)
    
    def remove_duplicate_fee_records(self, keep_id: int, remove_ids: List[int]) -> Dict:
        """
        Remove duplicate fee records, keeping one.
        Log which records were removed.
        """
        removed_count = 0
        removed_ids = []
        
        for record_id in remove_ids:
            record = self.db.query(models.FeeRecord).filter(
                models.FeeRecord.id == record_id
            ).first()
            
            if record:
                self.db.delete(record)
                removed_count += 1
                removed_ids.append(record_id)
        
        self.db.commit()
        
        # Log the action
        from agents.audit_generator import create_audit_log, ChangeType
        create_audit_log(
            self.db,
            self.user_id,
            ChangeType.DELETE,
            "FeeRecord",
            keep_id,
            context=f"Removed {removed_count} duplicate records: {removed_ids}"
        )
        
        return {
            'success': True,
            'message': f'Removed {removed_count} duplicate fee records',
            'kept_id': keep_id,
            'removed_ids': removed_ids
        }
    
    def merge_students(self, primary_id: int, duplicate_ids: List[int]) -> Dict:
        """
        Merge duplicate students into one record.
        Move all transactions from duplicates to primary.
        """
        primary = self.db.query(models.Student).filter(
            models.Student.id == primary_id
        ).first()
        
        if not primary:
            return {'success': False, 'message': 'Primary student not found'}
        
        merged_records = 0
        removed_ids = []
        
        for dup_id in duplicate_ids:
            dup_student = self.db.query(models.Student).filter(
                models.Student.id == dup_id
            ).first()
            
            if dup_student:
                # Move fee records
                fee_records = self.db.query(models.FeeRecord).filter(
                    models.FeeRecord.student_id == dup_id
                ).all()
                
                for fee in fee_records:
                    fee.student_id = primary_id
                
                # Move transactions
                transactions = self.db.query(models.Transaction).filter(
                    models.Transaction.student_id == dup_id
                ).all()
                
                for txn in transactions:
                    txn.student_id = primary_id
                
                # Delete duplicate student
                self.db.delete(dup_student)
                merged_records += 1
                removed_ids.append(dup_id)
        
        self.db.commit()
        
        # Log the action
        from agents.audit_generator import create_audit_log, ChangeType
        create_audit_log(
            self.db,
            self.user_id,
            ChangeType.UPDATE,
            "Student",
            primary_id,
            context=f"Merged {merged_records} duplicate student records: {removed_ids}"
        )
        
        return {
            'success': True,
            'message': f'Merged {merged_records} student records',
            'primary_id': primary_id,
            'merged_ids': removed_ids
        }
    
    def clean_fee_report(self, aggressive: bool = False) -> Dict:
        """
        Clean fee report:
        - Remove exact duplicates (same student, amount, time)
        - Optionally remove suspicious patterns
        Returns: summary of cleaning actions
        """
        report = {
            'exact_duplicates_found': 0,
            'exact_duplicates_removed': 0,
            'suspicious_patterns_found': 0,
            'actions_taken': []
        }
        
        # Find exact duplicates
        duplicates = self.detector.find_duplicate_fee_records()
        report['exact_duplicates_found'] = sum(len(d.record_ids) for d in duplicates)
        
        # Remove duplicates (keep first, remove rest)
        for dup_group in duplicates:
            keep_id = dup_group.record_ids[0]
            remove_ids = dup_group.record_ids[1:]
            
            result = self.remove_duplicate_fee_records(keep_id, remove_ids)
            report['exact_duplicates_removed'] += len(remove_ids)
            report['actions_taken'].append({
                'type': 'removed_duplicates',
                'kept': keep_id,
                'removed': remove_ids,
                'reason': dup_group.reason
            })
        
        # Find suspicious patterns if aggressive
        if aggressive:
            suspicious = self.detector.find_suspicious_patterns()
            report['suspicious_patterns_found'] = len(suspicious)
            
            for suspicious_group in suspicious:
                report['actions_taken'].append({
                    'type': 'flagged_suspicious',
                    'record_ids': suspicious_group.record_ids,
                    'reason': suspicious_group.reason
                })
        
        return report

class DeduplicationReport:
    """Generate reports on deduplication results."""
    
    @staticmethod
    def format_duplicate_summary(db: Session) -> str:
        """Generate text summary of duplicate status."""
        detector = DuplicateDetector(db)
        
        student_dups = detector.find_duplicate_students()
        fee_dups = detector.find_duplicate_fee_records()
        suspicious = detector.find_suspicious_patterns()
        
        lines = [
            "📊 **Deduplication Report**\n",
            f"🔍 **Duplicate Students Found:** {len(student_dups)}",
        ]
        
        total_affected_students = sum(len(d.record_ids) for d in student_dups)
        lines.append(f"   Total affected: {total_affected_students} students")
        
        for dup in student_dups[:3]:
            names = ", ".join([s.name for s in dup.records[:2]])
            lines.append(f"   - {names} (similarity: {dup.similarity_score:.1%})")
        
        lines.append(f"\n💳 **Duplicate Fee Records Found:** {len(fee_dups)}")
        total_affected_fees = sum(len(d.record_ids) for d in fee_dups)
        lines.append(f"   Total records: {total_affected_fees}")
        
        if fee_dups:
            lines.append("   Recommended action: Remove duplicate records")
        
        lines.append(f"\n⚠️ **Suspicious Patterns Found:** {len(suspicious)}")
        
        if student_dups or fee_dups:
            lines.append("\n✅ **Action:** Run `remove_duplicates` command to clean data")
        else:
            lines.append("\n✅ **Status:** No duplicates detected. Data is clean!")
        
        return "\n".join(lines)

# Helper functions
def get_duplicate_summary(db: Session) -> Dict:
    """Get summary of duplicates in the system."""
    detector = DuplicateDetector(db)
    return {
        'student_duplicates': len(detector.find_duplicate_students()),
        'fee_duplicates': len(detector.find_duplicate_fee_records()),
        'suspicious_patterns': len(detector.find_suspicious_patterns())
    }

def auto_clean_duplicates(db: Session, user_id: int, aggressive: bool = False) -> Dict:
    """Automatically clean duplicates."""
    engine = DeduplicationEngine(db, user_id)
    return engine.clean_fee_report(aggressive=aggressive)
