/* ═══════════════════════════════════════
   Bookshelf — Client-side JavaScript
   ═══════════════════════════════════════ */

// ── READ LATER TOGGLE ──────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.btn-read-later').forEach(btn => {
    btn.addEventListener('click', async () => {
      const bookId = btn.dataset.bookId;
      try {
        const res  = await fetch(`/read-later/toggle/${bookId}`, { method: 'POST' });
        const data = await res.json();
        if (res.status === 401) {
          window.location.href = '/login';
          return;
        }
        if (data.action === 'added') {
          btn.classList.add('active');
          btn.querySelector('.rl-icon').textContent = '🔖';
          btn.querySelector('.rl-text').textContent = 'Saved';
          showToast('Added to Read Later 🔖', 'success');
        } else {
          btn.classList.remove('active');
          btn.querySelector('.rl-icon').textContent = '+ ';
          btn.querySelector('.rl-text').textContent = 'Read Later';
          showToast('Removed from Read Later', 'info');
        }
      } catch (e) {
        showToast('Something went wrong.', 'error');
      }
    });
  });

  // Auto-dismiss flashes after 5s
  document.querySelectorAll('.flash').forEach(el => {
    setTimeout(() => el.remove(), 5000);
  });

  // Status form radio updates progress section visibility
  document.querySelectorAll('.status-opt input[type=radio]').forEach(r => {
    r.addEventListener('change', () => {
      const wrap = document.querySelector('.progress-wrap');
      if (wrap) wrap.style.display = r.value === 'reading' ? 'block' : 'none';
    });
  });
});

// ── PROFILE TABS ───────────────────────────────────────────────────────────
function showTab(name, btn) {
  document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  btn.classList.add('active');
}

// ── EDIT PROFILE TOGGLE ────────────────────────────────────────────────────
function toggleEdit() {
  const panel = document.getElementById('edit-panel');
  if (panel) {
    const isHidden = panel.style.display === 'none' || !panel.style.display;
    panel.style.display = isHidden ? 'block' : 'none';
    panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
}

// ── TOAST NOTIFICATIONS ────────────────────────────────────────────────────
function showToast(msg, type = 'info') {
  const container = document.querySelector('.flash-container') || (() => {
    const c = document.createElement('div');
    c.className = 'flash-container';
    document.body.appendChild(c);
    return c;
  })();
  const toast = document.createElement('div');
  toast.className = `flash flash-${type}`;
  toast.innerHTML = `${msg} <button class="flash-close" onclick="this.parentElement.remove()">×</button>`;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 4000);
}

// ── PROGRESS BAR REAL-TIME UPDATE ──────────────────────────────────────────
document.addEventListener('input', e => {
  if (e.target.name === 'progress') {
    const bar = document.querySelector('.progress-fill');
    if (bar) bar.style.width = e.target.value + '%';
  }
});

/* ═══════════════════════════════════════════════════════════
   PHASE 2 — SKIPER-UI INSPIRED INTERACTIONS
   ═══════════════════════════════════════════════════════════ */

// ── 1. 3D CARD TILT ────────────────────────────────────────
document.addEventListener('mousemove', e => {
  document.querySelectorAll('.book-card').forEach(card => {
    const rect = card.getBoundingClientRect();
    const isOver = (
      e.clientX >= rect.left && e.clientX <= rect.right &&
      e.clientY >= rect.top  && e.clientY <= rect.bottom
    );
    if (isOver) {
      const cx = rect.left + rect.width  / 2;
      const cy = rect.top  + rect.height / 2;
      const dx = (e.clientX - cx) / (rect.width  / 2);
      const dy = (e.clientY - cy) / (rect.height / 2);
      card.style.transform = `perspective(700px) rotateX(${dy * 8}deg) rotateY(${-dx * 8}deg) translateY(-5px)`;
    } else {
      card.style.transform = '';
    }
  });
});
document.addEventListener('mouseleave', () => {
  document.querySelectorAll('.book-card').forEach(c => c.style.transform = '');
});

// ── 2. HERO SPOTLIGHT ──────────────────────────────────────
const heroEl = document.querySelector('.hero');
const spotEl = document.querySelector('.hero-spotlight');
if (heroEl && spotEl) {
  heroEl.addEventListener('mousemove', e => {
    const rect = heroEl.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width  * 100).toFixed(2);
    const y = ((e.clientY - rect.top)  / rect.height * 100).toFixed(2);
    spotEl.style.setProperty('--x', x + '%');
    spotEl.style.setProperty('--y', y + '%');
  });
}

// ── 3. SCROLL REVEAL ───────────────────────────────────────
const revealObserver = new IntersectionObserver(
  entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        revealObserver.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.12, rootMargin: '0px 0px -40px 0px' }
);
document.querySelectorAll('.section-title, .section-h2, .page-title, .genre-title').forEach(el => {
  el.classList.add('reveal');
  revealObserver.observe(el);
});
document.querySelectorAll('.book-card').forEach(card => {
  card.classList.add('reveal');
  revealObserver.observe(card);
});
document.querySelectorAll('.stat-bar, .goal-section, .profile-header, .trending-card').forEach(el => {
  el.classList.add('reveal');
  revealObserver.observe(el);
});

/* ═══════════════════════════════════════════════════════════
   AUTH & PROFILE INTERACTIONS
   ═══════════════════════════════════════════════════════════ */

// ── PASSWORD SHOW/HIDE ──────────────────────────────────────
function togglePassword(fieldId, icon) {
  const field = document.getElementById(fieldId);
  if (!field) return;
  if (field.type === 'password') {
    field.type = 'text';
    icon.textContent = '🙈';
  } else {
    field.type = 'password';
    icon.textContent = '👁';
  }
}

// ── PASSWORD STRENGTH METER ─────────────────────────────────
const pwField = document.getElementById('password');
const pwFill  = document.getElementById('pw-fill');
const pwLabel = document.getElementById('pw-label');

if (pwField && pwFill && pwLabel) {
  pwField.addEventListener('input', () => {
    const val = pwField.value;
    let strength = 0;
    if (val.length >= 6)  strength++;
    if (val.length >= 10) strength++;
    if (/[A-Z]/.test(val)) strength++;
    if (/[0-9]/.test(val)) strength++;
    if (/[^A-Za-z0-9]/.test(val)) strength++;

    const levels = [
      { pct: '0%',   color: 'transparent', label: 'Enter a password' },
      { pct: '25%',  color: '#e74c3c',     label: 'Weak' },
      { pct: '50%',  color: '#e67e22',     label: 'Fair' },
      { pct: '75%',  color: '#f1c40f',     label: 'Good' },
      { pct: '90%',  color: '#2ecc71',     label: 'Strong' },
      { pct: '100%', color: '#27ae60',     label: '💪 Very Strong' },
    ];
    const lvl = levels[Math.min(strength, 5)];
    pwFill.style.width    = lvl.pct;
    pwFill.style.background = lvl.color;
    pwLabel.textContent   = lvl.label;
    pwLabel.style.color   = lvl.color === 'transparent' ? '' : lvl.color;
  });
}

// ── ANIMATED STAT COUNTERS ──────────────────────────────────
function animateCounters() {
  document.querySelectorAll('.counter').forEach(el => {
    const target = parseInt(el.dataset.target) || 0;
    if (target === 0) { el.textContent = '0'; return; }
    let current = 0;
    const step = Math.max(1, Math.floor(target / 40));
    const timer = setInterval(() => {
      current = Math.min(current + step, target);
      el.textContent = current;
      if (current >= target) clearInterval(timer);
    }, 30);
  });
}

// Run counters when profile stats come into view
const statsGrid = document.querySelector('.profile-stats-grid');
if (statsGrid) {
  const statsObserver = new IntersectionObserver(entries => {
    if (entries[0].isIntersecting) {
      animateCounters();
      statsObserver.disconnect();
    }
  }, { threshold: 0.3 });
  statsObserver.observe(statsGrid);
}

// ── PROFILE TAB SWITCHING ───────────────────────────────────
function switchTab(name, btn) {
  document.querySelectorAll('.ptab-content').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.ptab').forEach(el => el.classList.remove('active'));
  const content = document.getElementById('tab-' + name);
  if (content) content.classList.add('active');
  btn.classList.add('active');
}

// ── EDIT PROFILE PANEL TOGGLE ───────────────────────────────
function toggleEditPanel() {
  const panel = document.getElementById('edit-panel');
  if (!panel) return;
  panel.classList.toggle('open');
  panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

/* ═══════════════════════════════════════════════════════════
   PROFILE — Patterns + Interactive Effects
   ═══════════════════════════════════════════════════════════ */

// ── SMOOTH TAB SWITCH with fade ─────────────────────────────
function pfSwitchTab(name, btn) {
  // Fade out current
  const current = document.querySelector('.pf-content[style="display: block"], .pf-content.active, #pf-tab-reviews, #pf-tab-readlater');
  document.querySelectorAll('.pf-content').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(10px)';
    el.style.transition = 'opacity .2s ease, transform .2s ease';
    setTimeout(() => { el.style.display = 'none'; }, 200);
  });
  document.querySelectorAll('.pf-tab').forEach(el => el.classList.remove('active'));

  // Fade in new
  setTimeout(() => {
    const target = document.getElementById('pf-tab-' + name);
    if (target) {
      target.style.display = 'block';
      target.style.opacity = '0';
      target.style.transform = 'translateY(10px)';
      requestAnimationFrame(() => {
        target.style.transition = 'opacity .3s ease, transform .3s ease';
        target.style.opacity = '1';
        target.style.transform = 'translateY(0)';
      });
    }
  }, 220);
  btn.classList.add('active');
}

// ── EDIT PANEL TOGGLE ───────────────────────────────────────
function togglePfEdit() {
  const panel = document.getElementById('pf-edit-panel');
  if (!panel) return;
  panel.classList.toggle('open');
  if (panel.classList.contains('open')) {
    setTimeout(() => panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' }), 50);
  }
}

// ── STAT CARD MOUSE SPOTLIGHT ───────────────────────────────
document.querySelectorAll('.pf-stat-card').forEach(card => {
  card.addEventListener('mousemove', e => {
    const r  = card.getBoundingClientRect();
    const x  = ((e.clientX - r.left) / r.width  * 100).toFixed(1);
    const y  = ((e.clientY - r.top)  / r.height * 100).toFixed(1);
    card.style.background = `radial-gradient(circle at ${x}% ${y}%, rgba(196,134,43,.1) 0%, rgba(196,134,43,.04) 60%, transparent 100%)`;
  });
  card.addEventListener('mouseleave', () => {
    card.style.background = '';
  });
});

// ── AVATAR TILT on hover ────────────────────────────────────
const pfAvatar = document.querySelector('.pf-avatar-box');
if (pfAvatar) {
  pfAvatar.addEventListener('mousemove', e => {
    const r  = pfAvatar.getBoundingClientRect();
    const dx = (e.clientX - r.left  - r.width  / 2) / (r.width  / 2);
    const dy = (e.clientY - r.top   - r.height / 2) / (r.height / 2);
    pfAvatar.style.transform = `scale(1.06) perspective(400px) rotateX(${-dy * 12}deg) rotateY(${dx * 12}deg)`;
  });
  pfAvatar.addEventListener('mouseleave', () => {
    pfAvatar.style.transform = '';
  });
}

// ── REVIEW ROW — parallax cover on mouse ───────────────────
document.querySelectorAll('.pf-review-row').forEach(row => {
  const cover = row.querySelector('.pf-rr-cover img');
  if (!cover) return;
  row.addEventListener('mousemove', e => {
    const r  = row.getBoundingClientRect();
    const dy = (e.clientY - r.top - r.height / 2) / (r.height / 2);
    cover.style.transform = `scale(1.07) translateY(${dy * -4}px)`;
  });
  row.addEventListener('mouseleave', () => {
    cover.style.transform = '';
  });
});
