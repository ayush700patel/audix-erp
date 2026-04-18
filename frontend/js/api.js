const API_BASE = 'http://localhost:8000';

const api = {
  token: localStorage.getItem('audix_token'),
  user: JSON.parse(localStorage.getItem('audix_user') || 'null'),

  setAuth(token, user) {
    this.token = token;
    this.user = user;
    localStorage.setItem('audix_token', token);
    localStorage.setItem('audix_user', JSON.stringify(user));
  },

  clearAuth() {
    this.token = null;
    this.user = null;
    localStorage.removeItem('audix_token');
    localStorage.removeItem('audix_user');
  },

  async request(path, options = {}) {
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    if (this.token) headers['Authorization'] = `Bearer ${this.token}`;
    const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
    if (res.status === 401) {
      this.clearAuth();
      window.location.href = '/index.html';
      return;
    }
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Request failed' }));
      throw new Error(err.detail || 'Request failed');
    }
    const ct = res.headers.get('content-type') || '';
    // Only treat as blob for explicit export/download endpoints, not for normal API responses
    const isDownloadEndpoint = path.includes('/download') || path.includes('/export') || options.forceBlob === true;
    if (isDownloadEndpoint && ct.includes('text/csv')) return res.blob();
    if (isDownloadEndpoint && ct.includes('application/vnd.ms-excel')) return res.blob();
    if (ct.includes('application/json')) return res.json();
    if (ct.includes('text/csv')) return res.json(); // Treat CSV as JSON in normal responses
    return res.text();
  },

  get: (path) => api.request(path),
  post: (path, body) => api.request(path, { method: 'POST', body: JSON.stringify(body) }),
  patch: (path, body) => api.request(path, { method: 'PATCH', body: JSON.stringify(body) }),
  delete: (path) => api.request(path, { method: 'DELETE' }),

  async login(email, password) {
    const form = new URLSearchParams({ username: email, password });
    const res = await fetch(`${API_BASE}/api/auth/login`, {
      method: 'POST', body: form,
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
    if (!res.ok) throw new Error('Invalid credentials');
    const data = await res.json();
    this.setAuth(data.access_token, data.user);
    return data;
  },

  async uploadDocument(file, autoSync = true) {
    const form = new FormData();
    form.append('file', file);
    form.append('auto_sync', autoSync);
    const res = await fetch(`${API_BASE}/api/documents/upload`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${this.token}` },
      body: form
    });
    if (!res.ok) throw new Error('Upload failed');
    return res.json();
  }
};

// Guard: redirect to login if not authenticated (except on login page)
if (!api.token && !window.location.pathname.endsWith('index.html') && window.location.pathname !== '/') {
  window.location.href = '/index.html';
}

// Populate user info in sidebar
function initUserUI() {
  const user = api.user;
  if (!user) return;
  const nameEl = document.getElementById('user-name');
  const roleEl = document.getElementById('user-role');
  const avatarEl = document.getElementById('user-avatar');
  if (nameEl) nameEl.textContent = user.name;
  if (roleEl) roleEl.textContent = user.role?.replace('_', ' ').toUpperCase();
  if (avatarEl) avatarEl.textContent = user.name?.[0] || 'U';
}

function logout() {
  api.clearAuth();
  window.location.href = '/index.html';
}

// Notification system
function notify(message, type = 'info', duration = 4000) {
  const icons = { success: '✅', error: '❌', warning: '⚠️', info: 'ℹ️' };
  const n = document.createElement('div');
  n.className = `notification ${type}`;
  n.innerHTML = `<span style="font-size:20px">${icons[type]}</span><div><div style="font-weight:600;margin-bottom:4px">${type.charAt(0).toUpperCase()+type.slice(1)}</div><div style="font-size:13px;color:var(--text-secondary)">${message}</div></div><button onclick="this.parentElement.remove()" style="background:none;border:none;color:var(--text-muted);cursor:pointer;margin-left:auto;font-size:18px">×</button>`;
  document.body.appendChild(n);
  setTimeout(() => { n.style.opacity = '0'; setTimeout(() => n.remove(), 300); }, duration);
}

// Format currency
function formatCurrency(amount) {
  if (amount >= 100000) return `₹${(amount/100000).toFixed(1)}L`;
  if (amount >= 1000) return `₹${(amount/1000).toFixed(1)}K`;
  return `₹${amount?.toFixed(0) || 0}`;
}

// Format date
function formatDate(dateStr) {
  if (!dateStr) return '—';
  return new Date(dateStr).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
}

// Status badge
function statusBadge(status) {
  const map = {
    approved: ['badge-success', '✓ Approved'],
    paid: ['badge-success', '✓ Paid'],
    synced: ['badge-success', '✓ Synced'],
    submitted: ['badge-info', '↗ Submitted'],
    processing: ['badge-info', '⟳ Processing'],
    pending: ['badge-pending', '⏳ Pending'],
    partial: ['badge-pending', '◑ Partial'],
    uploaded: ['badge-pending', '↑ Uploaded'],
    extracted: ['badge-info', '✦ Extracted'],
    flagged: ['badge-danger', '⚑ Flagged'],
    rejected: ['badge-danger', '✗ Rejected'],
    error: ['badge-danger', '! Error'],
    draft: ['badge-muted', '◌ Draft'],
    unpaid: ['badge-danger', '✗ Unpaid'],
  };
  const [cls, label] = map[status] || ['badge-muted', status];
  return `<span class="badge ${cls}">${label}</span>`;
}

// Simple markdown renderer
function renderMarkdown(text) {
  if (!text) return '';
  return text
    .replace(/^# (.+)$/gm, '<h1>$1</h1>')
    .replace(/^## (.+)$/gm, '<h2>$2</h2>'.replace('$2','$1'))
    .replace(/^### (.+)$/gm, '<h3>$1</h3>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/`(.+?)`/g, '<code>$1</code>')
    .replace(/^\| (.+) \|$/gm, (match) => {
      const cells = match.split('|').filter(c => c.trim()).map(c => `<td>${c.trim()}</td>`).join('');
      return `<tr>${cells}</tr>`;
    })
    .replace(/(<tr>.*<\/tr>)/gs, '<table class="w-full">$1</table>')
    .replace(/^• (.+)$/gm, '<li>$1</li>')
    .replace(/(<li>.*<\/li>)/gs, '<ul>$1</ul>')
    .replace(/\n\n/g, '<br><br>')
    .replace(/\n/g, '<br>');
}

document.addEventListener('DOMContentLoaded', initUserUI);
