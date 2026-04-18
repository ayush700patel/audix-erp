"""
LLM-Powered Chatbot Engine
Uses Ollama (free, local LLM) to provide ChatGPT-like natural language understanding
No API keys needed - runs entirely locally on your machine
"""
import requests
import json
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

class OllamaLLMEngine:
    """
    Connects to Ollama for real LLM-powered responses
    Ollama must be running on http://localhost:11434
    Download from: https://ollama.ai
    """
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "mistral"):
        """
        Initialize Ollama LLM engine
        
        Args:
            base_url: Ollama server URL (default: localhost:11434)
            model: Model to use - options: mistral, neural-chat, dolphin-mixtral, etc.
                   Download with: ollama pull mistral
        """
        self.base_url = base_url
        self.model = model
        self.available = False
        self._check_connection()
    
    def _check_connection(self) -> bool:
        """Check if Ollama is running and accessible"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=2)
            if response.status_code == 200:
                self.available = True
                models = response.json().get("models", [])
                logger.info(f"✅ Ollama connected! Available models: {[m['name'] for m in models]}")
                return True
        except Exception as e:
            logger.warning(f"⚠️ Ollama not available at {self.base_url}: {str(e)}")
            logger.warning("💡 Install Ollama from https://ollama.ai and run: ollama pull mistral")
        self.available = False
        return False
    
    def generate_response(self, prompt: str, context: str = "", stream: bool = False) -> Dict[str, Any]:
        """
        Generate response using Ollama LLM
        
        Args:
            prompt: User query
            context: Additional context (database info, policies, etc.)
            stream: Whether to stream response
            
        Returns:
            Dictionary with response and metadata
        """
        if not self.available:
            return {
                "error": "Ollama not available",
                "status": "offline",
                "message": "Download and run Ollama from https://ollama.ai",
                "fallback": True
            }
        
        # Create system prompt for ERP-specific understanding
        system_prompt = f"""You are an expert ERP system AI assistant. You understand financial, procurement, 
and academic database operations. You help users by:
1. Understanding their intent even with varied phrasing
2. Extracting key information and entities
3. Suggesting database operations
4. Explaining compliance and policy requirements

Additional Context:
{context}

Respond concisely and actionable. When the user needs a database operation, clearly state what should be done."""

        full_prompt = f"""{system_prompt}

User: {prompt}
Assistant:"""

        try:
            # Call Ollama generate API
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": stream,
                    "temperature": 0.3,  # Lower = more consistent/focused
                    "top_p": 0.9,
                    "top_k": 40
                },
                timeout=60
            )
            
            if response.status_code == 200:
                if stream:
                    # Handle streaming response
                    full_response = ""
                    for line in response.iter_lines():
                        if line:
                            data = json.loads(line)
                            full_response += data.get("response", "")
                            if data.get("done"):
                                break
                    return {
                        "response": full_response.strip(),
                        "model": self.model,
                        "status": "success",
                        "stream": True
                    }
                else:
                    # Handle single response
                    data = response.json()
                    return {
                        "response": data.get("response", "").strip(),
                        "model": self.model,
                        "status": "success",
                        "stream": False
                    }
            else:
                return {
                    "error": f"Ollama error: {response.status_code}",
                    "status": "error",
                    "fallback": True
                }
        
        except requests.exceptions.Timeout:
            return {
                "error": "Ollama connection timeout",
                "status": "timeout",
                "fallback": True
            }
        except Exception as e:
            logger.error(f"LLM error: {str(e)}")
            return {
                "error": str(e),
                "status": "error",
                "fallback": True
            }
    
    def understand_intent(self, query: str, context: str = "") -> Dict[str, Any]:
        """
        Use LLM to understand user intent
        Returns structured intent understanding
        """
        intent_prompt = f"""Analyze this user query and extract:
1. INTENT: What does the user want? (view, create, modify, approve, report, etc.)
2. ENTITIES: What objects are involved? (students, vendors, fees, approvals, etc.)
3. ACTION: What database operation? (select, update, insert, delete, etc.)
4. PARAMETERS: Key values mentioned (amounts, dates, names, etc.)
5. CONFIDENCE: How clear is the intent? (high/medium/low)

Query: {query}

Respond in JSON format:
{{
    "intent": "...",
    "entities": [...],
    "action": "...",
    "parameters": {{...}},
    "confidence": "..."
}}"""
        
        response = self.generate_response(intent_prompt, context)
        
        try:
            # Extract JSON from response
            resp_text = response.get("response", "{}")
            # Try to find JSON in response
            start = resp_text.find("{")
            end = resp_text.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = resp_text[start:end]
                parsed = json.loads(json_str)
                return {
                    "intent_analysis": parsed,
                    "status": "success"
                }
        except:
            pass
        
        return {
            "intent_analysis": {
                "raw_response": response.get("response", ""),
                "confidence": "low"
            },
            "status": "partial"
        }
    
    def extract_entities(self, query: str) -> Dict[str, Any]:
        """
        Extract key entities from user query using LLM
        Examples: student IDs, amounts, vendor names, dates, etc.
        """
        entity_prompt = f"""Extract all key entities from this query:
Query: {query}

List all:
- Student IDs (format: STU\\d+CS\\d+)
- Vendor names
- Amounts (in rupees)
- Dates
- Departments
- Actions (verbs)

Format: key: [list of values]"""
        
        response = self.generate_response(entity_prompt)
        
        return {
            "entities": response.get("response", ""),
            "status": "success"
        }
    
    def explain_response(self, action: str, parameters: Dict) -> str:
        """
        Generate human-readable explanation of what the system will do
        """
        explain_prompt = f"""Explain in simple terms what this database operation will do:
Action: {action}
Parameters: {json.dumps(parameters, indent=2)}

Be concise, specific, and mention any policy implications."""
        
        response = self.generate_response(explain_prompt)
        return response.get("response", "")


# Fallback: Non-LLM version using pattern matching
class FallbackNLPEngine:
    """
    Fallback to pattern matching when Ollama is not available
    Less powerful but always works
    """
    
    def generate_response(self, prompt: str, context: str = "") -> Dict[str, Any]:
        """Generate simple pattern-based response"""
        query_lower = prompt.lower()
        
        # Simple intent detection
        intent = "chat"
        if any(word in query_lower for word in ["unpaid", "pending", "outstanding"]):
            intent = "view_unpaid_fees"
        elif any(word in query_lower for word in ["mark", "paid", "fee"]):
            intent = "mark_paid"
        elif any(word in query_lower for word in ["vendor", "procurement", "purchase"]):
            intent = "procurement"
        elif any(word in query_lower for word in ["report", "generate"]):
            intent = "report"
        
        return {
            "response": f"Pattern-matched intent: {intent}. Using fallback NLP (not real LLM).",
            "intent": intent,
            "status": "fallback",
            "warning": "Ollama not available - using pattern matching"
        }
    
    def understand_intent(self, query: str, context: str = "") -> Dict[str, Any]:
        """Simple pattern-based intent understanding"""
        return {"intent_analysis": {"raw_response": query, "confidence": "low"}, "status": "fallback"}
    
    def extract_entities(self, query: str) -> Dict[str, Any]:
        """Simple entity extraction"""
        return {"entities": query, "status": "fallback"}
    
    def explain_response(self, action: str, parameters: Dict) -> str:
        """Simple explanation"""
        return f"Will {action} with {parameters}"


# Global LLM engine instance
_llm_engine: Optional[OllamaLLMEngine] = None
_fallback_engine: Optional[FallbackNLPEngine] = None

def get_llm_engine() -> Any:
    """Get or create LLM engine instance"""
    global _llm_engine, _fallback_engine
    
    if _llm_engine is None:
        _llm_engine = OllamaLLMEngine()
        if not _llm_engine.available:
            _fallback_engine = FallbackNLPEngine()
    
    return _llm_engine if _llm_engine.available else _fallback_engine

def is_ollama_available() -> bool:
    """Check if Ollama is available"""
    engine = get_llm_engine()
    return isinstance(engine, OllamaLLMEngine) and engine.available
