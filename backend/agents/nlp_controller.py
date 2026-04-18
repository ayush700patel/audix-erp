"""
Enhanced NLP-Integrated Controller
Wraps the existing controller with NLP parsing, smart navigation, and audit trails
"""

from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
import models
from agents.nlp_engine import parse_user_command, NLPEngine
from agents.smart_navigator import smart_navigate, SmartNavigator
from agents.audit_generator import AuditTrailViewer, create_audit_log, ChangeType
from agents.duplicate_remover import (
    get_duplicate_summary, auto_clean_duplicates,
    DeduplicationReport, DuplicateDetector
)
from financial_engine import calculate_gst, get_gst_rate_for_category
import json

class EnhancedNLPController:
    """
    Enhanced controller that adds:
    1. Natural language query parsing
    2. Smart navigation/deep linking
    3. Auto audit trail generation
    4. Duplicate detection & removal
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.nlp_engine = NLPEngine(db)
    
    def handle_natural_language(
        self,
        user_message: str,
        user_id: int = 1,
        user_role: str = "finance_officer"
    ) -> Dict[str, Any]:
        """
        Process user command with full NLP + navigation + audit support.
        """
        from agents.controller import ControllerAgent
        
        # Phase 1: Parse the command
        parsed = self.nlp_engine.parse_command(user_message)
        
        # Phase 2: Check for navigation intent
        navigation_target = smart_navigate(user_message, self.db)
        
        # Phase 3: Get action and execute
        intent = parsed['intent']
        entities = parsed['entities']
        parameters = parsed['parameters']
        
        response_data = self._execute_intent(
            intent, entities, parameters, user_id, user_role
        )
        
        # Phase 4: Add audit trail
        if response_data.get('data_modified'):
            self._create_audit_entry(
                user_id, intent, entities, response_data
            )
        
        # Phase 5: Add navigation link if applicable
        if navigation_target:
            response_data['navigation'] = navigation_target
        
        return response_data
    
    def _execute_intent(
        self,
        intent: Optional[str],
        entities: Dict,
        parameters: Dict,
        user_id: int,
        user_role: str
    ) -> Dict[str, Any]:
        """Execute the parsed intent."""
        
        if not intent:
            return self._response(
                "I didn't understand that command. Try:\n"
                "• Show unpaid students\n"
                "• Mark fee paid for [student]\n"
                "• Show pending approvals above ₹[amount]\n"
                "• Create PR for [vendor]",
                data={'needs_clarification': True}
            )
        
        # Permission check
        write_intents = {'mark_paid', 'create_pr', 'approve'}
        if intent in write_intents and user_role in ('auditor', 'student'):
            return self._response(
                f"⛔ Access denied. Your role ({user_role}) cannot perform {intent.replace('_', ' ')}."
            )
        
        # Execute by intent
        if intent == 'show_unpaid':
            return self._handle_unpaid_students(entities, parameters)
        
        elif intent == 'show_pending_approvals':
            return self._handle_pending_approvals(entities, parameters)
        
        elif intent == 'mark_paid':
            return self._handle_mark_paid(entities, parameters, user_id)
        
        elif intent == 'create_pr':
            return self._handle_create_pr(entities, parameters, user_id)
        
        elif intent == 'calculate_gst':
            return self._handle_calculate_gst(parameters)
        
        elif intent == 'generate_report':
            return self._handle_generate_report(parameters)
        
        elif intent == 'show_vendors':
            return self._handle_show_vendors()
        
        elif intent == 'predict_revenue':
            return self._handle_predict_revenue()
        
        elif intent == 'remove_duplicates':
            return self._handle_remove_duplicates(user_id)
        
        elif intent == 'navigate_to':
            return self._handle_navigation(parameters)
        
        else:
            return self._response(f"Intent '{intent}' not yet implemented.")
    
    def _handle_unpaid_students(self, entities: Dict, parameters: Dict) -> Dict:
        """Handle unpaid students query."""
        department = parameters.get('department')
        
        query = self.db.query(models.FeeRecord).join(models.Student).filter(
            models.FeeRecord.status != "paid"
        )
        
        if department:
            query = query.filter(models.Student.department_id == department.id)
        
        records = query.order_by(models.FeeRecord.due_amount.desc()).all()
        total_due = sum(r.due_amount for r in records)
        
        lines = [
            f"| {r.student.student_id} | {r.student.name} | ₹{r.due_amount:,.0f} | {r.status} |"
            for r in records
        ]
        
        response_text = (
            f"**Unpaid Students — {len(records)} found (Total due: ₹{total_due:,.0f})**\n\n"
            f"| Student ID | Name | Amount Due | Status |\n"
            f"|-----------|------|----------|--------|\n"
            + "\n".join(lines)
        )
        
        return self._response(
            response_text,
            actions=[
                {'label': '📊 Download Report', 'action': 'download', 'type': 'unpaid_students'},
                {'label': '📧 Send Reminders', 'action': 'send_reminders'},
            ],
            data={
                'count': len(records),
                'total_due': total_due,
                'records': [
                    {
                        'student_id': r.student.student_id,
                        'name': r.student.name,
                        'amount': r.due_amount,
                        'status': r.status
                    }
                    for r in records
                ]
            }
        )
    
    def _handle_pending_approvals(self, entities: Dict, parameters: Dict) -> Dict:
        """Handle pending approvals query."""
        above_amount = parameters.get('above_amount')
        date_range = parameters.get('date_range')
        
        query = self.db.query(models.Transaction).filter(
            models.Transaction.status == "pending"
        )
        
        if above_amount:
            query = query.filter(models.Transaction.amount >= above_amount)
        
        if date_range:
            start, end = date_range
            query = query.filter(
                models.Transaction.created_at >= start,
                models.Transaction.created_at <= end
            )
        
        txns = query.order_by(models.Transaction.amount.desc()).all()
        total = sum(t.amount for t in txns)
        
        lines = [
            f"| {t.transaction_id} | ₹{t.amount:,.0f} | {t.transaction_type} | {t.created_at.strftime('%d %b %Y') if t.created_at else '-'} |"
            for t in txns
        ]
        
        response_text = (
            f"**Pending Approvals — {len(txns)} transactions** (Total: ₹{total:,.0f})\n\n"
            f"| Transaction ID | Amount | Type | Date |\n"
            f"|-------------|--------|------|------|\n"
            + "\n".join(lines)
        )
        
        return self._response(
            response_text,
            actions=[
                {'label': '✅ Approve All', 'action': 'approve_all'},
                {'label': '📊 Download', 'action': 'download', 'type': 'pending'},
            ],
            data={'count': len(txns), 'total': total}
        )
    
    def _handle_mark_paid(self, entities: Dict, parameters: Dict, user_id: int) -> Dict:
        """Handle mark fee as paid."""
        student = entities.get('student')
        amount = parameters.get('amount')
        
        if not student:
            return self._response("❌ Please specify student name")
        
        fee_records = self.db.query(models.FeeRecord).filter(
            models.FeeRecord.student_id == student.id,
            models.FeeRecord.status != "paid"
        ).all()
        
        if not fee_records:
            return self._response(
                f"✅ {student.name} has no pending fees"
            )
        
        if amount:
            # Find matching fee
            matching_fee = next(
                (f for f in fee_records if abs(f.due_amount - amount) < 100),
                None
            )
            if not matching_fee:
                return self._response(
                    f"❌ No fee found for ₹{amount} for {student.name}"
                )
            fee_record = matching_fee
        else:
            # Mark first unpaid fee
            fee_record = fee_records[0]
        
        # Mark as paid
        old_status = fee_record.status
        fee_record.status = "paid"
        fee_record.payment_date = models.datetime.utcnow()
        fee_record.paid_amount = fee_record.due_amount
        fee_record.due_amount = 0
        
        self.db.commit()
        
        # Create audit log
        create_audit_log(
            self.db, user_id, ChangeType.MARK_PAID, "FeeRecord",
            fee_record.id,
            old_values={'status': old_status, 'due_amount': fee_record.due_amount},
            new_values={'status': 'paid', 'paid_amount': fee_record.paid_amount},
            context=student.student_id
        )
        
        return self._response(
            f"✅ **Fee Marked as PAID**\n"
            f"• Student: {student.name}\n"
            f"• Amount: ₹{fee_record.paid_amount:,.0f}\n"
            f"• Receipt: Auto-generated",
            data={
                'modified': True,
                'student_id': student.id,
                'amount': fee_record.paid_amount
            },
            data_modified=True
        )
    
    def _handle_create_pr(self, entities: Dict, parameters: Dict, user_id: int) -> Dict:
        """Handle procurement request creation."""
        vendor = entities.get('vendor')
        amount = parameters.get('amount')
        
        if not vendor or not amount:
            return self._response("❌ Please specify vendor and amount")
        
        # Calculate GST
        gst_rate = get_gst_rate_for_category(vendor.category or 'General')
        gst_result = calculate_gst(amount, gst_rate)
        
        total = amount + gst_result['total_gst']
        
        response_text = (
            f"**Procurement Request Created**\n\n"
            f"• Vendor: {vendor.name}\n"
            f"• Base Amount: ₹{amount:,.0f}\n"
            f"• CGST (9%): ₹{gst_result['cgst']:,.0f}\n"
            f"• SGST (9%): ₹{gst_result['sgst']:,.0f}\n"
            f"• **Total: ₹{total:,.0f}**\n\n"
            f"Status: ⏳ Pending Approval"
        )
        
        return self._response(
            response_text,
            actions=[
                {'label': '✅ Approve', 'action': 'approve_pr'},
                {'label': '📧 Send to Vendor', 'action': 'send_vendor'},
            ],
            data={
                'vendor_id': vendor.id,
                'base_amount': amount,
                'gst': gst_result,
                'total': total,
                'modified': True
            },
            data_modified=True
        )
    
    def _handle_calculate_gst(self, parameters: Dict) -> Dict:
        """Handle GST calculation."""
        amount = parameters.get('amount')
        
        if not amount:
            return self._response("❌ Please specify amount")
        
        # Assume 18% GST (can vary by category)
        gst_result = calculate_gst(amount, 18.0)
        
        response_text = (
            f"**GST Calculation @ 18%**\n\n"
            f"• Base Amount: ₹{amount:,.0f}\n"
            f"• CGST (9%): ₹{gst_result['cgst']:,.0f}\n"
            f"• SGST (9%): ₹{gst_result['sgst']:,.0f}\n"
            f"• **Total Amount: ₹{gst_result['total']:,.0f}**"
        )
        
        return self._response(response_text)
    
    def _handle_generate_report(self, parameters: Dict) -> Dict:
        """Handle report generation."""
        report_type = parameters.get('type', 'fee_report')
        
        if report_type == 'fee_report':
            fee_records = self.db.query(models.FeeRecord).all()
            total_fees = sum(f.total_fee for f in fee_records)
            paid = sum(f.paid_amount for f in fee_records)
            pending = total_fees - paid
            
            response_text = (
                f"**Fee Report Generated**\n\n"
                f"• Total Fee Collected: ₹{paid:,.0f}\n"
                f"• Pending: ₹{pending:,.0f}\n"
                f"• Total Fee: ₹{total_fees:,.0f}\n"
                f"• Collection Rate: {(paid/total_fees*100):.1f}%"
            )
        else:
            response_text = f"Report type '{report_type}' not yet implemented"
        
        return self._response(response_text)
    
    def _handle_show_vendors(self) -> Dict:
        """Handle vendor listing."""
        vendors = self.db.query(models.Vendor).limit(10).all()
        
        lines = [
            f"| {v.vendor_code} | {v.name} | {v.category} | {'✅' if v.is_verified else '❌'} |"
            for v in vendors
        ]
        
        response_text = (
            f"**Top 10 Vendors**\n\n"
            f"| Code | Name | Category | Verified |\n"
            f"|------|------|----------|----------|\n"
            + "\n".join(lines)
        )
        
        return self._response(
            response_text,
            actions=[
                {'label': '🏢 View All Vendors', 'action': 'navigate', 'page': 'vendors'},
            ]
        )
    
    def _handle_predict_revenue(self) -> Dict:
        """Handle revenue prediction."""
        from financial_engine import predict_next_month_revenue
        
        pred = predict_next_month_revenue(self.db)
        
        response_text = (
            f"**📈 Revenue Prediction**\n\n"
            f"• Predicted Next Month: ₹{pred['predicted_revenue']:,.0f}\n"
            f"• Outstanding Due: ₹{pred['outstanding_dues']:,.0f}\n"
            f"• Confidence: {pred['confidence'].title()}\n"
            f"• Basis: {pred['basis']}"
        )
        
        return self._response(response_text)
    
    def _handle_remove_duplicates(self, user_id: int) -> Dict:
        """Handle duplicate removal."""
        # Get summary
        summary = get_duplicate_summary(self.db)
        
        response_text = (
            f"**🔍 Duplicate Analysis**\n\n"
            f"• Duplicate Student Records: {summary['student_duplicates']}\n"
            f"• Duplicate Fee Entries: {summary['fee_duplicates']}\n"
            f"• Suspicious Patterns: {summary['suspicious_patterns']}\n\n"
        )
        
        if summary['fee_duplicates'] > 0:
            # Auto-clean
            clean_result = auto_clean_duplicates(self.db, user_id, aggressive=False)
            response_text += (
                f"✅ **Action Taken:**\n"
                f"• Removed {clean_result['exact_duplicates_removed']} duplicate fee records\n"
            )
            
            if clean_result['suspicious_patterns_found'] > 0:
                response_text += f"• Found {clean_result['suspicious_patterns_found']} suspicious patterns (flagged)"
        else:
            response_text += "✅ No duplicates found. Data is clean!"
        
        return self._response(response_text, data_modified=True)
    
    def _handle_navigation(self, parameters: Dict) -> Dict:
        """Handle navigation intents."""
        navigation_type = parameters.get('type')
        value = parameters.get('value')
        
        if navigation_type == 'fee_transaction':
            return self._response(
                f"📍 Navigating to fee transaction for {value}...",
                navigation={'page': 'transactions', 'filter': 'fee', 'student': value}
            )
        elif navigation_type == 'student_profile':
            return self._response(
                f"📍 Opening student profile for {value}...",
                navigation={'page': 'transactions', 'view': 'student', 'name': value}
            )
        else:
            return self._response(f"📍 Navigating to {navigation_type}...")
    
    def _create_audit_entry(
        self,
        user_id: int,
        intent: str,
        entities: Dict,
        response: Dict
    ) -> None:
        """Create audit trail entry."""
        try:
            create_audit_log(
                self.db,
                user_id,
                ChangeType.UPDATE,
                "System",
                0,
                context=f"NLP: {intent}",
                new_values={'action': intent}
            )
        except Exception as e:
            print(f"Error creating audit log: {e}")
    
    def _response(
        self,
        response_text: str,
        actions: Optional[list] = None,
        data: Optional[dict] = None,
        data_modified: bool = False,
        navigation: Optional[dict] = None
    ) -> Dict[str, Any]:
        """Format response."""
        result = {
            'response': response_text,
            'agent': 'enhanced_nlp_controller',
            'citations': [],
            'actions': actions or [],
            'data': data or {},
            'data_modified': data_modified
        }
        
        if navigation:
            result['navigation'] = navigation
        
        return result

# Public interface
def handle_nlp_command(
    user_message: str,
    db: Session,
    user_id: int = 1,
    user_role: str = "finance_officer"
) -> Dict[str, Any]:
    """Public interface for NLP command handling."""
    controller = EnhancedNLPController(db)
    return controller.handle_natural_language(user_message, user_id, user_role)
