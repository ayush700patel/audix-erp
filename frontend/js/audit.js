// ═══════════════════════════════════════════════════════════════════════════════
// AUDIX ERP — AUDIT TRAIL MODULE
// ═══════════════════════════════════════════════════════════════════════════════

let filters = {
  startDate: null,
  endDate: null,
  actor: '',
  action: '',
  resource: '',
  status: ''
};

const actionIcons = {
  'create_transaction': '✏️',
  'approve_transaction': '✅',
  'reject_transaction': '❌',
  'upload_document': '📤',
  'document_sync': '🔄',
  'fee_payment': '💳',
  'fee_waiver': '🎓',
  'procurement_create': '🛒',
  'procurement_approve': '✅',
  'budget_alert': '💰',
  'vendor_created': '🏢',
  'user_login': '🔐',
  'user_logout': '🚪',
  'data_export': '📊',
  'audit_export': '📋',
  'role_change': '👤',
  'default': '⚡'
};

// ═══════════════════════════════════════════════════════════════════════════════
// PAGE INITIALIZATION
// ═══════════════════════════════════════════════════════════════════════════════

async function initAuditPage() {
  initUserUI();
  setupFilters();
  await loadAuditTrail();
  initLiveTime();
}

function initLiveTime() {
  setInterval(() => {
    const now = new Date();
    document.getElementById('live-time').textContent = now.toLocaleTimeString('en-IN');
  }, 1000);
}

// ═══════════════════════════════════════════════════════════════════════════════
// FILTER SETUP
// ═══════════════════════════════════════════════════════════════════════════════

function setupFilters() {
  const startDateEl = document.getElementById('startDate');
  const endDateEl = document.getElementById('endDate');
  const actorEl = document.getElementById('filterActor');
  const actionEl = document.getElementById('filterAction');
  const resourceEl = document.getElementById('filterResource');
  
  if (startDateEl) startDateEl.addEventListener('change', () => { filters.startDate = startDateEl.value; applyFilters(); });
  if (endDateEl) endDateEl.addEventListener('change', () => { filters.endDate = endDateEl.value; applyFilters(); });
  if (actorEl) actorEl.addEventListener('change', () => { filters.actor = actorEl.value; applyFilters(); });
  if (actionEl) actionEl.addEventListener('change', () => { filters.action = actionEl.value; applyFilters(); });
  if (resourceEl) resourceEl.addEventListener('change', () => { filters.resource = resourceEl.value; applyFilters(); });
}

// ═══════════════════════════════════════════════════════════════════════════════
// LOAD AUDIT TRAIL
// ═══════════════════════════════════════════════════════════════════════════════

async function loadAuditTrail() {
  try {
    const params = new URLSearchParams({
      skip: 0,
      limit: 100,
      ...(filters.startDate && { start_date: filters.startDate }),
      ...(filters.endDate && { end_date: filters.endDate }),
      ...(filters.actor && { actor_id: filters.actor }),
      ...(filters.action && { action: filters.action }),
      ...(filters.resource && { resource_type: filters.resource })
    });
    
    const data = await api.get(`/api/audit/logs?${params}`);
    renderAuditTrail(data);
    
    // Update filter dropdowns with available options
    updateFilterOptions(data);
  } catch(e) {
    console.error('Failed to load audit trail:', e);
    notify('Failed to load audit trail', 'error');
  }
}

function updateFilterOptions(logs) {
  const actors = [...new Set(logs.map(l => l.actor_name))];
  const actions = [...new Set(logs.map(l => l.action))];
  const resources = [...new Set(logs.map(l => l.resource_type))];
  
  const actorEl = document.getElementById('filterActor');
  const actionEl = document.getElementById('filterAction');
  const resourceEl = document.getElementById('filterResource');
  
  if (actorEl) {
    actorEl.innerHTML = '<option value="">All Actors</option>' + 
      actors.map(a => `<option value="${a}">${a}</option>`).join('');
  }
  if (actionEl) {
    actionEl.innerHTML = '<option value="">All Actions</option>' +
      actions.map(a => `<option value="${a}">${a.replace('_', ' ').toUpperCase()}</option>`).join('');
  }
  if (resourceEl) {
    resourceEl.innerHTML = '<option value="">All Resources</option>' +
      resources.map(r => `<option value="${r}">${r}</option>`).join('');
  }
}

// ═══════════════════════════════════════════════════════════════════════════════
// RENDER AUDIT TRAIL
// ═══════════════════════════════════════════════════════════════════════════════

function renderAuditTrail(logs) {
  const table = document.getElementById('auditTable');
  if (!table) return;
  
  if (logs.length === 0) {
    table.innerHTML = '<tr><td colspan="8" style="text-align:center;padding:40px;color:var(--text-muted)">No audit records found</td></tr>';
    return;
  }
  
  table.innerHTML = logs.map((log, idx) => {
    const icon = actionIcons[log.action] || actionIcons['default'];
    const timestamp = new Date(log.created_at);
    const time = timestamp.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    const date = timestamp.toLocaleDateString('en-IN', { day: '2-digit', month: 'short' });
    
    // Determine status badge
    let statusClass = 'badge-info';
    let statusIcon = '⚡';
    if (log.action.includes('approve')) { statusClass = 'badge-success'; statusIcon = '✅'; }
    else if (log.action.includes('reject')) { statusClass = 'badge-danger'; statusIcon = '❌'; }
    else if (log.action.includes('create')) { statusClass = 'badge-info'; statusIcon = '✏️'; }
    
    return `<tr data-audit-id="${log.id}">
      <td style="font-size:12px;color:var(--text-muted)">${date}</td>
      <td style="font-size:11px;font-family:monospace;color:var(--accent-cyan)">${time}</td>
      <td>${icon} ${log.action.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase()).substring(0,20)}</td>
      <td style="font-size:13px">${escHtml(log.actor_name || '—')}</td>
      <td style="font-size:12px;color:var(--text-secondary)">${log.resource_type} ${log.resource_id ? `#${log.resource_id}` : ''}</td>
      <td style="font-size:12px;max-width:200px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${escHtml(log.description || '—')}</td>
      <td>
        <button class="btn btn-sm btn-secondary" onclick="viewAuditDetails(${log.id}, ${JSON.stringify(log).replace(/"/g, '&quot;')})">
          👁️ View
        </button>
      </td>
      <td style="font-size:11px">
        <span class="badge ${statusClass}">${statusIcon}</span>
      </td>
    </tr>`;
  }).join('');
}

// ═══════════════════════════════════════════════════════════════════════════════
// VIEW AUDIT DETAILS MODAL
// ═══════════════════════════════════════════════════════════════════════════════

function viewAuditDetails(auditId, log) {
  const modal = document.getElementById('auditDetailsModal');
  if (!modal) createAuditModal();
  
  const modifiedModal = document.getElementById('auditDetailsModal');
  
  // Populate modal with log details
  const timestamp = new Date(log.created_at);
  const detailsHtml = `
    <div style="display:grid;grid-template-columns:180px 1fr;gap:16px;font-size:13px">
      <!-- Left Column -->
      <div style="background:rgba(255,255,255,0.03);padding:16px;border-radius:8px">
        <div style="font-weight:700;margin-bottom:12px;color:var(--accent-blue)">📋 Basic Info</div>
        
        <div style="margin-bottom:12px;padding-bottom:12px;border-bottom:1px solid rgba(255,255,255,0.1)">
          <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;margin-bottom:4px">Audit ID</div>
          <div style="font-family:monospace;color:var(--accent-cyan)">${log.id}</div>
        </div>
        
        <div style="margin-bottom:12px;padding-bottom:12px;border-bottom:1px solid rgba(255,255,255,0.1)">
          <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;margin-bottom:4px">Action</div>
          <div style="font-weight:700">${log.action.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase())}</div>
        </div>
        
        <div style="margin-bottom:12px;padding-bottom:12px;border-bottom:1px solid rgba(255,255,255,0.1)">
          <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;margin-bottom:4px">Actor</div>
          <div>${escHtml(log.actor_name || '—')}</div>
          <div style="font-size:11px;color:var(--text-muted);margin-top:2px">${escHtml(log.actor_role || '—')}</div>
        </div>
        
        <div style="margin-bottom:12px;padding-bottom:12px;border-bottom:1px solid rgba(255,255,255,0.1)">
          <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;margin-bottom:4px">Timestamp</div>
          <div>${timestamp.toLocaleString('en-IN')}</div>
        </div>
        
        <div style="margin-bottom:0">
          <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;margin-bottom:4px">IP Address</div>
          <div style="font-family:monospace;font-size:12px">${log.ip_address || '—'}</div>
        </div>
      </div>
      
      <!-- Right Column: Changes -->
      <div style="background:rgba(155,89,250,0.05);padding:16px;border-radius:8px;border:1px solid rgba(155,89,250,0.15)">
        <div style="font-weight:700;margin-bottom:12px;color:var(--accent-purple)">📝 Changes Made</div>
        
        ${log.before_value || log.after_value ? `
          <div style="margin-bottom:12px">
            <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;margin-bottom:6px">Resource</div>
            <div style="font-family:monospace;background:rgba(0,0,0,0.2);padding:8px;border-radius:4px">
              ${log.resource_type} #${log.resource_id}
            </div>
          </div>
        ` : ''}
        
        ${log.before_value ? `
          <div style="margin-bottom:12px">
            <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;margin-bottom:6px">Before</div>
            <div style="background:rgba(255,0,0,0.1);padding:8px;border-left:3px solid #ff4444;border-radius:4px;font-family:monospace;font-size:12px;white-space:pre-wrap;word-break:break-word">
              ${escHtml(log.before_value)}
            </div>
          </div>
        ` : ''}
        
        ${log.after_value ? `
          <div style="margin-bottom:12px">
            <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;margin-bottom:6px">After</div>
            <div style="background:rgba(0,229,160,0.1);padding:8px;border-left:3px solid #00e5a0;border-radius:4px;font-family:monospace;font-size:12px;white-space:pre-wrap;word-break:break-word">
              ${escHtml(log.after_value)}
            </div>
          </div>
        ` : ''}
        
        ${log.change_summary ? `
          <div>
            <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;margin-bottom:6px">Summary</div>
            <div style="padding:8px;background:rgba(0,212,255,0.08);border-radius:4px;color:var(--text-secondary)">
              ${escHtml(log.change_summary)}
            </div>
          </div>
        ` : ''}
        
        ${!log.before_value && !log.after_value && !log.change_summary ? `
          <div style="color:var(--text-muted);font-style:italic">No specific changes recorded</div>
        ` : ''}
      </div>
    </div>
    
    <!-- Additional Details -->
    ${log.reason ? `
      <div style="margin-top:16px;padding:12px;background:rgba(255,165,0,0.06);border:1px solid rgba(255,165,0,0.15);border-radius:8px">
        <div style="font-weight:700;color:var(--accent-gold);margin-bottom:6px">💬 Reason / Note</div>
        <div style="color:var(--text-secondary)">${escHtml(log.reason)}</div>
      </div>
    ` : ''}
  `;
  
  document.getElementById('auditDetailsContent').innerHTML = detailsHtml;
  modifiedModal.style.display = 'flex';
}

function closeAuditModal() {
  const modal = document.getElementById('auditDetailsModal');
  if (modal) modal.style.display = 'none';
}

function createAuditModal() {
  const modal = document.createElement('div');
  modal.className = 'modal-overlay';
  modal.id = 'auditDetailsModal';
  modal.style.display = 'none';
  modal.onclick = function(e) { if (e.target === this) closeAuditModal(); };
  
  modal.innerHTML = `
    <div class="modal-card" style="width:90%;max-width:900px;max-height:85vh;overflow-y:auto">
      <div class="modal-header" style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;padding-bottom:12px;border-bottom:1px solid var(--border)">
        <div style="font-size:18px;font-weight:700">🔍 Audit Details</div>
        <button class="btn btn-secondary btn-sm" onclick="closeAuditModal()">✕ Close</button>
      </div>
      <div id="auditDetailsContent" style="font-size:13px"></div>
      <div style="margin-top:20px;padding-top:12px;border-top:1px solid var(--border);display:flex;gap:8px;justify-content:flex-end">
        <button class="btn btn-secondary" onclick="closeAuditModal()">Close</button>
        <button class="btn btn-primary" onclick="downloadAuditRecord()">⬇️ Download as PDF</button>
      </div>
    </div>
  `;
  
  document.body.appendChild(modal);
}

// ═══════════════════════════════════════════════════════════════════════════════
// UTILITIES
// ═══════════════════════════════════════════════════════════════════════════════

function applyFilters() {
  loadAuditTrail();
}

function escHtml(text) {
  if (!text) return '—';
  const map = {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;'};
  return String(text).replace(/[&<>"']/g, m => map[m]);
}

function downloadAuditRecord() {
  notify('Audit record download to PDF - feature coming soon', 'info');
}

async function exportAuditTrail() {
  try {
    const token = api.token || localStorage.getItem('audix_token');
    const r = await fetch('http://localhost:8000/api/audit/export?days=30', {
      headers: { Authorization: `Bearer ${token}` }
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const blob = await r.blob();
    const cd = r.headers.get('content-disposition') || '';
    let filename = `audit_trail_${new Date().toISOString().split('T')[0]}.csv`;
    const m = cd.match(/filename=["']?([^"';\n]+)["']?/);
    if (m) filename = m[1].trim().replace(/"/g, '');
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 1000);
    notify('Audit trail exported!', 'success');
  } catch(e) {
    notify('Export failed: ' + e.message, 'error');
  }
}

// ═══════════════════════════════════════════════════════════════════════════════
// PAGE LOAD
// ═══════════════════════════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', initAuditPage);
