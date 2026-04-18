"""
Audix AI Agent System v2 — Fully Connected to Real Database
Every intent maps to real API → real DB query/mutation → structured response.
Includes: RAG citations, chatbot action buttons, workflow step tracking.
"""
import json, re, uuid
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
import models
from rag import RAGRetriever
from financial_engine import (
    calculate_gst, get_gst_rate_for_category,
    BudgetEngine, FraudDetector, predict_next_month_revenue
)

# Helper: Text number conversion
def text_to_number(text: str) -> str:
    """Convert text numbers to digits. E.g., 'ten' -> '10', 'five' -> '5'"""
    text_numbers = {
        "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
        "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
        "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13",
        "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17",
        "eighteen": "18", "nineteen": "19", "twenty": "20", "thirty": "30",
        "forty": "40", "fifty": "50", "hundred": "100", "thousand": "1000"
    }
    return text_numbers.get(text.lower(), text)

# ─── Base Agent ───────────────────────────────────────────────────────────────

class BaseAgent:
    def __init__(self, agent_id: str, db: Session):
        self.agent_id = agent_id
        self.db = db
        self.rag = RAGRetriever(db)

    def log(self, action: str, entity_type: str | None = None, entity_id: int | None = None, details: dict | None = None):
        entry = models.AuditLog(
            action=action, entity_type=entity_type, entity_id=entity_id,
            agent_id=self.agent_id, details=json.dumps(details) if details else None)
        self.db.add(entry)
        self.db.commit()

    def _ok(self, text: str, citations=None, actions=None, steps=None, data=None):
        return {"response": text, "agent": self.agent_id,
                "citations": citations or [], "actions": actions or [],
                "workflow_steps": steps or [], "data": data or {}}

    def _err(self, msg: str):
        return self._ok(f"⚠️ {msg}", actions=[{"label": "Retry", "action": "retry"}])


# ─── Retriever Agent ──────────────────────────────────────────────────────────

class RetrieverAgent(BaseAgent):
    def __init__(self, db: Session):
        super().__init__("retriever_agent", db)

    # ── FINANCIAL QUERIES (all → real DB) ────────────────────────────────────

    def unpaid_students(self, dept_code: str | None = None, limit: int | None = None) -> dict:
        q = self.db.query(models.FeeRecord).join(models.Student).filter(
            models.FeeRecord.status != "paid")
        if dept_code:
            dept = self.db.query(models.Department).filter(
                models.Department.code == dept_code.upper()).first()
            if dept:
                q = q.filter(models.Student.department_id == dept.id)
        records = q.order_by(models.FeeRecord.due_amount.desc()).all()
        if limit:
            records = records[:limit]

        total_due = sum(r.due_amount for r in records)
        lines = [f"| {r.student.student_id} | {r.student.name} | {r.semester} | ₹{r.due_amount:,.0f} | {r.status} |"
                 for r in records]
        text = (f"**Unpaid Students — {len(records)} found (Total due: ₹{total_due:,.0f})**\n\n"
                f"| Student ID | Name | Semester | Due Amount | Status |\n"
                f"|------------|------|----------|------------|--------|\n" + "\n".join(lines))
        cites = self.rag.get_citations("fee payment policy unpaid student")
        actions = [
            {"label": "📊 Download Report", "action": "download_report", "params": {"type": "unpaid_students"}},
            {"label": "📧 Send Reminders", "action": "send_reminders"},
        ]
        self.log("query_unpaid_students", details={"count": len(records), "total_due": total_due})
        return self._ok(text, cites, actions,
                        steps=["SQL: fee_records WHERE status != paid", "JOIN students", f"Found {len(records)} records"],
                        data={"count": len(records), "total_due": total_due})

    def pending_approvals(self, above_amount: float = None) -> dict:
        q = self.db.query(models.Transaction).filter(models.Transaction.status == "pending")
        if above_amount:
            q = q.filter(models.Transaction.amount >= above_amount)
        txns = q.order_by(models.Transaction.amount.desc()).all()
        total = sum(t.amount for t in txns)
        lines = [f"| {t.transaction_id} | ₹{t.amount:,.0f} | {t.transaction_type} | {t.transaction_date.strftime('%d %b') if t.transaction_date else '-'} |"
                 for t in txns]
        text = (f"**Pending Approvals — {len(txns)} transactions** (Total: ₹{total:,.0f})\n\n"
                f"| Transaction ID | Amount | Type | Date |\n"
                f"|--------------|--------|------|------|\n" + "\n".join(lines))
        actions = [{"label": "✅ Approve All", "action": "approve_all_pending"},
                   {"label": "📊 Download List", "action": "download_report", "params": {"type": "pending"}}]
        self.log("query_pending", details={"count": len(txns)})
        return self._ok(text, self.rag.get_citations("pending approval policy"),
                        actions, steps=["Query: transactions WHERE status=pending", f"Returned {len(txns)} records"])

    def transactions_above(self, amount: float) -> dict:
        txns = self.db.query(models.Transaction).filter(
            models.Transaction.amount >= amount).order_by(models.Transaction.amount.desc()).all()
        lines = [f"| {t.transaction_id} | ₹{t.amount:,.0f} | {t.transaction_type} | {t.status} |" for t in txns]
        text = (f"**Transactions above ₹{amount:,.0f} — {len(txns)} found**\n\n"
                f"| Transaction ID | Amount | Type | Status |\n"
                f"|--------------|--------|------|--------|\n" + "\n".join(lines))
        return self._ok(text, [], [], steps=[f"Filter: amount >= {amount}", f"Found {len(txns)}"])

    def flagged_transactions(self) -> dict:
        txns = self.db.query(models.Transaction).filter(
            models.Transaction.is_flagged == True).order_by(models.Transaction.created_at.desc()).all()
        lines = [f"| {t.transaction_id} | ₹{t.amount:,.0f} | {t.flag_reason or 'Suspicious'} |" for t in txns]
        text = (f"**Flagged Transactions — {len(txns)} found**\n\n"
                f"| Transaction ID | Amount | Flag Reason |\n"
                f"|--------------|--------|-------------|\n" + "\n".join(lines))
        cites = self.rag.get_citations("fraud suspicious flagged transaction")
        actions = [{"label": "🔍 Review All", "action": "open_page", "params": {"page": "audit"}}]
        return self._ok(text, cites, actions)

    def budget_status(self, dept_code: str = None) -> dict:
        q = self.db.query(models.Department)
        if dept_code:
            q = q.filter(models.Department.code == dept_code.upper())
        depts = q.all()
        lines = []
        for d in depts:
            util = (d.spent / d.budget * 100) if d.budget > 0 else 0
            warn = "⚠️" if util >= d.alert_threshold_pct else ""
            lines.append(f"| {d.code} | {d.name} | ₹{d.budget:,.0f} | ₹{d.spent:,.0f} | ₹{d.budget-d.spent:,.0f} | {util:.1f}% {warn} |")
        text = ("**Budget Status by Department**\n\n"
                "| Code | Name | Budget | Spent | Remaining | Utilization |\n"
                "|------|------|--------|-------|-----------|-------------|\n" + "\n".join(lines))
        cites = self.rag.get_citations("budget allocation department policy")
        actions = [{"label": "📊 Budget Report", "action": "generate_report", "params": {"type": "budget"}}]
        return self._ok(text, cites, actions)

    def vendor_info(self, vendor_name: str = None) -> dict:
        q = self.db.query(models.Vendor)
        if vendor_name:
            q = q.filter(models.Vendor.name.ilike(f"%{vendor_name}%"))
        vendors = q.all()
        lines = [f"| {v.vendor_code} | {v.name} | {v.category} | {'✅' if v.is_verified else '❌'} | ₹{v.total_payments:,.0f} | {v.transaction_count} txns |"
                 for v in vendors]
        text = ("**Vendor Registry**\n\n"
                "| Code | Name | Category | Verified | Total Paid | Transactions |\n"
                "|------|------|---------|---------|-----------|-------------|\n" + "\n".join(lines))
        cites = self.rag.get_citations("vendor empanelment GST compliance")
        return self._ok(text, cites, [])

    def recent_payments(self, days: int = 10) -> dict:
        from datetime import timedelta
        cutoff = datetime.utcnow() - timedelta(days=days)
        txns = self.db.query(models.Transaction).filter(
            models.Transaction.transaction_type == "fee_payment",
            models.Transaction.created_at >= cutoff
        ).order_by(models.Transaction.created_at.desc()).all()

        lines = [f"| {t.student.student_id if t.student else '—'} | {t.student.name if t.student else '—'} | ₹{t.amount:,.0f} | {t.created_at.strftime('%d %b %H:%M') if t.created_at else '-'} |"
                 for t in txns]

        text = (f"**Recent Fee Payments (Last {days} days) — {len(txns)} found**\n\n"
                f"| Student ID | Name | Amount | Date |\n"
                f"|------------|------|--------|------|\n" + "\n".join(lines))

        # Cache as report
        report = models.Report(
            title=f"Recent Payments ({days} days)",
            report_type="fee_collection", generated_by=1, agent_used="retriever_agent", content=text)
        self.db.add(report); self.db.commit(); self.db.refresh(report)

        actions = [{"label": "📥 Download List", "action": "download_report", "params": {"id": report.id}}]
        return self._ok(text, [], actions, steps=[f"Query: transactions WHERE type=fee_payment AND date > {days} days", f"Cached as Report ID {report.id}"])

    def student_fee_detail(self, student_id_str: str) -> dict:
        student = self.db.query(models.Student).filter(
            models.Student.student_id == student_id_str).first()
        if not student:
            return self._err(f"Student {student_id_str} not found in ERP")
        records = self.db.query(models.FeeRecord).filter(
            models.FeeRecord.student_id == student.id).all()
        lines = [f"| {r.semester} | ₹{r.total_fee:,.0f} | ₹{r.paid_amount:,.0f} | ₹{r.due_amount:,.0f} | {r.status} |"
                 for r in records]
        text = (f"**Fee Details: {student.name} ({student_id_str})**\n\n"
                f"Department: {student.department_id} | Year: {student.year}\n\n"
                f"| Semester | Total Fee | Paid | Due | Status |\n"
                f"|---------|---------|------|-----|--------|\n" + "\n".join(lines))
        total_due = sum(r.due_amount for r in records)
        actions = [{"label": f"✅ Mark Fee Paid", "action": "mark_fee_paid",
                            "params": {"student_id": student_id_str}, "confirm": True}]
        return self._ok(text, [], actions, data={"student_id": student.id, "total_due": total_due})

    def recent_transactions(self, limit: int = 10) -> dict:
        txns = self.db.query(models.Transaction).order_by(
            models.Transaction.created_at.desc()).limit(limit).all()
        lines = [f"| {t.transaction_id} | ₹{t.amount:,.0f} | {t.transaction_type} | {t.status} | {t.created_at.strftime('%d %b %H:%M') if t.created_at else '-'} |"
                 for t in txns]
        text = (f"**Recent Transactions — showing last {len(txns)}**\n\n"
                f"| Transaction ID | Amount | Type | Status | Date |\n"
                f"|--------------|--------|------|--------|------|\n" + "\n".join(lines))
        
        # Cache as report for download
        report = models.Report(
            title=f"Recent Transactions (Last {limit})",
            report_type="audit", generated_by=1, agent_used="retriever_agent", content=text)
        self.db.add(report); self.db.commit(); self.db.refresh(report)
        
        cites = self.rag.get_citations("audit trail transaction policy")
        actions = [{"label": "📥 Download List", "action": "download_report", "params": {"id": report.id}}]
        return self._ok(text, cites, actions, steps=[f"Query: transactions LIMIT {limit}", f"Cached as Report ID {report.id}"])

    def alerts_summary(self) -> dict:
        alerts = self.db.query(models.Alert).filter(
            models.Alert.is_resolved == False).order_by(models.Alert.created_at.desc()).all()
        if not alerts:
            return self._ok("✅ **No active alerts.** All systems normal.")
        lines = [f"| {'🔴' if a.severity=='critical' else '🟡'} | {a.alert_type} | {a.title} | {a.created_at.strftime('%d %b') if a.created_at else '-'} |"
                 for a in alerts]
        text = (f"**Active Alerts — {len(alerts)} unresolved**\n\n"
                f"| Sev | Type | Message | Date |\n"
                f"|-----|------|---------|------|\n" + "\n".join(lines))
        return self._ok(text, [], [{"label": "🔍 View Audit Trail", "action": "open_page", "params": {"page": "audit"}}])

    def predictive_insight(self) -> dict:
        pred = predict_next_month_revenue(self.db)
        cites = self.rag.get_citations("financial statement revenue")
        text = (f"**Predictive Revenue Insight**\n\n"
                f"• Predicted next month collection: ₹{pred['predicted_revenue']:,.0f}\n"
                f"• Outstanding dues: ₹{pred['outstanding_dues']:,.0f}\n"
                f"• Confidence: {pred['confidence'].title()}\n"
                f"• Basis: {pred['basis']}")
        return self._ok(text, cites, [])

    def view_documents(self) -> dict:
        """List all uploaded documents"""
        docs = self.db.query(models.Document).order_by(models.Document.created_at.desc()).limit(20).all()
        if not docs:
            return self._ok("No documents uploaded yet.")
        
        lines = [f"| {d.id} | {d.original_filename} | {d.file_type.upper()} | {d.status} | ₹{d.amount_extracted or 0:,.0f} | {d.created_at.strftime('%d %b %H:%M') if d.created_at else '-'} |"
                 for d in docs]
        text = (f"**Uploaded Documents — {len(docs)} found**\n\n"
                f"| ID | Filename | Type | Status | Amount | Uploaded |\n"
                f"|----|----------|------|--------|--------|----------|\n" + "\n".join(lines))
        actions = [{"label": "📤 Upload New Document", "action": "open_page", "params": {"page": "documents"}}]
        return self._ok(text, [], actions, steps=[f"Query documents table", f"Found {len(docs)} records"])

    def view_document_details(self, doc_id: int) -> dict:
        """Show full extracted data for a specific document"""
        doc = self.db.query(models.Document).filter(models.Document.id == doc_id).first()
        if not doc:
            return self._ok(f"Document with ID {doc_id} not found.")

        extracted = {}
        if doc.extracted_data:
            try:
                extracted = json.loads(doc.extracted_data)
            except:
                extracted = {"raw_text": doc.extracted_data}

        # Format as a clean list of info
        info = [f"• **Filename**: {doc.original_filename or doc.filename}",
                f"• **Status**: {doc.status}",
                f"• **Type**: {doc.file_type}",
                f"• **Synced to ERP**: {'✅ Yes' if doc.erp_synced else '❌ No'}"]

        if "csv_rows" in extracted:
            info.append(f"• **CSV Rows**: {extracted['csv_rows']}")
            info.append(f"• **Imported**: {extracted['imported']}")
            info.append(f"• **Total Amount**: ₹{extracted.get('total_amount', 0):,.2f}")
        else:
            if doc.student_id_extracted: info.append(f"• **Student ID**: {doc.student_id_extracted}")
            if doc.amount_extracted: info.append(f"• **Amount**: ₹{doc.amount_extracted:,.2f}")
            if doc.transaction_id_extracted: info.append(f"• **Transaction ID**: {doc.transaction_id_extracted}")
            if doc.date_extracted: info.append(f"• **Date**: {doc.date_extracted}")

        text = (f"### Document Details (ID: {doc.id})\n\n" + "\n".join(info) + "\n\n"
                f"**Extracted Raw Preview:**\n```json\n{json.dumps(extracted, indent=2)[:500]}...\n```")

        actions = []
        if not doc.erp_synced and doc.status == "extracted":
            actions.append({"label": "🔄 Sync to ERP", "action": "sync_document", "params": {"id": doc.id}})

        return self._ok(text, [], actions)

    def general_query(self, query: str) -> dict:
        ctx = self.rag.get_context(query)
        cites = self.rag.get_citations(query)
        counts = {
            "txns": self.db.query(models.Transaction).count(),
            "students": self.db.query(models.Student).count(),
            "docs": self.db.query(models.Document).count(),
            "pending": self.db.query(models.Transaction).filter(models.Transaction.status == "pending").count(),
        }
        hint = f"\n\n**Relevant Policy Context:**\n{ctx[:400]}" if ctx else ""
        text = (f"**ERP Overview**\n\n"
                f"• Transactions: {counts['txns']} ({counts['pending']} pending)\n"
                f"• Students: {counts['students']}\n"
                f"• Documents: {counts['docs']}\n{hint}\n\n"
                f"Try: *\"Show unpaid students\"*, *\"Budget status for CSE\"*, *\"Pending approvals above ₹1 lakh\"*")
        return self._ok(text, cites, [])


# ─── Mutation Agent (Action Agent) ───────────────────────────────────────────

class MutationAgent(BaseAgent):
    """Handles all ERP mutations: mark paid, approve, flag, create transactions"""

    def __init__(self, db: Session):
        super().__init__("mutation_agent", db)
        self.budget_engine = BudgetEngine(db)
        self.fraud_detector = FraudDetector(db)

    def mark_fee_paid(self, student_id_str: str, amount: float = None, user_id: int = 1) -> dict:
        student = self.db.query(models.Student).filter(
            models.Student.student_id == student_id_str).first()
        if not student:
            return self._err(f"Student {student_id_str} not found")
        record = self.db.query(models.FeeRecord).filter(
            models.FeeRecord.student_id == student.id,
            models.FeeRecord.status != "paid").first()
        if not record:
            return self._ok(f"✅ No outstanding fees found for {student.name} ({student_id_str})")

        pay_amount = amount or record.due_amount
        record.paid_amount = min(record.total_fee, record.paid_amount + pay_amount)
        record.due_amount = max(0, record.total_fee - record.paid_amount)
        record.status = "paid" if record.due_amount == 0 else "partial"
        record.payment_date = datetime.utcnow()
        record.receipt_number = f"REC-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"

        # Create transaction record
        txn = models.Transaction(
            transaction_id=f"TXN-{str(uuid.uuid4())[:8].upper()}",
            amount=pay_amount, base_amount=pay_amount,
            transaction_type="fee_payment", status="approved",
            description=f"Fee payment for {student.name} ({student_id_str}) — {record.semester}",
            student_id=student.id, created_by=user_id)
        self.db.add(txn)
        self.db.commit()

        self.log("mark_fee_paid", "fee_record", record.id, {"student_id": student_id_str, "amount": pay_amount})
        return self._ok(
            f"✅ **Fee Marked as Paid**\n\n"
            f"• Student: {student.name} ({student_id_str})\n"
            f"• Amount Paid: ₹{pay_amount:,.0f}\n"
            f"• Receipt: `{record.receipt_number}`\n"
            f"• Status: {record.status.title()}\n"
            f"• Transaction: `{txn.transaction_id}`",
            [], [{"label": "📄 Download Receipt", "action": "download_doc", "params": {"id": record.id}}],
            steps=["Update fee_records", "Create transaction", "Generate receipt number"])

    def approve_transaction(self, txn_id_str: str, user_id: int = 1) -> dict:
        txn = self.db.query(models.Transaction).filter(
            models.Transaction.transaction_id == txn_id_str).first()
        if not txn:
            # Try by DB id
            try:
                txn = self.db.query(models.Transaction).filter(
                    models.Transaction.id == int(txn_id_str)).first()
            except:
                pass
        if not txn:
            return self._err(f"Transaction {txn_id_str} not found")
        txn.status = "approved"
        txn.approved_by = user_id
        self.db.commit()
        self.log("approve_transaction", "transaction", txn.id, {"txn_id": txn.transaction_id})
        return self._ok(
            f"✅ **Transaction Approved**\n\n"
            f"• ID: `{txn.transaction_id}`\n"
            f"• Amount: ₹{txn.amount:,.0f}\n"
            f"• Type: {txn.transaction_type}",
            [], [], steps=["Update status → approved", "Set approved_by"])

    def bulk_add_to_transactions(self, delta: float, txn_type: str = None, user_id: int = 1) -> dict:
        """Add delta to all (optionally filtered) approved transactions"""
        q = self.db.query(models.Transaction).filter(
            models.Transaction.status.in_(["approved", "pending"]))
        if txn_type:
            q = q.filter(models.Transaction.transaction_type == txn_type)
        txns = q.all()
        for txn in txns:
            txn.amount = round(txn.amount + delta, 2)
        self.db.commit()
        self.log("bulk_add_amounts", details={"delta": delta, "count": len(txns), "type": txn_type})
        return self._ok(
            f"✅ **Bulk Amount Update Done**\n\n"
            f"• Added ₹{delta:,.0f} to **{len(txns)} transactions**"
            f"{' (type: ' + txn_type + ')' if txn_type else ''}\n"
            f"• All amounts updated in database.",
            [], [], steps=[f"Filter transactions", f"Add ₹{delta} to each", f"Updated {len(txns)} rows"])

    def create_transaction(self, amount: float, txn_type: str, description: str,
                           dept_id: int = None, vendor_id: int = None,
                           student_id: int = None, gst_rate: float = None,
                           user_id: int = 1) -> dict:
        # Fraud check
        fraud = self.fraud_detector.analyze_transaction(amount, vendor_id, txn_type, user_id)
        # GST calculation
        gst_data = calculate_gst(amount, gst_rate or 0)
        # Budget check
        budget_check = None
        if dept_id:
            budget_check = self.budget_engine.check_budget(dept_id, amount)
            if not budget_check["ok"]:
                return self._err(f"Budget insufficient: {budget_check['reason']}")

        txn_id = f"TXN-{str(uuid.uuid4())[:8].upper()}"
        txn = models.Transaction(
            transaction_id=txn_id,
            amount=gst_data["total"] if gst_rate else amount,
            base_amount=amount,
            tax_amount=gst_data["tax_amount"],
            tax_type=gst_data["tax_type"],
            cgst=gst_data["cgst"], sgst=gst_data["sgst"], igst=gst_data["igst"],
            gst_rate=gst_rate or 0,
            transaction_type=txn_type,
            status="pending" if fraud["is_suspicious"] else "approved",
            description=description,
            department_id=dept_id, vendor_id=vendor_id, student_id=student_id,
            is_flagged=fraud["is_suspicious"],
            flag_reason="; ".join(fraud["flags"]) if fraud["flags"] else None,
            created_by=user_id)
        self.db.add(txn)
        self.db.flush()
        if dept_id:
            self.budget_engine.debit_budget(dept_id, amount)
        if fraud["is_suspicious"]:
            self.fraud_detector.create_fraud_alert(txn.id, fraud["flags"], fraud["risk_score"])
        self.db.commit()
        self.log("create_transaction", "transaction", txn.id, {"amount": amount, "type": txn_type})

        gst_note = ""
        if gst_rate:
            gst_note = (f"\n• Base: ₹{amount:,.0f} + GST @ {gst_rate}%"
                        f"\n• Tax: ₹{gst_data['tax_amount']:,.0f} ({gst_data['tax_type']})"
                        f"\n• **Total: ₹{gst_data['total']:,.0f}**")
        fraud_note = f"\n\n⚠️ **Flagged for review** — Risk score: {fraud['risk_score']}" if fraud["is_suspicious"] else ""

        return self._ok(
            f"{'⚠️' if fraud['is_suspicious'] else '✅'} **Transaction Created**\n\n"
            f"• ID: `{txn_id}`\n"
            f"• Amount: ₹{amount:,.0f}{gst_note}\n"
            f"• Type: {txn_type}\n"
            f"• Status: {txn.status}{fraud_note}",
            [], [{"label": "✅ Approve", "action": "approve_txn", "params": {"id": txn_id}}] if txn.status == "pending" else [],
            steps=["GST compute", "Fraud check", "Budget debit", "Insert transaction"])


# ─── Drafting Agent ──────────────────────────────────────────────────────────

class DraftingAgent(BaseAgent):
    def __init__(self, db: Session):
        super().__init__("drafting_agent", db)

    def generate_report(self, report_type: str, filters: dict = None) -> dict:
        filters = filters or {}
        dept_filter = filters.get("department")
        limit = filters.get("limit")
        steps = ["Retrieve data", "Apply filters", "Format report", "Cache to DB"]

        if report_type == "fee_collection":
            content = self._fee_collection(dept_filter)
        elif report_type == "audit":
            content = self._audit()
        elif report_type == "budget":
            content = self._budget(dept_filter)
        elif report_type == "procurement":
            content = self._procurement()
        elif report_type == "unpaid_students":
            content = self._unpaid()
        elif report_type == "gst_summary":
            content = self._gst_summary()
        elif report_type == "recent_transactions":
            content = self._recent_transactions()
        elif report_type == "fraud_risk":
            content = self._fraud_risk()
        else:
            content = self._fee_collection(dept_filter)

        # Cache report in DB
        report = models.Report(title=f"{report_type.replace('_',' ').title()} Report",
                               report_type=report_type, generated_by=1,
                               agent_used="drafting_agent", content=content)
        self.db.add(report)
        self.db.commit()
        self.db.refresh(report)
        self.log("draft_report", "report", report.id, {"type": report_type})

        cites = self.rag.get_citations(report_type + " report financial")
        actions = [
            {"label": "📊 Download CSV", "action": "download_report", "params": {"id": report.id, "format": "csv"}},
            {"label": "🖨️ Print", "action": "print_report", "params": {"id": report.id}},
        ]
        return self._ok(content, cites, actions, steps, data={"report_id": report.id})

    def _fee_collection(self, dept_filter=None):
        records = self.db.query(models.FeeRecord).join(models.Student).all()
        if dept_filter:
            dept = self.db.query(models.Department).filter(models.Department.code == dept_filter.upper()).first()
            if dept:
                records = [r for r in records if r.student.department_id == dept.id]
        
        # Sort records by Student ID, then by Semester
        records = sorted(records, key=lambda r: (r.student.student_id, r.semester))
        
        tf = sum(r.total_fee for r in records); tp = sum(r.paid_amount for r in records)
        td = sum(r.due_amount for r in records); paid_n = len([r for r in records if r.status == "paid"])
        rate = tp/tf*100 if tf > 0 else 0
        
        # Enhanced table with tax columns
        rows = []
        for r in records[:50]:
            # Mock tax data if missing from student fee records (usually students don't pay GST but let's show columns)
            rows.append(f"| {r.student.student_id} | {r.student.name} | {r.semester} | ₹{r.total_fee:,.0f} | ₹0 | ₹0 | ₹0 | ₹{r.paid_amount:,.0f} | ₹{r.due_amount:,.0f} | {r.status} |")
            
        return (f"# Fee Collection Report\n**Generated:** {datetime.now().strftime('%d %b %Y %H:%M')}  "
                f"**Dept:** {dept_filter or 'All'}\n\n"
                f"| Metric | Value |\n|--------|-------|\n"
                f"| Total Records | {len(records)} |\n| Total Fees | ₹{tf:,.0f} |\n"
                f"| Collected | ₹{tp:,.0f} |\n| Outstanding | ₹{td:,.0f} |\n"
                f"| Collection Rate | {rate:.1f}% |\n\n"
                f"## Student-wise Breakdown\n| Student ID | Name | Semester | Base Fee | CGST | SGST | IGST | Paid | Due | Status |\n"
                f"|-----------|------|---------|----------|------|------|------|------|-----|--------|\n" + "\n".join(rows))

    def _audit(self):
        logs = self.db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc()).limit(30).all()
        flagged = self.db.query(models.Transaction).filter(models.Transaction.is_flagged == True).all()
        alerts = self.db.query(models.Alert).filter(models.Alert.is_resolved == False).all()
        rows = "\n".join(f"| {l.action} | {l.entity_type or '-'} | {l.agent_id or 'user'} | {l.timestamp.strftime('%d %b %H:%M') if l.timestamp else '-'} |"
                         for l in logs[:15])
        flagrows = "\n".join(f"| {t.transaction_id} | ₹{t.amount:,.0f} | {t.flag_reason or 'Suspicious'} |" for t in flagged)
        return (f"# Audit Summary Report\n**Generated:** {datetime.now().strftime('%d %b %Y %H:%M')}\n\n"
                f"## Risk Summary\n| Flagged Transactions | {len(flagged)} |\n"
                f"| Active Alerts | {len(alerts)} |\n\n"
                f"## Flagged Transactions\n| Transaction ID | Amount | Flag Reason |\n"
                f"|--------------|--------|-------------|\n{flagrows}\n\n"
                f"## Audit Trail (Last 15)\n| Action | Entity | Agent | Time |\n"
                f"|--------|--------|-------|------|\n{rows}")

    def _budget(self, dept_filter=None):
        depts = self.db.query(models.Department).all()
        rows = []
        for d in depts:
            if d.budget > 0:
                # Include tax breakdown in spending
                txns_for_dept = self.db.query(models.Transaction).filter(
                    models.Transaction.department_id == d.id
                ).all()
                tax_paid = sum(t.tax_amount or 0 for t in txns_for_dept)
                rows.append(f"| {d.name} | ₹{d.budget:,.0f} | ₹{d.spent:,.0f} | ₹{tax_paid:,.0f} | ₹{d.budget-d.spent:,.0f} | {(d.spent/d.budget*100):.1f}% |")
        
        return (f"# Budget Utilization Report with Tax Breakdown\n**Generated:** {datetime.now().strftime('%d %b %Y %H:%M')}\n\n"
                f"| Department | Budget | Spent (Base) | Taxes Paid | Remaining | Utilization |\n"
                f"|-----------|--------|------|--------|-----------|---------|------|\n" + "\n".join(rows))

    def _procurement(self):
        prs = self.db.query(models.ProcurementRequest).order_by(models.ProcurementRequest.created_at.desc()).all()
        total = sum(p.total_cost for p in prs)
        total_gst = sum(p.gst_amount or 0 for p in prs)
        rows = []
        for p in prs[:15]:
            rows.append(f"| {p.pr_number} | {p.title[:30]} | ₹{p.total_cost:,.0f} | ₹{p.gst_amount or 0:,.0f} | ₹{p.total_with_gst or p.total_cost:,.0f} | {p.status} | {'✅' if p.policy_compliant else '❌'} |")
        return (f"# Procurement Report\n**Generated:** {datetime.now().strftime('%d %b %Y %H:%M')}\n\n"
                f"**Total Requests:** {len(prs)} | **Total Value:** ₹{total:,.0f} | **Total GST:** ₹{total_gst:,.0f} | **Grand Total:** ₹{total+total_gst:,.0f}\n\n"
                f"| PR Number | Title | Base Cost | GST | Total with GST | Status | Policy |\n"
                f"|----------|-------|-----------|-----|----------------|--------|--------|\n" + "\n".join(rows))

    def _unpaid(self):
        records = self.db.query(models.FeeRecord).join(models.Student).filter(
            models.FeeRecord.status != "paid").all()
        total_due = sum(r.due_amount for r in records)
        rows = "\n".join(f"| {r.student.student_id} | {r.student.name} | {r.semester} | ₹{r.due_amount:,.0f} | {r.status} |"
                         for r in records)
        return (f"# Unpaid Students Report\n**Generated:** {datetime.now().strftime('%d %b %Y %H:%M')}\n"
                f"**Total Unpaid:** {len(records)} | **Total Due:** ₹{total_due:,.0f}\n\n"
                f"| Student ID | Name | Semester | Due | Status |\n|-----------|------|---------|-----|--------|\n{rows}")

    def _gst_summary(self):
        txns = self.db.query(models.Transaction).filter(models.Transaction.tax_amount > 0).all()
        total_cgst = sum(t.cgst or 0 for t in txns); total_sgst = sum(t.sgst or 0 for t in txns)
        total_igst = sum(t.igst or 0 for t in txns)
        
        rows = []
        for t in txns[:50]:
            rows.append(f"| {t.transaction_id} | {t.transaction_type} | ₹{t.base_amount or t.amount:,.0f} | ₹{t.cgst or 0:,.0f} | ₹{t.sgst or 0:,.0f} | ₹{t.igst or 0:,.0f} | ₹{t.amount:,.0f} | {t.created_at.strftime('%d %b') if t.created_at else '-'} |")

        return (f"# GST Detailed Summary Report\n**Generated:** {datetime.now().strftime('%d %b %Y %H:%M')}\n\n"
                f"| Tax Component | Amount |\n|-------------|--------|\n"
                f"| Total CGST | ₹{total_cgst:,.0f} |\n| Total SGST | ₹{total_sgst:,.0f} |\n"
                f"| Total IGST | ₹{total_igst:,.0f} |\n| **Grand Total Tax** | **₹{total_cgst+total_sgst+total_igst:,.0f}** |\n\n"
                f"## Transaction-wise Tax Breakdown\n"
                f"| Txn ID | Type | Base Amount | CGST | SGST | IGST | Total Amount | Date |\n"
                f"|--------|------|-------------|------|------|------|--------------|------|\n" + "\n".join(rows))

    def _recent_transactions(self, limit=100):
        limit = int(limit) if limit else 100
        txns = self.db.query(models.Transaction).order_by(models.Transaction.created_at.desc()).limit(limit).all()
        rows = []
        for t in txns:
            rows.append(f"| {t.transaction_id} | {t.transaction_type} | ₹{t.base_amount or t.amount:,.0f} | ₹{t.cgst or 0:,.0f} | ₹{t.sgst or 0:,.0f} | ₹{t.igst or 0:,.0f} | ₹{t.amount:,.0f} | {t.status} |")
        
        return (f"# Recent Transactions Detail Report\n**Generated:** {datetime.now().strftime('%d %b %Y %H:%M')}\n\n"
                f"| Txn ID | Type | Base | CGST | SGST | IGST | Total | Status |\n"
                f"|--------|------|------|------|------|------|-------|--------|\n" + "\n".join(rows))

    def _fraud_risk(self):
        flagged = self.db.query(models.Transaction).filter(models.Transaction.is_flagged == True).all()
        alerts = self.db.query(models.Alert).filter(models.Alert.alert_type == "fraud_suspected").all()
        rows = "\n".join(f"| {t.transaction_id} | ₹{t.amount:,.0f} | {t.flag_reason or 'Unknown'} |" for t in flagged)
        return (f"# Fraud Risk Report\n**Generated:** {datetime.now().strftime('%d %b %Y %H:%M')}\n\n"
                f"**Flagged:** {len(flagged)} | **Fraud Alerts:** {len(alerts)}\n\n"
                f"| Transaction | Amount | Reason |\n|------------|--------|--------|\n{rows}")


# ─── Procurement Agent ────────────────────────────────────────────────────────

class ProcurementAgent(BaseAgent):
    def __init__(self, db: Session):
        super().__init__("procurement_agent", db)
        self.budget_engine = BudgetEngine(db)

    def process_request(self, query: str, user_id: int = 1) -> dict:
        amount_m = re.search(r'[₹rs\.]*\s*([\d,]+)', query, re.IGNORECASE)
        qty_m = re.search(r'(\d+)\s+(?:units?|pieces?|items?|chairs?|tables?|laptops?|computers?|oscilloscopes?|printers?)', query, re.IGNORECASE)
        amount = float(amount_m.group(1).replace(',', '')) if amount_m else 0
        qty = int(qty_m.group(1)) if qty_m else 1

        vendors = self.db.query(models.Vendor).filter(models.Vendor.is_verified == True,
                                                       models.Vendor.is_blacklisted == False).all()
        matched_vendor = next((v for v in vendors if any(w in query.lower() for w in v.name.lower().split())), None)

        # GST on procurement
        cat = matched_vendor.category if matched_vendor else "default"
        gst_rate = get_gst_rate_for_category(cat)
        gst_data = calculate_gst(amount, gst_rate)

        # Policy check
        policy_ok = True; policy_note = ""
        if amount > 500000:
            policy_ok = False
            policy_note = "⚠️ Exceeds ₹5L — Finance Committee approval required"
        elif amount > 200000:
            policy_note = "ℹ️ Exceeds ₹2L — Finance Officer approval required"

        # Budget check
        dept = self.db.query(models.Department).first()
        budget_ok = self.budget_engine.check_budget(dept.id, amount) if dept else {"ok": True}

        pr_number = f"PR-{datetime.now().strftime('%Y%m')}-{str(uuid.uuid4())[:6].upper()}"
        pr = models.ProcurementRequest(
            pr_number=pr_number, title=f"Purchase: {query[:80]}",
            description=query, quantity=qty,
            unit_cost=amount / qty if qty > 0 else amount, total_cost=amount,
            gst_amount=gst_data["tax_amount"],
            total_with_gst=gst_data["total"],
            department_id=dept.id if dept else 1,
            vendor_id=matched_vendor.id if matched_vendor else None,
            status="submitted" if policy_ok else "draft",
            policy_compliant=policy_ok,
            requested_by=user_id)
        self.db.add(pr)
        self.db.commit()
        self.db.refresh(pr)

        if matched_vendor:
            matched_vendor.transaction_count = (matched_vendor.transaction_count or 0) + 1
            self.db.commit()

        self.log("create_pr", "procurement_request", pr.id, {"pr_number": pr_number, "amount": amount})
        cites = self.rag.get_citations("procurement vendor GST policy purchase")

        text = (f"**Procurement Request Created**\n\n"
                f"• PR: `{pr_number}` | Status: **{pr.status}**\n"
                f"• Qty: {qty} | Base: ₹{amount:,.0f}\n"
                f"• GST @{gst_rate}%: ₹{gst_data['tax_amount']:,.0f} ({gst_data['tax_type']})\n"
                f"• **Total with GST: ₹{gst_data['total']:,.0f}**\n"
                f"• Vendor: {matched_vendor.name if matched_vendor else 'Not assigned'}\n"
                f"• Budget: {'✅ OK' if budget_ok.get('ok') else '❌ ' + budget_ok.get('reason','')}\n"
                + (f"\n{policy_note}" if policy_note else ""))
        actions = [{"label": "✅ Approve PR", "action": "approve_pr", "params": {"id": pr.id}, "confirm": True}]
        return self._ok(text, cites, actions,
                        steps=["Parse intent", "Match vendor", "Compute GST", "Check policy", "Check budget", "Create PR"])


# ─── Verifier Agent ──────────────────────────────────────────────────────────

class VerifierAgent(BaseAgent):
    def __init__(self, db: Session):
        super().__init__("verifier_agent", db)
        self.fraud_detector = FraudDetector(db)

    def verify_transaction(self, data: dict) -> dict:
        errors, warnings = [], []
        amount = data.get("amount", 0)
        txn_id = data.get("transaction_id_extracted")

        if not amount or amount <= 0:
            errors.append("Amount missing or zero")
        if txn_id and self.db.query(models.Transaction).filter(
                models.Transaction.transaction_id == txn_id).first():
            errors.append(f"Duplicate transaction ID: {txn_id}")

        if amount > 500000:
            warnings.append("Amount exceeds ₹5L threshold — requires Finance Committee approval")
        elif amount > 200000:
            warnings.append("Amount exceeds ₹2L — Finance Officer approval required")

        fraud = self.fraud_detector.analyze_transaction(amount, transaction_type=data.get("payment_type", ""))
        if fraud["is_suspicious"]:
            warnings.extend(fraud["flags"])

        passed = len(errors) == 0
        cites = self.rag.get_citations("compliance verification policy threshold")
        self.log("verify", details={"passed": passed, "errors": errors, "warnings": warnings})
        text = (f"{'✅ Validation Passed' if passed else '❌ Validation Failed'}\n\n"
                + (f"**Errors:**\n" + "\n".join(f"• {e}" for e in errors) + "\n\n" if errors else "")
                + (f"**Warnings:**\n" + "\n".join(f"• {w}" for w in warnings) if warnings else ""))
        return self._ok(text, cites, [], steps=["Check duplicates", "Check thresholds", "Fraud analysis"])


# ─── Controller Agent ─────────────────────────────────────────────────────────

class ControllerAgent:
    """Intent classifier + dispatcher. Every path hits real DB."""

    INTENT_MAP = [
        # Unpaid students
        (["unpaid student", "not paid", "fee defaulter", "outstanding fee", "due student"], "unpaid_students"),
        # Pending approvals
        (["pending approval", "pending transaction", "awaiting approval", "not approved"], "pending_approvals"),
        # Transactions above X
        (["transaction above", "above ₹", "above rs", "above lakh", "high value transaction"], "txn_above"),
        # Flagged / fraud
        (["flagged", "suspicious", "fraud", "anomaly", "risk"], "flagged_txns"),
        # Budget
        (["budget", "utilization", "spending limit", "allocated", "department fund"], "budget"),
        # Vendor
        (["vendor", "supplier", "empanelled", "gstin"], "vendor_info"),
        # Student fee detail
        (["fee detail", "fee for student", "fee balance"], "student_fee"),
        # Recent payments
        (["paid fees in last", "paid in last", "paid last", "recent payment", "paid today",
          "paid this week", "paid fees today", "last 10 days", "last 7 days", "last 30 days"], "recent_payments"),
        # Mark fee paid
        (["mark", "mark fee", "clear fee", "pay fee for"], "mark_fee_paid"),
        # Approve transaction
        (["approve transaction", "approve txn", "approve id"], "approve_txn"),
        # Create transaction
        (["create transaction", "new transaction", "add transaction"], "create_txn"),
        # Bulk add to all transaction amounts
        (["add to all", "add to all transaction", "add to every", "increase all amount",
          "add amount to all"], "bulk_add"),
        # GST calculation
        (["gst", "cgst", "sgst", "igst", "tax", "calculate tax"], "gst_calc"),
        # Reports with download
        (["generate report", "create report", "audit report", "fee report", "budget report",
          "unpaid report", "gst report", "fraud report", "procurement report",
          "download report", "export report", "group by", "filter by", "download"], "report"),
        # Procurement / PR
        (["raise pr", "purchase request", "buy ", "order ", "procure", "procurement"], "procurement"),
        # Alerts
        (["alert", "warning", "notification", "active issues"], "alerts"),
        # Insights
        (["predict", "forecast", "next month", "expected revenue", "projection"], "predict"),
        # Verify
        (["verify", "validate", "compliance check"], "verify"),
        # Documents  
        (["document", "uploaded file", "view doc", "list doc", "show doc", "uploaded doc"], "documents"),
        # Document Details
        (["doc detail", "view document detail", "what is in document", "inspect doc"], "doc_details"),
        # Recent Transactions
        (["recent transaction", "last 10 transaction", "last 5 transaction", "transaction history", "show transactions"], "recent_transactions"),
    ]

    def __init__(self, db: Session):
        self.db = db
        self.retriever = RetrieverAgent(db)
        self.mutation = MutationAgent(db)
        self.drafter = DraftingAgent(db)
        self.procurement = ProcurementAgent(db)
        self.verifier = VerifierAgent(db)

    def classify(self, query: str) -> str:
        q = query.lower()
        
        # Normalize text numbers to digits for matching
        for word in ["ten", "five", "twenty", "thirty", "hundred"]:
            q = q.replace(word, text_to_number(word))
        
        # Check recent_payments BEFORE mark_fee_paid to avoid false positives
        if any(k in q for k in ["paid fees in last", "paid in last", "paid last", "recent payment",
                                  "last 10 days", "last 7 days", "last 30 days", "paid today",
                                  "paid this week", "paid fees today"]):
            return "recent_payments"
        if any(k in q for k in ["add to all", "add to all transaction", "add to every",
                                  "increase all amount", "add amount to all", "add 500 to",
                                  "add to the amount"]):
            return "bulk_add"
        if any(k in q for k in ["document", "uploaded file", "view doc", "list doc", "show doc",
                                  "uploaded doc"]):
            return "documents"
        # IMPROVED: Handle recent transactions with flexible number patterns
        if any(k in q for k in ["recent transaction", "last transaction", "transaction history", 
                                "show transaction", "show last", "last 10", "last 5", 
                                "transactions"]) and not any(x in q for x in ["approve", "create", "add"]):
            return "recent_transactions"
        for keywords, intent in self.INTENT_MAP:
            if any(k in q for k in keywords):
                return intent
        return "general"

    def handle(self, query: str, user_id: int = 1, user_role: str = "finance_officer") -> dict:
        intent = self.classify(query)
        q = query.lower()

        # ── RBAC enforcement ────────────────────────────────────────────────
        write_intents = {"mark_fee_paid", "approve_txn", "create_txn", "procurement"}
        if intent in write_intents and user_role in ("auditor", "student"):
            return {"response": f"⛔ Access denied. Your role ({user_role}) cannot perform {intent.replace('_',' ')}.",
                    "agent": "controller_agent", "citations": [], "actions": [], "workflow_steps": []}

        # ── Route to agent ──────────────────────────────────────────────────
        result = {}
        if intent == "unpaid_students":
            dept = re.search(r'\b(CSE|ECE|MECH|CIVIL|MBA|FIN)\b', query.upper())
            result = self.retriever.unpaid_students(dept.group(1) if dept else None)

        elif intent == "pending_approvals":
            am = re.search(r'above\s+[₹rs\.]*\s*([\d,]+)', q)
            amount = float(am.group(1).replace(',', '')) if am else None
            result = self.retriever.pending_approvals(amount)

        elif intent == "txn_above":
            am = re.search(r'([\d,]+)', query.replace('₹', '').replace('rs', ''))
            amount = float(am.group(1).replace(',', '')) if am else 100000
            result = self.retriever.transactions_above(amount)

        elif intent == "flagged_txns":
            result = self.retriever.flagged_transactions()

        elif intent == "budget":
            dept = re.search(r'\b(CSE|ECE|MECH|CIVIL|MBA|FIN)\b', query.upper())
            result = self.retriever.budget_status(dept.group(1) if dept else None)

        elif intent == "vendor_info":
            name_m = re.search(r'vendor\s+(\w+)', q)
            result = self.retriever.vendor_info(name_m.group(1) if name_m else None)

        elif intent == "recent_payments":
            days_m = re.search(r'(\d+)\s+days?', q)
            days = int(days_m.group(1)) if days_m else 10
            if "week" in q:
                days = 7
            elif "month" in q:
                days = 30
            elif "today" in q:
                days = 1
            result = self.retriever.recent_payments(days)

        elif intent == "bulk_add":
            am = re.search(r'add\s+([\d,]+)\s+to', q)
            delta = float(am.group(1).replace(",", "")) if am else 0
            type_m = re.search(r'(fee_payment|vendor_payment|procurement|scholarship)', q)
            txn_type = type_m.group(1) if type_m else None
            if delta > 0:
                result = self.mutation.bulk_add_to_transactions(delta, txn_type, user_id)
            else:
                result = {"response": "Please specify the amount to add. Example: 'Add 500 to all transactions'",
                          "agent": "controller_agent", "citations": [], "actions": [], "workflow_steps": []}

        elif intent == "documents":
            result = self.retriever.view_documents()

        elif intent == "recent_transactions":
            # IMPROVED: Extract limit from patterns like "last 10 transactions", "show 5 transactions"
            limit_m = re.search(r'(?:last|show|get)\s+(?:me\s+)?(\d+)\s+(?:transaction|txn)', query, re.IGNORECASE)
            if not limit_m:
                limit_m = re.search(r'(\d+)(?:\s+(?:transaction|txn))?', query)
            limit = int(limit_m.group(1)) if limit_m else 10
            result = self.retriever.recent_transactions(limit)

        elif intent == "doc_details":
            did_m = re.search(r'(\d+)', query)
            if did_m:
                result = self.retriever.view_document_details(int(did_m.group(1)))
            else:
                result = self.retriever.view_documents()

        elif intent == "student_fee":
            sid = re.search(r'(VIT\d{2}[A-Z]{3}\d+)', query.upper())
            if sid:
                result = self.retriever.student_fee_detail(sid.group(1))
            else:
                result = self.retriever.unpaid_students()

        elif intent == "mark_fee_paid":
            sid = re.search(r'(VIT\d{2}[A-Z]{3}\d+)', query.upper())
            if sid:
                am = re.search(r'[₹rs\.]*\s*([\d,]+)', q)
                amount = float(am.group(1).replace(',', '')) if am else None
                result = self.mutation.mark_fee_paid(sid.group(1), amount, user_id)
            else:
                result = {"response": "Please provide the Student ID (e.g. VIT22BCS1001) to mark fee as paid.",
                          "agent": "controller_agent", "citations": [], "actions": [], "workflow_steps": []}

        elif intent == "approve_txn":
            tid = re.search(r'(TXN-[A-Z0-9\-]+|\d+)', query.upper())
            if tid:
                result = self.mutation.approve_transaction(tid.group(1), user_id)
            else:
                result = self.retriever.pending_approvals()

        elif intent == "create_txn":
            am = re.search(r'[₹rs\.]*\s*([\d,]+)', q)
            amount = float(am.group(1).replace(',', '')) if am else 0
            result = self.mutation.create_transaction(amount, "general", query, user_id=user_id)

        elif intent == "gst_calc":
            am = re.search(r'[₹rs\.]*\s*([\d,]+)', q)
            rate_m = re.search(r'(\d+)\s*%', q)
            base = float(am.group(1).replace(',', '')) if am else 0
            rate = float(rate_m.group(1)) if rate_m else 18.0
            if base > 0:
                gst = calculate_gst(base, rate)
                result = {"response": (f"**GST Calculation**\n\n"
                                       f"• Base Amount: ₹{base:,.0f}\n"
                                       f"• GST Rate: {rate}%\n"
                                       f"• CGST ({rate/2}%): ₹{gst['cgst']:,.0f}\n"
                                       f"• SGST ({rate/2}%): ₹{gst['sgst']:,.0f}\n"
                                       f"• **Total Tax: ₹{gst['tax_amount']:,.0f}**\n"
                                       f"• **Invoice Total: ₹{gst['total']:,.0f}**"),
                          "agent": "verifier_agent", "citations": self.verifier.rag.get_citations("GST rate"),
                          "actions": [], "workflow_steps": ["Parse amount & rate", "Compute CGST+SGST", "Return breakdown"]}
            else:
                result = {"response": "Please specify base amount and GST rate. Example: 'Calculate GST on ₹1,00,000 at 18%'",
                          "agent": "controller_agent", "citations": [], "actions": [], "workflow_steps": []}

        elif intent == "report":
            q_l = query.lower()
            if "audit" in q_l:
                rtype = "audit"
            elif "budget" in q_l:
                rtype = "budget"
            elif "procurement" in q_l:
                rtype = "procurement"
            elif "unpaid" in q_l:
                rtype = "unpaid_students"
            elif "gst" in q_l or "tax" in q_l:
                rtype = "gst_summary"
            elif "fraud" in q_l or "risk" in q_l:
                rtype = "fraud_risk"
            else:
                rtype = "fee_collection"
            dept = re.search(r'\b(CSE|ECE|MECH|CIVIL|MBA|FIN)\b', query.upper())
            result = self.drafter.generate_report(rtype, {"department": dept.group(1) if dept else None})

        elif intent == "procurement":
            result = self.procurement.process_request(query, user_id)

        elif intent == "alerts":
            result = self.retriever.alerts_summary()

        elif intent == "predict":
            result = self.retriever.predictive_insight()

        elif intent == "verify":
            result = self.verifier.verify_transaction({"amount": 0})

        else:
            result = self.retriever.general_query(query)

        return result
