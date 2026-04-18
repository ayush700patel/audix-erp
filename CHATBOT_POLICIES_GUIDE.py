"""
CHATBOT POLICIES & CAPABILITIES - Complete Documentation
Explains what the chatbot understands, how it processes commands, and system policies
"""

# ═══════════════════════════════════════════════════════════════════════════════
# 1. CHATBOT CAPABILITIES (NOT Just Pre-trained)
# ═══════════════════════════════════════════════════════════════════════════════

CAPABILITIES = {
    "semantic_understanding": {
        "description": "Uses Groq LLM (llama-3.3-70b-versatile) for semantic understanding",
        "details": [
            "✓ NOT just pattern matching like traditional chatbots",
            "✓ Understands context and meaning (like ChatGPT)",
            "✓ Can interpret variations of the same command",
            "✓ Learns relationships between entities",
            "✓ Generates contextual responses using RAG (Retrieval Augmented Generation)"
        ],
        "example_variations": {
            "command": "Add 500 to due amount for all unpaid students",
            "variations_understood": [
                "Add 500 to the outstanding fees for unpaid students",
                "Increase dues by 500 for students who haven't paid",
                "Update pending student fees - add 500 to each",
                "All unpaid students: add 500 to their outstanding amount"
            ]
        }
    },
    
    "fallback_mechanism": {
        "description": "When Groq LLM analysis gives unclear results",
        "flow": [
            "1. Try to parse using Groq LLM semantic analysis",
            "2. Extract entities: action, target, parameters",
            "3. If Groq returns None/unclear, use keyword-based fallback",
            "4. Look for keyword patterns (e.g., 'paid', 'unpaid', 'due', 'collected')",
            "5. Route to appropriate agent based on detected keywords"
        ],
        "fallback_keywords": {
            "fee_updates": ["add", "deduct", "update", "increase", "decrease"],
            "status_filters": ["paid", "unpaid", "pending", "collected"],
            "amounts": ["500", "1000", "rupees", "rs", "amount"],
            "bulk_operations": ["all", "every", "each", "entire"]
        }
    },
    
    "rag_integration": {
        "description": "Retrieval Augmented Generation for policy knowledge",
        "how_it_works": [
            "1. User asks about a policy (e.g., 'What's the fee payment policy?')",
            "2. Chatbot searches knowledge base using keyword matching",
            "3. Retrieves relevant policy documents from database",
            "4. Combines retrieved context with LLM response",
            "5. Returns answer with citations/sources"
        ],
        "knowledge_base_documents": [
            "Procurement Policy (POL-001)",
            "Fee Payment Policy (POL-002)",
            "Vendor Empanelment & GST Compliance (POL-003)",
            "Budget Allocation Policy (POL-004)",
            "Audit & Compliance Policy (POL-005)",
            "Sample Receipts & Invoices"
        ]
    }
}

# ═══════════════════════════════════════════════════════════════════════════════
# 2. SYSTEM POLICIES (What the Chatbot Enforces)
# ═══════════════════════════════════════════════════════════════════════════════

SYSTEM_POLICIES = {
    "POL-001: Procurement Policy": {
        "title": "Purchase Threshold Guidelines",
        "source": "Finance Office Manual, Section 4",
        "thresholds": {
            "up_to_50k": "Department Head approval required",
            "50k_to_2lakh": "Finance Officer approval required",
            "2lakh_to_5lakh": "Finance Director approval required",
            "above_5lakh": "Finance Committee + Management approval required"
        },
        "vendor_requirements": [
            "Vendor must be empanelled for contracts above ₹1,00,000",
            "Vendor must have valid GST invoice",
            "Clean track record required (minimum 2 years in business)"
        ],
        "agent_enforcement": "When user says 'Raise PR for laptops', chatbot checks amount",
        "example": "Raise PR for 10 laptops from CompuWorld for 750000 → Needs Finance Committee approval (>5L)"
    },
    
    "POL-002: Fee Payment Policy": {
        "title": "Scholarship & Waiver Guidelines",
        "source": "Academic Finance Manual, Section 7",
        "policies": {
            "fee_due_dates": {
                "odd_semester": "15th July",
                "even_semester": "15th January"
            },
            "late_penalty": "1.5% per month on outstanding amount",
            "merit_scholarship": "GPA >= 7.5 AND family income < ₹2,50,000/year",
            "economic_aid": "Family income < ₹1,00,000 eligible for full waiver"
        },
        "agent_enforcement": "When checking student fees, system applies penalties if overdue",
        "example": "Show unpaid students → System checks due dates, calculates penalties"
    },
    
    "POL-003: Vendor GST & Compliance": {
        "title": "Vendor Registration & Tax Compliance",
        "source": "Accounts Department Policy Manual v3.2",
        "requirements": [
            "Valid GSTIN mandatory",
            "Minimum 2 years business history",
            "Clean compliance record",
            "No blacklist status"
        ],
        "gst_rates": {
            "it_equipment_services": "18%",
            "stationery": "12%",
            "food": "5%",
            "books_education": "0%"
        },
        "payment_terms": {
            "standard": "30 days from invoice",
            "msme_delayed": "6% interest if delayed beyond 30 days"
        },
        "agent_enforcement": "When generating PO, system auto-calculates GST based on vendor category",
        "example": "Raise PR for 10 laptops → System calculates 18% GST + validates vendor GSTIN"
    },
    
    "POL-004: Budget Allocation": {
        "title": "Departmental Budget Controls",
        "source": "Finance Committee Circular 2024-25",
        "controls": {
            "budget_cycle": "Allocated in April, reviewed quarterly",
            "overspend_prevention": "Cannot exceed allocated budget without approval",
            "alert_threshold": "85% spending triggers alert",
            "budget_transfer": "Requires Finance Director approval",
            "year_end_review": "Unspent budgets >20% may be reduced next year"
        },
        "agent_enforcement": "When user tries purchase action, system checks budget availability",
        "example": "Raise PR for 10 laptops → System checks CSE dept budget, triggers alert if >85% used"
    },
    
    "POL-005: Audit & Compliance": {
        "title": "Transaction Controls & Fraud Detection",
        "source": "Internal Audit Department Manual",
        "controls": {
            "high_value_txns": "All amounts >₹1,00,000 require secondary review",
            "duplicate_detection": "Same amount + same vendor within 48 hours = FLAGGED",
            "suspicious_detection": "Unusual amounts, off-hours, round numbers flagged",
            "reconciliation": "Monthly ERP vs bank statement mandatory",
            "audit_trail": "All mutations logged with user ID + timestamp + agent decision"
        },
        "agent_enforcement": "Fraud detection agent monitors all transactions in real-time",
        "example": "User tries to add same ₹100,000 vendor payment twice in 2 hours → BLOCKED (fraud detection)"
    }
}

# ═══════════════════════════════════════════════════════════════════════════════
# 3. CHATBOT COMMAND UNDERSTANDING (How it Parses Commands)
# ═══════════════════════════════════════════════════════════════════════════════

COMMAND_PROCESSING = {
    "input": "Add 500 to due amount for all unpaid students",
    
    "groq_llm_analysis": {
        "step_1_parsing": {
            "action": "bulk_update_fee",
            "target": "unpaid_students",
            "change_type": "add",
            "amount": 500,
            "field": "due_amount"
        },
        "step_2_semantic_understanding": {
            "intent": "Increase outstanding fee dues for students with unpaid status",
            "affected_count": "~3256 records (estimated)",
            "business_logic": "Penalty or new charge for unpaid students"
        }
    },
    
    "fallback_keyword_matching": {
        "match_if_groq_fails": [
            'Keyword "unpaid" found → Filter by status != "paid"',
            'Keyword "add" found → Action type = add/increase',
            'Number "500" found → Amount = 500',
            'Keyword "all" found → Bulk operation = true'
        ]
    },
    
    "entity_extraction": {
        "entities_found": {
            "status_filter": "unpaid_students",
            "delta": 500,
            "operation": "bulk_update",
            "field": "due_amount"
        }
    },
    
    "policy_check": {
        "applied_policies": [
            "POL-002: Fee Payment Policy (penalties on overdue)",
            "POL-005: Audit & Compliance (log transaction with audit trail)"
        ]
    },
    
    "execution": {
        "database_update": "UPDATE fee_records SET due_amount = due_amount + 500 WHERE status != 'paid'",
        "records_affected": 3256,
        "audit_logged": True,
        "response": "✓ Updated 3256 unpaid student records. Added ₹500 to each."
    }
}

# ═══════════════════════════════════════════════════════════════════════════════
# 4. COMPARISON: Traditional Chatbot vs This Chatbot
# ═══════════════════════════════════════════════════════════════════════════════

COMPARISON = {
    "traditional_chatbot": {
        "method": "Pre-trained response matching",
        "how_it_works": [
            "User: 'Add 500 to unpaid students'",
            "Bot: Looks up exact phrase in database",
            "If exact match found → Returns canned response",
            "If no match → 'I don\\'t understand'",
            "❌ Cannot understand variations",
            "❌ Cannot learn new commands",
            "❌ Cannot reason about business logic"
        ]
    },
    
    "your_chatbot_architecture": {
        "method": "LLM + RAG + Agents + Policies",
        "how_it_works": [
            "User: 'Add 500 to outstanding dues for students who haven\\'t paid'",
            "Bot: Passes to Groq LLM (llama-3.3-70b-versatile)",
            "LLM: Understands semantically similar meaning",
            "Extraction: Parses entities (action, amount, target)",
            "Policy Check: Applies POL-002 (Fee policy)",
            "Database: Executes with audit trail",
            "✓ Understands infinite variations",
            "✓ Reasons about policies",
            "✓ Makes intelligent decisions",
            "✓ Logs everything for compliance"
        ]
    }
}

# ═══════════════════════════════════════════════════════════════════════════════
# 5. CHATBOT COMMAND EXAMPLES & POLICIES APPLIED
# ═══════════════════════════════════════════════════════════════════════════════

COMMAND_EXAMPLES = [
    {
        "command": "Show unpaid students in CSE",
        "policies_applied": ["POL-002 (Fee Payment)", "POL-005 (Audit)"],
        "chatbot_reasoning": "User wants to see students with unpaid status in CSE department",
        "database_query": "SELECT * FROM students WHERE department='CSE' AND fee_status='unpaid'",
        "audit_logged": True,
        "response": "✓ Found 145 unpaid students in CSE. Total dues: ₹72,50,000"
    },
    {
        "command": "Generate audit report",
        "policies_applied": ["POL-005 (Audit & Compliance)"],
        "chatbot_reasoning": "User requests compliance audit - system must check all logged transactions",
        "generates": ["Transaction audit trail", "Flagged transactions", "Duplicate transactions"],
        "response": "✓ Audit report generated. 12 suspicious transactions flagged for review"
    },
    {
        "command": "Raise PR for 10 laptops from CompuWorld for 750000",
        "policies_applied": ["POL-001 (Procurement)", "POL-003 (GST)", "POL-004 (Budget)"],
        "chatbot_reasoning": "Amount > ₹5L → Needs Finance Committee approval",
        "policy_check": [
            "✓ Procurement threshold: ₹750,000 (Above ₹5L)",
            "✓ Vendor verification: CompuWorld is empanelled",
            "✓ GST calculation: 18% on IT equipment = ₹135,000",
            "✓ Budget check: CSE budget has ₹900,000 available",
            "→ Requires Finance Committee approval (POL-001)"
        ],
        "response": "⚠ PR created but requires Finance Committee approval (amount >₹5L)"
    },
    {
        "command": "Calculate GST on 100000 at 18%",
        "policies_applied": ["POL-003 (GST Compliance)"],
        "chatbot_reasoning": "Simple financial calculation with GST policy verification",
        "calculation": "18% of ₹100,000 = ₹18,000",
        "response": "✓ GST Amount: ₹18,000 | Total with GST: ₹118,000"
    },
    {
        "command": "Mark fee paid for STU24CSE0001",
        "policies_applied": ["POL-002 (Fee Policy)", "POL-005 (Audit Trail)"],
        "chatbot_reasoning": "Updates student fee status and applies late payment penalty if applicable",
        "penalty_check": "If payment is late (>15 days), adds 1.5% per month penalty",
        "audit": "Logs: Who marked as paid, when, amount, penalty calculated",
        "response": "✓ Fee marked paid for STU24CSE0001. Late penalty applied: ₹1,250"
    }
]

# ═══════════════════════════════════════════════════════════════════════════════
# 6. CONTROLLER AGENT - DECISION TREE
# ═══════════════════════════════════════════════════════════════════════════════

CONTROLLER_AGENT_LOGIC = """
┌─────────────────────────────────────────────────────────────────────┐
│              CONTROLLER AGENT: Intelligent Command Routing           │
└─────────────────────────────────────────────────────────────────────┘

User Input (Natural Language)
         ↓
    ┌────────────────────────────────────────┐
    │ Pass to Groq LLM (Semantic Analysis)   │
    │ - Extract intent                        │
    │ - Identify entities                     │
    │ - Detect policies involved              │
    └────────────────────────────────────────┘
         ↓
    ┌─── Is Intent Clear? ──────────────┐
    │                                    │
    ├─ YES → Route to appropriate agent │
    │         ├─ Fee Agent              │
    │         ├─ Procurement Agent      │
    │         ├─ Finance Agent          │
    │         ├─ Audit Agent            │
    │         └─ etc.                   │
    │                                    │
    └─ NO → Fallback keyword matching  │
            (Pattern-based parsing)      │
            Then route to agent          │
         ↓
    ┌────────────────────────────────────────┐
    │ Specific Agent Processes Command       │
    │ - Validates against policies           │
    │ - Checks authorization/permissions     │
    │ - Executes database operations         │
    │ - Logs audit trail                     │
    │ - Retrieves relevant policy documents  │
    └────────────────────────────────────────┘
         ↓
    ┌────────────────────────────────────────┐
    │ RAG Retriever: Get Policy Context      │
    │ - Search knowledge base for citations  │
    │ - Attach sources to response           │
    │ - Explain policy constraints applied   │
    └────────────────────────────────────────┘
         ↓
    Response to User (with citations)
"""

# ═══════════════════════════════════════════════════════════════════════════════
# PRESENTATION NOTES FOR YOUR MENTOR
# ═══════════════════════════════════════════════════════════════════════════════

PRESENTATION_TALKING_POINTS = """
🎯 KEY POINTS TO TELL YOUR MENTOR:

1️⃣ "NOT Just Pre-trained Responses"
   ✓ Uses Groq LLM (same technology as ChatGPT)
   ✓ Semantic understanding of any variation
   ✓ Can reason about business logic
   ✓ Example: Understands 100 different ways to say "add fee to unpaid students"

2️⃣ "RAG (Retrieval Augmented Generation)"
   ✓ Can search policy documents dynamically
   ✓ Combines LLM intelligence with real knowledge base
   ✓ Citations show where information came from
   ✓ Stays accurate and up-to-date

3️⃣ "Policy Enforcement"
   ✓ 5 major policies implemented in system
   ✓ Chatbot automatically checks policies for each command
   ✓ Example: PR above ₹5L triggers Finance Committee approval flow
   ✓ Example: Duplicate payments within 48 hours are blocked (fraud detection)

4️⃣ "Fallback Mechanism"
   ✓ Primary: Groq LLM semantic analysis (preferred)
   ✓ Secondary: Keyword pattern matching (when LLM unclear)
   ✓ Ensures reliability even if LLM response is ambiguous

5️⃣ "Real-world Example"
   Command: "Add 500 to due amount for all unpaid students"
   
   What the system does:
   • Groq LLM parses: action=bulk_update_fee, target=unpaid_students, amount=500
   • Policy check: Applies POL-002 (Fee Policy)
   • Authorization: Checks user role (must be admin/finance)
   • Database: Updates 3256 records
   • Audit: Logs who, when, what, why
   • User: Gets confirmation + affected count

6️⃣ "Vendor Filtering & Search"
   ✓ Dynamic filtering by category
   ✓ Full-text search by name or code
   ✓ Pagination for large datasets
   ✓ Realistic vendor data with different categories

7️⃣ "RAG Knowledge Base"
   Contains:
   • 5 Policy Documents (Procurement, Fee, Vendor GST, Budget, Audit)
   • Sample receipts & invoices
   • Real business examples

Show the user: "Ask about any policy → Chatbot retrieves document + explains"
"""

if __name__ == "__main__":
    print(PRESENTATION_TALKING_POINTS)
