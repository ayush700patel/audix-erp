"""
Enhanced Chat Router with Advanced NLP Command Processing
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
import models, auth
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/chat", tags=["chat"])

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"

@router.post("/")
def chat(request: ChatRequest, db: Session = Depends(get_db),
         current_user: models.User = Depends(auth.get_current_user)):
    """
    Chat endpoint with Groq LLM - ChatGPT Level Natural Language Understanding
    Understands ANY command phrasing and executes database operations
    
    Examples:
    - "Add 500 to unpaid students' due"
    - "Mark fee paid for STU24CS0001"
    - "Show vendors in IT Equipment"
    - "Generate GST report in Excel"
    - And ANY non-standard phrasing of these!
    """
    from groq_llm import groq_llm
    from llm_command_processor import LLMCommandProcessor
    from audit_logger import audit_log
    
    result = None
    
    try:
        # Step 1: Use Groq LLM to understand the query (real semantic understanding)
        print(f"[GROQ] Processing: {request.message}")
        llm_understanding = groq_llm.understand_query(request.message)
        
        # Step 2: Process using LLM Command Processor
        processor = LLMCommandProcessor(db, current_user.id, current_user.role)
        command_result = processor.process_command(request.message)
        
        # Step 3: Format response
        if command_result.get("success"):
            result = {
                "response": command_result.get("message", "Command executed successfully"),
                "agent": "groq_llm_chatbot",
                "action": command_result.get("action"),
                "records_affected": command_result.get("records_affected", 0),
                "data": command_result.get("data", {}),
                "llm_metadata": {
                    "understanding": llm_understanding,
                    "user_input": request.message
                },
                "actions": [
                    {"label": "✅ View Details", "action": "view_result"},
                    {"label": "📝 Log Action", "action": "view_audit"}
                ]
            }
            
            # Log successful command
            audit_log(
                db=db,
                user_id=current_user.id,
                action=command_result.get("action", "chat_command"),
                resource_type="ChatCommand",
                resource_id=None,
                before_value="none",
                after_value=str(command_result.get("records_affected", 0)),
                reason=f"LLM Chat: {request.message}"
            )
        else:
            result = {
                "response": command_result.get("message", "Could not process command"),
                "agent": "groq_llm_chatbot",
                "error": True,
                "actions": [
                    {"label": "🔍 Help", "action": "show_help"},
                    {"label": "📞 Support", "action": "contact_support"}
                ]
            }
        
        audit_logger = DetailedAuditLogger(db)
        
        # Handle different action types
        if nlp_result.get("action") == "delegate_to_retriever":
            # Delegate to retriever agent for data fetching
            controller = ControllerAgent(db)
            result = controller.handle(
                request.message,
                user_id=current_user.id,
                user_role=current_user.role
            )
            
            # Enhance with ultra-NLP insights
            if result:
                result["nlp_analysis"] = {
                    "semantic_intent": ultra_analysis.get("semantic_intent"),
                    "confidence": ultra_analysis.get("semantic_confidence"),
                    "entities": ultra_analysis.get("entities"),
                }
        
        elif nlp_result.get("action") == "delegate_to_mutation":
            # Mutation was detected by NLP, delegate to mutation handler
            controller = ControllerAgent(db)
            result = controller.handle(
                request.message,
                user_id=current_user.id,
                user_role=current_user.role
            )
            
            # Enhance with ultra-NLP insights
            if result:
                result["nlp_analysis"] = {
                    "semantic_intent": ultra_analysis.get("semantic_intent"),
                    "extracted_context": ultra_analysis.get("context"),
                }
        
        elif nlp_result.get("success"):
            # Command executed directly
            audit_logger.log_action(
                action="nlp_command_executed",
                entity_type="command",
                user_id=current_user.id,
                description=f"NLP: {request.message}",
                details={
                    "result_type": nlp_result.get("intent"),
                    "semantic_intent": ultra_analysis.get("semantic_intent"),
                    "confidence": ultra_analysis.get("match_confidence")
                }
            )
            
            result = {
                "response": nlp_result.get("message", "Command executed"),
                "agent": "ultra_advanced_nlp_agent",
                "action_type": nlp_result.get("intent"),
                "semantic_type": ultra_analysis.get("matched_intent"),
                "data": nlp_result.get("data", {}),
                "actions": [
                    {"label": "📊 View Details", "action": "view_result"},
                    {"label": "📝 Log Action", "action": "view_audit"}
                ],
                "workflow_steps": [
                    f"Semantic Analysis: {ultra_analysis.get('matched_intent')}",
                    f"Advanced NLP: {nlp_result.get('intent')}",
                    f"Executed: {request.message}"
                ],
                "nlp_confidence": {
                    "semantic": ultra_analysis.get("semantic_confidence"),
                    "pattern_match": ultra_analysis.get("match_confidence"),
                    "is_confident": ultra_analysis.get("is_confident")
                }
            }
        
        else:
            # Fallback or error case
            if not nlp_result.get("success"):
                result = {
                    "response": nlp_result.get("message", "Could not understand command"),
                    "agent": "advanced_nlp_agent",
                    "error": True,
                    "actions": [
                        {"label": "🔍 Try Help", "action": "show_help"},
                        {"label": "📞 Contact Support", "action": "contact_support"}
                    ]
                }
    
    except Exception as nlp_error:
        print(f"NLP Error: {str(nlp_error)}")
        result = None
    
    # Fallback to controller if NLP doesn't handle
    if result is None:
        try:
            controller = ControllerAgent(db)
            result = controller.handle(
                request.message,
                user_id=current_user.id,
                user_role=current_user.role
            )
        except Exception as e:
            result = {
                "response": f"❌ Error processing request: {str(e)}",
                "agent": "error_handler",
                "error": True
            }
    
    # Log chat message
    try:
        user_msg = models.ChatMessage(
            session_id=request.session_id,
            role="user",
            content=request.message,
            user_id=current_user.id
        )
        asst_msg = models.ChatMessage(
            session_id=request.session_id,
            role="assistant",
            content=result.get("response", ""),
            agent_used=result.get("agent", "unknown"),
            citations=json.dumps(result.get("citations", [])),
            actions=json.dumps(result.get("actions", [])),
            workflow_steps=json.dumps(result.get("workflow_steps", [])),
            user_id=current_user.id
        )
        db.add(user_msg)
        db.add(asst_msg)
        db.commit()
    except Exception as e:
        print(f"Error logging chat message: {str(e)}")
    
    return {
        "response": result.get("response", ""),
        "agent": result.get("agent", "controller_agent"),
        "citations": result.get("citations", []),
        "actions": result.get("actions", []),
        "workflow_steps": result.get("workflow_steps", []),
        "data": result.get("data", {}),
    }

@router.get("/history/{session_id}")
def chat_history(session_id: str, db: Session = Depends(get_db),
                 current_user: models.User = Depends(auth.get_current_user)):
    msgs = db.query(models.ChatMessage).filter(
        models.ChatMessage.session_id == session_id,
        models.ChatMessage.user_id == current_user.id
    ).order_by(models.ChatMessage.created_at).all()
    return [{
        "role": m.role, "content": m.content, "agent": m.agent_used,
        "citations": json.loads(m.citations or "[]"),
        "actions": json.loads(m.actions or "[]"),
        "workflow_steps": json.loads(m.workflow_steps or "[]"),
        "timestamp": m.created_at.isoformat() if m.created_at else None
    } for m in msgs]

@router.delete("/history/{session_id}")
def clear_history(session_id: str, db: Session = Depends(get_db),
                  current_user: models.User = Depends(auth.get_current_user)):
    db.query(models.ChatMessage).filter(
        models.ChatMessage.session_id == session_id,
        models.ChatMessage.user_id == current_user.id
    ).delete()
    db.commit()
    return {"message": "Cleared"}
