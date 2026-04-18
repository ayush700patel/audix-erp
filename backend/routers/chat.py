"""
Chat Router - Audix ERP  v3  (Groq-First NLU)
================================================
Architecture:
  1. Groq LLM classifies intent into a STRICT action enum + extracts entities
  2. Route to the correct handler based on action
  3. If Groq fails, enhanced keyword + regex fallback covers common patterns
  4. Every response always has {response, agent, citations, actions, workflow_steps}
"""
import re
import json
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from database import get_db
import models, auth
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"


def ok(response: str, agent: str = "controller_agent",
       actions: list = None, citations: list = None,
       workflow_steps: list = None, **extra) -> dict:
    return {
        "response": response,
        "agent": agent,
        "actions": actions or [],
        "citations": citations or [],
        "workflow_steps": workflow_steps or [],
        **extra
    }


# ============================================================
#  GROQ SYSTEM PROMPT  --  strict action enum
# ============================================================
GROQ_SYSTEM = """You are the NLU engine for Audix ERP.
Classify the user message into EXACTLY ONE action and extract entities.
Users may write commands in ANY format, wordings, or style - be very flexible.

VALID ACTIONS (use these exact strings):
  show_unpaid_students      - list students with unpaid/partial fees
                              e.g. "unpaid students", "who hasn't paid", "students with dues",
                              "outstanding fee list", "fee pending students", "not yet paid"
  show_paid_students        - list students whose fees are fully paid
                              e.g. "paid students", "cleared fees", "who paid", "fee paid list",
                              "students who have paid", "paid fee students"
  show_students             - list all students with NO fee filter (when no paid/unpaid context)
  mark_fee_paid             - mark one student's fee as paid (student ID must be mentioned)
                              e.g. "mark STU001 paid", "clear fee for STU001", "STU001 has paid"
  bulk_update_fee           - add or subtract amount to/from due_amount of unpaid student records
                              e.g. "add 500 to due", "add due amount 500 to all students",
                              "increase fee by 200", "deduct 100 from all unpaid",
                              "add ₹150 to all student ids", "add 500 to amount due for all",
                              "increment due by 300", "raise fee by 1000 for all"
  show_budget               - budget status per department
                              e.g. "budget status", "how much spent", "department budget",
                              "spending overview", "budget for ECE"
  calc_gst                  - calculate GST breakdown for a given amount and rate
                              e.g. "calculate GST on 80000 at 18%", "GST for 50000",
                              "what is GST on 1 lakh"
  show_gst_summary          - GST collected from all transactions in DB
                              e.g. "GST report", "GST summary", "generate GST report"
  show_transactions         - recent or filtered list of transactions
                              e.g. "show last 10 transactions", "recent transactions",
                              "show transactions", "last 5 txns", "transaction history"
  show_flagged              - fraudulent/flagged/suspicious transactions
                              e.g. "flagged transactions", "fraud", "suspicious", "anomalies"
  show_pending_approvals    - transactions awaiting approval
                              e.g. "pending approvals", "approve", "awaiting review",
                              "transactions to approve"
  generate_audit_report     - audit log trail report
                              e.g. "audit report", "audit log", "activity trail"
  generate_fee_report       - fee collection statistics
                              e.g. "fee report", "fee collection report", "fee statistics"
  show_vendors              - list vendors, optionally filtered by category
                              e.g. "vendor list", "show suppliers", "vendors in IT"
  raise_pr                  - create a purchase/procurement request
                              e.g. "raise PR", "new purchase request", "procure laptops"
  predict_revenue           - forecast next month revenue
                              e.g. "predict revenue", "forecast", "next month earnings"
  show_alerts               - active system alerts
                              e.g. "show alerts", "notifications", "system warnings"
  show_dashboard            - overall KPI summary
                              e.g. "dashboard", "summary", "overview", "KPIs"
  unknown                   - truly unrecognizable intent

IMPORTANT RULES:
- For bulk_update_fee: set delta = positive number if adding, negative if subtracting.
  ALWAYS set delta in entities when action is bulk_update_fee.
- For show_transactions: always set limit from any number mentioned (e.g. "last 10" -> limit=10).
- Never return show_students when user mentions "paid" or "unpaid" context.

Return ONLY valid JSON (no markdown fences, no explanation):
{
  "action": "<one of the valid actions>",
  "entities": {
    "department": "<CSE|ECE|Mechanical|Civil|MBA|IT|null>",
    "student_id": "<student id if mentioned, else null>",
    "amount": <number or null>,
    "gst_rate": <number or null>,
    "is_interstate": <true|false>,
    "limit": <number or null>,
    "vendor_category": "<category or null>",
    "report_type": "<type or null>",
    "quantity": <number or null>,
    "item_name": "<item or null>",
    "vendor_name": "<vendor or null>",
    "status_filter": "<paid|unpaid|partial|pending|approved|null>",
    "delta": <positive or negative number for bulk_update_fee, or null>
  }
}"""


def _groq_classify(message: str) -> Dict[str, Any]:
    """Call Groq and get {action, entities}. Returns {} on failure."""
    try:
        from groq_llm import groq_llm
        raw = groq_llm.call(message, GROQ_SYSTEM, temperature=0.1)
        if not raw:
            return {}
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            data = json.loads(raw[start:end])
            if "action" in data:
                return data
    except Exception as e:
        print(f"[CHAT] Groq classify error: {e}")
    return {}


# ============================================================
#  KEYWORD / REGEX FALLBACK  --  covers Groq failures
# ============================================================
_BULK_PAT = re.compile(
    r'(add|increase|increment|raise|subtract|reduce|deduct|decrease)'
    r'.*?(\d[\d,]*(?:\.\d+)?)'
    r'.*(due|fee|amount)',
    re.IGNORECASE
)
_BULK_PAT2 = re.compile(
    r'(due|fee|amount).*?(\d[\d,]*(?:\.\d+)?)'
    r'.*(add|increase|subtract|reduce|deduct)',
    re.IGNORECASE
)
_GST_AMT = re.compile(r'(?:rs\.?|inr|rupees?|rs\s)?\s*(\d[\d,]*(?:\.\d+)?)', re.IGNORECASE)
_GST_RATE = re.compile(r'(\d+(?:\.\d+)?)\s*%', re.IGNORECASE)
_STUDENT_ID = re.compile(r'\b([A-Za-z]{2,6}\d{2,4}[A-Za-z]{0,5}\d{3,6})\b')
_AMOUNT_NUM = re.compile(r'(?:rs\.?|inr|rupees?|\u20b9)?\s*([\d,]+(?:\.\d+)?)\s*(?:lakh|l\b)?', re.IGNORECASE)


def _fallback_classify(msg: str) -> Dict[str, Any]:
    """Comprehensive keyword+regex classification when Groq is unavailable."""
    ml = msg.lower().strip()
    entities = {}

    # ── Extract numeric amount (₹, rs, inr, plain number) ─────────────────
    am = _AMOUNT_NUM.search(ml)
    if am:
        val = float(am.group(1).replace(",", ""))
        if "lakh" in ml or " l " in ml:
            val *= 100000
        entities["amount"] = val

    # ── Extract GST rate (%)
    gst_r = _GST_RATE.search(ml)
    if gst_r:
        entities["gst_rate"] = float(gst_r.group(1))

    # ── Extract student ID ────────────────────────────────────────────────
    sid = _STUDENT_ID.search(msg)
    if sid:
        entities["student_id"] = sid.group(1).upper()

    # ── Extract numeric limit (for transactions) ──────────────────────────
    lim_m = re.search(r'\b(?:last|recent|top|show)?\s*(\d{1,3})\b', ml)
    if lim_m:
        entities["_limit_candidate"] = int(lim_m.group(1))

    # ── Extract department ────────────────────────────────────────────────
    for kw, code in [
        ("computer science", "CSE"), ("cse", "CSE"),
        ("ece", "ECE"), ("electronics", "ECE"),
        ("mechanical", "Mechanical"), ("mech", "Mechanical"),
        ("civil", "Civil"), ("mba", "MBA"),
        ("information technology", "IT"), (" it dept", "IT"),
    ]:
        if kw in ml:
            entities["department"] = code
            break

    is_subtract = any(k in ml for k in [
        "subtract", "reduce", "deduct", "decrease", "remove", "minus", "less"
    ])
    has_amount = bool(entities.get("amount"))

    # ================================================================
    # 1.  BULK FEE UPDATE  (highest priority - catch all phrasings)
    # ================================================================
    _BULK_TRIGGERS = [
        "add", "increase", "increment", "raise", "hike",
        "subtract", "reduce", "deduct", "decrease", "remove",
    ]
    _FEE_TARGETS = [
        "due", "fee", "amount due", "due amount", "outstanding",
        "student", "unpaid", "all student",
    ]
    has_bulk_trigger = any(k in ml for k in _BULK_TRIGGERS)
    has_fee_target   = any(k in ml for k in _FEE_TARGETS)

    if has_bulk_trigger and has_fee_target and has_amount:
        amt = entities["amount"]
        entities["delta"] = -amt if is_subtract else amt
        return {"action": "bulk_update_fee", "entities": entities}

    # Also catch patterns like "add due 500 to all" / "500 add to fees"
    m1 = _BULK_PAT.search(ml)
    m2 = _BULK_PAT2.search(ml)
    if (m1 or m2) and has_amount:
        amt = entities["amount"]
        entities["delta"] = -amt if is_subtract else amt
        return {"action": "bulk_update_fee", "entities": entities}

    # ================================================================
    # 2.  TRANSACTIONS  ("last N transactions", "show txns", "history")
    # ================================================================
    _TXN_KW = [
        "transaction", "txn", "payment history", "recent payment",
        "last transaction", "show transaction", "transaction list",
        "payment record", "history",
    ]
    if any(k in ml for k in _TXN_KW):
        if entities.get("_limit_candidate"):
            entities["limit"] = entities.pop("_limit_candidate")
        return {"action": "show_transactions", "entities": entities}

    # "show last N" with a number but no other context → transactions
    if re.search(r'\blast\s+\d+\b', ml):
        if entities.get("_limit_candidate"):
            entities["limit"] = entities.pop("_limit_candidate")
        return {"action": "show_transactions", "entities": entities}

    # ================================================================
    # 3.  PAID STUDENTS  (must come before generic show_students)
    # ================================================================
    _PAID_KW = [
        "paid student", "paid fee", "students who paid", "who have paid",
        "fee paid student", "cleared fee", "fee cleared", "fee paid list",
        "list of paid", "show paid", "paid list", "students that paid",
        "fee completed", "fully paid",
    ]
    if any(k in ml for k in _PAID_KW):
        return {"action": "show_paid_students", "entities": entities}

    # ================================================================
    # 4.  UNPAID STUDENTS
    # ================================================================
    _UNPAID_KW = [
        "unpaid", "not paid", "hasn't paid", "have not paid",
        "pending fee", "fee due", "due fee", "outstanding fee",
        "fee not cleared", "fee pending", "dues pending",
        "who hasn't paid", "who have not paid", "fee outstanding",
    ]
    if any(k in ml for k in _UNPAID_KW):
        return {"action": "show_unpaid_students", "entities": entities}

    # ================================================================
    # 5.  MARK SINGLE STUDENT FEE PAID
    # ================================================================
    if entities.get("student_id") and any(k in ml for k in [
        "mark", "paid", "cleared", "settle", "clear fee",
    ]):
        return {"action": "mark_fee_paid", "entities": entities}

    if any(k in ml for k in ["mark fee", "clear fee", "pay fee", "settle fee"]):
        return {"action": "mark_fee_paid", "entities": entities}

    # ================================================================
    # 6.  BUDGET
    # ================================================================
    if any(k in ml for k in [
        "budget", "spending", "expenditure", "allocated", "budget status",
        "how much spent", "funds used", "department funds",
    ]):
        return {"action": "show_budget", "entities": entities}

    # ================================================================
    # 7.  GST
    # ================================================================
    if "gst" in ml:
        if any(k in ml for k in [
            "calculate", "calc", "compute", "how much", "what is", "find",
        ]):
            return {"action": "calc_gst", "entities": entities}
        return {"action": "show_gst_summary", "entities": entities}

    # GST calc without the word "gst" but has % and amount
    if entities.get("gst_rate") and has_amount:
        return {"action": "calc_gst", "entities": entities}

    # ================================================================
    # 8.  FLAGGED / FRAUD
    # ================================================================
    if any(k in ml for k in [
        "flagged", "fraud", "suspicious", "anomal", "flag",
        "fraudulent", "marked suspicious",
    ]):
        return {"action": "show_flagged", "entities": entities}

    # ================================================================
    # 9.  PENDING APPROVALS
    # ================================================================
    if any(k in ml for k in [
        "pending approval", "approve", "awaiting", "waiting for approval",
        "need approval", "pending review", "to be approved",
    ]):
        return {"action": "show_pending_approvals", "entities": entities}

    # ================================================================
    # 10. AUDIT
    # ================================================================
    if any(k in ml for k in [
        "audit", "audit log", "audit trail", "activity log",
        "access log", "change history",
    ]):
        return {"action": "generate_audit_report", "entities": entities}

    # ================================================================
    # 11. FEE REPORT
    # ================================================================
    if any(k in ml for k in [
        "fee report", "fee collection", "collection report",
        "collection stat", "fee summary", "fee statistics",
    ]):
        return {"action": "generate_fee_report", "entities": entities}

    # ================================================================
    # 12. VENDORS
    # ================================================================
    if any(k in ml for k in ["vendor", "supplier", "vendor list", "show vendor"]):
        return {"action": "show_vendors", "entities": entities}

    # ================================================================
    # 13. RAISE PR
    # ================================================================
    if any(k in ml for k in [
        "raise pr", "purchase request", "new pr", "procurement req",
        "create pr", "raise purchase", "procure",
    ]):
        return {"action": "raise_pr", "entities": entities}

    # ================================================================
    # 14. REVENUE / FORECAST
    # ================================================================
    if any(k in ml for k in [
        "predict", "forecast", "next month revenue", "revenue forecast",
        "predict revenue", "projected revenue", "income forecast",
    ]):
        return {"action": "predict_revenue", "entities": entities}

    # ================================================================
    # 15. ALERTS
    # ================================================================
    if any(k in ml for k in ["alert", "notification", "warning", "system alert"]):
        return {"action": "show_alerts", "entities": entities}

    # ================================================================
    # 16. STUDENTS (generic — must be AFTER paid/unpaid checks)
    # ================================================================
    if any(k in ml for k in ["student", "student list", "all students", "list student"]):
        return {"action": "show_students", "entities": entities}

    # ================================================================
    # 17. DASHBOARD
    # ================================================================
    if any(k in ml for k in ["dashboard", "summary", "overview", "kpi", "home"]):
        return {"action": "show_dashboard", "entities": entities}

    # Clean up internal key
    entities.pop("_limit_candidate", None)
    return {"action": "unknown", "entities": entities}


# ============================================================
#  MAIN ENDPOINT
# ============================================================

@router.post("/")
def chat(request: ChatRequest,
         db: Session = Depends(get_db),
         current_user: models.User = Depends(auth.get_current_user)):
    msg = request.message.strip()
    print(f"[CHAT] '{msg}' from {current_user.email}")

    # 1. Try Groq first
    classified = _groq_classify(msg)

    # 2. If Groq fails or returns unknown/no action, use fallback
    if not classified or classified.get("action") == "unknown":
        classified = _fallback_classify(msg)

    action = classified.get("action", "unknown")
    entities = classified.get("entities", {}) or {}
    print(f"[CHAT] action={action} entities={entities}")

    # 3. Route to handler
    result = _dispatch(action, msg, entities, db, current_user)
    result.setdefault("citations", [])
    result.setdefault("actions", [])
    result.setdefault("workflow_steps", [])

    # 4. Persist history
    try:
        db.add(models.ChatMessage(session_id=request.session_id, role="user",
                                  content=msg, user_id=current_user.id))
        db.add(models.ChatMessage(session_id=request.session_id, role="assistant",
                                  content=result.get("response", ""),
                                  agent_used=result.get("agent", "controller_agent"),
                                  user_id=current_user.id))
        db.commit()
    except Exception as e:
        print(f"[CHAT] History log error: {e}")

    # Explicitly return JSON response with correct content-type
    return JSONResponse(content=result, media_type="application/json")


def _dispatch(action: str, msg: str, ent: dict, db: Session, user: models.User) -> dict:
    h = {
        "show_unpaid_students":    lambda: _unpaid_students(msg, ent, db),
        "show_paid_students":      lambda: _paid_students(msg, ent, db),
        "show_students":           lambda: _student_list(msg, ent, db),
        "mark_fee_paid":           lambda: _mark_fee_paid(msg, ent, db, user),
        "bulk_update_fee":         lambda: _bulk_update_fee(msg, ent, db, user),
        "show_budget":             lambda: _budget_status(msg, ent, db),
        "calc_gst":                lambda: _calc_gst(msg, ent),
        "show_gst_summary":        lambda: _gst_summary(db),
        "show_transactions":       lambda: _show_transactions(msg, ent, db),
        "show_flagged":            lambda: _flagged_transactions(db),
        "show_pending_approvals":  lambda: _pending_approvals(msg, ent, db),
        "generate_audit_report":   lambda: _audit_report(db),
        "generate_fee_report":     lambda: _fee_report(msg, ent, db),
        "show_vendors":            lambda: _vendor_list(msg, ent, db),
        "raise_pr":                lambda: _raise_pr(msg, ent, db, user),
        "predict_revenue":         lambda: _revenue_forecast(db),
        "show_alerts":             lambda: _active_alerts(db),
        "show_dashboard":          lambda: _dashboard_summary(db),
    }
    fn = h.get(action)
    if fn:
        return fn()
    return _help_response()


# ============================================================
#  HELPERS
# ============================================================

def _dept_filter(msg_l: str, ent: dict):
    """Return (dept_code_or_name, label)"""
    d = ent.get("department")
    if d:
        return d, d
    dept_map = [
        (["computer science", "cse"], "CSE"),
        (["ece", "electronics", "electronic & comm"], "ECE"),
        (["mechanical", "mech"], "Mechanical"),
        (["civil"], "Civil"),
        (["mba"], "MBA"),
        (["information technology", " it dept", " it "], "IT"),
    ]
    ml = msg_l.lower()
    for kws, code in dept_map:
        if any(k in ml for k in kws):
            return code, code
    return None, "all departments"


def _parse_amount(msg: str, ent: dict) -> Optional[float]:
    """Extract amount from entities or message."""
    if ent.get("amount"):
        return float(ent["amount"])
    m = re.search(r'[\u20b9$]?\s*([\d,]+(?:\.\d+)?)', msg)
    if m:
        return float(m.group(1).replace(",", ""))
    return None


# ============================================================
#  HANDLERS
# ============================================================

def _unpaid_students(msg: str, ent: dict, db: Session) -> dict:
    dept, label = _dept_filter(msg.lower(), ent)
    try:
        q = db.query(models.FeeRecord, models.Student).join(
            models.Student, models.FeeRecord.student_id == models.Student.id
        ).filter(models.FeeRecord.status != "paid")
        if dept:
            q = q.join(models.Department,
                       models.Student.department_id == models.Department.id,
                       isouter=True).filter(
                (models.Department.code == dept) | (models.Department.name == dept)
            )
        rows = q.limit(30).all()
        if not rows:
            return ok(f"No unpaid students found in **{label}**.",
                      agent="retriever_agent",
                      workflow_steps=["Controller", "Fee Query", "Filter Unpaid", "Done"])
        total_due = sum(fr.due_amount or 0 for fr, _ in rows)
        table_rows = "\n".join(
            f"| {st.student_id} | {st.name} | {fr.due_amount:,.0f} | {fr.status} |"
            for fr, st in rows
        )
        return ok(
            f"## Unpaid Students - {label}\n\n"
            f"Found **{len(rows)}** unpaid record(s). Total outstanding: **{total_due:,.0f}**\n\n"
            f"| Student ID | Name | Amount Due | Status |\n"
            f"|------------|------|-----------|--------|\n"
            f"{table_rows}",
            agent="retriever_agent",
            workflow_steps=["Controller", "Fee Query", f"Filter: {label}", "Table Render"],
            actions=[
                {"label": "Download Report", "action": "download_report",
                 "params": {"type": "fee_collection", "department": dept}},
            ],
        )
    except Exception as e:
        return ok(f"Error fetching unpaid students: {e}", agent="retriever_agent")


def _paid_students(msg: str, ent: dict, db: Session) -> dict:
    dept, label = _dept_filter(msg.lower(), ent)
    try:
        q = db.query(models.FeeRecord, models.Student).join(
            models.Student, models.FeeRecord.student_id == models.Student.id
        ).filter(models.FeeRecord.status == "paid")
        if dept:
            q = q.join(models.Department,
                       models.Student.department_id == models.Department.id,
                       isouter=True).filter(
                (models.Department.code == dept) | (models.Department.name == dept)
            )
        rows = q.limit(30).all()
        if not rows:
            return ok(f"No paid students found in **{label}**.", agent="retriever_agent")
        table_rows = "\n".join(
            f"| {st.student_id} | {st.name} | {fr.total_fee:,.0f} | {fr.payment_date.strftime('%d %b %Y') if fr.payment_date else '-'} |"
            for fr, st in rows
        )
        return ok(
            f"## Paid Students - {label}\n\nFound **{len(rows)}** paid record(s).\n\n"
            f"| Student ID | Name | Total Fee | Paid On |\n"
            f"|------------|------|----------|---------|\n"
            f"{table_rows}",
            agent="retriever_agent",
            workflow_steps=["Controller", "Fee Query", "Filter: Paid", "Render"],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="retriever_agent")


def _bulk_update_fee(msg: str, ent: dict, db: Session, user: models.User) -> dict:
    """Add or subtract from due_amount for all unpaid/paid/all fee records."""
    delta = ent.get("delta")
    if delta is None:
        # Try to extract from message directly
        m = re.search(r'[\u20b9$]?\s*([\d,]+(?:\.\d+)?)', msg)
        if m:
            val = float(m.group(1).replace(",", ""))
            ml = msg.lower()
            if any(k in ml for k in ["subtract", "reduce", "deduct", "decrease"]):
                delta = -val
            else:
                delta = val

    if not delta:
        return ok(
            "Please specify an amount. Examples:\n"
            "- *Add 500 to due amount for all unpaid students*\n"
            "- *Add 100 to paid amount for all paid students*\n"
            "- *Deduct 200 from fee due of all students*",
            agent="mutation_agent",
        )

    dept, label = _dept_filter(msg.lower(), ent)
    direction = "Added" if delta > 0 else "Deducted"
    abs_delta = abs(delta)

    # Determine target: paid, unpaid, or all
    # First check if Groq extracted a status_filter
    status_filter = ent.get("status_filter")
    
    if status_filter:
        target_status = status_filter.lower()
        status_label = target_status
    else:
        # Fall back to keyword matching
        # IMPORTANT: Check for "unpaid" FIRST to avoid matching "unpaid students" -> contains "paid student"
        msg_lower = msg.lower()
        if "unpaid" in msg_lower or ("due" in msg_lower and "paid" not in msg_lower):
            target_status = "unpaid"
            status_label = "unpaid"
        elif "paid student" in msg_lower or "paid amount" in msg_lower or ("payment" in msg_lower):
            target_status = "paid"
            status_label = "paid"
        else:
            target_status = "all"
            status_label = "all"

    try:
        q = db.query(models.FeeRecord, models.Student).join(
            models.Student, models.FeeRecord.student_id == models.Student.id
        )
        
        # Apply status filter
        if target_status == "paid":
            q = q.filter(models.FeeRecord.status == "paid")
        elif target_status == "unpaid":
            q = q.filter(models.FeeRecord.status != "paid")
        # else: "all" - no status filter
        
        if dept:
            q = q.join(models.Department,
                       models.Student.department_id == models.Department.id,
                       isouter=True).filter(
                (models.Department.code == dept) | (models.Department.name == dept)
            )
        rows = q.all()
        if not rows:
            return ok(f"No {status_label} students found in {label}.", agent="mutation_agent")

        count = 0
        for fr, st in rows:
            old = fr.due_amount or 0
            new_val = max(0, old + delta)   # don't go below 0
            fr.due_amount = new_val
            count += 1

        db.commit()
        return ok(
            f"## Fee Update Complete\n\n"
            f"**{direction}** {abs_delta:,.0f} to/from due amount for **{count}** {status_label} student record(s) in **{label}**.\n\n"
            f"| Metric | Value |\n"
            f"|--------|-------|\n"
            f"| Records Updated | {count} |\n"
            f"| Amount {direction} | {abs_delta:,.0f} per record |\n"
            f"| Total Change | {abs_delta * count:,.0f} |\n"
            f"| Filter | {label} |",
            agent="mutation_agent",
            workflow_steps=["Controller", "Parse Amount", f"Query {status_label.capitalize()}", "Bulk Update", "Commit"],
            actions=[
                {"label": "View Updated Records", "action": "navigate",
                 "params": {"url": "dashboard.html"}},
            ],
        )
    except Exception as e:
        db.rollback()
        return ok(f"Error updating fees: {e}", agent="mutation_agent")


def _mark_fee_paid(msg: str, ent: dict, db: Session, user: models.User) -> dict:
    sid = ent.get("student_id")
    if not sid:
        m = _STUDENT_ID.search(msg)
        if m:
            sid = m.group(1).upper()
    if not sid:
        return ok(
            "Please provide a student ID. Example: *Mark fee paid for STU24CSE0001*",
            agent="mutation_agent",
        )
    student = db.query(models.Student).filter(models.Student.student_id == sid).first()
    if not student:
        return ok(f"No student found with ID **{sid}**.", agent="mutation_agent")
    fee = db.query(models.FeeRecord).filter(
        models.FeeRecord.student_id == student.id,
        models.FeeRecord.status != "paid"
    ).first()
    if not fee:
        return ok(f"No outstanding fee for **{sid}** ({student.name}) - already fully paid.",
                  agent="mutation_agent")
    old = fee.status
    fee.status = "paid"
    fee.payment_date = datetime.now()
    fee.paid_amount = fee.total_fee
    fee.due_amount = 0
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        return ok(f"DB error: {e}", agent="mutation_agent")
    return ok(
        f"## Fee Marked as Paid\n\n"
        f"| Field | Value |\n"
        f"|-------|-------|\n"
        f"| Student ID | {sid} |\n"
        f"| Name | {student.name} |\n"
        f"| Status | {old} -> paid |\n"
        f"| Amount | {fee.total_fee:,.0f} |\n"
        f"| Date | {datetime.now().strftime('%d %b %Y')} |",
        agent="mutation_agent",
        workflow_steps=["Controller", "Find Student", "Update FeeRecord", "Commit", "Done"],
        actions=[{"label": "Send Receipt", "action": "send_receipt",
                  "params": {"student_id": sid}}],
    )


def _budget_status(msg: str, ent: dict, db: Session) -> dict:
    dept, label = _dept_filter(msg.lower(), ent)
    try:
        q = db.query(models.Department)
        if dept:
            q = q.filter((models.Department.code == dept) | (models.Department.name == dept))
        depts = q.all()
        if not depts:
            return ok(f"No department found matching **{dept}**.", agent="retriever_agent")
        rows = []
        for d in depts:
            remaining = (d.budget or 0) - (d.spent or 0)
            util = round(d.spent / d.budget * 100, 1) if d.budget else 0
            bar = "GREEN" if util < 70 else ("YELLOW" if util < 90 else "RED")
            icon = {"GREEN": "ok", "YELLOW": "warn", "RED": "critical"}[bar]
            rows.append(
                f"| {d.name} | {d.budget:,.0f} | {d.spent:,.0f} | "
                f"{remaining:,.0f} | {util}% [{icon}] |"
            )
        table = (
            "| Department | Budget | Spent | Remaining | Utilization |\n"
            "|------------|--------|-------|-----------|-------------|\n" +
            "\n".join(rows)
        )
        return ok(
            f"## Budget Status - {label}\n\n{table}\n\n"
            "[ok] < 70%  [warn] 70-90%  [critical] > 90%",
            agent="retriever_agent",
            workflow_steps=["Controller", "Budget Query", "Calculate Utilization", "Render"],
            actions=[{"label": "Full Budget Ledger", "action": "navigate",
                      "params": {"url": "dashboard.html"}}],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="retriever_agent")


def _calc_gst(msg: str, ent: dict) -> dict:
    amount = ent.get("amount") or _parse_amount(msg, {})
    rate = ent.get("gst_rate")
    if not rate:
        m = _GST_RATE.search(msg)
        if m:
            rate = float(m.group(1))
    if not amount:
        return ok(
            "Please specify an amount and GST rate. Example: *Calculate GST on 100000 at 18%*",
            agent="retriever_agent",
        )
    rate = rate or 18.0
    is_igst = ent.get("is_interstate", False) or "interstate" in msg.lower() or "igst" in msg.lower()
    cgst = round(amount * rate / 200, 2) if not is_igst else 0
    sgst = round(amount * rate / 200, 2) if not is_igst else 0
    igst = round(amount * rate / 100, 2) if is_igst else 0
    total_tax = round(amount * rate / 100, 2)
    total_payable = round(amount + total_tax, 2)
    breakdown = (
        "| Component | Rate | Amount |\n"
        "|-----------|------|--------|\n"
    )
    if is_igst:
        breakdown += f"| IGST | {rate}% | {igst:,.2f} |\n"
    else:
        breakdown += f"| CGST | {rate/2:.1f}% | {cgst:,.2f} |\n"
        breakdown += f"| SGST | {rate/2:.1f}% | {sgst:,.2f} |\n"
    breakdown += (
        f"| **Total Tax** | **{rate}%** | **{total_tax:,.2f}** |\n"
        f"| **Payable** |  | **{total_payable:,.2f}** |"
    )
    return ok(
        f"## GST Calculation\n\nBase Amount: {amount:,.2f} | Rate: {rate}% | "
        f"Type: {'IGST (Interstate)' if is_igst else 'CGST+SGST (Intrastate)'}\n\n{breakdown}",
        agent="retriever_agent",
        workflow_steps=["Controller", "Parse Amount & Rate", "Calculate GST", "Breakdown"],
    )


def _gst_summary(db: Session) -> dict:
    try:
        txns = db.query(models.Transaction).filter(models.Transaction.tax_amount > 0).limit(500).all()
        total_cgst = sum(t.cgst or 0 for t in txns)
        total_sgst = sum(t.sgst or 0 for t in txns)
        total_igst = sum(t.igst or 0 for t in txns)
        total_tax = total_cgst + total_sgst + total_igst
        return ok(
            f"## GST Summary Report\n\nBased on **{len(txns)}** taxable transactions:\n\n"
            f"| Tax Type | Collected |\n"
            f"|----------|-----------|\n"
            f"| CGST | {total_cgst:,.2f} |\n"
            f"| SGST | {total_sgst:,.2f} |\n"
            f"| IGST | {total_igst:,.2f} |\n"
            f"| **Total GST** | **{total_tax:,.2f}** |",
            agent="retriever_agent",
            workflow_steps=["Controller", "Query Transactions", "Aggregate GST", "Report"],
            actions=[{"label": "Download GST Report", "action": "download_report",
                      "params": {"type": "gst_summary"}}],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="retriever_agent")


def _show_transactions(msg: str, ent: dict, db: Session) -> dict:
    try:
        limit = int(ent.get("limit") or 10)
        status_filter = ent.get("status_filter")

        # Extract limit from message if not in entities
        lim_m = re.search(r'\b(last\s+)?(\d+)\b', msg, re.IGNORECASE)
        if lim_m and not ent.get("limit"):
            n = int(lim_m.group(2))
            if 1 <= n <= 100:
                limit = n

        q = db.query(models.Transaction).order_by(models.Transaction.created_at.desc())
        if status_filter:
            q = q.filter(models.Transaction.status == status_filter)
        txns = q.limit(limit).all()
        if not txns:
            return ok("No transactions found.", agent="retriever_agent")
        rows = "\n".join(
            f"| {t.transaction_id or t.id} | {(t.description or 'N/A')[:40]} | "
            f"{t.amount:,.0f} | {t.status} | "
            f"{t.created_at.strftime('%d %b') if t.created_at else '-'} |"
            for t in txns
        )
        return ok(
            f"## Last {len(txns)} Transactions\n\n"
            f"| ID | Description | Amount | Status | Date |\n"
            f"|----|-------------|--------|--------|------|\n"
            f"{rows}",
            agent="retriever_agent",
            workflow_steps=["Controller", "Query Transactions", f"Limit: {limit}", "Render"],
            actions=[{"label": "View All Transactions", "action": "navigate",
                      "params": {"url": "transactions.html"}}],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="retriever_agent")


def _flagged_transactions(db: Session) -> dict:
    try:
        txns = db.query(models.Transaction).filter(
            models.Transaction.is_flagged == True
        ).limit(20).all()
        if not txns:
            return ok("No flagged transactions found. All transactions look clean.",
                      agent="verifier_agent",
                      workflow_steps=["Controller", "Fraud Check", "All Clear"])
        rows = "\n".join(
            f"| {t.id} | {(t.description or 'N/A')[:40]} | {t.amount:,.0f} | {t.status} |"
            for t in txns
        )
        return ok(
            f"## Flagged Transactions ({len(txns)})\n\n"
            f"| ID | Description | Amount | Status |\n"
            f"|----|-------------|--------|--------|\n"
            f"{rows}",
            agent="verifier_agent",
            workflow_steps=["Controller", "Fraud Detection", "Flag Filter", "Render"],
            actions=[{"label": "View Audit Trail", "action": "navigate",
                      "params": {"url": "audit.html"}}],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="verifier_agent")


def _pending_approvals(msg: str, ent: dict, db: Session) -> dict:
    try:
        threshold = 0
        amt = _parse_amount(msg, ent)
        if amt:
            threshold = amt
        q = db.query(models.Transaction).filter(models.Transaction.status == "pending")
        if threshold > 0:
            q = q.filter(models.Transaction.amount >= threshold)
        txns = q.order_by(models.Transaction.amount.desc()).limit(20).all()
        if not txns:
            label = f"above {threshold:,.0f}" if threshold else ""
            return ok(f"No pending approvals {label}.", agent="controller_agent")
        rows = "\n".join(
            f"| {t.id} | {(t.description or 'N/A')[:40]} | {t.amount:,.0f} | "
            f"{t.created_at.strftime('%d %b') if t.created_at else '-'} |"
            for t in txns
        )
        label = f"above {threshold:,.0f}" if threshold else "(all)"
        return ok(
            f"## Pending Approvals {label} - {len(txns)} found\n\n"
            f"| ID | Description | Amount | Date |\n"
            f"|----|-------------|--------|------|\n"
            f"{rows}",
            agent="controller_agent",
            workflow_steps=["Controller", "Query Transactions", f"Filter: pending {label}", "Render"],
            actions=[
                {"label": "Approve All", "action": "approve_all_pending",
                 "params": {}, "confirm": True},
            ],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="controller_agent")


def _audit_report(db: Session) -> dict:
    try:
        logs = db.query(models.AuditLog).order_by(
            models.AuditLog.timestamp.desc()
        ).limit(25).all()
        if not logs:
            return ok("No audit log entries found.", agent="drafting_agent")
        rows = "\n".join(
            f"| {l.action} | {l.entity_type or '-'} | "
            f"{l.description[:40] if l.description else '-'} | "
            f"{l.timestamp.strftime('%d %b %H:%M') if l.timestamp else '-'} |"
            for l in logs
        )
        return ok(
            f"## Audit Trail - Last {len(logs)} entries\n\n"
            f"| Action | Resource | Description | Time |\n"
            f"|--------|----------|-------------|------|\n"
            f"{rows}",
            agent="drafting_agent",
            workflow_steps=["Controller", "Audit Query", "Sort by Time", "Render"],
            actions=[
                {"label": "View Full Audit", "action": "navigate",
                 "params": {"url": "audit.html"}},
                {"label": "Download Report", "action": "download_report",
                 "params": {"type": "audit_trail"}},
            ],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="drafting_agent")


def _fee_report(msg: str, ent: dict, db: Session) -> dict:
    dept, label = _dept_filter(msg.lower(), ent)
    try:
        q = db.query(models.FeeRecord, models.Student).join(
            models.Student, models.FeeRecord.student_id == models.Student.id
        )
        if dept:
            q = q.join(models.Department,
                       models.Student.department_id == models.Department.id,
                       isouter=True).filter(
                (models.Department.code == dept) | (models.Department.name == dept)
            )
        rows_raw = q.limit(200).all()
        fees = [fr for fr, _ in rows_raw]
        total = len(fees)
        paid = sum(1 for f in fees if f.status == "paid")
        unpaid = total - paid
        total_revenue = sum(f.paid_amount or 0 for f in fees)
        total_due = sum(f.due_amount or 0 for f in fees if f.status != "paid")
        return ok(
            f"## Fee Collection Report - {label}\n\n"
            f"| Metric | Value |\n"
            f"|--------|-------|\n"
            f"| Total Records | {total} |\n"
            f"| Paid | {paid} |\n"
            f"| Unpaid/Partial | {unpaid} |\n"
            f"| Revenue Collected | {total_revenue:,.0f} |\n"
            f"| Outstanding Due | {total_due:,.0f} |\n"
            f"| Collection Rate | {round(paid/total*100,1) if total else 0}% |",
            agent="drafting_agent",
            workflow_steps=["Controller", "Fee Query", "Aggregate Stats", "Report"],
            actions=[{"label": "Download CSV", "action": "download_report",
                      "params": {"type": "fee_collection", "department": dept}}],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="drafting_agent")


def _vendor_list(msg: str, ent: dict, db: Session) -> dict:
    try:
        category = ent.get("vendor_category") or ent.get("category")
        cat_map = {"it": "IT Equipment", "laptop": "IT Equipment",
                   "computer": "IT Equipment", "lab": "Lab Supplies",
                   "furniture": "Furniture", "office": "Office Supplies",
                   "electronic": "Electronics", "stationery": "Stationery"}
        ml = msg.lower()
        if not category:
            for kw, cat in cat_map.items():
                if kw in ml:
                    category = cat
                    break
        q = db.query(models.Vendor)
        if category:
            q = q.filter(models.Vendor.category.ilike(f"%{category}%"))
        vendors = q.limit(20).all()
        if not vendors:
            return ok("No vendors found.", agent="retriever_agent")
        rows = "\n".join(
            f"| {v.name} | {v.category or '-'} | {v.rating or '-'} | {v.contact_email or '-'} |"
            for v in vendors
        )
        label = f"in {category}" if category else "(all)"
        return ok(
            f"## Vendors {label} - {len(vendors)} found\n\n"
            f"| Vendor | Category | Rating | Email |\n"
            f"|--------|----------|--------|-------|\n"
            f"{rows}",
            agent="retriever_agent",
            workflow_steps=["Controller", "Vendor Query", "Filter", "Render"],
            actions=[{"label": "View Procurement", "action": "navigate",
                      "params": {"url": "procurement.html"}}],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="retriever_agent")


def _raise_pr(msg: str, ent: dict, db: Session, user: models.User) -> dict:
    qty = ent.get("quantity")
    item = ent.get("item_name")
    vendor = ent.get("vendor_name")
    amount = _parse_amount(msg, ent)

    # Parse from message: "Raise PR for 10 laptops from CompuWorld for 750000"
    m = re.search(
        r'for\s+(\d+)\s+(.+?)\s+from\s+(.+?)\s+(?:for|at)\s+[\u20b9$]?([\d,]+)',
        msg, re.IGNORECASE
    )
    if m:
        qty = int(m.group(1))
        item = m.group(2).strip()
        vendor = m.group(3).strip()
        amount = float(m.group(4).replace(",", ""))

    if not (qty and item and amount):
        return ok(
            "To raise a PR, specify: quantity, item, vendor, and amount.\n"
            "Example: *Raise PR for 10 laptops from CompuWorld for 750000*",
            agent="procurement_agent",
        )

    gst = round(amount * 0.18, 2)
    total_with_gst = round(amount + gst, 2)
    return ok(
        f"## Purchase Request Created\n\n"
        f"| Field | Value |\n"
        f"|-------|-------|\n"
        f"| Item | {item} |\n"
        f"| Quantity | {qty} |\n"
        f"| Vendor | {vendor or 'TBD'} |\n"
        f"| Base Amount | {amount:,.0f} |\n"
        f"| GST (18%) | {gst:,.0f} |\n"
        f"| Total with GST | {total_with_gst:,.0f} |\n"
        f"| Status | Pending Approval |",
        agent="procurement_agent",
        workflow_steps=["Controller", "Parse PR", "GST Calc", "Draft PR", "Pending Approval"],
        actions=[{"label": "Go to Procurement", "action": "navigate",
                  "params": {"url": "procurement.html"}}],
    )


def _revenue_forecast(db: Session) -> dict:
    try:
        from financial_engine import predict_next_month_revenue
        pred = predict_next_month_revenue(db)
        rev = pred.get("predicted_revenue", 0)
        conf = pred.get("confidence", "Medium")
        trend = pred.get("trend", "Stable")
    except Exception:
        try:
            txns = db.query(models.Transaction).filter(
                models.Transaction.status == "approved"
            ).limit(90).all()
            rev = (sum(t.amount for t in txns) / max(len(txns), 1)) * 30
            conf, trend = "Estimated", "Based on recent avg"
        except Exception as e:
            return ok(f"Forecast unavailable: {e}", agent="controller_agent")
    return ok(
        f"## Revenue Forecast\n\n"
        f"| Metric | Value |\n"
        f"|--------|-------|\n"
        f"| Predicted Next Month | {rev:,.0f} |\n"
        f"| Confidence | {conf} |\n"
        f"| Trend | {trend} |",
        agent="controller_agent",
        workflow_steps=["Controller", "Historical Data", "ML Forecast", "Render"],
    )


def _active_alerts(db: Session) -> dict:
    try:
        alerts = db.query(models.Alert).filter(
            models.Alert.is_resolved == False
        ).order_by(models.Alert.created_at.desc()).limit(20).all()
        if not alerts:
            return ok("No active alerts. Everything looks good.",
                      agent="verifier_agent",
                      workflow_steps=["Controller", "Alert Query", "All Clear"])
        rows = "\n".join(
            f"| {a.severity or 'info'} | {a.title or ''} | "
            f"{(a.message or '')[:50]} |"
            for a in alerts
        )
        return ok(
            f"## Active Alerts ({len(alerts)})\n\n"
            f"| Severity | Title | Message |\n"
            f"|----------|-------|---------|\n"
            f"{rows}",
            agent="verifier_agent",
            workflow_steps=["Controller", "Alert Query", "Sort by Severity", "Render"],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="verifier_agent")


def _student_list(msg: str, ent: dict, db: Session) -> dict:
    dept, label = _dept_filter(msg.lower(), ent)
    try:
        q = db.query(models.Student, models.Department).join(
            models.Department, models.Student.department_id == models.Department.id,
            isouter=True
        )
        if dept:
            q = q.filter(
                (models.Department.code == dept) | (models.Department.name == dept)
            )
        rows_raw = q.limit(25).all()
        if not rows_raw:
            return ok(f"No students found in {label}.", agent="retriever_agent")
        rows = "\n".join(
            f"| {s.student_id} | {s.name} | {d.code if d else '-'} |"
            for s, d in rows_raw
        )
        return ok(
            f"## Students - {label} ({len(rows_raw)} shown)\n\n"
            f"| ID | Name | Department |\n"
            f"|----|------|------------|\n"
            f"{rows}",
            agent="retriever_agent",
            workflow_steps=["Controller", "Student Query", f"Filter: {label}", "Render"],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="retriever_agent")


def _dashboard_summary(db: Session) -> dict:
    try:
        students = db.query(models.Student).count()
        txns = db.query(models.Transaction).count()
        unpaid = db.query(models.FeeRecord).filter(models.FeeRecord.status != "paid").count()
        vendors = db.query(models.Vendor).count()
        pending = db.query(models.Transaction).filter(models.Transaction.status == "pending").count()
        return ok(
            f"## Dashboard Summary\n\n"
            f"| Metric | Value |\n"
            f"|--------|-------|\n"
            f"| Total Students | {students} |\n"
            f"| Unpaid Fee Records | {unpaid} |\n"
            f"| Transactions | {txns} |\n"
            f"| Pending Approvals | {pending} |\n"
            f"| Vendors | {vendors} |",
            agent="controller_agent",
            workflow_steps=["Controller", "DB Summary", "KPI Render"],
            actions=[{"label": "Go to Dashboard", "action": "navigate",
                      "params": {"url": "dashboard.html"}}],
        )
    except Exception as e:
        return ok(f"Error: {e}", agent="controller_agent")


def _help_response() -> dict:
    return ok(
        "I understand many types of commands. Examples:\n\n"
        "**Fee Management**\n"
        "- Show unpaid students in CSE\n"
        "- Add 500 to due amount for all unpaid students\n"
        "- Deduct 200 from all pending fee dues\n"
        "- Mark fee paid for STU24CSE0001\n"
        "- Show paid students list\n\n"
        "**Finance & Reports**\n"
        "- Budget status for ECE\n"
        "- Calculate GST on 100000 at 18%\n"
        "- Generate GST summary report\n"
        "- Show last 10 transactions\n"
        "- Generate audit report\n\n"
        "**Procurement & Others**\n"
        "- Show vendor list\n"
        "- Raise PR for 10 laptops from CompuWorld for 750000\n"
        "- Show pending approvals above 2 lakh\n"
        "- Show flagged transactions\n"
        "- Predict next month revenue",
        agent="controller_agent",
        workflow_steps=["Controller", "Intent Analysis", "Help Response"],
    )


# ============================================================
#  HISTORY ENDPOINTS
# ============================================================

@router.get("/history/{session_id}")
def chat_history(session_id: str, db: Session = Depends(get_db),
                 current_user: models.User = Depends(auth.get_current_user)):
    msgs = db.query(models.ChatMessage).filter(
        models.ChatMessage.session_id == session_id,
        models.ChatMessage.user_id == current_user.id,
    ).order_by(models.ChatMessage.created_at).all()
    return [
        {"role": m.role, "content": m.content,
         "agent": m.agent_used or "controller_agent",
         "timestamp": m.created_at.isoformat() if m.created_at else None}
        for m in msgs
    ]


@router.delete("/history/{session_id}")
def clear_history(session_id: str, db: Session = Depends(get_db),
                  current_user: models.User = Depends(auth.get_current_user)):
    db.query(models.ChatMessage).filter(
        models.ChatMessage.session_id == session_id,
        models.ChatMessage.user_id == current_user.id,
    ).delete()
    db.commit()
    return {"message": "Chat history cleared"}
