"""
Smart Navigator — Route "show me", "take me", "open" commands to correct page with context
"""
from sqlalchemy.orm import Session
import models
from typing import Dict, Optional, Tuple


class SmartNavigator:
    """Convert NLP navigation commands to frontend routing instructions"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def navigate(self, intent: str, entities: Dict, user_role: str = "finance_officer") -> Dict:
        """Generate navigation action for frontend"""
        page = entities.get("page", "dashboard")
        student_id = entities.get("student_id")
        vendor_id = entities.get("vendor_id")
        
        nav_config = {
            "page": page,
            "params": {},
            "action": "navigate"
        }
        
        if page == "fee_transaction" and student_id:
            student = self.db.query(models.Student).filter(
                models.Student.student_id == student_id
            ).first()
            if student:
                nav_config["params"]["student_id"] = student.id
                nav_config["params"]["student_name"] = student.name
                nav_config["params"]["filter_unpaid"] = True
        
        elif page == "vendors" and vendor_id:
            vendor = self.db.query(models.Vendor).filter(
                models.Vendor.id == vendor_id
            ).first()
            if vendor:
                nav_config["params"]["vendor_id"] = vendor.id
                nav_config["params"]["vendor_name"] = vendor.name
        
        elif page == "audit":
            nav_config["params"]["filter_type"] = "flagged" if "flagged" in entities else None
        
        return nav_config
    
    def generate_link(self, page: str, params: Dict = None) -> str:
        """Generate a direct link for frontend navigation"""
        base_pages = {
            "dashboard": "/dashboard.html",
            "fee_transaction": "/transactions.html",
            "vendors": "/vendors.html",
            "procurement": "/procurement.html",
            "audit": "/audit.html",
            "chat": "/chat.html",
            "reports": "/reports.html"
        }
        
        url = base_pages.get(page, "/dashboard.html")
        
        if params:
            query_params = []
            for key, value in params.items():
                if value is not None:
                    query_params.append(f"{key}={value}")
            if query_params:
                url += "?" + "&".join(query_params)
        
        return url
