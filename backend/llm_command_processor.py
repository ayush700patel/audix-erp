"""
LLM-Powered Command Processor for AUDIX ERP
Uses Groq LLM (free API) to understand and execute natural language commands
Replaces pure pattern matching with true semantic understanding like ChatGPT
"""
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
import models
from groq_llm import groq_llm
from audit_logger import audit_log
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class LLMCommandProcessor:
    """
    Processes user commands using real LLM for semantic understanding
    Examples:
    - "Add 500 to unpaid students' fees" → Finds all unpaid, adds 500
    - "Show vendors in IT Equipment" → Filters vendors by category
    - "Mark fee paid for STU24CS0001" → Updates fee status
    - "Generate GST report in Excel" → Creates report with GST breakdown
    """
    
    def __init__(self, db: Session, user_id: int, user_role: str):
        self.db = db
        self.user_id = user_id
        self.user_role = user_role
        self.llm = get_llm_engine()
        self.ollama_available = is_ollama_available()
    
    def process_command(self, user_query: str) -> Dict[str, Any]:
        """
        Main entry point - processes user query with LLM understanding
        """
        logger.info(f"🧠 Processing with LLM: {user_query}")
        
        # Get database context for LLM
        context = self._build_database_context()
        
        # Step 1: Use LLM to understand intent
        intent_result = self.llm.understand_intent(user_query, context)
        
        if self.ollama_available:
            # Real LLM - parse structured response
            intent_analysis = intent_result.get("intent_analysis", {})
            intent = intent_analysis.get("intent", "query")
            action = intent_analysis.get("action", "select")
            parameters = intent_analysis.get("parameters", {})
            confidence = intent_analysis.get("confidence", "low")
        else:
            # Fallback pattern matching
            logger.warning("⚠️ Using fallback NLP (Ollama not available)")
            intent = self._detect_intent_pattern(user_query)
            action = "select"
            parameters = {}
            confidence = "medium"
        
        logger.info(f"Intent: {intent}, Action: {action}, Confidence: {confidence}")
        
        # Step 2: Extract entities
        entities = self.llm.extract_entities(user_query)
        
        # Step 3: Route to appropriate handler
        if intent == "view" or intent == "query":
            result = self._handle_view_query(user_query, parameters, context)
        elif intent == "create":
            result = self._handle_create(user_query, parameters, context)
        elif intent == "modify" or intent == "update":
            result = self._handle_update(user_query, parameters, context)
        elif intent == "delete":
            result = self._handle_delete(user_query, parameters, context)
        elif intent == "approve":
            result = self._handle_approve(user_query, parameters, context)
        elif intent == "report" or intent == "generate":
            result = self._handle_report(user_query, parameters, context)
        else:
            result = self._handle_generic_query(user_query, context)
        
        # Add LLM metadata
        result["llm_metadata"] = {
            "ollama_available": self.ollama_available,
            "intent": intent,
            "confidence": confidence,
            "action": action,
            "parameters": parameters
        }
        
        return result
    
    def _build_database_context(self) -> str:
        """Build database context for LLM to use"""
        try:
            unpaid_count = self.db.query(func.count(models.Fee.id)).filter(
                models.Fee.status == "pending"
            ).scalar() or 0
            
            student_count = self.db.query(func.count(models.Student.id)).scalar() or 0
            vendor_count = self.db.query(func.count(models.Vendor.id)).scalar() or 0
            pending_pr_count = self.db.query(func.count(models.ProcurementRequest.id)).filter(
                models.ProcurementRequest.status == "pending"
            ).scalar() or 0
            
            context = f"""
Database Context:
- Total Students: {student_count}
- Unpaid Fees: {unpaid_count}
- Registered Vendors: {vendor_count}
- Pending Procurement Requests: {pending_pr_count}
- Your Role: {self.user_role}

Available Actions You Can Help With:
- View student fees (unpaid, paid, all)
- Mark fees as paid
- View/filter vendors
- Create procurement requests
- Approve/reject requests
- Generate reports

Use this context to understand what the user likely wants to do."""
            
            return context
        except Exception as e:
            logger.error(f"Context building error: {str(e)}")
            return f"Your role: {self.user_role}"
    
    def _handle_view_query(self, query: str, parameters: Dict, context: str) -> Dict[str, Any]:
        """Handle view/query operations using LLM understanding"""
        
        query_lower = query.lower()
        
        # LLM-powered detection of what to query
        llm_response = self.llm.generate_response(
            f"What does this query ask for? {query}",
            context
        )
        
        # View unpaid students
        if any(word in query_lower for word in ["unpaid", "outstanding", "pending fee"]):
            unpaid_fees = self.db.query(models.Fee).filter(
                models.Fee.status == "pending"
            ).all()
            
            student_ids = [f.student_id for f in unpaid_fees]
            students = self.db.query(models.Student).filter(
                models.Student.id.in_(student_ids)
            ).all() if student_ids else []
            
            return {
                "action": "view_unpaid_fees",
                "data": {
                    "unpaid_count": len(unpaid_fees),
                    "total_outstanding": sum(f.amount for f in unpaid_fees),
                    "students": [
                        {
                            "id": s.student_id,
                            "name": s.name,
                            "email": s.email,
                            "outstanding_fees": [
                                {"amount": f.amount, "semester": f.semester}
                                for f in unpaid_fees if f.student_id == s.id
                            ]
                        }
                        for s in students
                    ]
                },
                "message": f"Found {len(unpaid_fees)} unpaid fee records totaling ₹{sum(f.amount for f in unpaid_fees)}"
            }
        
        # View vendors
        elif any(word in query_lower for word in ["vendor", "supplier", "provider"]):
            vendors = self.db.query(models.Vendor).all()
            
            # Filter by category if mentioned
            category = None
            for v in vendors:
                if v.category and v.category.lower() in query_lower:
                    category = v.category
                    break
            
            filtered = [v for v in vendors if not category or v.category == category]
            
            return {
                "action": "view_vendors",
                "data": {
                    "total_vendors": len(filtered),
                    "vendors": [
                        {
                            "id": v.id,
                            "name": v.vendor_name,
                            "category": v.category,
                            "rating": v.rating,
                            "gst_number": v.gst_number
                        }
                        for v in filtered[:10]  # Limit to 10
                    ]
                },
                "message": f"Found {len(filtered)} vendors" + (f" in {category}" if category else "")
            }
        
        # Default: fetch data based on LLM analysis
        return {
            "action": "query",
            "data": {"llm_analysis": llm_response.get("response", "")},
            "message": "Query processed. Use specific category names for better results."
        }
    
    def _handle_create(self, query: str, parameters: Dict, context: str) -> Dict[str, Any]:
        """Handle create operations"""
        query_lower = query.lower()
        
        if "procurement" in query_lower or "pr" in query_lower:
            return {"action": "create_pr", "message": "To create PR: specify vendor, item, amount"}
        elif "fee" in query_lower:
            return {"action": "create_fee", "message": "To create fee record: specify student and amount"}
        
        return {"action": "create", "message": "Specify what you want to create"}
    
    def _handle_update(self, query: str, parameters: Dict, context: str) -> Dict[str, Any]:
        """Handle update/modify operations"""
        query_lower = query.lower()
        
        # Mark fee as paid
        if any(word in query_lower for word in ["mark", "paid", "fee paid"]):
            # Try to extract student ID
            import re
            student_id_match = re.search(r'STU\d+CS\d+', query, re.IGNORECASE)
            
            if student_id_match:
                student_id = student_id_match.group()
                fee = self.db.query(models.Fee).filter(
                    models.Fee.student_id == student_id,
                    models.Fee.status == "pending"
                ).first()
                
                if fee:
                    fee.status = "paid"
                    self.db.commit()
                    return {
                        "action": "mark_paid",
                        "success": True,
                        "data": {"student_id": student_id, "amount": fee.amount},
                        "message": f"✅ Fee for {student_id} marked as paid (₹{fee.amount})"
                    }
            
            return {
                "action": "mark_paid",
                "success": False,
                "message": "Please specify student ID (format: STU24CS0001)"
            }
        
        # Add amount to unpaid fees
        elif any(word in query_lower for word in ["add", "increase", "amount"]):
            import re
            amount_match = re.search(r'₹?(\d+)', query)
            amount = int(amount_match.group(1)) if amount_match else None
            
            if amount and ("unpaid" in query_lower or "pending" in query_lower):
                unpaid_fees = self.db.query(models.Fee).filter(
                    models.Fee.status == "pending"
                ).all()
                
                for fee in unpaid_fees:
                    fee.amount += amount
                
                self.db.commit()
                return {
                    "action": "add_amount_to_unpaid",
                    "success": True,
                    "data": {
                        "records_updated": len(unpaid_fees),
                        "amount_added": amount
                    },
                    "message": f"✅ Added ₹{amount} to {len(unpaid_fees)} unpaid student fees"
                }
        
        return {"action": "update", "message": "Specify what to update"}
    
    def _handle_delete(self, query: str, parameters: Dict, context: str) -> Dict[str, Any]:
        """Handle delete operations (with proper authorization)"""
        if self.user_role not in ["admin", "finance_officer"]:
            return {
                "action": "delete",
                "success": False,
                "message": "❌ Only finance officers and admins can delete records"
            }
        
        return {"action": "delete", "message": "Delete operation requires confirmation"}
    
    def _handle_approve(self, query: str, parameters: Dict, context: str) -> Dict[str, Any]:
        """Handle approval operations"""
        if self.user_role not in ["admin", "head"]:
            return {
                "action": "approve",
                "success": False,
                "message": "❌ Only heads and admins can approve requests"
            }
        
        query_lower = query.lower()
        
        if "procurement" in query_lower or "pr" in query_lower:
            pending_prs = self.db.query(models.ProcurementRequest).filter(
                models.ProcurementRequest.status == "pending"
            ).all()
            
            if pending_prs:
                # Approve all or specific?
                if "all" in query_lower:
                    for pr in pending_prs:
                        pr.status = "approved"
                        pr.approved_by = self.user_id
                    self.db.commit()
                    return {
                        "action": "approve_prs",
                        "success": True,
                        "data": {"approved_count": len(pending_prs)},
                        "message": f"✅ Approved {len(pending_prs)} procurement requests"
                    }
            
            return {"action": "approve", "message": f"Found {len(pending_prs)} pending PRs"}
        
        return {"action": "approve", "message": "Specify what to approve"}
    
    def _handle_report(self, query: str, parameters: Dict, context: str) -> Dict[str, Any]:
        """Handle report generation"""
        query_lower = query.lower()
        
        if "audit" in query_lower:
            return {"action": "audit_report", "report_type": "audit_summary"}
        elif "gst" in query_lower:
            return {"action": "gst_report", "report_type": "gst_analysis"}
        elif "spending" in query_lower or "spend" in query_lower:
            return {"action": "spend_forecast", "report_type": "spending_forecast"}
        elif "vendor" in query_lower:
            return {"action": "vendor_report", "report_type": "vendor_analysis"}
        
        return {"action": "report", "message": "Specify report type (audit, gst, spending, vendor)"}
    
    def _handle_generic_query(self, query: str, context: str) -> Dict[str, Any]:
        """Handle generic queries using LLM"""
        response = self.llm.generate_response(query, context)
        
        return {
            "action": "query",
            "data": {"response": response.get("response", "")},
            "message": response.get("response", "Query processed")
        }
    
    def _detect_intent_pattern(self, query: str) -> str:
        """Fallback pattern-based intent detection"""
        query_lower = query.lower()
        
        if any(word in query_lower for word in ["show", "list", "view", "get", "see"]):
            return "view"
        elif any(word in query_lower for word in ["create", "add", "new", "make"]):
            return "create"
        elif any(word in query_lower for word in ["update", "modify", "change", "mark", "set"]):
            return "modify"
        elif any(word in query_lower for word in ["delete", "remove", "clear"]):
            return "delete"
        elif any(word in query_lower for word in ["approve", "confirm", "accept"]):
            return "approve"
        elif any(word in query_lower for word in ["report", "generate", "create"]):
            return "report"
        
        return "query"
