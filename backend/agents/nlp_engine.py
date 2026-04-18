"""
Advanced NLP Engine v3 — Flexible Natural Language Command Processing
Understands commands in any format/phrasing and executes database operations
Examples: "add 500 to due", "increase due by 500", "add 500 amount to unpaid students"
"""
import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from difflib import SequenceMatcher, get_close_matches
import json
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
import models


class EntityExtractor:
    """Extract entities (student, vendor, amount, date, semester) from user text"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def extract_student_id(self, text: str) -> Optional[str]:
        """Extract student ID from text (STU24CS2001, STU25ME2002, etc)"""
        pattern = r'STU\d{2}[A-Z]{2}\d{4}'
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(0) if match else None
    
    def extract_student_name(self, text: str) -> Optional[Tuple[str, models.Student]]:
        """Extract student name and return matching student object"""
        words = text.lower().split()
        names = self.db.query(models.Student).all()
        for student in names:
            name_words = student.name.lower().split()
            # Fuzzy name matching
            for word in name_words:
                if word in words:
                    return student.name, student
        return None, None
    
    def extract_vendor_name(self, text: str) -> Optional[Tuple[str, models.Vendor]]:
        """Extract vendor name from text"""
        vendors = self.db.query(models.Vendor).all()
        for vendor in vendors:
            if vendor.name.lower() in text.lower() or text.lower() in vendor.name.lower():
                return vendor.name, vendor
        return None, None
    
    def extract_amount(self, text: str) -> Optional[float]:
        """Extract amount from text (₹100000, 100000, one lakh, etc)"""
        # Handle word numbers
        text_numbers = {
            "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "eleven": 11, "twelve": 12, "hundred": 100, "thousand": 1000,
            "lakh": 100000, "lac": 100000, "million": 1000000, "crore": 10000000
        }
        
        # Pattern 1: Direct numbers ₹100000, 100000
        pattern1 = r'[₹]?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)'
        matches = re.findall(pattern1, text)
        if matches:
            amount_str = matches[-1].replace(',', '')
            return float(amount_str)
        
        # Pattern 2: Word numbers "one lakh", "fifty thousand"
        pattern2 = r'(\w+)\s+(?:lakh|lac|thousand|crore|hundred|million)'
        match = re.search(pattern2, text, re.IGNORECASE)
        if match:
            word = match.group(1).lower()
            multiplier_words = match.group(0).lower()
            word_val = text_numbers.get(word, 0)
            if "lakh" in multiplier_words or "lac" in multiplier_words:
                return float(word_val * 100000)
            elif "thousand" in multiplier_words:
                return float(word_val * 1000)
            elif "crore" in multiplier_words:
                return float(word_val * 10000000)
        
        return None
    
    def extract_semester(self, text: str) -> Optional[str]:
        """Extract semester from text (sem 2024 even, etc)"""
        pattern = r'(?:sem|semester)\s+(\d{4})\s+(even|odd)'
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return f"{match.group(1)} {match.group(2).lower()}"
        return None
    
    def extract_date_range(self, text: str) -> Optional[Tuple[datetime, datetime]]:
        """Extract date range (last 30 days, since Jan 2026, etc)"""
        now = datetime.now()
        
        if "last" in text.lower():
            if "day" in text.lower():
                days = re.search(r'last\s+(\d+)\s+days?', text, re.IGNORECASE)
                if days:
                    n = int(days.group(1))
                    return (now - timedelta(days=n), now)
            elif "month" in text.lower():
                months = re.search(r'last\s+(\d+)\s+months?', text, re.IGNORECASE)
                if months:
                    n = int(months.group(1))
                    return (now - timedelta(days=30*n), now)
        
        return None


class IntentDetector:
    """Detect user intent from natural language"""
    
    def __init__(self, db: Session):
        self.db = db
        self.extractor = EntityExtractor(db)
    
    INTENTS = {
        "show_unpaid": ["show unpaid", "unpaid students", "who didn't pay", "haven't paid", "outstanding"],
        "show_pending": ["pending approval", "awaiting approval", "pending transactions", "to approve"],
        "filter_amount": ["above", "more than", "greater than", "exceeds"],
        "remove_duplicate": ["remove duplicate", "delete duplicate", "dedup", "eliminate duplicate", "remove duplicates"],
        "mark_paid": ["mark paid", "mark as paid", "fee paid", "payment confirmed"],
        "generate_report": ["report", "generate", "create report", "export", "download"],
        "budget_status": ["budget status", "budget utilization", "spending", "budget"],
        "show_vendor": ["vendor", "show vendor", "vendor profile", "vendor info"],
        "flag_suspicious": ["flag", "suspicious", "fraud", "unusual"],
        "gst_calculate": ["calculate gst", "gst", "tax", "compute tax"],
        "predict_revenue": ["predict", "forecast", "next month", "revenue"],
        "navigate_to": ["take me", "show me", "open", "go to", "redirect"],
    }
    
    def detect(self, text: str) -> Tuple[str, Dict[str, Any]]:
        """Detect intent and extract relevant entities"""
        text_lower = text.lower()
        
        # NEW: Check for flexible mutation patterns first
        # Pattern: "add/increase/subtract/update <amount> to/from <field> for/on <target>"
        mutation_match = self._detect_mutation_pattern(text)
        if mutation_match:
            return mutation_match[0], mutation_match[1]
        
        # Check each intent
        for intent, keywords in self.INTENTS.items():
            for keyword in keywords:
                if keyword in text_lower:
                    entities = self._extract_entities_for_intent(intent, text)
                    return intent, entities
        
        # Default: query/search intent
        return "search_general", {"query": text}
    
    def _detect_mutation_pattern(self, text: str) -> Optional[Tuple[str, Dict[str, Any]]]:
        """Detect flexible mutation patterns like 'add 500 to due amount for unpaid students'"""
        text_lower = text.lower()
        
        # Pattern 1: Add/increase/subtract <amount> to/from <field> for <target>
        # Examples: "add 500 to due", "increase due by 500", "add 500 amount to unpaid"
        pattern1 = r'(add|increase|subtract|reduce|update|change|modify|set)\s+(?:a\s+)?(?:(\d+(?:,\d{3})*(?:\.\d{2})?)|(\w+)\s+(?:\w+)*?\s+(\d+(?:,\d{3})*(?:\.\d{2})?))\s+(?:to|for|amount|rupees?|₹)?\s+(?:the\s+)?([\w\s]+?)(?:\s+(?:for|to|of|on)\s+(.+))?$|'
        
        # Simplified patterns
        add_pattern = r'(add|increase|subtract|reduce)\s+(?:(?:an?\s+)?amount\s+of\s+)?(₹?\s*\d+(?:,\d{3})*)\s+(?:to|from|for)\s+(?:the\s+)?([a-z\s]+?)(?:\s+(?:for|of)\s+(.+?))?(?:\s+(?:student|record|entry|item|transaction))?$'
        
        match = re.search(add_pattern, text_lower)
        if match:
            operation = match.group(1)  # add, increase, subtract, reduce
            amount_str = re.sub(r'[₹,\s]', '', match.group(2))
            amount = float(amount_str) if amount_str else None
            field = match.group(3).strip()  # due, fee, amount, etc.
            target = match.group(4).strip() if match.group(4) else "unpaid students"
            
            if amount:
                # Map operation
                op_map = {
                    "add": "add",
                    "increase": "add",
                    "subtract": "subtract",
                    "reduce": "subtract"
                }
                
                # Map field
                field_map = {
                    "due": "due_amount",
                    "fee": "total_fee",
                    "amount": "amount",
                    "paid": "paid_amount",
                    "payment": "paid_amount"
                }
                
                # Map target
                target_map = {
                    "unpaid": "unpaid_students",
                    "unpaid students": "unpaid_students",
                    "paid": "paid_students",
                    "paid students": "paid_students",
                    "all students": "all_students",
                    "semester": "semester_filter",
                    "department": "department_filter"
                }
                
                mapped_field = field_map.get(field, field)
                mapped_target = target_map.get(target, target)
                mapped_op = op_map.get(operation, operation)
                
                return ("update_field", {
                    "operation": mapped_op,
                    "amount": amount,
                    "field": mapped_field,
                    "target": mapped_target,
                    "original_text": text
                })
        
        # Pattern 2: Mark/approve/reject <entity>
        approve_pattern = r'(mark|approve|reject|flag|unflag|verify|confirm)\s+(?:as\s+)?(\w+)\s+(?:for\s+)?([a-z0-9\s]+)?$'
        match = re.search(approve_pattern, text_lower)
        if match:
            action = match.group(1)
            status = match.group(2)
            entity = match.group(3) if match.group(3) else None
            
            return (f"update_status_{action}", {
                "action": action,
                "status": status,
                "entity": entity,
                "original_text": text
            })
        
        # Pattern 3: Create/generate/make <entity> for <target>
        create_pattern = r'(create|generate|make|initiate|raise|start)\s+(?:a\s+)?(?:new\s+)?([a-z\s]+?)\s+(?:for|on|to)\s+(?:the\s+)?([a-z0-9\s]+)$'
        match = re.search(create_pattern, text_lower)
        if match:
            action = match.group(1)
            entity_type = match.group(2).strip()
            target = match.group(3).strip()
            
            return (f"create_{entity_type.replace(' ', '_')}", {
                "action": action,
                "entity_type": entity_type,
                "target": target,
                "original_text": text
            })
        
        return None
    
    def _extract_entities_for_intent(self, intent: str, text: str) -> Dict[str, Any]:
        """Extract specific entities based on intent"""
        entities = {}
        
        if intent in ["remove_duplicate", "mark_paid", "navigate_to"]:
            student_id = self.extractor.extract_student_id(text)
            if student_id:
                entities["student_id"] = student_id
            else:
                name, student = self.extractor.extract_student_name(text)
                if student:
                    entities["student"] = student
        
        if intent in ["filter_amount", "flag_suspicious", "gst_calculate"]:
            amount = self.extractor.extract_amount(text)
            if amount:
                entities["amount"] = amount
        
        if intent == "remove_duplicate":
            entities["target"] = "fee_collection" if "fee" in text.lower() else "transactions"
        
        if intent == "navigate_to":
            if "fee" in text.lower():
                entities["page"] = "fee_transaction"
            elif "vendor" in text.lower():
                entities["page"] = "vendors"
            elif "procurement" in text.lower():
                entities["page"] = "procurement"
        
        return entities


class QueryBuilder:
    """Build and execute database queries from NLP intent"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def build_remove_duplicates_query(self, target: str, student=None) -> List[Dict]:
        """Find and prepare duplicate records for removal"""
        duplicates = []
        
        if target == "fee_collection":
            if student:
                records = self.db.query(models.FeeRecord).filter(
                    models.FeeRecord.student_id == student.id
                ).all()
            else:
                records = self.db.query(models.FeeRecord).all()
            
            # Group by semester and identify duplicates
            from collections import defaultdict
            by_semester = defaultdict(list)
            for rec in records:
                by_semester[rec.semester].append(rec)
            
            for semester, recs in by_semester.items():
                if len(recs) > 1:
                    # Keep latest, mark others for deletion
                    sorted_recs = sorted(recs, key=lambda r: r.created_at, reverse=True)
                    for dup_rec in sorted_recs[1:]:
                        duplicates.append({
                            "id": dup_rec.id,
                            "type": "fee_record",
                            "student_id": dup_rec.student_id,
                            "semester": dup_rec.semester,
                            "amount": dup_rec.total_fee,
                            "reason": f"Duplicate fee record for {semester}",
                            "keep": False
                        })
        
        elif target == "transactions":
            # Find duplicate transactions (same amount, vendor, within 48h)
            all_txns = self.db.query(models.Transaction).order_by(models.Transaction.created_at).all()
            
            seen = set()
            for txn in all_txns:
                key = f"{txn.vendor_id}_{txn.amount}_{txn.transaction_date.date() if txn.transaction_date else 'unknown'}"
                
                if key in seen:
                    # Check if within 48 hours
                    for prev_txn in all_txns:
                        prev_key = f"{prev_txn.vendor_id}_{prev_txn.amount}_{prev_txn.transaction_date.date() if prev_txn.transaction_date else 'unknown'}"
                        if prev_key == key and prev_txn.id < txn.id:
                            time_diff = (txn.created_at - prev_txn.created_at).total_seconds() / 3600
                            if time_diff < 48:
                                duplicates.append({
                                    "id": txn.id,
                                    "type": "transaction",
                                    "transaction_id": txn.transaction_id,
                                    "amount": txn.amount,
                                    "vendor_id": txn.vendor_id,
                                    "time_diff_hours": time_diff,
                                    "reason": f"Duplicate transaction (same amount/vendor within {time_diff:.1f}h)",
                                    "keep": False
                                })
                            break
                seen.add(key)
        
        return duplicates
    
    def build_mark_paid_query(self, student_id: str, amount: float = None) -> Dict[str, Any]:
        """Build query to mark fees as paid"""
        student = self.db.query(models.Student).filter(
            models.Student.student_id == student_id
        ).first()
        
        if not student:
            return {"error": f"Student {student_id} not found"}
        
        fee_records = self.db.query(models.FeeRecord).filter(
            models.FeeRecord.student_id == student.id,
            models.FeeRecord.status != "paid"
        ).all()
        
        if not fee_records:
            return {"message": f"No unpaid fees for {student_id}"}
        
        return {
            "student_id": student_id,
            "student": student,
            "records": fee_records,
            "total_amount": sum(r.due_amount for r in fee_records)
        }


class NLPEngine:
    """Main orchestrator for NLP processing"""
    
    def __init__(self, db: Session):
        self.db = db
        self.intent_detector = IntentDetector(db)
        self.query_builder = QueryBuilder(db)
        self.extractor = EntityExtractor(db)
    
    def process(self, user_message: str) -> Dict[str, Any]:
        """Process natural language command and return actionable result"""
        intent, entities = self.intent_detector.detect(user_message)
        
        result = {
            "intent": intent,
            "entities": entities,
            "action": None,
            "data": None,
            "message": ""
        }
        
        # NEW: Handle flexible mutation patterns
        if intent == "update_field":
            update_result = self._execute_field_update(entities)
            result["action"] = "update_field"
            result["data"] = update_result
            result["message"] = update_result.get("message", "Field updated")
            return result
        
        if intent.startswith("update_status_"):
            status_result = self._execute_status_update(entities)
            result["action"] = "update_status"
            result["data"] = status_result
            result["message"] = status_result.get("message", "Status updated")
            return result
        
        if intent.startswith("create_"):
            create_result = self._execute_entity_creation(intent, entities)
            result["action"] = "create_entity"
            result["data"] = create_result
            result["message"] = create_result.get("message", "Entity created")
            return result
        
        # Original handling
        if intent == "remove_duplicate":
            duplicates = self.query_builder.build_remove_duplicates_query(
                entities.get("target", "fee_collection"),
                entities.get("student")
            )
            result["action"] = "remove_duplicates"
            result["data"] = duplicates
            result["message"] = f"Found {len(duplicates)} duplicate records"
        
        elif intent == "mark_paid":
            student_id = entities.get("student_id")
            if student_id:
                paid_query = self.query_builder.build_mark_paid_query(student_id)
                result["action"] = "mark_paid"
                result["data"] = paid_query
                result["message"] = f"Ready to mark paid for {student_id}"
        
        elif intent == "navigate_to":
            page = entities.get("page", "dashboard")
            student_id = entities.get("student_id")
            result["action"] = "navigate"
            result["data"] = {"page": page, "student_id": student_id}
        
        return result
    
    def _execute_field_update(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Execute field update operations like 'add 500 to due for unpaid students'"""
        operation = entities.get("operation")  # add, subtract
        amount = entities.get("amount")
        field = entities.get("field")  # due_amount, total_fee, etc.
        target = entities.get("target")  # unpaid_students, all_students
        
        updated_count = 0
        total_updated = 0
        
        try:
            if target == "unpaid_students":
                # Get all unpaid fee records
                records = self.db.query(models.FeeRecord).filter(
                    models.FeeRecord.status != "paid"
                ).all()
                
                for record in records:
                    old_value = getattr(record, field, 0) or 0
                    
                    if operation == "add":
                        new_value = old_value + amount
                    elif operation == "subtract":
                        new_value = max(0, old_value - amount)
                    else:
                        new_value = old_value
                    
                    setattr(record, field, new_value)
                    
                    # Log the change
                    self.db.add(models.AuditLog(
                        action=f"field_update_{operation}",
                        entity_type="fee_record",
                        entity_id=record.id,
                        details=json.dumps({
                            "field": field,
                            "operation": operation,
                            "old_value": old_value,
                            "new_value": new_value,
                            "amount": amount
                        })
                    ))
                    
                    updated_count += 1
                    total_updated += amount
                
                self.db.commit()
                return {
                    "success": True,
                    "updated_count": updated_count,
                    "total_updated": total_updated,
                    "message": f"✅ Updated {updated_count} unpaid student records: {operation}ed ₹{amount:,.0f} {field} for each"
                }
            
            elif target == "paid_students":
                # Get all paid fee records
                records = self.db.query(models.FeeRecord).filter(
                    models.FeeRecord.status == "paid"
                ).all()
                
                for record in records:
                    old_value = getattr(record, field, 0) or 0
                    
                    if operation == "add":
                        new_value = old_value + amount
                    elif operation == "subtract":
                        new_value = max(0, old_value - amount)
                    else:
                        new_value = old_value
                    
                    setattr(record, field, new_value)
                    
                    # Log the change
                    self.db.add(models.AuditLog(
                        action=f"field_update_{operation}",
                        entity_type="fee_record",
                        entity_id=record.id,
                        details=json.dumps({
                            "field": field,
                            "operation": operation,
                            "old_value": old_value,
                            "new_value": new_value,
                            "amount": amount
                        })
                    ))
                    
                    updated_count += 1
                    total_updated += amount
                
                self.db.commit()
                return {
                    "success": True,
                    "updated_count": updated_count,
                    "total_updated": total_updated,
                    "message": f"✅ Updated {updated_count} paid student records: {operation}ed ₹{amount:,.0f} {field} for each"
                }
            
            elif target == "all_students":
                records = self.db.query(models.FeeRecord).all()
                for record in records:
                    old_value = getattr(record, field, 0) or 0
                    if operation == "add":
                        new_value = old_value + amount
                    elif operation == "subtract":
                        new_value = max(0, old_value - amount)
                    else:
                        new_value = old_value
                    
                    setattr(record, field, new_value)
                    updated_count += 1
                
                self.db.commit()
                return {
                    "success": True,
                    "updated_count": updated_count,
                    "total_updated": total_updated,
                    "message": f"✅ Updated {updated_count} records"
                }
            
            else:
                return {
                    "success": False,
                    "message": f"❌ Unknown target: {target}"
                }
        
        except Exception as e:
            return {
                "success": False,
                "message": f"❌ Error: {str(e)}"
            }
    
    def _execute_status_update(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Execute status/approval updates"""
        action = entities.get("action")
        status = entities.get("status")
        entity = entities.get("entity")
        
        # Map user actions to database statuses
        status_map = {
            "approved": "approved",
            "approved": "approved",
            "rejected": "rejected",
            "rejected": "rejected",
            "paid": "paid",
            "marked": "paid",
            "flagged": "flagged",
            "pending": "pending"
        }
        
        mapped_status = status_map.get(status, status)
        
        return {
            "success": True,
            "action": action,
            "status": mapped_status,
            "entity": entity,
            "message": f"✅ Ready to {action} with status: {mapped_status}"
        }
    
    def _execute_entity_creation(self, intent: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Execute entity creation (procurement requests, transactions, etc.)"""
        entity_type = entities.get("entity_type", "").replace("_", " ")
        target = entities.get("target")
        
        return {
            "success": True,
            "entity_type": entity_type,
            "target": target,
            "message": f"✅ Ready to create {entity_type} for {target}"
        }

