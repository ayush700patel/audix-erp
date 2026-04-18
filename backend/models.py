from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import enum

# ─── Core Tables ──────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="finance_officer")
    department = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True)
    name = Column(String, nullable=False)
    budget = Column(Float, default=0.0)
    spent = Column(Float, default=0.0)
    head_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    alert_threshold_pct = Column(Float, default=85.0)  # Alert when spent > X% of budget
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    transactions = relationship("Transaction", back_populates="department")

class Student(Base):
    __tablename__ = "students"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String, unique=True, index=True)
    name = Column(String, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"))
    year = Column(Integer, default=1)
    email = Column(String)
    phone = Column(String, nullable=True)
    gpa = Column(Float, nullable=True)
    family_income = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    fee_records = relationship("FeeRecord", back_populates="student")

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True)
    amount = Column(Float, nullable=False)
    base_amount = Column(Float, nullable=True)          # pre-tax
    tax_amount = Column(Float, default=0.0)
    tax_type = Column(String, nullable=True)            # CGST, SGST, IGST, NONE
    cgst = Column(Float, default=0.0)
    sgst = Column(Float, default=0.0)
    igst = Column(Float, default=0.0)
    gst_rate = Column(Float, default=0.0)               # e.g. 18.0
    transaction_type = Column(String)
    status = Column(String, default="pending")
    description = Column(Text, nullable=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    is_flagged = Column(Boolean, default=False)
    flag_reason = Column(Text, nullable=True)
    transaction_date = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    department = relationship("Department", back_populates="transactions", foreign_keys=[department_id])

class FeeRecord(Base):
    __tablename__ = "fee_records"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    semester = Column(String)
    total_fee = Column(Float)
    paid_amount = Column(Float, default=0.0)
    due_amount = Column(Float)
    payment_date = Column(DateTime(timezone=True), nullable=True)
    due_date = Column(DateTime(timezone=True), nullable=True)
    status = Column(String, default="unpaid")
    receipt_number = Column(String, nullable=True)
    late_fee = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    student = relationship("Student", back_populates="fee_records")

class Vendor(Base):
    __tablename__ = "vendors"
    id = Column(Integer, primary_key=True, index=True)
    vendor_code = Column(String, unique=True, index=True)
    name = Column(String, nullable=False)
    category = Column(String)
    contact_email = Column(String, nullable=True)
    contact_phone = Column(String, nullable=True)
    address = Column(Text, nullable=True)
    gstin = Column(String, nullable=True)               # GST registration number
    is_verified = Column(Boolean, default=False)
    is_blacklisted = Column(Boolean, default=False)
    rating = Column(Float, default=0.0)
    total_payments = Column(Float, default=0.0)
    transaction_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ProcurementRequest(Base):
    __tablename__ = "procurement_requests"
    id = Column(Integer, primary_key=True, index=True)
    pr_number = Column(String, unique=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    quantity = Column(Integer, default=1)
    unit_cost = Column(Float)
    total_cost = Column(Float)
    gst_amount = Column(Float, default=0.0)
    total_with_gst = Column(Float, nullable=True)
    department_id = Column(Integer, ForeignKey("departments.id"))
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    status = Column(String, default="draft")
    policy_compliant = Column(Boolean, default=True)
    requested_by = Column(Integer, ForeignKey("users.id"))
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    original_filename = Column(String)
    file_type = Column(String)
    file_path = Column(String)
    doc_category = Column(String, default="general")    # fee_receipt, invoice, policy, ledger
    status = Column(String, default="uploaded")
    extracted_data = Column(Text, nullable=True)
    erp_synced = Column(Boolean, default=False)
    student_id_extracted = Column(String, nullable=True)
    amount_extracted = Column(Float, nullable=True)
    transaction_id_extracted = Column(String, nullable=True)
    date_extracted = Column(String, nullable=True)
    payment_type_extracted = Column(String, nullable=True)
    vendor_extracted = Column(String, nullable=True)
    upload_by = Column(Integer, ForeignKey("users.id"))
    version = Column(Integer, default=1)
    parent_document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String, nullable=False)              # view, create, update_field, approve, delete
    entity_type = Column(String, nullable=True)          # Transaction, FeeRecord, User, etc.
    entity_id = Column(Integer, nullable=True)
    old_value = Column(Text, nullable=True)              # Previous value (for updates)
    new_value = Column(Text, nullable=True)              # New value (for updates)
    description = Column(Text, nullable=True)            # Human readable description
    reason = Column(Text, nullable=True)                 # Why action was taken
    ip_address = Column(String, nullable=True)
    agent_id = Column(String, nullable=True)             # Which agent performed action
    details = Column(Text, nullable=True)                # JSON extra details
    status = Column(String, default="completed")         # completed, failed, pending
    error_message = Column(Text, nullable=True)          # If failed
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    role = Column(String)  # user, assistant
    content = Column(Text)
    agent_used = Column(String, nullable=True)  # Which agent responded
    citations = Column(Text, nullable=True)  # JSON array of citations
    actions = Column(Text, nullable=True)  # JSON array of actions
    workflow_steps = Column(Text, nullable=True)  # JSON execution steps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    report_type = Column(String, index=True)  # fee_collection, gst_summary, audit, etc.
    generated_by = Column(Integer, ForeignKey("users.id"))
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    agent_used = Column(String, nullable=True)
    content = Column(Text)  # Markdown content
    file_path = Column(String, nullable=True)  # If saved as file
    filters_applied = Column(Text, nullable=True)  # JSON of filters
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class DocumentEmbedding(Base):
    """Stores embeddings for RAG retrieval"""
    __tablename__ = "document_embeddings"
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"))
    content = Column(Text, nullable=False)  # Original text
    embedding = Column(Text, nullable=False)  # JSON array of floats
    chunk_index = Column(Integer, default=0)  # For multi-chunk documents
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class NotificationLog(Base):
    """Tracks all notifications sent to users"""
    __tablename__ = "notification_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    notification_type = Column(String)  # fee_reminder, approval_needed, fraud_alert
    subject = Column(String)
    message = Column(Text)
    is_read = Column(Boolean, default=False)
    triggered_by_audit_id = Column(Integer, ForeignKey("audit_logs.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

class Policy(Base):
    """System policies and rules"""
    __tablename__ = "policies"
    id = Column(Integer, primary_key=True, index=True)
    policy_name = Column(String, unique=True, nullable=False)
    description = Column(Text)
    policy_text = Column(Text, nullable=False)
    category = Column(String)  # procurement, financial, compliance, etc.
    code = Column(String, unique=True, nullable=True)
    threshold_amount = Column(Float, nullable=True)
    requires_approval_above = Column(Float, nullable=True)
    version = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

# ─── NEW: Smart Alerts ─────────────────────────────────────────────────────────

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String)         # budget_exceeded, fraud_suspected, duplicate_txn, etc.
    severity = Column(String, default="warning")  # info, warning, critical
    title = Column(String, nullable=False)
    message = Column(Text)
    entity_type = Column(String, nullable=True)
    entity_id = Column(Integer, nullable=True)
    is_resolved = Column(Boolean, default=False)
    resolved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# ─── NEW: Budget Ledger ────────────────────────────────────────────────────────

class BudgetLedger(Base):
    __tablename__ = "budget_ledger"
    id = Column(Integer, primary_key=True, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"))
    fiscal_year = Column(String)
    allocated = Column(Float, default=0.0)
    used = Column(Float, default=0.0)
    remaining = Column(Float, default=0.0)
    last_updated = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

# ─── NEW: RAG Document Knowledge Base ─────────────────────────────────────────

class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    doc_type = Column(String)           # policy, receipt, invoice, financial_statement, manual
    content = Column(Text)              # Full text for search
    keywords = Column(Text, nullable=True)  # Comma-separated keywords
    source = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

# ─── NEW: Financial Year Config ───────────────────────────────────────────────

class FinancialConfig(Base):
    __tablename__ = "financial_config"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True)
    value = Column(String)
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
