"""
Vendor Demo - Showcase Filter & Search Options
Demonstrates how to use vendor filtering by category and search capabilities
"""

import requests
import json

# Base URL
BASE_URL = "http://localhost:8000/api"
AUTH_TOKEN = "admin@institution.edu"  

# Sample vendor data to add (diverse categories to showcase filtering)
DEMO_VENDORS = [
    {
        "vendor_code": "COMP-001",
        "name": "CompuWorld Systems",
        "category": "IT & Hardware",
        "contact_email": "sales@compuworld.com",
        "contact_phone": "+91-9876543210",
        "address": "Bangalore Tech Park, Karnataka",
        "gstin": "33AABCC9876A1Z2",
        "is_verified": True,
    },
    {
        "vendor_code": "LAB-001",
        "name": "LabCo India Pvt Ltd",
        "category": "Lab Equipment",
        "contact_email": "contact@labco.in",
        "contact_phone": "+91-8765432109",
        "address": "Chennai Scientific Park, Tamil Nadu",
        "gstin": "33AABCL1234A1Z5",
        "is_verified": True,
    },
    {
        "vendor_code": "STAT-001",
        "name": "Premium Stationery Co",
        "category": "Stationery & Supplies",
        "contact_email": "orders@premstat.com",
        "contact_phone": "+91-7654321098",
        "address": "Delhi Office Supplies, Delhi",
        "gstin": "07AABPK1234A1Z0",
        "is_verified": True,
    },
    {
        "vendor_code": "CATR-001",
        "name": "Food & Catering Services",
        "category": "Catering & Food",
        "contact_email": "events@foodcatering.com",
        "contact_phone": "+91-6543210987",
        "address": "Pune Catering Hub, Maharashtra",
        "gstin": "27AABCF1234A1Z3",
        "is_verified": True,
    },
    {
        "vendor_code": "CONS-001",
        "name": "BuildTech Construction",
        "category": "Construction & Infrastructure",
        "contact_email": "bids@buildtech.com",
        "contact_phone": "+91-5432109876",
        "address": "Hyderabad Construction Zone, Telangana",
        "gstin": "36AABCC1234A1Z7",
        "is_verified": False,
    },
    {
        "vendor_code": "PRINT-001",
        "name": "Quality Printing Press",
        "category": "Printing & Publications",
        "contact_email": "print@qualitypress.in",
        "contact_phone": "+91-4321098765",
        "address": "Kolkata Print Hub, West Bengal",
        "gstin": "19AABCP1234A1Z1",
        "is_verified": True,
    },
    {
        "vendor_code": "SOFT-001",
        "name": "DataSoft Solutions",
        "category": "Software & Services",
        "contact_email": "sales@datasoft.in",
        "contact_phone": "+91-3210987654",
        "address": "Pune IT Hub, Maharashtra",
        "gstin": "27AABDS1234A1Z4",
        "is_verified": True,
    },
    {
        "vendor_code": "BIO-001",
        "name": "BioTech Research Ltd",
        "category": "Lab Equipment",
        "contact_email": "procurement@biotech.in",
        "contact_phone": "+91-2109876543",
        "address": "Bangalore Science Park, Karnataka",
        "gstin": "33AABCT1234A1Z6",
        "is_verified": True,
    },
]

def demo_vendor_listing():
    """DEMO 1: Show all vendors"""
    print("\n" + "="*80)
    print("DEMO 1: LIST ALL VENDORS (Basic Listing)")
    print("="*80)
    print("\nURL: GET /api/vendors/")
    print("Usage: Fetch all vendors with pagination (10 per page)")
    
    response = requests.get(
        f"{BASE_URL}/vendors/",
        headers={"Authorization": f"Bearer {AUTH_TOKEN}"}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n✓ Total Vendors: {data.get('total', 'N/A')}")
        print("\nFirst 3 vendors:")
        for v in data.get('vendors', [])[:3]:
            print(f"  • {v['vendor_code']}: {v['name']} ({v['category']})")
    else:
        print(f"✗ Error: {response.status_code}")

def demo_filter_by_category():
    """DEMO 2: Filter vendors by category"""
    print("\n" + "="*80)
    print("DEMO 2: FILTER BY CATEGORY")
    print("="*80)
    
    categories = ["IT & Hardware", "Lab Equipment", "Stationery & Supplies"]
    
    for category in categories:
        print(f"\n🔍 Category Filter: '{category}'")
        print(f"   URL: GET /api/vendors/?category={category.replace(' ', '%20')}")
        
        response = requests.get(
            f"{BASE_URL}/vendors/",
            params={"category": category},
            headers={"Authorization": f"Bearer {AUTH_TOKEN}"}
        )
        
        if response.status_code == 200:
            data = response.json()
            vendors = data.get('vendors', [])
            print(f"   ✓ Found {len(vendors)} vendor(s)")
            for v in vendors:
                print(f"     • {v['vendor_code']}: {v['name']}")
                print(f"       Total Value: ₹{v.get('total_value', 0):,.0f}")
                print(f"       Transactions: {v.get('transaction_count', 0)}")
                print(f"       Verified: {'✓ Yes' if v.get('is_verified') else '✗ No'}")
        else:
            print(f"   ✗ Error: {response.status_code}")

def demo_search_vendors():
    """DEMO 3: Search vendors by name/code"""
    print("\n" + "="*80)
    print("DEMO 3: SEARCH VENDORS (By Name or Vendor Code)")
    print("="*80)
    
    search_queries = ["Compu", "Lab", "Print"]
    
    for query in search_queries:
        print(f"\n🔎 Search Query: '{query}'")
        print(f"   URL: GET /api/vendors/?search={query}")
        
        response = requests.get(
            f"{BASE_URL}/vendors/",
            params={"search": query},
            headers={"Authorization": f"Bearer {AUTH_TOKEN}"}
        )
        
        if response.status_code == 200:
            data = response.json()
            vendors = data.get('vendors', [])
            print(f"   ✓ Found {len(vendors)} match(es)")
            for v in vendors:
                print(f"     • {v['vendor_code']}: {v['name']}")
        else:
            print(f"   ✗ Error: {response.status_code}")

def demo_advanced_filters():
    """DEMO 4: Combined filtering (category + search)"""
    print("\n" + "="*80)
    print("DEMO 4: COMBINED FILTERS (Category + Search + Pagination)")
    print("="*80)
    
    print(f"\n🔎 Filter: Category='Lab Equipment' + Search='Co' + Limit=5")
    print(f"   URL: GET /api/vendors/?category=Lab Equipment&search=Co&limit=5")
    
    response = requests.get(
        f"{BASE_URL}/vendors/",
        params={"category": "Lab Equipment", "search": "Co", "limit": 5},
        headers={"Authorization": f"Bearer {AUTH_TOKEN}"}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"   ✓ Got {len(data.get('vendors', []))} results")
        for v in data.get('vendors', []):
            print(f"     • {v['vendor_code']}: {v['name']} - {v.get('category', 'N/A')}")
    else:
        print(f"   ✗ Error: {response.status_code}")

def demo_vendor_profile():
    """DEMO 5: Get detailed vendor profile"""
    print("\n" + "="*80)
    print("DEMO 5: VENDOR PROFILE (Detailed View)")
    print("="*80)
    
    print(f"\n📊 Fetching profile for vendor code: COMP-001")
    print(f"   URL: GET /api/vendors/COMP-001")
    
    response = requests.get(
        f"{BASE_URL}/vendors/COMP-001",
        headers={"Authorization": f"Bearer {AUTH_TOKEN}"}
    )
    
    if response.status_code == 200:
        data = response.json()
        print(f"\n   ✓ Vendor Profile:")
        print(f"     Name: {data.get('name')}")
        print(f"     Category: {data.get('category')}")
        print(f"     GSTIN: {data.get('gstin')}")
        print(f"     Verified: {'✓ Yes' if data.get('is_verified') else '✗ No'}")
        print(f"     Total Transactions: {data.get('total_transactions')}")
        print(f"     Total Value: ₹{data.get('total_value', 0):,.0f}")
        print(f"     Avg Transaction: ₹{data.get('avg_transaction_value', 0):,.0f}")
        print(f"     Reliability Score: {data.get('reliability_score', 0):.2f}/10")
    else:
        print(f"   ✗ Error: {response.status_code}")

def demo_pagination():
    """DEMO 6: Pagination with limit and page"""
    print("\n" + "="*80)
    print("DEMO 6: PAGINATION (Page 1 with 5 items per page)")
    print("="*80)
    
    print(f"\n📄 Page 1 - Limit 5 vendors per page")
    print(f"   URL: GET /api/vendors/?page=1&limit=5")
    
    response = requests.get(
        f"{BASE_URL}/vendors/",
        params={"page": 1, "limit": 5},
        headers={"Authorization": f"Bearer {AUTH_TOKEN}"}
    )
    
    if response.status_code == 200:
        data = response.json()
        total = data.get('total', 0)
        vendors = data.get('vendors', [])
        print(f"   ✓ Total vendors available: {total}")
        print(f"   ✓ Showing page 1 of {(total + 4) // 5} pages")
        print(f"   ✓ Vendors on this page: {len(vendors)}")
        for i, v in enumerate(vendors, 1):
            print(f"     {i}. {v['vendor_code']}: {v['name']}")
    else:
        print(f"   ✗ Error: {response.status_code}")

if __name__ == "__main__":
    print("\n" + "█"*80)
    print("  VENDOR MANAGEMENT - FILTER & SEARCH SHOWCASE")
    print("  Learn how to use the vendor API for filtering, searching & analysis")
    print("█"*80)
    
    # Run all demos
    demo_vendor_listing()
    demo_filter_by_category()
    demo_search_vendors()
    demo_advanced_filters()
    demo_vendor_profile()
    demo_pagination()
    
    print("\n" + "█"*80)
    print("  KEY TAKEAWAYS FOR YOUR MENTOR PRESENTATION:")
    print("█"*80)
    print("""
┌─ Query Parameters Available ────────────────────────────────────────┐
│                                                                      │
│  1. category   - Filter by vendor category                         │
│  2. search     - Search by vendor name or code                     │
│  3. page       - Pagination page number (default: 1)               │
│  4. limit      - Items per page, 5-100 (default: 10)              │
│                                                                      │
│  These parameters can be combined for powerful queries!            │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘

💡 EXAMPLES FOR YOUR MENTOR:

   ✓ Show only verified IT vendors:
     /api/vendors/?category=IT&Hardware&search=Verified
   
   ✓ Search for "Compu" with pagination:
     /api/vendors/?search=Compu&page=1&limit=5
   
   ✓ List completed vendors by category:
     /api/vendors/?category=Hardware&limit=20
   
   ✓ Filter by reliability (above 8.5 score):
     Shows high-reliability vendors for critical purchases
    """)
    
    print("\n✨ Run this script before your presentation to see live examples!")
    print("🎯 Customize demo_search_vendors() with your own queries\n")
