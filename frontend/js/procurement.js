// ═══════════════════════════════════════════════════════════════════════════════
// AUDIX ERP — PROCUREMENT MODULE  (compatibility layer for new HTML)
// Injects 30-vendor static DB into the new procurement page's live system.
// ═══════════════════════════════════════════════════════════════════════════════

// ── 30-vendor Static Database (used as fallback when API has few vendors) ──────
const STATIC_VENDORS_DB = [
  // IT Equipment
  { id: 'V001', name: 'CompuWorld Systems',    category: 'IT Equipment',          rating: 4.8, transaction_count: 342, products: 'Laptops, Desktops, Servers',              gstin: '33AABCC9876A1Z2', min_order: 50000, is_verified: true, contact_email: 'sales@compuworld.in' },
  { id: 'V002', name: 'TechZone India',         category: 'IT Equipment',          rating: 4.5, transaction_count: 215, products: 'Monitors, Keyboards, Mice',                gstin: '11AABCT1234B1Z0', min_order: 25000, is_verified: true, contact_email: 'b2b@techzone.in' },
  { id: 'V003', name: 'DigitalHub Solutions',   category: 'IT Equipment',          rating: 4.7, transaction_count: 189, products: 'Printers, Scanners, Projectors',            gstin: '29AABDH5678B1Z3', min_order: 30000, is_verified: true, contact_email: 'corporate@digitalhub.in' },
  // Office Supplies
  { id: 'V004', name: 'StatioMart Express',     category: 'Office Supplies',       rating: 4.3, transaction_count: 567, products: 'Paper, Folders, Pens',                      gstin: '06AABCS2468C1Z1', min_order: 10000, is_verified: true, contact_email: 'orders@stationmart.in' },
  { id: 'V005', name: 'OfficeMax India',         category: 'Office Supplies',       rating: 4.4, transaction_count: 423, products: 'Desk Accessories, Organizers, Files',       gstin: '22AABCO7890C1Z2', min_order: 15000, is_verified: true, contact_email: 'b2b@officemax.in' },
  { id: 'V006', name: 'PaperPlus Corporation',  category: 'Office Supplies',       rating: 4.2, transaction_count: 301, products: 'Notebooks, Stationery, Envelopes',          gstin: '09AABPP1357C1Z4', min_order: 8000,  is_verified: true, contact_email: 'bulk@paperplus.in' },
  // Furniture
  { id: 'V007', name: 'LabCo India',            category: 'Furniture',             rating: 4.9, transaction_count: 278, products: 'Lab Tables, Chairs, Benches',               gstin: '33AABCL1234A1Z5', min_order: 40000, is_verified: true, contact_email: 'corporate@labco.in' },
  { id: 'V008', name: 'FurniturePro Designs',   category: 'Furniture',             rating: 4.6, transaction_count: 195, products: 'Office Desks, Conference Tables',           gstin: '27AABFP2468A1Z6', min_order: 50000, is_verified: true, contact_email: 'sales@furniturепro.in' },
  { id: 'V009', name: 'ComfortSeating Ltd',     category: 'Furniture',             rating: 4.7, transaction_count: 312, products: 'Ergonomic Chairs, Sofas, Stools',           gstin: '19AABCS9876A1Z7', min_order: 35000, is_verified: true, contact_email: 'b2b@comfortseating.in' },
  { id: 'V010', name: 'StudyDesk Solutions',    category: 'Furniture',             rating: 4.4, transaction_count: 156, products: 'Study Tables, Shelving, Cabinets',          gstin: '08AABSD5432A1Z8', min_order: 25000, is_verified: true, contact_email: 'orders@studydesk.in' },
  // Electronics
  { id: 'V011', name: 'ElectroMart Electronics',category: 'Electronics',           rating: 4.5, transaction_count: 289, products: 'Cables, Power Supplies, Adapters',         gstin: '11AABEM3456B1Z3', min_order: 20000, is_verified: true, contact_email: 'b2b@electromart.in' },
  { id: 'V012', name: 'PowerPlus Distribution', category: 'Electronics',           rating: 4.6, transaction_count: 234, products: 'UPS, Batteries, Inverters',                gstin: '22AABPD6789B1Z4', min_order: 30000, is_verified: true, contact_email: 'corporate@powerplus.in' },
  { id: 'V013', name: 'CircuitHub Tech',        category: 'Electronics',           rating: 4.3, transaction_count: 167, products: 'Components, Arduino, Testing Equipment',   gstin: '05AABCH2468B1Z5', min_order: 15000, is_verified: true, contact_email: 'labs@circuithub.in' },
  // Stationery / Printing
  { id: 'V014', name: 'PrintCo Services',       category: 'Stationery',            rating: 4.7, transaction_count: 412, products: 'Cartridges, Toner, Printing Paper',        gstin: '23AABPC7890C1Z6', min_order: 5000,  is_verified: true, contact_email: 'bulk@printco.in' },
  { id: 'V015', name: 'InkSupply Hub',          category: 'Stationery',            rating: 4.4, transaction_count: 289, products: 'Inks, Labels, Thermal Paper',              gstin: '10AABIC1357C1Z7', min_order: 8000,  is_verified: true, contact_email: 'orders@inksupply.in' },
  { id: 'V016', name: 'DigitalPrint Solutions', category: 'Stationery',            rating: 4.6, transaction_count: 356, products: 'Large Format Prints, Banners, Signage',   gstin: '31AABDP2468C1Z8', min_order: 12000, is_verified: true, contact_email: 'b2b@digitalprint.in' },
  // Lab Supplies
  { id: 'V017', name: 'LabSupply India',        category: 'Lab Supplies',          rating: 4.8, transaction_count: 198, products: 'Oscilloscopes, Multimeters, Lab Kits',    gstin: '29AABLS4567D1Z2', min_order: 30000, is_verified: true, contact_email: 'labs@labsupply.in' },
  { id: 'V018', name: 'ScienceMart Exports',    category: 'Lab Supplies',          rating: 4.6, transaction_count: 145, products: 'Microscopes, Glassware, Reagents',         gstin: '12AABSM6789D1Z3', min_order: 25000, is_verified: true, contact_email: 'science@sciencemart.in' },
  // Maintenance / Cleaning
  { id: 'V019', name: 'CleanCorp Services',     category: 'Services',              rating: 4.5, transaction_count: 501, products: 'Cleaning Supplies, Detergents',            gstin: '29AABCL4567D1Z2', min_order: 3000,  is_verified: true, contact_email: 'b2b@cleancorp.in' },
  { id: 'V020', name: 'MaintiX Solutions',      category: 'Services',              rating: 4.6, transaction_count: 378, products: 'Maintenance Tools, Spare Parts, Repair',   gstin: '12AABMX6789D1Z3', min_order: 10000, is_verified: true, contact_email: 'service@maintix.in' },
  // Catering / Food
  { id: 'V021', name: 'FoodPlus Catering',      category: 'Services',              rating: 4.8, transaction_count: 678, products: 'Fresh Meals, Snacks, Beverages',           gstin: '23AABFC7890E1Z5', min_order: 2000,  is_verified: true, contact_email: 'orders@foodplus.in' },
  // Logistics
  { id: 'V022', name: 'LogistiXpress India',    category: 'Services',              rating: 4.5, transaction_count: 445, products: 'Courier Services, Bulk Transport',         gstin: '11AABLX9876F1Z1', min_order: 0,     is_verified: true, contact_email: 'logistics@logistixpress.in' },
  { id: 'V023', name: 'SpeedCargo Express',     category: 'Services',              rating: 4.7, transaction_count: 289, products: 'Same-day Delivery, Warehousing',          gstin: '18AABSC1234F1Z3', min_order: 0,     is_verified: true, contact_email: 'express@speedcargo.in' },
  // Professional Services
  { id: 'V024', name: 'ConsultPro India',       category: 'Services',              rating: 4.7, transaction_count: 201, products: 'IT Consulting, Security Audits, ERP',     gstin: '10AABCP1357G1Z4', min_order: 50000, is_verified: true, contact_email: 'consult@consultpro.in' },
  { id: 'V025', name: 'LegalComply LLC',        category: 'Services',              rating: 4.8, transaction_count: 156, products: 'Legal Services, Compliance, Documentation',gstin: '06AABLC6789G1Z6', min_order: 40000, is_verified: true, contact_email: 'legal@legalcomply.in' },
  // Additional IT
  { id: 'V026', name: 'ServerZone India',       category: 'IT Equipment',          rating: 4.6, transaction_count: 134, products: 'Servers, NAS, Rack Equipment',             gstin: '14AABSZ2468H1Z1', min_order: 100000,is_verified: true, contact_email: 'enterprise@serverzone.in' },
  { id: 'V027', name: 'NetworkPro Systems',     category: 'IT Equipment',          rating: 4.5, transaction_count: 178, products: 'Routers, Switches, Wifi Access Points',   gstin: '25AABNP3579H1Z2', min_order: 30000, is_verified: true, contact_email: 'nets@networkpro.in' },
  // Additional Furniture
  { id: 'V028', name: 'ClassRoom Interiors',    category: 'Furniture',             rating: 4.7, transaction_count: 221, products: 'Student Benches, Podiums, Whiteboards',   gstin: '07AABCI8901A1Z1', min_order: 50000, is_verified: true, contact_email: 'edu@classroominteriors.in' },
  // Additional Electronics
  { id: 'V029', name: 'AudioVisual Direct',     category: 'Electronics',           rating: 4.8, transaction_count: 267, products: 'Projectors, PA Systems, Cameras, LED',    gstin: '16AABAV4567B1Z9', min_order: 40000, is_verified: true, contact_email: 'av@audiovisiualdirect.in' },
  // Additional Office
  { id: 'V030', name: 'SafetyFirst Supplies',   category: 'Office Supplies',       rating: 4.5, transaction_count: 312, products: 'First Aid Kits, Safety Gear, Fire Equipment',gstin:'21AABSF6789C1Z3',min_order: 10000, is_verified: true, contact_email: 'safety@safetyfirst.in' },
];

// ── Merge static vendors into the live system after page load ─────────────────
function mergeStaticVendors() {
  // Only merge if the API returned few or no vendors
  if (typeof allVendors === 'undefined') return;

  if (allVendors.length < 5) {
    // API vendors are sparse — use static DB as primary source
    allVendors = STATIC_VENDORS_DB;
    displayVendors = [];
    if (typeof applyFilters === 'function') applyFilters();
  } else {
    // Merge: add static vendors that aren't in API results (by name similarity)
    const apiNames = new Set(allVendors.map(v => v.name.toLowerCase()));
    const toAdd = STATIC_VENDORS_DB.filter(v => !apiNames.has(v.name.toLowerCase()));
    if (toAdd.length > 0) {
      allVendors = [...allVendors, ...toAdd];
      if (typeof applyFilters === 'function') applyFilters();
    }
  }
}

// ── Utility helpers expected by old scripts ───────────────────────────────────
function formatCurrency(n) {
  if (!n && n !== 0) return '₹0';
  n = parseFloat(n);
  if (n >= 10000000) return '₹' + (n / 10000000).toFixed(2) + ' Cr';
  if (n >= 100000)   return '₹' + (n / 100000).toFixed(2) + ' L';
  if (n >= 1000)     return '₹' + (n / 1000).toFixed(1) + 'K';
  return '₹' + n.toFixed(0);
}

// Ensure formatCurrency is not doubly defined
if (typeof window !== 'undefined') {
  window.formatCurrency = window.formatCurrency || formatCurrency;
}

// ── Auto-merge once DOM + live data loads ─────────────────────────────────────
// We wait 1.5s for the live API call in procurement.html to finish first
setTimeout(mergeStaticVendors, 1500);
// Re-try at 3s in case API is slow
setTimeout(mergeStaticVendors, 3000);
