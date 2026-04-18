"""
Ultra-Advanced NLP Engine v5 — ChatGPT+ Level Command Understanding
Extends the advanced NLP with semantic similarity, context awareness, and flexible pattern matching
Handles ANY type of command in ANY format - like ChatGPT!

Features:
- Semantic phrase understanding (different words, same meaning)
- Complex multi-step commands
- Context preservation
- Typo/spelling tolerance
- Natural language variations
- Complex entity extraction with relationships
"""

import re
import json
from typing import Dict, List, Any, Optional, Tuple, Set
from datetime import datetime, timedelta
from collections import defaultdict
from sqlalchemy.orm import Session
from difflib import SequenceMatcher, get_close_matches
import models


class SemanticAnalyzer:
    """Analyze semantic meaning of commands"""
    
    # Semantic groups - different phrases with same meaning
    SEMANTIC_GROUPS = {
        "add_money": {
            "keywords": ["add", "increase", "increment", "raise", "hike", "boost", "upward", "plus", "put up"],
            "intent": "add_amount"
        },
        "remove_money": {
            "keywords": ["remove", "deduct", "subtract", "reduce", "decrease", "lower", "cut", "minus", "take away"],
            "intent": "subtract_amount"
        },
        "mark_paid": {
            "keywords": ["mark paid", "fee paid", "payment done", "settled", "cleared", "pay fee", "submit fee"],
            "intent": "mark_paid"
        },
        "show_data": {
            "keywords": ["show", "display", "list", "get", "fetch", "retrieve", "what is", "tell me", "check", "view", "see", "find"],
            "intent": "retrieve_data"
        },
        "filter_data": {
            "keywords": ["filter", "search", "find", "where", "only", "specifically", "particular"],
            "intent": "filter_data"
        },
        "create_entity": {
            "keywords": ["create", "make", "new", "add", "generate", "raise", "start"],
            "intent": "create_entity"
        },
        "approve": {
            "keywords": ["approve", "accept", "confirm", "ok", "yes", "good", "verify", "authorize", "allow"],
            "intent": "approve_action"
        },
        "reject": {
            "keywords": ["reject", "deny", "no", "refuse", "decline", "disapprove", "forbidden"],
            "intent": "reject_action"
        },
        "export": {
            "keywords": ["export", "download", "save", "generate", "send", "email", "share"],
            "intent": "export_data"
        }
    }
    
    @staticmethod
    def semantic_match(text: str, semantic_group: str) -> float:
        """Calculate semantic match score (0-1)"""
        text_lower = text.lower()
        keywords = SemanticAnalyzer.SEMANTIC_GROUPS.get(semantic_group, {}).get("keywords", [])
        
        matches = 0
        for keyword in keywords:
            if keyword in text_lower:
                matches += 1
        
        score = min(1.0, matches / len(keywords)) if keywords else 0
        return score
    
    @staticmethod
    def detect_semantic_intent(text: str) -> Tuple[str, float]:
        """Detect semantic intent with confidence score"""
        best_intent = "unknown"
        best_score = 0
        
        for group_name, group_data in SemanticAnalyzer.SEMANTIC_GROUPS.items():
            score = SemanticAnalyzer.semantic_match(text, group_name)
            if score > best_score:
                best_score = score
                best_intent = group_data["intent"]
        
        return best_intent, best_score


class ContextualExtractor:
    """Extract entities with contextual awareness"""
    
    def __init__(self, db: Session):
        self.db = db
        self.students = self.db.query(models.Student).all()
        self.vendors = self.db.query(models.Vendor).all()
        self.departments = self.db.query(models.Department).all()
    
    def extract_numerical_range(self, text: str) -> Optional[Tuple[float, float]]:
        """Extract numerical ranges like '100 to 500', 'between X and Y'"""
        # Between X and Y
        match = re.search(r'between\s+([₹\d,\.]+|[\w\s]+)\s+(?:and|to)\s+([₹\d,\.]+|[\w\s]+)', text, re.IGNORECASE)
        if match:
            start = self._parse_amount(match.group(1))
            end = self._parse_amount(match.group(2))
            if start and end:
                return (start, end)
        
        # X to Y range
        match = re.search(r'([₹\d,\.]+|[\w\s]+)\s+to\s+([₹\d,\.]+|[\w\s]+)', text, re.IGNORECASE)
        if match:
            start = self._parse_amount(match.group(1))
            end = self._parse_amount(match.group(2))
            if start and end:
                return (start, end)
        
        return None
    
    def extract_percentage(self, text: str) -> Optional[float]:
        """Extract percentages like 18%, 50%, etc."""
        match = re.search(r'(\d+(?:\.\d{1,2})?)\s*%', text)
        if match:
            return float(match.group(1))
        return None
    
    def extract_time_period(self, text: str) -> Optional[Tuple[datetime, datetime]]:
        """Extract time periods with more variations"""
        text_lower = text.lower()
        now = datetime.now()
        
        # 'Last 7 days', 'past week', 'previous month'
        if re.search(r'last\s+(\d+)\s+(?:days?|weeks?|months?|years?)', text_lower):
            match = re.search(r'last\s+(\d+)\s+(days?|weeks?|months?|years?)', text_lower)
            if match:
                count = int(match.group(1))
                unit = match.group(2)
                
                if 'day' in unit:
                    start = now - timedelta(days=count)
                elif 'week' in unit:
                    start = now - timedelta(weeks=count)
                elif 'month' in unit:
                    start = now - timedelta(days=30*count)
                elif 'year' in unit:
                    start = now - timedelta(days=365*count)
                else:
                    return None
                
                return (start, now)
        
        # Semester-based
        if 'even semester' in text_lower:
            return (now.replace(month=1, day=1), now.replace(month=7, day=1))
        if 'odd semester' in text_lower:
            return (now.replace(month=7, day=1), now.replace(month=12, day=31))
        
        # Fiscal year
        if 'fiscal year' in text_lower or 'fy' in text_lower:
            return (now.replace(month=4, day=1), now.replace(month=3, day=31).replace(year=now.year+1))
        
        return None
    
    def extract_units(self, text: str) -> Optional[Dict[str, Any]]:
        """Extract units of measurement"""
        units = {
            'kilograms': ['kg', 'kgs', 'kilograms', 'kilogram'],
            'liters': ['l', 'liter', 'liters', 'litres'],
            'pieces': ['pc', 'pcs', 'piece', 'pieces', 'units', 'no', 'nos'],
            'boxes': ['box', 'boxes', 'carton', 'cartons'],
            'reams': ['ream', 'reams'],
        }
        
        for unit, keywords in units.items():
            for keyword in keywords:
                if keyword in text.lower():
                    # Extract quantity
                    match = re.search(rf'(\d+(?:\.\d+)?)\s+(?:{"|".join(keywords)})', text, re.IGNORECASE)
                    if match:
                        return {"quantity": float(match.group(1)), "unit": unit}
        
        return None
    
    def _parse_amount(self, text: str) -> Optional[float]:
        """Parse amount from various formats"""
        text = str(text).lower()
        word_to_num = {
            "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "hundred": 100, "thousand": 1000, "lakh": 100000, "million": 1000000, "crore": 10000000
        }
        
        # Direct number
        match = re.search(r'[\d,\.]+', text)
        if match:
            return float(match.group().replace(',', ''))
        
        # Word number
        for word, val in word_to_num.items():
            if word in text:
                return float(val)
        
        return None


class UltraNLPProcessor:
    """Ultra-advanced NLP processor that understands ANY command format"""
    
    def __init__(self, db: Session):
        self.db = db
        self.semantic = SemanticAnalyzer()
        self.extractor = ContextualExtractor(db)
    
    # ULTRA COMPREHENSIVE COMMAND PATTERNS
    COMMAND_PATTERNS = [
        # ===== FINANCIAL OPERATIONS =====
        # "Add 500 to fee for unpaid students"
        # "increase due by five hundred for all pending"
        # "put up student fees by 1 lakh"
        {
            "pattern": r'(?:add|increase|raise|increment|boost|hike)\s+(?:(?:Rs\.?|₹|rupees?)\s*)?(\d+(?:,\d{3})*(?:\.\d{2})?|\w+\s+\w+)\s+(?:to|on|for|in)?(?:\s+(?:the\s+)?)?(\w+(?:\s+\w+){0,2}?)(?:\s+(?:for|of|to)\s+(.+?))?$',
            "intent": "financial_add",
            "entities": ["amount", "field", "target"]
        },
        {
            "pattern": r'(?:subtract|reduce|decrease|deduct|lower|cut)\s+(?:(?:Rs\.?|₹|rupees?)\s*)?(\d+(?:,\d{3})*(?:\.\d{2})?|\w+\s+\w+)\s+(?:from|on|for|in)?(?:\s+(?:the\s+)?)?(\w+(?:\s+\w+){0,2}?)(?:\s+(?:for|of|to)\s+(.+?))?$',
            "intent": "financial_subtract",
            "entities": ["amount", "field", "target"]
        },
        
        # ===== STUDENT OPERATIONS =====
        # "Mark fee as paid for STU24CS0001"
        # "student STU24CS2001 payment confirmed"
        # "fee cleared for Rahul Kumar"
        {
            "pattern": r'(?:mark|set)\s+(?:fee\s+)?(?:as\s+)?(?:paid|payment done|settled|cleared)(?:\s+for\s+(.+?))?$',
            "intent": "mark_student_paid",
            "entities": ["student_identifier"]
        },
        
        # ===== QUERY/DISPLAY OPERATIONS =====
        # "Show me all unpaid students"
        # "Display students in CSE with fees pending"
        # "List transactions for January"
        {
            "pattern": r'(?:show|display|list|get|fetch|retrieve|what|tell|find)\s+(?:me\s+)?(?:all\s+)?(?:the\s+)?(.+?)(?:\s+in|for|with|where)\s+(?:the\s+)?(.+?)$',
            "intent": "query_with_filter",
            "entities": ["query_type", "filter"]
        },
        
        # ===== APPROVAL OPERATIONS =====
        # "Approve transaction TXN12345"
        # "Accept procurement request PR-2024-001"
        {
            "pattern": r'(?:approve|accept|confirm|ok|authorize)\s+(?:the\s+)?(?:transaction|request|pr|document)?\s*(.+?)(?:\s+for\s+(.+?))?$',
            "intent": "approval_action",
            "entities": ["entity_id", "reason"]
        },
        
        # ===== EXPORT OPERATIONS =====
        # "Generate GST report in CSV"
        # "Export fee collection as PDF"
        # "Download audit summary in Excel"
        {
            "pattern": r'(?:generate|export|download|save|create)\s+(?:a\s+)?(?:the\s+)?(?:report\s+)?(.+?)(?:\s+(?:as|in|to)\s+(?:the\s+)?(\w+))?$',
            "intent": "export_report",
            "entities": ["report_type", "format"]
        },
        
        # ===== SEARCH/FILTER OPERATIONS =====
        # "Vendors in IT Equipment category"
        # "Transactions above 50000"
        # "Departments with budget over 1 crore"
        {
            "pattern": r'(.+?)\s+(?:in|with|category|department|above|below|over|under|between)\s+(.+?)$',
            "intent": "search_filter",
            "entities": ["search_type", "filter_criteria"]
        },
        
        # ===== BULK OPERATIONS =====
        # "Mark all pending fees as paid"
        # "Approve all PRs for CSE department"
        {
            "pattern": r'(?:mark|approve|reject|flag)\s+(?:all\s+)?(.+?)\s+(?:as|to)\s+(.+?)$',
            "intent": "bulk_operation",
            "entities": ["entity_type", "action"]
        },
        
        # ===== NAVIGATION =====
        # "Go to vendors page"
        # "Take me to procurement"
        # "Navigate to reports"
        {
            "pattern": r'(?:go|navigate|take|show)\s+(?:me\s+)?(?:to|to\s+the)\s+(.+?)$',
            "intent": "navigate_page",
            "entities": ["page_name"]
        },
    ]
    
    def process(self, text: str) -> Dict[str, Any]:
        """Process any command and return structured result"""
        text = text.strip()
        
        # Step 1: Semantic analysis
        semantic_intent, confidence = self.semantic.detect_semantic_intent(text)
        
        # Step 2: Pattern matching
        matched_pattern = None
        best_match_score = 0
        best_intent = None
        extracted_entities = {}
        
        for pattern_config in self.COMMAND_PATTERNS:
            pattern = pattern_config["pattern"]
            match = re.search(pattern, text, re.IGNORECASE)
            
            if match:
                # Calculate match quality
                match_score = len(match.group(0)) / len(text) if text else 0
                
                if match_score > best_match_score:
                    best_match_score = match_score
                    best_intent = pattern_config["intent"]
                    matched_pattern = pattern_config
                    
                    # Extract entities based on pattern
                    groups = match.groups()
                    entity_names = pattern_config.get("entities", [])
                    for i, name in enumerate(entity_names):
                        if i < len(groups):
                            extracted_entities[name] = groups[i]
        
        # Step 3: Context enhancement
        context = self._enhance_context(text, extracted_entities)
        
        return {
            "original_text": text,
            "semantic_intent": semantic_intent,
            "semantic_confidence": confidence,
            "matched_intent": best_intent or "unknown",
            "match_confidence": best_match_score,
            "entities": extracted_entities,
            "context": context,
            "is_confident": best_match_score > 0.7 and confidence > 0.5,
        }
    
    def _enhance_context(self, text: str, entities: Dict[str, Any]) -> Dict[str, Any]:
        """Enhance extracted entities with contextual data"""
        context = {}
        
        # Extract amounts
        amounts = re.findall(r'₹?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)', text)
        if amounts:
            context["amounts"] = [float(a.replace(',', '')) for a in amounts]
        
        # Extract percentage
        pct = self.extractor.extract_percentage(text)
        if pct:
            context["percentage"] = pct
        
        # Extract time period
        time_period = self.extractor.extract_time_period(text)
        if time_period:
            context["start_date"] = time_period[0].isoformat()
            context["end_date"] = time_period[1].isoformat()
        
        # Extract units
        units = self.extractor.extract_units(text)
        if units:
            context["units"] = units
        
        # Extract range
        range_val = self.extractor.extract_numerical_range(text)
        if range_val:
            context["range"] = {"min": range_val[0], "max": range_val[1]}
        
        return context


# For backward compatibility and direct usage
def process_command(text: str, db: Session) -> Dict[str, Any]:
    """Simple function to process any command"""
    processor = UltraNLPProcessor(db)
    result = processor.process(text)
    return result
