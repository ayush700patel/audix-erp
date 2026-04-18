"""
Advanced NLP Engine v4 — ChatGPT-like Command Understanding
Handles ANY type of command/query in flexible formats
Uses semantic matching + template patterns + fuzzy matching
"""
import re
import json
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
import models
from difflib import SequenceMatcher, get_close_matches


class AdvancedEntityExtractor:
    """Extract all types of entities from flexible user input"""
    
    def __init__(self, db: Session):
        self.db = db
        self._build_entity_cache()
    
    def _build_entity_cache(self):
        """Build cache of known entities for fuzzy matching"""
        self.students = self.db.query(models.Student).all()
        self.vendors = self.db.query(models.Vendor).all()
        self.departments = self.db.query(models.Department).all()
        self.users = self.db.query(models.User).all()
    
    def fuzzy_match(self, text: str, candidates: List[str], threshold: float = 0.6) -> Optional[str]:
        """Fuzzy match text against candidates"""
        text_lower = text.lower()
        best_match = None
        best_score = threshold
        
        for candidate in candidates:
            # Exact match
            if candidate.lower() == text_lower:
                return candidate
            
            # Substring match (weighted higher)
            if candidate.lower() in text_lower or text_lower in candidate.lower():
                return candidate
            
            # Sequence matching
            ratio = SequenceMatcher(None, text_lower, candidate.lower()).ratio()
            if ratio > best_score:
                best_score = ratio
                best_match = candidate
        
        return best_match if best_match and best_score >= threshold else None
    
    def extract_student(self, text: str) -> Optional[models.Student]:
        """Extract student from text (fuzzy match by ID or name)"""
        # Try ID pattern first
        id_pattern = r'STU\d{2}[A-Z]{2}\d{4}'
        id_match = re.search(id_pattern, text, re.IGNORECASE)
        if id_match:
            student_id = id_match.group(0)
            return self.db.query(models.Student).filter(
                models.Student.student_id == student_id).first()
        
        # Try name matching
        student_names = [s.name for s in self.students]
        matched_name = self.fuzzy_match(text, student_names, threshold=0.5)
        if matched_name:
            return next(s for s in self.students if s.name == matched_name)
        
        # Try partial word matching
        for student in self.students:
            name_words = student.name.lower().split()
            text_words = text.lower().split()
            if any(word in text_words for word in name_words):
                return student
        
        return None
    
    def extract_vendor(self, text: str) -> Optional[models.Vendor]:
        """Extract vendor from text (fuzzy match)"""
        vendor_names = [v.name for v in self.vendors]
        matched_name = self.fuzzy_match(text, vendor_names, threshold=0.5)
        if matched_name:
            return next(v for v in self.vendors if v.name == matched_name)
        return None
    
    def extract_department(self, text: str) -> Optional[models.Department]:
        """Extract department from text"""
        dept_names = [d.name for d in self.departments] + [d.code for d in self.departments]
        matched = self.fuzzy_match(text, dept_names, threshold=0.5)
        if matched:
            return next((d for d in self.departments if d.name == matched or d.code == matched), None)
        return None
    
    def extract_amount(self, text: str) -> Optional[float]:
        """Extract amount from text (flexible formats)"""
        # Word numbers mapping
        word_to_num = {
            "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
            "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
            "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
            "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100,
            "thousand": 1000, "thousand": 1000, "lakh": 100000, "lac": 100000,
            "million": 1000000, "crore": 10000000
        }
        
        # Pattern 1: Direct numbers (1000, 1,000, ₹1000, etc.)
        patterns = [
            r'₹\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',
            r'(?:rs\.?|rupees?)\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',
            r'(\d+(?:,\d{3})*(?:\.\d{2})?)\s*(?:rupees?|rs\.?)',
            r'(?:amount|sum|total).*?(\d+(?:,\d{3})*(?:\.\d{2})?)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(',', '')
                return float(amount_str)
        
        # Pattern 2: Word numbers (five thousand, one lakh fifty thousand, etc.)
        words_lower = text.lower()
        
        # Try compound patterns like "five lakh" or "one point five"
        compound_pattern = r'(\w+)\s+(?:point|dot)\s+(\w+)\s+(?:lakh|thousand|crore)?|(\w+)\s+(lakh|lac|thousand|crore|hundred|million)'
        match = re.search(compound_pattern, words_lower)
        if match:
            groups = match.groups()
            if groups[2]:  # Simple format: "five lakh"
                num_word = groups[2]
                multiplier = groups[3]
                base_val = word_to_num.get(num_word, 0)
                multiplier_val = word_to_num.get(multiplier, 1)
                return float(base_val * multiplier_val)
        
        # Simple word number
        for word, val in word_to_num.items():
            if f' {word} ' in f' {words_lower} ':
                # Check if it's a standalone number word
                if re.search(rf'\b{word}\b', words_lower):
                    # Look for multiplier after it
                    multiplier_key = ['lakh', 'thousand', 'crore', 'hundred', 'million']
                    for mult in multiplier_key:
                        if mult in words_lower:
                            mult_val = word_to_num.get(mult, 1)
                            return float(val * mult_val)
                    return float(val)
        
        return None
    
    def extract_target_entity(self, text: str) -> str:
        """Extract what the command targets: 'unpaid_students', 'all_students', 'department', etc."""
        text_lower = text.lower()
        
        targets = {
            "unpaid_students": ["unpaid", "outstanding", "haven't paid", "havent paid", "not paid", "due"],
            "paid_students": ["paid", "payment confirmed", "fee paid"],
            "all_students": ["all students", "every student", "each student"],
            "department": ["department", "dept", "cs", "it", "cse", "me"],
            "specific_semester": ["semester", "sem", "spring", "fall", "even", "odd"],
            "flagged_transactions": ["flagged", "suspicious", "fraud", "unusual"],
            "pending_approvals": ["pending", "awaiting approval", "to approve"],
            "recent_transactions": ["recent", "latest", "last", "previous"],
        }
        
        for entity, keywords in targets.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return entity
        
        return "general"
    
    def extract_date_range(self, text: str) -> Optional[Tuple[datetime, datetime]]:
        """Extract date range from text"""
        text_lower = text.lower()
        now = datetime.now()
        
        # Last N days
        match = re.search(r'last\s+(\d+)\s+days?', text_lower)
        if match:
            days = int(match.group(1))
            return (now - timedelta(days=days), now)
        
        # Last N months
        match = re.search(r'last\s+(\d+)\s+months?', text_lower)
        if match:
            months = int(match.group(1))
            return (now - timedelta(days=30*months), now)
        
        # This month/year
        if "this month" in text_lower:
            first_day = now.replace(day=1)
            return (first_day, now)
        
        if "this year" in text_lower:
            first_day = now.replace(month=1, day=1)
            return (first_day, now)
        
        return None
    
    def extract_operation(self, text: str) -> str:
        """Extract operation type: add, update, subtract, approve, etc."""
        text_lower = text.lower()
        
        operations = {
            "add": ["add", "increase", "plus", "increment", "raise"],
            "subtract": ["subtract", "reduce", "decrease", "minus", "deduct", "lower"],
            "set": ["set", "update", "change", "modify", "put"],
            "approve": ["approve", "accept", "confirm", "authorize"],
            "reject": ["reject", "deny", "refuse", "decline"],
            "flag": ["flag", "mark", "highlight", "label"],
            "remove": ["remove", "delete", "eliminate", "erase", "clear"],
            "fetch": ["show", "display", "list", "get", "fetch", "retrieve"],
            "export": ["export", "download", "save", "generate", "create report"],
        }
        
        for op, keywords in operations.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return op
        
        return "unknown"
    
    def extract_field_name(self, text: str) -> str:
        """Extract field being modified: due_amount, paid_amount, status, etc."""
        text_lower = text.lower()
        
        field_patterns = {
            "due_amount": ["due", "outstanding", "pending"],
            "paid_amount": ["paid", "payment"],
            "fee": ["fee", "fees", "charges"],
            "status": ["status", "mark", "state"],
            "amount": ["amount", "sum", "total"],
            "semester": ["semester", "sem"],
            "department": ["department", "dept"],
            "gst": ["gst", "tax", "cgst", "sgst", "igst"],
        }
        
        for field, keywords in field_patterns.items():
            for keyword in keywords:
                if keyword in text_lower:
                    return field
        
        return "amount"


class AdvancedIntentDetector:
    """Advanced intent detection with template patterns and semantic understanding"""
    
    def __init__(self, db: Session):
        self.db = db
        self.extractor = AdvancedEntityExtractor(db)
    
    QUERY_TEMPLATES = [
        # Fetch templates
        (r'(?:show|display|list|get|fetch|retrieve|what.?s?|how many|tell.*?about)\s+(.+?)(?:\s+(?:in|for|of)\s+(?:the\s+)?(.+?))?$', "fetch_data"),
        (r'(?:unpaid|outstanding|pending|flagged|suspicious|recent)\s+(.+)', "fetch_data"),
        
        # Update templates
        (r'(?:add|increase|raise|plus|increment)\s+(?:an?\s+)?(?:amount\s+of\s+)?([₹\d,\.]+|.+?)\s+(?:to|on|for|in)\s+(?:the\s+)?(.+?)(?:\s+(?:for|of|on)\s+(.+?))?$', "update_field"),
        (r'(?:subtract|reduce|decrease|minus|deduct|lower)\s+(?:an?\s+)?(?:amount\s+of\s+)?([₹\d,\.]+)\s+(?:from|on|for|in)\s+(?:the\s+)?(.+?)(?:\s+(?:for|of|on)\s+(.+?))?$', "update_field"),
        (r'(?:set|change|update|modify)\s+(?:the\s+)?(.+?)\s+(?:to|as)\s+(?:([₹\d,\.]+|.+?))(?:\s+(?:for|of|on)\s+(.+?))?$', "update_field"),
        
        # Approval templates
        (r'(?:approve|accept|confirm|authorize)\s+(.+?)(?:\s+for\s+(?:the\s+)?(.+?))?$', "approve_action"),
        (r'(?:reject|deny|refuse|decline)\s+(.+?)(?:\s+for\s+(?:the\s+)?(.+?))?$', "reject_action"),
        
        # Creation templates
        (r'(?:create|generate|make|raise|new|start)\s+(?:a\s+)?(?:new\s+)?(.+?)\s+(?:for|with|on|to)\s+(?:the\s+)?(.+?)$', "create_entity"),
        
        # Navigation
        (r'(?:go|navigate|take|show|open|redirect)\s+(?:to|me)\s+(?:the\s+)?(.+?)$', "navigate"),
        
        # Export/Report
        (r'(?:export|download|save|generate)\s+(?:a\s+)?(?:report\s+)?(?:as|in|to)\s+(?:the\s+)?(.+?)$', "export_data"),
    ]
    
    def detect(self, text: str) -> Dict[str, Any]:
        """Detect intent using template matching and entity extraction"""
        text_clean = text.strip()
        
        # Try pattern matching
        for pattern, intent in self.QUERY_TEMPLATES:
            match = re.search(pattern, text_clean.lower())
            if match:
                entities = self._extract_from_match(text_clean, match, intent)
                return {
                    "intent": intent,
                    "confidence": 0.9,
                    "matched_pattern": pattern[:50],
                    "entities": entities,
                }
        
        # Default: treat as search/fetch
        return {
            "intent": "fetch_data",
            "confidence": 0.5,
            "matched_pattern": "default_search",
            "entities": {"query": text_clean},
        }
    
    def _extract_from_match(self, text: str, match: Any, intent: str) -> Dict[str, Any]:
        """Extract entities from regex match groups"""
        entities = {"original_text": text}
        groups = match.groups()
        
        if intent == "fetch_data":
            entities["query"] = groups[0] if groups else ""
            entities["target"] = self.extractor.extract_target_entity(text)
        
        elif intent == "update_field":
            if len(groups) >= 3:
                entities["amount"] = self.extractor.extract_amount(groups[0])
                entities["field"] = self.extractor.extract_field_name(text)
                entities["target_entity"] = groups[1] if groups[1] else "general"
                entities["target_filter"] = groups[2] if len(groups) > 2 and groups[2] else None
            elif len(groups) >= 2:
                entities["field"] = self.extractor.extract_field_name(groups[0])
                entities["value"] = self.extractor.extract_amount(groups[1] or groups[0])
        
        elif intent == "approve_action":
            entities["entity_id"] = groups[0] if groups else ""
            entities["entity_type"] = self.extractor.extract_target_entity(text)
        
        elif intent == "create_entity":
            entities["entity_type"] = groups[0] if groups else ""
            entities["for_entity"] = groups[1] if len(groups) > 1 else ""
        
        elif intent == "navigate":
            entities["page"] = groups[0] if groups else ""
        
        elif intent == "export_data":
            entities["format"] = groups[0] if groups else "csv"
        
        # Universal entity extraction
        entities["student"] = self.extractor.extract_student(text)
        entities["vendor"] = self.extractor.extract_vendor(text)
        entities["department"] = self.extractor.extract_department(text)
        entities["date_range"] = self.extractor.extract_date_range(text)
        
        return entities


class CommandExecutor:
    """Execute commands based on detected intent and entities"""
    
    def __init__(self, db: Session, user_id: int, user_role: str):
        self.db = db
        self.user_id = user_id
        self.user_role = user_role
        self.detector = AdvancedIntentDetector(db)
        self.extractor = AdvancedEntityExtractor(db)
    
    def _create_audit_log(self, action: str, entity_type: str, entity_id: int = None,
                         old_value: str = None, new_value: str = None, description: str = None):
        """Create audit log entry"""
        audit = models.AuditLog(
            user_id=self.user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_value=old_value,
            new_value=new_value,
            description=description,
            agent_id="advanced_nlp_executor"
        )
        self.db.add(audit)
        self.db.commit()
        return audit
    
    def execute(self, text: str) -> Dict[str, Any]:
        """Execute command based on detected intent"""
        
        # Check RBAC
        allowed_mutations = ["finance_officer", "admin", "head"]
        
        # Detect intent
        detection = self.detector.detect(text)
        intent = detection["intent"]
        entities = detection["entities"]
        
        try:
            if intent == "fetch_data":
                return self._handle_fetch(text, entities)
            
            elif intent == "update_field":
                if self.user_role not in allowed_mutations:
                    return {
                        "success": False,
                        "message": f"⚠️ Insufficient permissions. Only {', '.join(allowed_mutations)} can modify data.",
                        "data": {}
                    }
                return self._handle_update(text, entities)
            
            elif intent == "approve_action":
                if self.user_role not in ["head", "admin"]:
                    return {
                        "success": False,
                        "message": "⚠️ Only heads and admins can approve actions.",
                        "data": {}
                    }
                return self._handle_approve(text, entities)
            
            elif intent == "create_entity":
                if self.user_role not in allowed_mutations:
                    return {
                        "success": False,
                        "message": f"⚠️ Insufficient permissions to create entities.",
                        "data": {}
                    }
                return self._handle_create(text, entities)
            
            elif intent == "export_data":
                return self._handle_export(text, entities)
            
            elif intent == "navigate":
                return self._handle_navigate(text, entities)
            
            else:
                return {
                    "success": False,
                    "message": f"⚠️ Intent '{intent}' not recognized.",
                    "data": {}
                }
        
        except Exception as e:
            self._create_audit_log("execute_command_error", "command", description=f"Error: {str(e)}")
            return {
                "success": False,
                "message": f"❌ Error executing command: {str(e)}",
                "data": {"error": str(e)}
            }
    
    def _handle_fetch(self, text: str, entities: Dict) -> Dict[str, Any]:
        """Handle data fetching/querying"""
        self._create_audit_log("query", "general", description=f"Query: {text}")
        
        # This will be handled by controller agents
        return {
            "success": True,
            "intent": "fetch_data",
            "action": "delegate_to_retriever",
            "text": text
        }
    
    def _handle_update(self, text: str, entities: Dict) -> Dict[str, Any]:
        """Handle field updates (add, subtract, modify)"""
        field = entities.get("field", "amount")
        amount = entities.get("amount", 0)
        target = entities.get("target_entity", "general")
        
        if field == "due_amount" and amount > 0:
            # Update due amounts for target students
            student = entities.get("student")
            if student:
                fee_records = self.db.query(models.FeeRecord).filter(
                    models.FeeRecord.student_id == student.id
                ).all()
                
                updated_count = 0
                for record in fee_records:
                    old_val = record.due_amount
                    if "add" in text.lower() or "increase" in text.lower():
                        record.due_amount += amount
                    elif "subtract" in text.lower() or "reduce" in text.lower():
                        record.due_amount = max(0, record.due_amount - amount)
                    
                    self._create_audit_log(
                        "update_field",
                        "FeeRecord",
                        entity_id=record.id,
                        old_value=str(old_val),
                        new_value=str(record.due_amount),
                        description=f"Updated due amount: {old_val} → {record.due_amount}"
                    )
                    updated_count += 1
                
                self.db.commit()
                
                return {
                    "success": True,
                    "message": f"✅ Updated {updated_count} fee record(s)",
                    "data": {"updated": updated_count, "new_value": record.due_amount if fee_records else 0}
                }
            
            else:  # Update for all unpaid students
                fee_records = self.db.query(models.FeeRecord).filter(
                    models.FeeRecord.status != "paid"
                ).all()
                
                updated_count = 0
                for record in fee_records:
                    old_val = record.due_amount
                    if "add" in text.lower() or "increase" in text.lower():
                        record.due_amount += amount
                    elif "subtract" in text.lower() or "reduce" in text.lower():
                        record.due_amount = max(0, record.due_amount - amount)
                    
                    self._create_audit_log(
                        "batch_update_field",
                        "FeeRecord",
                        entity_id=record.id,
                        old_value=str(old_val),
                        new_value=str(record.due_amount),
                        description=f"Batch: due {old_val} → {record.due_amount}"
                    )
                    updated_count += 1
                
                self.db.commit()
                
                return {
                    "success": True,
                    "message": f"✅ Updated {updated_count} student due amounts",
                    "data": {"updated": updated_count, "amount_per_record": amount}
                }
        
        # For other fields, delegate to controller
        return {
            "success": True,
            "intent": "update_field",
            "action": "delegate_to_mutation",
            "text": text,
            "entities": entities
        }
    
    def _handle_approve(self, text: str, entities: Dict) -> Dict[str, Any]:
        """Handle approval actions"""
        entity_id = entities.get("entity_id")
        
        # Find transaction or other approvable entity
        txn = self.db.query(models.Transaction).filter(
            models.Transaction.transaction_id == entity_id
        ).first()
        
        if txn:
            old_status = txn.status
            txn.status = "approved"
            txn.approved_by = self.user_id
            
            self._create_audit_log(
                "approve",
                "Transaction",
                entity_id=txn.id,
                old_value=old_status,
                new_value="approved",
                description=f"Approved transaction {entity_id}"
            )
            
            self.db.commit()
            
            return {
                "success": True,
                "message": f"✅ Transaction {entity_id} approved",
                "data": {"transaction_id": entity_id}
            }
        
        return {"success": False, "message": f"⚠️ Transaction {entity_id} not found"}
    
    def _handle_create(self, text: str, entities: Dict) -> Dict[str, Any]:
        """Handle entity creation"""
        entity_type = entities.get("entity_type", "").lower()
        
        if "procurement" in entity_type or "pr" in entity_type:
            # Create procurement request
            # Delegate to procurement logic
            return {
                "success": True,
                "intent": "create_entity",
                "action": "delegate_to_procurement_agent",
                "text": text
            }
        
        return {
            "success": False,
            "message": f"⚠️ Cannot create {entity_type}"
        }
    
    def _handle_export(self, text: str, entities: Dict) -> Dict[str, Any]:
        """Handle data export"""
        export_format = entities.get("format", "csv").lower()
        
        # Delegate to report generation
        return {
            "success": True,
            "intent": "export_data",
            "action": "delegate_to_report_generator",
            "text": text,
            "format": export_format
        }
    
    def _handle_navigate(self, text: str, entities: Dict) -> Dict[str, Any]:
        """Handle page navigation"""
        page = entities.get("page", "dashboard").lower()
        
        page_map = {
            "chat": "chat.html",
            "dashboard": "dashboard.html",
            "transaction": "transactions.html",
            "vendor": "vendors.html",
            "procurement": "procurement.html",
            "document": "documents.html",
            "report": "reports.html",
            "audit": "audit.html",
        }
        
        target_page = page_map.get(page, "dashboard.html")
        
        return {
            "success": True,
            "message": f"🔗 Navigating to {page}...",
            "action": "navigate",
            "page": target_page
        }
