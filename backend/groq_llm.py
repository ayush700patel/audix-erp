"""
Groq LLM Integration for AUDIX ERP Chatbot
Handles all LLM calls to Groq API for natural language understanding
"""
import os
import json
import requests
from typing import Optional, Dict, Any
from datetime import datetime





# Currently available Groq models - check console.groq.com for latest
# GROQ_MODEL = "model"  # Latest stable model
# Other options: "mixtral-8x7b-32768", "llama-3.1-8b-instant"

class GroqLLM:
    """Interface to Groq LLM API"""
    
    def __init__(self, api_key: str = "GROQ_API_KEY"):
        self.api_key = api_key
        # self.model = GROQ_MODEL
        # self.base_url = GROQ_API_URL
        
    def call(self, prompt: str, system_message: Optional[str] = None, temperature: float = 0.7) -> str:
        """Make a call to Groq API"""
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            messages = []
            if system_message:
                messages.append({"role": "system", "content": system_message})
            messages.append({"role": "user", "content": prompt})
            
            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": min(temperature, 1.0),  # Cap temperature at 1.0
                "max_tokens": 1024,
                "top_p": 1.0,
                "stop": None
            }
            
            print(f"[GROQ DEBUG] Headers: {headers}")
            print(f"[GROQ DEBUG] Payload keys: {list(payload.keys())}")
            print(f"[GROQ DEBUG] Model: {self.model}")
            print(f"[GROQ DEBUG] API URL: {self.base_url}")
            
            response = requests.post(self.base_url, headers=headers, json=payload, timeout=30)
            
            if response.status_code != 200:
                print(f"[GROQ ERROR] Status {response.status_code}: {response.text}")
                response.raise_for_status()
            
            result = response.json()
            return result["choices"][0]["message"]["content"]
        
        except requests.exceptions.RequestException as e:
            print(f"[GROQ ERROR] API call failed: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"[GROQ ERROR] Response: {e.response.text}")
            return None
        except KeyError as e:
            print(f"[GROQ ERROR] Invalid response format: {str(e)}")
            print(f"[GROQ DEBUG] Full response: {result}")
            return None
        except Exception as e:
            print(f"[GROQ ERROR] Unexpected error: {str(e)}")
            return None
    
    def understand_query(self, user_input: str) -> Dict[str, Any]:
        """
        Use LLM to understand user query and extract:
        - Intent (what action user wants)
        - Entities (what data is involved)
        - Parameters (specific values)
        """
        system_prompt = """You are an ERP assistant that understands natural language commands for:
- Fee management (mark fees as paid, add to unpaid students, etc.)
- Vendor management (show vendors, filter by category, etc.)
- Reports (generate audit reports, financial reports, etc.)
- Procurement (raise PRs, approve requests, etc.)
- Dashboard (show metrics, KPIs, etc.)

Extract the intent, entities, and parameters from the user's command.
Return as JSON with fields: intent, entities, parameters, action_type, database_table, operation_type

Example user input: "Add 500 to unpaid students' due"
Example output: {
  "intent": "modify_fees",
  "entities": {"target_group": "unpaid_students", "amount": 500},
  "parameters": {"amount": 500, "status": "unpaid"},
  "action_type": "update_multiple",
  "database_table": "Fee",
  "operation_type": "increment"
}"""

        response = self.call(user_input, system_prompt, temperature=0.3)
        
        if not response:
            return {"error": "Failed to call LLM"}
        
        try:
            # Extract JSON from response
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = response[start:end]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        return {"raw_response": response, "error": "Could not parse JSON"}
    
    def generate_sql(self, query_understanding: Dict[str, Any]) -> str:
        """Generate SQL query from understood query"""
        system_prompt = """You are a SQL expert for SQLAlchemy ORM in Python.
Given an understood query with intent, entities, and parameters, generate SQL WHERE clause conditions.

Return ONLY the SQL condition (no SELECT/UPDATE statements), ready to use in SQLAlchemy.

Example:
Input intent: "modify_fees", operation: "increment", amount: 500, status: "unpaid"
Output: Fee.fee_status == "unpaid" and Fee.amount_due > 0"""

        prompt = f"Query understanding: {json.dumps(query_understanding)}"
        response = self.call(prompt, system_prompt, temperature=0.2)
        return response if response else ""
    
    def generate_response(self, query_result: Any, original_query: str) -> str:
        """Generate human-readable response from query results"""
        system_prompt = """You are a helpful ERP assistant. 
Given the results of a database query, provide a clear, concise, professional response.
Include: what action was taken, how many records affected, any warnings or notes."""

        prompt = f"""User asked: "{original_query}"
Database result: {str(query_result)[:500]}

Provide a clear response about what happened."""
        
        response = self.call(prompt, system_prompt, temperature=0.7)
        return response if response else "Task completed."
    
    def suggest_vendors(self, request_description: str, top_k: int = 5) -> str:
        """Suggest vendors based on procurement request description"""
        system_prompt = """You are a procurement assistant that recommends vendors.
Given a description of what's needed, suggest the best matching product categories and vendor characteristics.
Return JSON with: category, characteristics, min_budget, max_budget, suggested_vendors."""

        response = self.call(request_description, system_prompt, temperature=0.5)
        return response if response else ""
    
    def extract_entities(self, text: str) -> Dict[str, Any]:
        """Extract structured entities from unstructured text"""
        system_prompt = """Extract structured entities from the text.
Return JSON with any mentioned: amounts, student_ids, department_names, vendor_names, dates, actions."""
        
        response = self.call(text, system_prompt, temperature=0.2)
        
        try:
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(response[start:end])
        except:
            pass
        
        return {"raw": text}


# Initialize global LLM instance
groq_llm = GroqLLM("GROQ_API_KEY")
# groq_llm = GroqLLM(GROQ_API_KEY)


def test_groq_connection():
    """Test if Groq API is working"""
    try:
        response = groq_llm.call("Say 'Groq API is working!' in exactly 5 words")
        if response:
            print(f"✅ Groq API Connected! Response: {response}")
            return True
        else:
            print("❌ Groq API returned empty response")
            return False
    except Exception as e:
        print(f"❌ Groq API Connection Failed: {str(e)}")
        return False


if __name__ == "__main__":
    print("Testing Groq LLM Integration...")
    test_groq_connection()
