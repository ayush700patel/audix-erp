"""
Advanced ML-Based Spend Forecast Module
Predicts future spending, budget risks, and trend analysis
Uses simple statistical models (no external ML library needed)
"""
import numpy as np
from typing import Dict, List, Any, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
import models


class SpendForecaster:
    """Advanced spending forecasting with trend analysis"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def _simple_moving_average(self, values: List[float], window: int = 3) -> List[float]:
        """Calculate simple moving average"""
        if len(values) < window:
            return values
        
        mas = []
        for i in range(len(values) - window + 1):
            window_avg = np.mean(values[i:i+window])
            mas.append(window_avg)
        
        return values[:window-1] + mas
    
    def _exponential_smoothing(self, values: List[float], alpha: float = 0.3) -> List[float]:
        """Calculate exponential smoothing"""
        if not values:
            return []
        
        smoothed = [values[0]]
        for i in range(1, len(values)):
            smoothed.append(alpha * values[i] + (1 - alpha) * smoothed[i-1])
        
        return smoothed
    
    def _linear_regression(self, x: List[float], y: List[float]) -> Tuple[float, float]:
        """Calculate linear regression (returns slope, intercept)"""
        n = len(x)
        mean_x = float(np.mean(x))
        mean_y = float(np.mean(y))
        
        slope = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(n)) / \
                sum((x[i] - mean_x)**2 for i in range(n))
        intercept = mean_y - slope * mean_x
        
        return float(slope), float(intercept)
    
    def forecast_department_spending(self, department_id: int, months_ahead: int = 3) -> Dict[str, Any]:
        """Forecast spending for a department"""
        
        # Get historical spending data (last 12 months)
        dept = self.db.query(models.Department).filter(models.Department.id == int(department_id)).first()
        if not dept:
            return {"error": "Department not found"}
        
        now = datetime.now()
        monthly_spend = {}
        
        for i in range(12, 0, -1):
            month_date = now - timedelta(days=30*i)
            start = month_date.replace(day=1)
            
            if start.month == 12:
                end = start.replace(year=start.year+1, month=1, day=1) - timedelta(days=1)
            else:
                end = start.replace(month=start.month+1) - timedelta(days=1)
            
            spend = self.db.query(func.sum(models.Transaction.amount)).filter(
                and_(
                    models.Transaction.department_id == department_id,
                    models.Transaction.created_at >= start,
                    models.Transaction.created_at <= end,
                    models.Transaction.status == "approved"
                )
            ).scalar() or 0
            
            monthly_spend[start.strftime("%Y-%m")] = spend
        
        # Extract values for forecasting
        months = list(monthly_spend.keys())
        values = list(monthly_spend.values())
        
        if not values or sum(values) == 0:
            return {
                "department": dept.name,
                "forecast": [0] * months_ahead,
                "confidence": 0.3,
                "message": "Insufficient historical data"
            }
        
        # Apply multiple forecasting methods
        ma_values = self._simple_moving_average(values, window=3)
        exp_smooth = self._exponential_smoothing(values, alpha=0.3)
        
        # Linear regression for trend
        x = np.array(range(len(values)))
        slope, intercept = self._linear_regression(x.tolist(), values)
        
        # Generate forecasts
        forecasts = []
        for i in range(months_ahead):
            # Combine methods with weights
            ma_forecast = ma_values[-1] if ma_values else values[-1]
            exp_forecast = exp_smooth[-1]
            linear_forecast = intercept + slope * (len(values) + i)
            
            # Weighted average (moving average: 40%, exponential: 40%, linear: 20%)
            combined = (ma_forecast * 0.4) + (exp_forecast * 0.4) + (linear_forecast * 0.2)
            forecasts.append(max(0, combined))
        
        # Calculate confidence based on data consistency
        variance = np.var(values) if values else 0
        mean_val = np.mean(values) if values else 1
        coefficient_of_variation = (np.sqrt(variance) / mean_val) if mean_val > 0 else 0
        confidence = max(0.3, min(0.95, 1 - coefficient_of_variation))
        
        # Risk assessment
        risk_level = "low" if slope < mean_val * 0.05 else ("high" if slope > mean_val * 0.15 else "medium")
        
        return {
            "department": dept.name,
            "current_budget": dept.budget,
            "current_spent": dept.spent,
            "budget_remaining": dept.budget - dept.spent,
            "history": monthly_spend,
            "forecast": [round(f, 2) for f in forecasts],
            "average_monthly": round(np.mean(values), 2),
            "forecast_next_month": round(forecasts[0] if forecasts else 0, 2),
            "total_forecasted": round(sum(forecasts), 2),
            "trend": "increasing" if slope > 0 else "decreasing",
            "trend_strength": abs(round(slope, 2)),
            "confidence": round(confidence, 2),
            "risk_level": risk_level,
            "risk_score": min(100, round(float(dept.spent / dept.budget * 100) if float(dept.budget) > 0 else 0)),
            "recommendations": self._generate_recommendations(dept, forecasts, slope)
        }
    
    def predict_monthly_spend(self, department_id: int, months_ahead: int = 3) -> Dict[str, Any]:
        """Backward compatibility - calls forecast_department_spending"""
        return self.forecast_department_spending(department_id, months_ahead)
    
    def forecast_all_departments(self, months_ahead: int = 3) -> List[Dict[str, Any]]:
        """Forecast spending for all departments"""
        departments = self.db.query(models.Department).all()
        forecasts = []
        
        for dept in departments:
            forecast = self.forecast_department_spending(dept.id, months_ahead)
            if "error" not in forecast:
                forecasts.append(forecast)
        
        return forecasts
    
    def detect_spending_anomalies(self, department_id: int | None = None) -> List[Dict[str, Any]]:
        """Detect unusual spending patterns"""
        
        anomalies = []
        
        if department_id:
            transactions = self.db.query(models.Transaction).filter(
                models.Transaction.department_id == department_id
            ).all()
        else:
            transactions = self.db.query(models.Transaction).all()
        
        if not transactions:
            return anomalies
        
        amounts = [float(t.amount) for t in transactions]
        mean = float(np.mean(amounts))
        std = float(np.std(amounts))
        
        threshold = mean + (2 * std)  # 2 standard deviations
        
        for txn in transactions:
            if txn.amount > threshold:
                anomalies.append({
                    "transaction_id": txn.transaction_id,
                    "amount": txn.amount,
                    "deviation": round(((txn.amount - mean) / mean * 100), 2),
                    "severity": "high" if txn.amount > threshold * 1.5 else "medium",
                    "date": txn.created_at.isoformat(),
                    "description": txn.description
                })
        
        return sorted(anomalies, key=lambda x: x["amount"], reverse=True)
    
    def budget_burndown_analysis(self, department_id: int) -> Dict[str, Any]:
        """Analyze budget consumption rate and remaining runway"""
        
        dept = self.db.query(models.Department).filter(models.Department.id == department_id).first()
        if not dept:
            return {"error": "Department not found"}
        
        budget_remaining = float(dept.budget - dept.spent)
        dept_spent = float(dept.spent)
        dept_budget = float(dept.budget)
        utilization_pct = (dept_spent / dept_budget * 100) if dept_budget > 0 else 0
        
        # Calculate average daily burn rate (last 30 days)
        thirty_days_ago = datetime.now() - timedelta(days=30)
        recent_spend = self.db.query(func.sum(models.Transaction.amount)).filter(
            and_(
                models.Transaction.department_id == department_id,
                models.Transaction.created_at >= thirty_days_ago,
                models.Transaction.status == "approved"
            )
        ).scalar() or 0
        
        daily_burn_rate = float(recent_spend) / 30 if recent_spend > 0 else 0
        days_remaining = (budget_remaining / daily_burn_rate) if daily_burn_rate > 0 else float('inf')
        
        # Alert thresholds
        alert_level = "green"
        alert_message = "Budget status is healthy"
        
        if utilization_pct >= 95:
            alert_level = "red"
            alert_message = f"⚠️ Budget nearly exhausted! {utilization_pct:.1f}% used"
        elif utilization_pct >= 85:
            alert_level = "orange"
            alert_message = f"⚠️ Budget utilization above 85% ({utilization_pct:.1f}%)"
        elif utilization_pct >= 70:
            alert_level = "yellow"
            alert_message = f"Budget utilization at {utilization_pct:.1f}%"
        
        return {
            "department": dept.name,
            "budget": dept_budget,
            "spent": dept_spent,
            "remaining": budget_remaining,
            "utilization_pct": round(utilization_pct, 2),
            "daily_burn_rate": round(daily_burn_rate, 2),
            "days_remaining": round(days_remaining, 1) if days_remaining != float('inf') else "∞",
            "estimated_zero_date": (datetime.now() + timedelta(days=int(days_remaining))).isoformat() \
                                  if days_remaining != float('inf') else "No limit",
            "alert_level": alert_level,
            "alert_message": alert_message,
        }
    
    def _generate_recommendations(self, dept: models.Department,
                                 forecasts: List[float], trend_slope: float) -> List[str]:
        """Generate recommendations based on forecast"""
        
        recommendations = []
        
        total_forecasted = sum(forecasts)
        budget_remaining = float(dept.budget - dept.spent)
        
        if total_forecasted > budget_remaining:
            recommendations.append(f"⚠️ Forecasted spending ({total_forecasted:,.0f}) exceeds remaining budget ({budget_remaining:,.0f})")
        
        if trend_slope > 0:
            recommendations.append("📈 Spending trend is increasing - consider optimization")
        
        dept_spent = float(dept.spent)
        dept_budget = float(dept.budget)
        if dept_budget > 0 and (dept_spent / dept_budget) > 0.85:
            recommendations.append("🔴 Budget utilization above 85% - monitor closely")
        
        if len(recommendations) == 0:
            recommendations.append("✅ Budget tracking on schedule")
        
        return recommendations
    
    def generate_forecast_report(self) -> Dict[str, Any]:
        """Generate comprehensive spending forecast report"""
        
        dept_forecasts = self.forecast_all_departments(months_ahead=3)
        anomalies = self.detect_spending_anomalies()
        
        total_budget = sum(f["current_budget"] for f in dept_forecasts)
        total_spent = sum(f["current_spent"] for f in dept_forecasts)
        total_forecasted = sum(f["total_forecasted"] for f in dept_forecasts)
        
        critical_depts = [f for f in dept_forecasts if f["risk_level"] == "high"]
        
        return {
            "report_date": datetime.now().isoformat(),
            "overview": {
                "total_budget": total_budget,
                "total_spent": total_spent,
                "overall_utilization_pct": round((total_spent / total_budget * 100), 2) if total_budget > 0 else 0,
                "total_remaining": total_budget - total_spent,
                "forecasted_next_quarter": total_forecasted,
            },
            "department_forecasts": dept_forecasts,
            "critical_departments": critical_depts,
            "spending_anomalies": anomalies[:10],
            "recommendations": self._generate_global_recommendations(dept_forecasts),
        }
    
    def _generate_global_recommendations(self, forecasts: List[Dict]) -> List[str]:
        """Generate organization-wide recommendations"""
        
        recommendations = []
        
        high_risk_count = len([f for f in forecasts if f["risk_level"] == "high"])
        if high_risk_count > 0:
            recommendations.append(f"🔴 {high_risk_count} department(s) at high spending risk")
        
        increasing_trend_count = len([f for f in forecasts if f["trend"] == "increasing"])
        if increasing_trend_count > len(forecasts) * 0.5:
            recommendations.append("📈 Majority of departments show increasing spending - review controls")
        
        if len(recommendations) == 0:
            recommendations.append("✅ Overall budget status healthy")
        
        return recommendations


# Backward compatibility alias
class SpendForecastModel(SpendForecaster):
    """Alias for backward compatibility"""
    pass
