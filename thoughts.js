/* "What I think about you": exact-name search, no lists, no suggestions.
   Typing your exact name opens a short card (decrypted with a key made from the name itself).
   The "Premium" button on that card asks for a shared password to reveal the long version.
   Everything is AES-256-GCM ciphertext in assets/thoughts.enc.json; the people index is hashed, so no names are published. */
(() => {
  'use strict';
  const ENC_URL = 'assets/thoughts.enc.json?v=3';
  const CATS = [['all', 'All'], ['friends', 'Friends'], ['family', 'Family'], ['uni', 'Uni'], ['school', 'School'], ['college', 'College'], ['game', 'Game']];
  let panel, card, enc = null, pwKey = null, cat = 'all';

  const te = new TextEncoder(), td = new TextDecoder();
  const unb64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  const norm = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim().replace(/\s+/g, ' ');
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const load = async () => enc || (enc = await fetch(ENC_URL).then(r => r.json()));
  const derive = async (secret, salt, iterations) => crypto.subtle.deriveKey({ name: 'PBKDF2', salt: unb64(salt), iterations, hash: 'SHA-256' },
    await crypto.subtle.importKey('raw', te.encode(secret), 'PBKDF2', false, ['deriveKey']), { name: 'AES-GCM', length: 256 }, false, ['decrypt']);
  const open_ = async (key, o) => JSON.parse(td.decode(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(o.iv) }, key, unb64(o.ct))));

  async function lookup(name) {
    const e = await load(), n = norm(name); if (!n) return null;
    const id = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', te.encode(e.saltName + ':' + n)))).map(b => b.toString(16).padStart(2, '0')).join('');
    const entry = e.entries.find(x => x.id === id); if (!entry) return null;
    let basic; try { basic = await open_(await derive(n, e.saltName, e.iterName), entry.basic); } catch { return null; }
    if (cat !== 'all' && !(basic.cats || []).includes(cat)) return null;
    return { entry, basic };
  }

  function build() {
    panel = document.createElement('div');
    panel.className = 'th'; panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-modal', 'true'); panel.setAttribute('aria-label', 'What I think about you');
    panel.innerHTML = '<div class="th-bg"></div><div class="th-card"><button class="th-x" type="button" aria-label="Close">✕</button><div class="th-body"></div></div>';
    document.body.appendChild(panel);
    card = panel.querySelector('.th-card');
    panel.querySelector('.th-x').addEventListener('click', close); panel.querySelector('.th-bg').addEventListener('click', close);
    searchView();
  }
  const shake = () => { card.classList.remove('shake'); void card.offsetWidth; card.classList.add('shake'); };

  /* ---- search: nothing is listed or suggested ---- */
  function searchView() {
    const body = panel.querySelector('.th-body');
    body.innerHTML = `
      <div class="th-eyebrow">✦ HAMID NAEEM KHAN</div>
      <h2 class="th-title">WHAT I THINK<br>ABOUT <em>YOU.</em></h2>
      <p class="th-sub">Choose where we know each other, then type your name exactly as I know it.</p>
      <div class="th-chips" role="group" aria-label="Category">${CATS.map(([id, l]) => `<button type="button" class="th-chip" data-cat="${id}" aria-pressed="${id === cat}">${l}</button>`).join('')}</div>
      <form class="th-form" autocomplete="off">
        <div class="th-row"><input class="th-in" type="text" placeholder="your name" autocomplete="off" autocapitalize="words" spellcheck="false" aria-label="Your name"><button class="th-go" type="submit">SEARCH</button></div>
        <div class="th-msg" role="status" aria-live="polite"></div>
      </form>`;
    const form = body.querySelector('form'), input = body.querySelector('.th-in'), msg = body.querySelector('.th-msg');
    body.querySelectorAll('.th-chip').forEach(b => b.addEventListener('click', () => { cat = b.dataset.cat; body.querySelectorAll('.th-chip').forEach(x => x.setAttribute('aria-pressed', x === b)); }));
    form.addEventListener('submit', async e => {
      e.preventDefault(); const v = input.value; if (!norm(v)) return;
      const go = form.querySelector('.th-go'); go.disabled = true; msg.className = 'th-msg'; msg.textContent = 'Searching…';
      try { const r = await lookup(v); if (r) cardView(r); else { shake(); msg.className = 'th-msg bad'; msg.textContent = 'No match. Check the spelling, or try another category.'; input.select(); } }
      catch { msg.className = 'th-msg bad'; msg.textContent = 'Could not search right now. Check your connection.'; }
      finally { go.disabled = false; }
    });
    setTimeout(() => input.focus({ preventScroll: true }), 60);
  }

  /* ---- the short card + Premium button ---- */
  function cardView(r) {
    const b = r.basic, body = panel.querySelector('.th-body');
    body.innerHTML = `
      <button class="th-back" type="button">← BACK TO SEARCH</button>
      <article class="th-big" style="--a:${esc(b.accent || '#E45B3B')}">
        <div class="th-av big" aria-hidden="true">${esc(b.name[0])}</div>
        <div class="th-eyebrow" style="color:var(--a)">WHAT I THINK ABOUT</div>
        <h2 class="th-name">${esc(b.name)}</h2>
        <div class="th-tag">${esc(b.tag)}</div>
        <p class="th-note">${esc(b.note)}</p>
        <div class="th-more"><button class="th-prem" type="button">Premium</button></div>
      </article>`;
    body.querySelector('.th-back').addEventListener('click', searchView);
    const more = body.querySelector('.th-more');
    const reveal = async () => { const d = await open_(pwKey, r.entry.detail); more.innerHTML = `<div class="th-detail"><div class="th-eyebrow" style="color:var(--a)">IN DETAIL</div><p>${esc(d.detail)}</p></div>`; };
    const ask = () => {
      more.innerHTML = `<form class="th-form th-pw" autocomplete="off"><p class="th-sub">Enter the password to read the full details.</p><div class="th-row"><input class="th-in" type="password" placeholder="password" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Password"><button class="th-go" type="submit">UNLOCK</button></div><div class="th-msg" role="status" aria-live="polite"></div></form>`;
      const f = more.querySelector('form'), i = more.querySelector('.th-in'), m = more.querySelector('.th-msg');
      f.addEventListener('submit', async e => {
        e.preventDefault(); if (!i.value.trim()) return;
        const go = f.querySelector('.th-go'); go.disabled = true; m.className = 'th-msg'; m.textContent = 'Unlocking…';
        try { const e2 = await load(); pwKey = await derive(i.value.trim(), e2.saltPw, e2.iterPw); await reveal(); }
        catch (err) { pwKey = null; shake(); m.className = 'th-msg bad'; m.textContent = err && err.name === 'OperationError' ? 'Wrong password. Try again.' : 'Could not unlock right now. Check your connection.'; i.select(); }
        finally { go.disabled = false; }
      });
      i.focus({ preventScroll: true });
    };
    more.querySelector('.th-prem').addEventListener('click', async () => { if (pwKey) { try { await reveal(); return; } catch { pwKey = null; } } ask(); });
  }

  function open() { if (!panel) build(); panel.classList.add('on'); document.body.classList.add('mg-lock'); }
  function close() { if (!panel) return; panel.classList.remove('on'); pwKey = null; cat = 'all'; searchView(); if (!document.querySelector('.magic.open')) document.body.classList.remove('mg-lock'); }

  document.addEventListener('click', e => { const t = e.target.closest('[data-think]'); if (t) { e.preventDefault(); open(); } });
  addEventListener('keydown', e => { if (e.key === 'Escape' && panel && panel.classList.contains('on')) { e.stopPropagation(); close(); } }, true);
})();
