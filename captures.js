/* Camera chapter: sketchbook album modal. Code chapter: live GitHub contributions. Plain DOM, no dependencies. */
(() => {
  const USER = 'HamidKhan1001';
  const PAGES = [
    { id: 'nature', tab: 'Nature', title: 'Golden hours &amp; quiet places',
      svg: '<svg class="cp-svg" viewBox="0 0 110 80"><path d="M4 70 L34 24 L50 46 L68 14 L106 70 Z"/><path class="r" d="M80 10 a8 8 0 1 0 0.1 0"/><path d="M4 76 H106"/></svg>',
      text: ['I chase the hour when the sky cannot decide between orange and grey. Rivers that hold the sunset, orchards waiting for spring, a stone wall that leads somewhere nobody hurries.',
        'Nature never poses for you. You just show up, stay quiet and wait, and the light does the rest.'],
      note: 'best light = 20 min before dark',
      photos: [['nature-1.jpg', 'orchard sky', -2.2], ['nature-2.jpg', 'river gold', 1.8], ['nature-3.jpg', 'the walk home', -1.2]] },
    { id: 'vibe', tab: 'Vibe', title: 'Small moods, big feelings',
      svg: '<svg class="cp-svg" viewBox="0 0 110 80"><path d="M6 50 Q20 30 34 50 T62 50 T90 50 T108 44"/><path class="r" d="M55 10 l4 10 11 1 -8 7 3 11 -10 -6 -10 6 3 -11 -8 -7 11 -1 z"/><path d="M6 66 Q20 58 34 66 T62 66 T90 66"/></svg>',
      text: ['Not every frame needs a stage. A line in the water at dusk, friends with thumbs up, a folded napkin against a palm leaf and a stormy sky: the small moods people walk past.',
        'The vibe is the story a picture whispers. I keep the ones that make me feel something before I know why.'],
      note: 'feel first, explain later',
      photos: [['vibe-1.jpg', 'line in the water', 2], ['event-2.jpg', 'the good ones', -1.4], ['vibe-2.jpg', 'napkin &amp; palm', -2.4]] },
    { id: 'event', tab: 'Event', title: 'People at their best',
      svg: '<svg class="cp-svg" viewBox="0 0 110 80"><path d="M55 8 l6 16 17 1 -13 11 5 17 -15 -9 -15 9 5 -17 -13 -11 17 -1 z"/><path class="r" d="M8 66 q47 -16 94 0"/><path d="M14 74 q41 -10 82 0"/></svg>',
      text: ['Events are where I see people at their best. With a camera in hand I am the one at the edge of the room, waiting for the one honest second.',
        'I keep the memory so everyone else can live in the moment. From small gatherings to full halls.'],
      note: 'the crowd is the story',
      photos: [['event-3.jpg', 'full house', -1.4], ['event-1.jpg', 'between the sessions', 1.6]] },
  ];
  const $ = (s, r = document) => r.querySelector(s);
  const el = (h) => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstChild; };

  /* ---------- album modal ---------- */
  let modal = null, zoom = null, lastFocus = null;
  const buildModal = () => {
    modal = el(`<div class="cp-modal" role="dialog" aria-modal="true" aria-label="Photo album: I like to capture moments">
      <svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="cp-rough"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="3.2"/></filter></svg>
      <div class="cp-sheet"><button class="cp-x" type="button" aria-label="Close album">✕</button><div class="cp-scroll">
        <div class="cp-head"><h2 class="cp-title"><span>I like to capture moments</span></h2><p class="cp-sub">A little sketchbook of what I shoot. Pick a page.</p></div>
        <div class="cp-tabs" role="tablist">${PAGES.map((p, i) => `<button class="cp-tab" role="tab" type="button" data-i="${i}" aria-selected="${i === 0}">${p.tab}</button>`).join('')}</div>
        ${PAGES.map((p, i) => `<section class="cp-page${i === 0 ? ' on' : ''}" role="tabpanel" data-i="${i}">
          <div class="cp-copy"><h3>${p.title}</h3>${p.text.map(t => `<p>${t}</p>`).join('')}<span class="note">↳ ${p.note}</span></div>
          <div class="cp-grid">${p.photos.map(([src, cap, r], k) => `<figure class="cp-fig" style="--r:${r}deg;--i:${k};--t:${(k % 2 ? 5 : -5)}deg"><img src="assets/photos/${src}" alt="${cap.replace(/&amp;/g, 'and')}" loading="lazy" decoding="async"><figcaption>${cap}</figcaption></figure>`).join('')}</div>
        </section>`).join('')}
      </div></div></div>`);
    zoom = el('<div class="cp-zoom" aria-hidden="true"><figure><img alt=""><figcaption></figcaption></figure></div>');
    document.body.append(modal, zoom);
    modal.addEventListener('click', e => {
      if (e.target === modal || e.target.closest('.cp-x')) return close();
      const tab = e.target.closest('.cp-tab'); if (tab) return select(+tab.dataset.i);
      const fig = e.target.closest('.cp-fig'); if (fig) { const im = $('img', fig); $('img', zoom).src = im.src; $('img', zoom).alt = im.alt; $('figcaption', zoom).innerHTML = $('figcaption', fig).innerHTML; zoom.classList.add('on'); }
    });
    zoom.addEventListener('click', () => zoom.classList.remove('on'));
    modal.addEventListener('wheel', e => e.stopPropagation(), { passive: true });
  };
  const select = i => {
    modal.querySelectorAll('.cp-tab').forEach((t, k) => t.setAttribute('aria-selected', k === i));
    modal.querySelectorAll('.cp-page').forEach((p, k) => { p.classList.remove('on'); if (k === i) { void p.offsetWidth; p.classList.add('on'); } });
    $('.cp-scroll', modal).scrollTo({ top: 0, behavior: 'smooth' });
  };
  const open = () => { if (!modal) buildModal(); lastFocus = document.activeElement; select(0); requestAnimationFrame(() => { modal.classList.add('open'); $('.cp-x', modal).focus({ preventScroll: true }); }); };
  const close = () => { if (!modal) return; zoom.classList.remove('on'); modal.classList.remove('open'); if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true }); };
  addEventListener('keydown', e => {
    if (e.key !== 'Escape' || !modal) return;
    if (zoom.classList.contains('on')) { e.stopImmediatePropagation(); zoom.classList.remove('on'); }
    else if (modal.classList.contains('open')) { e.stopImmediatePropagation(); close(); }
  }, true);

  /* ---------- GitHub contributions ---------- */
  const level = n => (n === 0 ? 0 : n < 3 ? 1 : n < 6 ? 2 : n < 10 ? 3 : 4);
  const loadGH = async () => {
    try { const c = sessionStorage.getItem('mg-gh'); if (c) { const j = JSON.parse(c); if (Date.now() - j.t < 36e5) return j.d; } } catch (e) {}
    const r = await fetch(`https://github-contributions-api.jogruber.de/v4/${USER}?y=last`, { cache: 'no-store' });
    if (!r.ok) throw new Error('gh ' + r.status);
    const d = await r.json(); try { sessionStorage.setItem('mg-gh', JSON.stringify({ t: Date.now(), d })); } catch (e) {} return d;
  };
  const buildGH = (panel) => {
    panel.innerHTML = `<div class="gh-live"><i></i>LIVE FROM GITHUB / @${USER}</div>
      <div class="gh-big"><span class="gh-n">…</span><small>contributions in the last year</small></div>
      <p class="gh-text">Coding is a hobby I never switched off. Commits, pull requests and late-night fixes: this is my real activity, pulled live from GitHub.</p>
      <div class="gh-grid" aria-label="GitHub contribution calendar"></div>
      <div class="gh-stats"><span><strong class="gh-s1">–</strong>current streak (days)</span><span><strong class="gh-s2">–</strong>longest streak</span><span><strong class="gh-s3">–</strong>best day</span><a class="gh-link" href="https://github.com/${USER}" target="_blank" rel="noopener">github.com/${USER} ↗</a></div>`;
    loadGH().then(d => {
      let days = d.contributions || []; const narrow = innerWidth < 760;
      const weeks = narrow ? 20 : 53, startPad = days.length ? new Date(days[0].date + 'T00:00:00Z').getUTCDay() : 0;
      const total = (d.total && (d.total.lastYear ?? Object.values(d.total)[0])) ?? days.reduce((a, x) => a + x.count, 0);
      let best = 0, cur = 0, longest = 0, run = 0;
      days.forEach(x => { best = Math.max(best, x.count); if (x.count) { run++; longest = Math.max(longest, run); } else run = 0; });
      for (let i = days.length - 1; i >= 0; i--) { if (days[i].count) cur++; else if (i === days.length - 1) continue; else break; }
      let shown = days; if (narrow) shown = days.slice(-(weeks * 7 - 6));
      const pad = narrow ? (new Date(shown[0].date + 'T00:00:00Z').getUTCDay()) : startPad;
      const grid = $('.gh-grid', panel); let html = '';
      for (let i = 0; i < pad; i++) html += '<b style="visibility:hidden"></b>';
      shown.forEach((x, i) => { html += `<b class="l${x.level != null ? x.level : level(x.count)}" style="--d:${Math.min(1400, i * 4)}" title="${x.count} on ${x.date}"></b>`; });
      grid.innerHTML = html;
      const c = Math.max(6, Math.min(12, Math.floor((panel.clientWidth - 40 - 3 * (Math.ceil((shown.length + pad) / 7) - 1)) / Math.ceil((shown.length + pad) / 7))));
      grid.style.setProperty('--c', c + 'px');
      $('.gh-n', panel).textContent = Number(total).toLocaleString();
      $('.gh-s1', panel).textContent = cur; $('.gh-s2', panel).textContent = longest; $('.gh-s3', panel).textContent = best;
    }).catch(() => { $('.gh-n', panel).textContent = '—'; $('.gh-text', panel).style.display = 'block'; $('.gh-text', panel).textContent = 'Could not reach GitHub just now. Tap the link below to see my live activity.'; });
  };

  /* ---------- hook into the 3D overlay ---------- */
  const wire = (magic) => {
    const cap = $('.mg-cap', magic), scroller = $('.mg-scroll', magic);
    const cover = el(`<button class="cp-cover" type="button" aria-label="Open my photo album">
      <svg class="cp-doodle" viewBox="0 0 92 92" aria-hidden="true"><path d="M70 70 C40 78 14 58 18 30"/><path d="M8 38 L18 28 L30 38"/></svg>
      <img src="assets/photos/cover.jpg" alt="Me with my camera at an event" loading="lazy" decoding="async">
      <span class="cap">Me, shooting <em>open album ↗</em></span><span class="cp-hint" aria-hidden="true">tap to see what I capture</span></button>`);
    const gh = el('<aside class="gh-panel" aria-label="Live GitHub contributions"></aside>');
    magic.append(cover, gh); buildGH(gh);
    cover.addEventListener('click', open);
    [cover, gh].forEach(n => n.addEventListener('wheel', e => { scroller.scrollTop += e.deltaY; }, { passive: true }));
    const sync = () => {
      const on = cap.classList.contains('on'), n = ($('.n', cap).textContent || '');
      cover.classList.toggle('on', on && /^01 /.test(n)); gh.classList.toggle('on', on && /^02 /.test(n));
    };
    new MutationObserver(sync).observe(cap, { attributes: true, childList: true, subtree: true, characterData: true });
    new MutationObserver(() => { if (!magic.classList.contains('open')) close(); }).observe(magic, { attributes: true, attributeFilter: ['class'] });
    setInterval(sync, 150); // belt and braces: never leave a panel showing on the wrong chapter
    sync();
  };
  const t = setInterval(() => { const m = $('.magic'); if (m && $('.mg-cap', m)) { clearInterval(t); wire(m); } }, 250);
})();
