"""
Vendors Router — Vendor Management & Profiles
Provides: List vendors, show profiles, demo vendors, vendor analytics
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from database import get_db
import models, auth
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
import json

router = APIRouter(prefix="/api/vendors", tags=["vendors"])

# ─── Pydantic Models ──────────────────────────────────────────────────────────

class VendorProfileResponse(BaseModel):
    id: int
    vendor_code: str
    name: str
    category: str
    contact_email: Optional[str]
    contact_phone: Optional[str]
    address: Optional[str]
    gstin: Optional[str]
    is_verified: bool
    total_transactions: int
    total_value: float
    avg_transaction_value: float
    last_transaction_date: Optional[str]
    reliability_score: float
    
    class Config:
        from_attributes = True

class VendorListResponse(BaseModel):
    vendor_code: str
    name: str
    category: str
    total_value: float
    transaction_count: int
    is_verified: bool

# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/")
def list_vendors(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=5, le=100),
    category: Optional[str] = None,
    search: Optional[str] = None
):
    """
    List all vendors with pagination.
    Supports filtering by category and search.
    """
    q = db.query(models.Vendor)
    
    if category:
        q = q.filter(models.Vendor.category.ilike(f"%{category}%"))
    
    if search:
        q = q.filter(
            models.Vendor.name.ilike(f"%{search}%") | 
            models.Vendor.vendor_code.ilike(f"%{search}%")
        )
    
    total = q.count()
    vendors = q.offset((page - 1) * limit).limit(limit).all()
    
    # Enrich with transaction data
    vendor_list = []
    for vendor in vendors:
        txns = db.query(models.Transaction).filter(
            models.Transaction.vendor_id == vendor.id
        ).all()
        
        total_value = sum(t.amount for t in txns)
        
        vendor_list.append({
            'id': vendor.id,
            'vendor_code': vendor.vendor_code,
            'name': vendor.name,
            'category': vendor.category,
            'total_value': total_value,
            'transaction_count': len(txns),
            'is_verified': vendor.is_verified
        })
    
    return {
        'vendors': vendor_list,
        'total': total,
        'page': page,
        'limit': limit,
        'pages': (total + limit - 1) // limit
    }

@router.get("/{vendor_id}/profile")
def get_vendor_profile(
    vendor_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Get detailed vendor profile with analytics.
    Includes: transaction history, reliability score, GST info, etc.
    """
    vendor = db.query(models.Vendor).filter(models.Vendor.id == vendor_id).first()
    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")
    
    # Get transactions
    txns = db.query(models.Transaction).filter(
        models.Transaction.vendor_id == vendor_id
    ).all()
    
    total_value = sum(t.amount for t in txns)
    avg_value = total_value / len(txns) if txns else 0
    
    # Get last transaction date
    last_txn = db.query(models.Transaction).filter(
        models.Transaction.vendor_id == vendor_id
    ).order_by(models.Transaction.created_at.desc()).first()
    
    last_txn_date = last_txn.created_at.isoformat() if last_txn else None
    
    # Calculate reliability score (0-100)
    # Based on: verified status, on-time payments, transaction frequency
    reliability_score = 0
    if vendor.is_verified:
        reliability_score += 30
    
    # Check payment timeliness
    on_time_txns = len([t for t in txns if t.status == 'completed'])
    if len(txns) > 0:
        reliability_score += (on_time_txns / len(txns)) * 50
    
    # Transaction frequency (more is better)
    if len(txns) >= 10:
        reliability_score += 20
    elif len(txns) >= 5:
        reliability_score += 10
    
    return {
        'id': vendor.id,
        'vendor_code': vendor.vendor_code,
        'name': vendor.name,
        'category': vendor.category,
        'contact_email': vendor.contact_email,
        'contact_phone': vendor.contact_phone,
        'address': vendor.address,
        'gstin': vendor.gstin,
        'is_verified': vendor.is_verified,
        'total_transactions': len(txns),
        'total_value': total_value,
        'avg_transaction_value': avg_value,
        'last_transaction_date': last_txn_date,
        'reliability_score': round(reliability_score, 1),
        'transaction_history': [
            {
                'id': t.id,
                'transaction_id': t.transaction_id,
                'amount': t.amount,
                'date': t.created_at.isoformat(),
                'status': t.status,
                'type': t.transaction_type
            }
            for t in sorted(txns, key=lambda x: x.created_at, reverse=True)[:10]
        ]
    }

@router.get("/demo/populate")
def populate_demo_vendors(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """
    Populate 10 demo vendors if not already present.
    For demonstration and testing purposes.
    """
    if current_user.role not in ['admin', 'finance_officer']:
        raise HTTPException(status_code=403, detail="Permission denied")
    
    demo_vendors = [
        {
            'vendor_code': 'VND001',
            'name': 'CompuWorld Technologies',
            'category': 'IT & Electronics',
            'contact_email': 'sales@compuworld.in',
            'contact_phone': '+91-9876543210',
            'address': '123 Tech Park, Bangalore',
            'gstin': '18AABCU9603R1Z0',
            'is_verified': True
        },
        {
            'vendor_code': 'VND002',
            'name': 'Supreme Office Solutions',
            'category': 'Office Supplies',
            'contact_email': 'contact@supremeoffice.in',
            'contact_phone': '+91-9876543211',
            'address': '456 Business Ave, Mumbai',
            'gstin': '27AABCU9603R1Z1',
            'is_verified': True
        },
        {
            'vendor_code': 'VND003',
            'name': 'BuildTech Infrastructure',
            'category': 'Infrastructure',
            'contact_email': 'projects@buildtech.in',
            'contact_phone': '+91-9876543212',
            'address': '789 Industrial Road, Chennai',
            'gstin': '33AABCU9603R1Z2',
            'is_verified': False
        },
        {
            'vendor_code': 'VND004',
            'name': 'EduBooks & Media',
            'category': 'Educational Materials',
            'contact_email': 'sales@edubooks.in',
            'contact_phone': '+91-9876543213',
            'address': '321 Library Lane, Delhi',
            'gstin': '07AABCU9603R1Z3',
            'is_verified': True
        },
        {
            'vendor_code': 'VND005',
            'name': 'ProServices Pvt Ltd',
            'category': 'Professional Services',
            'contact_email': 'info@proservices.in',
            'contact_phone': '+91-9876543214',
            'address': '654 Corporate Plaza, Pune',
            'gstin': '27AABCU9603R1Z4',
            'is_verified': True
        },
        {
            'vendor_code': 'VND006',
            'name': 'Green Energy Solutions',
            'category': 'Utilities & Energy',
            'contact_email': 'contact@greenenergy.in',
            'contact_phone': '+91-9876543215',
            'address': '987 Solar Park, Hyderabad',
            'gstin': '36AABCU9603R1Z5',
            'is_verified': True
        },
        {
            'vendor_code': 'VND007',
            'name': 'Campus Care Services',
            'category': 'Facilities Management',
            'contact_email': 'support@campuscare.in',
            'contact_phone': '+91-9876543216',
            'address': '111 Service Plaza, Bangalore',
            'gstin': '29AABCU9603R1Z6',
            'is_verified': True
        },
        {
            'vendor_code': 'VND008',
            'name': 'Software Solutions Inc',
            'category': 'Software & IT Services',
            'contact_email': 'sales@softsol.in',
            'contact_phone': '+91-9876543217',
            'address': '222 Tech Hub, Bangalore',
            'gstin': '29AABCU9603R1Z7',
            'is_verified': True
        },
        {
            'vendor_code': 'VND009',
            'name': 'Logistics Express',
            'category': 'Logistics & Delivery',
            'contact_email': 'ops@logisticsex.in',
            'contact_phone': '+91-9876543218',
            'address': '333 Warehouse, Mumbai',
            'gstin': '27AABCU9603R1Z8',
            'is_verified': True
        },
        {
            'vendor_code': 'VND010',
            'name': 'Global Commodities Ltd',
            'category': 'Raw Materials',
            'contact_email': 'trading@globalcomm.in',
            'contact_phone': '+91-9876543219',
            'address': '444 Trade Center, Delhi',
            'gstin': '07AABCU9603R1Z9',
            'is_verified': False
        }
    ]
    
    added_count = 0
    for vendor_data in demo_vendors:
        existing = db.query(models.Vendor).filter(
            models.Vendor.vendor_code == vendor_data['vendor_code']
        ).first()
        
        if not existing:
            vendor = models.Vendor(**vendor_data)
            db.add(vendor)
            added_count += 1
    
    db.commit()
    
    return {
        'message': f'Added {added_count} new demo vendors',
        'total_vendors': db.query(models.Vendor).count()
    }

@router.get("/categories/list")
def get_vendor_categories(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Get list of unique vendor categories."""
    categories = db.query(models.Vendor.category).distinct().all()
    return {
        'categories': [c[0] for c in categories if c[0]]
    }

@router.get("/stats/summary")
def vendor_summary_stats(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Get vendor statistics summary."""
    total_vendors = db.query(models.Vendor).count()
    verified_vendors = db.query(models.Vendor).filter(
        models.Vendor.is_verified == True
    ).count()
    
    # Get total spending by vendor
    vendor_spending = db.query(
        models.Vendor.id,
        models.Vendor.name,
        func.sum(models.Transaction.amount).label('total_spent')
    ).join(
        models.Transaction,
        models.Transaction.vendor_id == models.Vendor.id,
        isouter=True
    ).group_by(models.Vendor.id, models.Vendor.name).all()
    
    top_vendors = sorted(
        vendor_spending,
        key=lambda x: x[2] or 0,
        reverse=True
    )[:5]
    
    total_spending = sum(v[2] or 0 for v in vendor_spending)
    
    return {
        'total_vendors': total_vendors,
        'verified_vendors': verified_vendors,
        'unverified_vendors': total_vendors - verified_vendors,
        'total_spending': total_spending,
        'top_5_vendors': [
            {'name': v[1], 'spending': v[2] or 0}
            for v in top_vendors
        ]
    }
