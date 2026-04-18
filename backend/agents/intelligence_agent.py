"""
Audix Intelligence Agent — Advanced AI Features
- Anomaly Detection (Outlier analysis)
- Budget Forecasting (Predictive trend analysis)
- Vendor Reliability / Compliance Scoring
- Smart Alerts Generation
"""
import json, math
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
import models

class IntelligenceAgent:
    def __init__(self, db: Session):
        self.db = db

    def detect_anomalies(self, department_id: int = None) -> List[Dict[str, Any]]:
        """
        Identify transactions that are statistical outliers (>2 standard deviations from mean).
        Useful for fraud detection or data entry errors.
        """
        q = self.db.query(models.Transaction)
        if department_id:
            q = q.filter(models.Transaction.department_id == department_id)
        
        txns = q.all()
        if not txns or len(txns) < 5:
            return []

        amounts = [t.amount for t in txns]
        mean = sum(amounts) / len(amounts)
        variance = sum((x - mean) ** 2 for x in amounts) / len(amounts)
        std_dev = math.sqrt(variance)

        anomalies = []
        for t in txns:
            if std_dev > 0 and abs(t.amount - mean) > 2 * std_dev:
                anomalies.append({
                    "id": t.id,
                    "transaction_id": t.transaction_id,
                    "amount": t.amount,
                    "mean": round(mean, 2),
                    "deviation_sigma": round(abs(t.amount - mean) / std_dev, 2),
                    "reason": "Outsized amount (Statistical Anomaly)",
                    "date": t.created_at.isoformat() if t.created_at else None
                })
        
        return sorted(anomalies, key=lambda x: x["deviation_sigma"], reverse=True)

    def predict_budget_overrun(self, department_id: int) -> Dict[str, Any]:
        """
        Forecast next month's spend using linear trend and check against budget.
        """
        dept = self.db.query(models.Department).filter(models.Department.id == department_id).first()
        if not dept or dept.budget == 0:
            return {"error": "Department not found or zero budget"}

        # Get monthly spend for last 6 months
        now = datetime.utcnow()
        monthly_spend = []
        for i in range(5, -1, -1):
            start = (now - timedelta(days=i*30)).replace(day=1, hour=0, minute=0, second=0)
            end = (start + timedelta(days=32)).replace(day=1)
            
            spend = self.db.query(func.sum(models.Transaction.amount)).filter(
                models.Transaction.department_id == department_id,
                models.Transaction.created_at >= start,
                models.Transaction.created_at < end
            ).scalar() or 0.0
            monthly_spend.append(float(spend))

        # Linear trend prediction (Simple)
        n = len(monthly_spend)
        x = list(range(n))
        y = monthly_spend
        
        # Slope = (n*sum(xy) - sum(x)*sum(y)) / (n*sum(x^2) - (sum(x))^2)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(xi * yi for xi, yi in zip(x, y))
        sum_x2 = sum(xi**2 for xi in x)
        
        denominator = (n * sum_x2 - sum_x**2)
        if denominator == 0:
            slope = 0
        else:
            slope = (n * sum_xy - sum_x * sum_y) / denominator
            
        prediction = max(0, y[-1] + slope)
        current_util = (dept.spent / dept.budget) * 100
        proj_util = ((dept.spent + prediction) / dept.budget) * 100
        
        return {
            "department": dept.name,
            "current_spent": float(dept.spent),
            "budget": float(dept.budget),
            "next_month_projected": round(prediction, 2),
            "projected_total": round(dept.spent + prediction, 2),
            "current_utilization": round(current_util, 1),
            "projected_utilization": round(proj_util, 1),
            "status": "critical" if proj_util > 100 else "warning" if proj_util > 85 else "ok",
            "trend": "increasing" if slope > 0 else "decreasing"
        }

    def get_vendor_reliability(self, vendor_id: int) -> Dict[str, Any]:
        """
        Rank vendor based on transaction volume, rating, and GST compliance flags.
        """
        vendor = self.db.query(models.Vendor).filter(models.Vendor.id == vendor_id).first()
        if not vendor:
            return {"error": "Vendor not found"}

        # Reliability score (0-100)
        score = (vendor.rating or 0) * 10  # 50 weight
        score += min(vendor.transaction_count, 50)  # 50 weight (cap at 50 txns)
        
        if vendor.is_blacklisted:
            score = 0
        elif not vendor.is_verified:
            score *= 0.5
            
        return {
            "name": vendor.name,
            "reliability_score": round(score, 1),
            "is_verified": vendor.is_verified,
            "is_blacklisted": vendor.is_blacklisted,
            "total_spend": float(vendor.total_payments),
            "txn_count": vendor.transaction_count,
            "risk_level": "High" if score < 40 else "Medium" if score < 75 else "Low"
        }

    def generate_smart_alerts(self):
        """
        Automatically check for anomalies and budget overruns and create Alert entries.
        """
        # Check all departments for budget overruns
        depts = self.db.query(models.Department).all()
        for d in depts:
            pred = self.predict_budget_overrun(d.id)
            if pred.get("status") in ("warning", "critical"):
                # Check if alert already exists for this dept/type today
                today = datetime.utcnow().replace(hour=0, minute=0, second=0)
                existing = self.db.query(models.Alert).filter(
                    models.Alert.entity_id == d.id,
                    models.Alert.alert_type == "budget_forecast",
                    models.Alert.created_at >= today
                ).first()
                
                if not existing:
                    alert = models.Alert(
                        alert_type="budget_forecast",
                        severity=pred["status"],
                        title=f"Budget Forewarning: {d.name}",
                        message=f"Auto-projection indicates {d.name} will reach {pred['projected_utilization']}% utilization next month. Current trend is {pred['trend']}.",
                        entity_type="department",
                        entity_id=d.id
                    )
                    self.db.add(alert)
        
        # Check for anomalies
        anomalies = self.detect_anomalies()
        for a in anomalies:
            existing = self.db.query(models.Alert).filter(
                models.Alert.entity_id == a["id"],
                models.Alert.alert_type == "anomaly_detected"
            ).first()
            if not existing:
                alert = models.Alert(
                    alert_type="anomaly_detected",
                    severity="warning",
                    title=f"Transaction Anomaly: {a['transaction_id']}",
                    message=f"A transaction of ₹{a['amount']:,.0f} flagged. Deviation is {a['deviation_sigma']} sigma from mean (₹{a['mean']:,.0f}).",
                    entity_type="transaction",
                    entity_id=a["id"]
                )
                self.db.add(alert)
        
        self.db.commit()
        return {"alerts_generated": True}
