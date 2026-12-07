/* "What I think about you": a password-locked panel with categories + name search.
   Content is published only as AES-256-GCM ciphertext (assets/thoughts.enc.json); the key is derived in the browser
   from the password with PBKDF2. Wrong password = decryption fails. Even after unlocking, names are never listed:
   you pick a category, type your own name, and only matches appear. */
(() => {
  'use strict';
  const ENC_URL = 'assets/thoughts.enc.json?v=2';
  let panel, card, enc = null, data = null, state = { cat: 'all', q: '' };

  const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  async function decrypt(password) {
    if (!enc) enc = await fetch(ENC_URL).then(r => r.json());
    const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, ['deriveKey']);
    const key = await crypto.subtle.deriveKey({ name: 'PBKDF2', salt: unb64(enc.salt), iterations: enc.iter, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
    const pt = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(enc.iv) }, key, unb64(enc.ct));
    return JSON.parse(new TextDecoder().decode(pt));
  }
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const norm = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();

  const LOCK = '<svg viewBox="0 0 24 24" width="34" height="34" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="10.5" width="16" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/><circle cx="12" cy="15.5" r="1.2"/></svg>';
  const OPEN = '<svg viewBox="0 0 24 24" width="34" height="34" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="10.5" width="16" height="10" rx="2"/><path d="M8 10.5V7.5a4 4 0 0 1 7.5-2"/><circle cx="12" cy="15.5" r="1.2"/></svg>';

  function build() {
    panel = document.createElement('div');
    panel.className = 'th'; panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-modal', 'true'); panel.setAttribute('aria-label', 'What I think about you');
    panel.innerHTML = `<div class="th-bg"></div><div class="th-card"><button class="th-x" type="button" aria-label="Close">✕</button><div class="th-body"></div></div>`;
    document.body.appendChild(panel);
    card = panel.querySelector('.th-card');
    panel.querySelector('.th-x').addEventListener('click', close); panel.querySelector('.th-bg').addEventListener('click', close);
    lockView();
  }

  /* ---- view 1: the lock ---- */
  function lockView() {
    data = null;
    const body = panel.querySelector('.th-body');
    body.innerHTML = `
      <div class="th-lock" aria-hidden="true">${LOCK}</div>
      <div class="th-eyebrow">PREMIUM · PRIVATE</div>
      <h2 class="th-title">WHAT I THINK<br>ABOUT <em>YOU.</em></h2>
      <form class="th-form" autocomplete="off">
        <p class="th-sub">This is for the people in my life only. Enter the secret password to continue.</p>
        <div class="th-row"><input class="th-in" type="password" placeholder="secret password" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Secret password"><button class="th-go" type="submit">UNLOCK</button></div>
        <div class="th-msg" role="status" aria-live="polite"></div>
      </form>`;
    const form = body.querySelector('form'), input = body.querySelector('.th-in'), msg = body.querySelector('.th-msg');
    form.addEventListener('submit', async e => {
      e.preventDefault();
      const pw = input.value.trim(); if (!pw) return;
      const go = form.querySelector('.th-go'); go.disabled = true; msg.textContent = 'Unlocking…'; msg.className = 'th-msg';
      try { data = await decrypt(pw); state = { cat: 'all', q: '' }; searchView(); }
      catch (err) {
        card.classList.remove('shake'); void card.offsetWidth; card.classList.add('shake');
        msg.textContent = err && err.name === 'OperationError' ? 'Wrong password. Try again.' : 'Could not unlock right now. Check your connection.'; msg.className = 'th-msg bad';
        input.select();
      } finally { go.disabled = false; }
    });
    setTimeout(() => input.focus({ preventScroll: true }), 60);
  }

  /* ---- view 2: categories + search (no names shown until you search) ---- */
  function searchView() {
    const cats = [{ id: 'all', label: 'All' }].concat(data.categories || []);
    const body = panel.querySelector('.th-body');
    body.innerHTML = `
      <div class="th-lock ok" aria-hidden="true">${OPEN}</div>
      <div class="th-eyebrow">UNLOCKED ✦</div>
      <h2 class="th-title">FIND<br>YOUR <em>NAME.</em></h2>
      <p class="th-sub">${esc(data.intro || '')} Pick where we know each other, then type your name.</p>
      <div class="th-chips" role="group" aria-label="Category">${cats.map(c => `<button type="button" class="th-chip" data-cat="${esc(c.id)}" aria-pressed="${c.id === state.cat}">${esc(c.label)}</button>`).join('')}</div>
      <div class="th-search"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/></svg><input class="th-q" type="search" placeholder="type your name" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Search your name" value="${esc(state.q)}"></div>
      <div class="th-results" aria-live="polite"></div>`;
    const q = body.querySelector('.th-q'), res = body.querySelector('.th-results');
    const render = () => {
      const term = norm(state.q);
      if (term.length < 2) { res.innerHTML = '<p class="th-hint">Type at least 2 letters of your name.</p>'; return; }
      const hits = data.people.filter(p => (state.cat === 'all' || (p.cats || []).includes(state.cat)) && norm(p.name).startsWith(term));
      if (!hits.length) { res.innerHTML = '<p class="th-hint">No one found with that name here. Try another category, or check the spelling.</p>'; return; }
      res.innerHTML = hits.map((p, i) => `<button type="button" class="th-hit" data-name="${esc(p.name)}" style="--a:${esc(p.accent || '#E45B3B')};--i:${i}"><span class="th-av" aria-hidden="true">${esc(p.name[0])}</span><span class="th-hn">${esc(p.name)}</span><span class="th-arrow" aria-hidden="true">→</span></button>`).join('');
    };
    q.addEventListener('input', () => { state.q = q.value; render(); });
    body.querySelectorAll('.th-chip').forEach(b => b.addEventListener('click', () => { state.cat = b.dataset.cat; body.querySelectorAll('.th-chip').forEach(x => x.setAttribute('aria-pressed', x === b)); render(); }));
    res.addEventListener('click', e => { const h = e.target.closest('.th-hit'); if (h) cardView(data.people.find(p => p.name === h.dataset.name)); });
    render(); setTimeout(() => q.focus({ preventScroll: true }), 60);
  }

  /* ---- view 3: the person's card ---- */
  function cardView(p) {
    const body = panel.querySelector('.th-body');
    body.innerHTML = `
      <button class="th-back" type="button">← BACK TO SEARCH</button>
      <article class="th-big" style="--a:${esc(p.accent || '#E45B3B')}">
        <div class="th-av big" aria-hidden="true">${esc(p.name[0])}</div>
        <div class="th-eyebrow" style="color:var(--a)">WHAT I THINK ABOUT</div>
        <h2 class="th-name">${esc(p.name)}</h2>
        <div class="th-tag">${esc(p.tag)}</div>
        <p class="th-note">${esc(p.note)}</p>
      </article>`;
    body.querySelector('.th-back').addEventListener('click', searchView);
  }

  function open() { if (!panel) build(); panel.classList.add('on'); document.body.classList.add('mg-lock'); }
  function close() { if (!panel) return; panel.classList.remove('on'); if (!document.querySelector('.magic.open')) document.body.classList.remove('mg-lock'); if (data) { /* keep unlocked this visit, but reset to search */ state = { cat: 'all', q: '' }; searchView(); } }

  document.addEventListener('click', e => { const t = e.target.closest('[data-think]'); if (t) { e.preventDefault(); open(); } });
  addEventListener('keydown', e => { if (e.key === 'Escape' && panel && panel.classList.contains('on')) { e.stopPropagation(); close(); } }, true);
})();
