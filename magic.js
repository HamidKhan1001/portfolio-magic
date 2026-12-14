/* "See the magic I can do" — scroll-driven 3D journey (Three.js, lazy-loaded on click).
   Scenes: camera / code / sports / movies (Batman). All models are procedural low-poly. */
(() => {
  'use strict';
  const PORTFOLIO_URL = 'https://hamidnaeemkhan.tech/';
  const THREE_URL = 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js';
  const btn = document.getElementById('magicBtn');
  if (!btn) return;
  // warm the cache while the visitor is still on the splash, so Enter feels instant (skipped on data saver / slow links)
  const conn = navigator.connection || {};
  if (!conn.saveData && !/2g/.test(conn.effectiveType || '')) {
    const warm = () => ['camera', 'laptop', 'football', 'cricket', 'pool', 'gaming', 'nature', 'earth', 'emblem', 'bat'].forEach(n => { fetch(`assets/models/${n}.json?v=6`, { priority: 'low' }).catch(() => {}); fetch(`assets/models/${n}.bin?v=6`, { priority: 'low' }).catch(() => {}); });
    (window.requestIdleCallback || (f => setTimeout(f, 1800)))(warm, { timeout: 4000 });
  }

  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const CHAPTERS = [
    { t: 0.0714, n: '01 / HOBBY', h: 'I LIKE TO CAPTURE MOMENTS.', p: 'Photography is how I slow time down: golden hours, quiet vibes and people at their best. Open the album and have a look.' },
    { t: 0.2143, n: '02 / HOBBY', h: 'I LIKE TO BUILD.', p: 'Coding started as a hobby and never stopped. Go, Python, Kubernetes, a keyboard and a late night. My GitHub shows it live.' },
    { t: 0.3571, n: '03 / HOBBY', h: 'I LIKE TO PLAY.', p: 'Football and cricket with friends. Teamwork, timing and the joy of just showing up for a match.' },
    { t: 0.5, n: '04 / HOBBY', h: 'I LIKE TO GAME.', p: '8 Ball Pool, snooker and PUBG. Childhood evenings and long teenage nights, same love of a friendly fight. One clean break, one chicken dinner.' },
    { t: 0.6429, n: '05 / HOBBY', h: 'I LIKE TO WANDER.', p: 'Mountains, trails and campfire nights. I feel most myself out in nature.' },
    { t: 0.7857, n: '06 / HOBBY', h: 'I LIKE TO GIVE BACK.', p: 'Social work and helping the environment. Leave every place better than you found it.' },
    { t: 0.9286, n: '07 / HOBBY', h: 'I LIKE THE NIGHT.', p: 'Movies are my escape, and the bat-signal is the best opening scene there is.' },
  ];


  let started = false, api = null;

  function buildDOM() {
    const el = document.createElement('div');
    el.className = 'magic';
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-modal', 'true');
    el.setAttribute('aria-label', 'Interactive 3D journey');
    el.innerHTML = `
      <canvas class="mg-gl" aria-hidden="true"></canvas>
      <div class="mg-vig"></div><div class="mg-flash"></div>
      <div class="mg-scroll"><div class="mg-spacer"></div></div>
      <div class="mg-ui">
        <div class="mg-top"><span><b>HAMID NAEEM KHAN</b><i> — THE MAGICIAN OF COMPUTERS</i></span><div class="mg-top-r"><button class="mg-pill" type="button" data-think><span class="long">WHAT I THINK ABOUT YOU</span><span class="short">ABOUT YOU</span></button><button class="mg-close" type="button">BACK ✕ ESC</button></div></div>
        <div class="mg-cap"><div class="n"></div><h3></h3><p></p></div>
        <div class="mg-end"><h3>SEE YOU IN<br>THE NEXT COMMIT.</h3><div class="mg-actions"><button class="mg-pill mg-think" type="button" data-think>WHAT I THINK ABOUT YOU</button><button class="mg-close mg-back" type="button">BACK TO PORTFOLIO ↩</button></div></div>
        <div class="mg-hint">SCROLL ↓</div>
        <div class="mg-bar"></div>
      </div>
      <div class="mg-msg"></div>`;
    document.body.appendChild(el);
    return el;
  }

  async function init() {
    const root = buildDOM();
    const $ = s => root.querySelector(s);
    const msg = $('.mg-msg');
    const fail = t => { msg.style.display = 'flex'; msg.innerHTML = t + '<br><br><button class="mg-close" style="pointer-events:auto">CLOSE</button>'; };
    let THREE, RoomEnvironment;
    try {
      if (!document.querySelector('script[type=importmap]')) { const im = document.createElement('script'); im.type = 'importmap'; im.textContent = JSON.stringify({ imports: { three: THREE_URL } }); document.head.appendChild(im); }
      THREE = await import(THREE_URL);
      ({ RoomEnvironment } = await import('https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/environments/RoomEnvironment.js'));
    } catch (e) { fail('Could not load the 3D engine. Check your connection and try again.'); return mkApi(root, null); }
    const canvas = $('.mg-gl');
    let renderer;
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: innerWidth >= 760 && devicePixelRatio < 2.5, powerPreference: 'high-performance' }); }
    catch (e) { fail('Your browser does not support WebGL, so the 3D show cannot run.'); return mkApi(root, null); }

    const mobile = innerWidth < 760;
    const maxPR = Math.min(devicePixelRatio, mobile ? 1.5 : 1.75); let curPR = maxPR; renderer.setPixelRatio(curPR);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.0;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x05060a);
    scene.fog = new THREE.FogExp2(0x05060a, 0.013);
    const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 400);
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), .04).texture;

    /* ---------- Blender model loader (tools/build_models.py -> assets/models/*.json + .bin) ---------- */
    const texLoader = new THREE.TextureLoader();
    const loadModel = async name => {
      const [meta, buf] = await Promise.all([fetch(`assets/models/${name}.json?v=6`).then(r => r.json()), fetch(`assets/models/${name}.bin?v=6`).then(r => r.arrayBuffer())]);
      const c = meta.counts; let off = 0;
      const take = (T, n) => { const a = new T(buf, off, n); off += n * 4; return a; };
      const pos = take(Float32Array, c.pos), nor = take(Float32Array, c.nor), uv = take(Float32Array, c.uv), idx = take(Uint32Array, c.idx);
      const A = { position: new THREE.BufferAttribute(pos, 3), normal: new THREE.BufferAttribute(nor, 3), uv: new THREE.BufferAttribute(uv, 2) };
      const mats = {};
      for (const [k, m] of Object.entries(meta.materials)) {
        const mm = new THREE.MeshPhysicalMaterial({ color: new THREE.Color().setRGB(...m.color, THREE.LinearSRGBColorSpace), metalness: m.metal, roughness: m.rough, clearcoat: m.coat, clearcoatRoughness: m.coatRough, ior: m.ior, envMapIntensity: .5 });
        if (m.emitS > 0) { mm.emissive = new THREE.Color().setRGB(...m.emit, THREE.LinearSRGBColorSpace); mm.emissiveIntensity = Math.min(m.emitS, 3); }
        if (m.map) { const t = texLoader.load(`assets/models/${m.map}`); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; mm.map = t; mm.color.set(0xffffff); }
        mm.name = k; mats[k] = mm;
      }
      const group = new THREE.Group(), byName = {};
      for (const p of meta.parts) {
        const g = new THREE.BufferGeometry(); g.setAttribute('position', A.position); g.setAttribute('normal', A.normal); g.setAttribute('uv', A.uv);
        g.setIndex(new THREE.BufferAttribute(idx.subarray(p.start, p.start + p.count), 1));
        const mesh = new THREE.Mesh(g, mats[p.material] || new THREE.MeshStandardMaterial()); mesh.name = p.name; mesh.userData.pivot = p.pivot;
        g.computeBoundingSphere();
        byName[p.name] = mesh; group.add(mesh);
      }
      return { group, parts: byName, mats };
    };
    const MODELS = {};
    await Promise.all(['camera', 'laptop', 'football', 'cricket', 'pool', 'gaming', 'nature', 'earth', 'emblem', 'bat'].map(async n => { MODELS[n] = await loadModel(n); }));
    const sub = (m, test) => { const g = new THREE.Group(); m.group.children.filter(c => test(c.name)).forEach(c => g.add(c)); return g; };
    const V = (x, y, z) => new THREE.Vector3(x, y, z);
    const clock = new THREE.Clock();

    /* ---------- helpers ---------- */
    const std = (color, o = {}) => new THREE.MeshStandardMaterial(Object.assign({ color, roughness: .45, metalness: .25, flatShading: true }, o));
    const mesh = (geo, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); return m; };
    const canvasTex = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
    const textSprite = (txt, color = '#E45B3B', size = 1.4) => {
      const t = canvasTex(256, 256, (g, w, h) => { g.font = '700 150px "IBM Plex Mono",monospace'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = color; g.shadowBlur = 24; g.fillStyle = color; g.fillText(txt, w / 2, h / 2); });
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
      s.scale.set(size, size, 1); return s;
    };

    /* Lights are the biggest cost in this scene (every extra PointLight is evaluated for every pixel of every model).
       So stations only describe their lights (specs) and a pool of 4 real lights follows the camera to the nearest station. */
    const specs = [];
    const pl = (c, i, d, dec, x, y, z) => { const o = new THREE.Object3D(); o.color = new THREE.Color(c); o.intensity = i; o.distance = d; o.decay = dec; o.position.set(x, y, z); specs.push(o); return o; };
    const SLOTS = 4, slots = [];
    for (let i = 0; i < SLOTS; i++) { const l = new THREE.PointLight(0xffffff, 0, 40, 1.7); scene.add(l); slots.push(l); }
    const topOf = o => { while (o.parent && o.parent !== scene) o = o.parent; return o; };
    let activeSt = null; const wp = new THREE.Vector3();
    const updateLights = (dt, camPos) => {
      let best = null, bd = 1e9, curD = 1e9;
      specs.forEach(sp => { const st = topOf(sp); if (st.parent !== scene) return; const d = camPos.distanceTo(st.position); if (st === activeSt) curD = d; if (d < bd) { bd = d; best = st; } });
      if (!activeSt || bd < curD * .8) activeSt = best;
      const mine = specs.filter(sp => topOf(sp) === activeSt), k = 1 - Math.pow(.0005, dt);
      slots.forEach((l, i) => { const sp = mine[i];
        if (!sp) { l.intensity += (0 - l.intensity) * k; return; }
        sp.getWorldPosition(wp); l.position.lerp(wp, k); l.color.lerp(sp.color, k); l.distance = sp.distance; l.decay = sp.decay; l.intensity += (sp.intensity - l.intensity) * k; });
    };
    /* ---------- lights ---------- */
    scene.add(new THREE.HemisphereLight(0x6a7aa8, 0x120a0a, .55));
    const key = new THREE.DirectionalLight(0xffffff, .8); key.position.set(6, 12, 10); scene.add(key);

    /* ---------- dust field along whole path ---------- */
    {
      const n = mobile ? 700 : 1800, pos = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) { pos[i * 3] = (Math.random() - .5) * 90; pos[i * 3 + 1] = (Math.random() - .3) * 40; pos[i * 3 + 2] = 20 - Math.random() * 190; }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      scene.add(new THREE.Points(g, new THREE.PointsMaterial({ color: 0xE45B3B, size: .09, transparent: true, opacity: .6, depthWrite: false, blending: THREE.AdditiveBlending })));
    }

    /* ---------- floor grid (ties the stations together) ---------- */
    const grid = new THREE.GridHelper(260, 26, 0xE45B3B, 0x2a1a1a); grid.position.set(0, -6, -70);
    grid.material.transparent = true; grid.material.opacity = .16; scene.add(grid);

    const animators = []; // (t, dt, p) => void

    /* =========================================================
       STATION A — CAMERA  (origin)
       ========================================================= */
    const A = new THREE.Group(); scene.add(A);
    const flashLight = pl(0xffffff, 0, 40, 1.6, 0, 3, 6); A.add(flashLight);
    A.add(pl(0xE45B3B, 90, 34, 1.7, -6, 3, 4));
    A.add(pl(0x4a7bff, 60, 34, 1.7, 6, 2, -3));
    const cam = new THREE.Group(); cam.add(MODELS.camera.group); MODELS.camera.group.scale.setScalar(27); MODELS.camera.group.position.y = -.2; A.add(cam);
    const flashGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: canvasTex(128, 128, (g, w, h) => { const r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, '#fff'); r.addColorStop(.3, 'rgba(255,240,220,.7)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 128, 128); }), transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    flashGlow.position.set(0, 2.6, .6); flashGlow.scale.set(4, 4, 1); cam.add(flashGlow);
    const orbitR = (o, pad) => { o.updateWorldMatrix(true, true); const sz = new THREE.Box3().setFromObject(o).getSize(new THREE.Vector3()); return Math.max(sz.x, sz.z) / 2 + pad; };
    const camR = Math.min(9, orbitR(cam, 0));
    // polaroids
    const polas = new THREE.Group(); A.add(polas);
    const palettes = [['#E45B3B', '#2a1a40'], ['#3b8be4', '#0a1030'], ['#e4c13b', '#301a0a'], ['#3be4a0', '#0a2a20'], ['#d03be4', '#1a0a30'], ['#e43b6a', '#10202a']];
    for (let i = 0; i < 9; i++) {
      const p = palettes[i % palettes.length];
      const tex = canvasTex(256, 300, (g, w, h) => {
        g.fillStyle = '#f2efe8'; g.fillRect(0, 0, w, h);
        const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, p[0]); gr.addColorStop(1, p[1]); g.fillStyle = gr; g.fillRect(16, 16, w - 32, w - 32);
        g.fillStyle = 'rgba(255,255,255,.25)'; g.beginPath(); g.arc(w * .65, w * .38, 34, 0, 7); g.fill();
        g.fillStyle = 'rgba(0,0,0,.35)'; g.beginPath(); g.moveTo(16, w - 16); g.lineTo(w * .4, w * .5); g.lineTo(w * .7, w - 16); g.fill();
      });
      const m = mesh(new THREE.PlaneGeometry(1.5, 1.8), new THREE.MeshBasicMaterial({ map: tex, side: THREE.DoubleSide }));
      m.userData = { a: i / 9 * Math.PI * 2, r: camR + 1.4 + (i % 3) * .9, y: -1.2 + (i % 4) * 1.1, s: .2 + (i % 3) * .06 };
      polas.add(m);
    }
    let lastFlash = 0, flashAmt = 0;
    const flashEl = $('.mg-flash');
    animators.push((t, dt, p) => {
      if (p > .22) return;
      cam.rotation.y = Math.sin(t * .5) * .3 + p * 1.2; cam.position.y = Math.sin(t * .9) * .15;
      polas.children.forEach(m => { const u = m.userData; const a = u.a + t * u.s; m.position.set(Math.cos(a) * u.r, u.y + Math.sin(t + u.a) * .25, Math.sin(a) * u.r); m.lookAt(0, m.position.y, 0); });
      const near = p < .11;
      if (near && t - lastFlash > 1.7) { lastFlash = t; flashAmt = 1; }
      flashAmt *= Math.pow(.0009, dt);
      flashLight.intensity = flashAmt * 260;
      flashGlow.material.opacity = flashAmt;
      flashEl.style.opacity = near ? Math.max(0, flashAmt - .35) * .55 : 0;
    });

    /* =========================================================
       STATION B — CODE  (14, 2, -18)
       ========================================================= */
    const B = new THREE.Group(); B.position.set(14, 2, -18); B.rotation.y = -.3; scene.add(B);
    B.add(pl(0x3be4a0, 90, 36, 1.7, 0, 3, 6));
    B.add(pl(0xE45B3B, 40, 30, 1.7, -5, 1, 4));
    const lap = new THREE.Group(); lap.add(MODELS.laptop.group); MODELS.laptop.group.scale.setScalar(21); MODELS.laptop.group.position.y = -2.3; B.add(lap);
    const codeLines = ['func main() {', '  ctx := context.Background()', '  db := openeverest.Connect(ctx)', '  defer db.Close()', '  for _, pr := range merged {', '    ship(pr) // 3 merged ✓', '  }', '}', '', 'def community(self):', '    return build_in_public()', '', '$ kubectl apply -f dream.yaml', 'deployment.apps/hamid created', '> leetcode.solve(350)', 'while True: learn(); build()', 'git commit -m "after the commit"', 'git push origin main  # magic'];
    const cc = document.createElement('canvas'); cc.width = 720; cc.height = 460; const cg = cc.getContext('2d');
    const codeTex = new THREE.CanvasTexture(cc); codeTex.colorSpace = THREE.SRGBColorSpace; codeTex.generateMipmaps = false; codeTex.minFilter = THREE.LinearFilter; codeTex.anisotropy = 1;
    const scrMesh = MODELS.laptop.parts.screen;
    scrMesh.material = new THREE.MeshBasicMaterial({ map: codeTex, side: THREE.DoubleSide });
    let frame = 0;
    const drawCode = t => {
      cg.fillStyle = '#07100d'; cg.fillRect(0, 0, 720, 460);
      cg.fillStyle = '#10201b'; cg.fillRect(0, 0, 720, 34);
      ['#e45b3b', '#e4c13b', '#3be4a0'].forEach((c, i) => { cg.fillStyle = c; cg.beginPath(); cg.arc(20 + i * 22, 17, 7, 0, 7); cg.fill(); });
      cg.fillStyle = '#6b7a74'; cg.font = '15px "IBM Plex Mono",monospace'; cg.fillText('hamid@portfolio ~ main', 96, 22);
      cg.font = '21px "IBM Plex Mono",monospace'; cg.textBaseline = 'top';
      const off = (t * 1.6) % codeLines.length;
      for (let i = 0; i < 14; i++) {
        const idx = (Math.floor(off) + i) % codeLines.length, ln = codeLines[idx], y = 50 + i * 29 - (off % 1) * 29;
        cg.fillStyle = ln.startsWith('$') || ln.startsWith('>') ? '#3be4a0' : /func|def|for|while|defer/.test(ln) ? '#E45B3B' : ln.includes('//') || ln.includes('#') ? '#6b7a74' : '#cfe8dc';
        cg.fillText(ln, 24, y);
      }
      if (Math.floor(t * 2) % 2) { cg.fillStyle = '#3be4a0'; cg.fillRect(640, 420, 13, 22); }
      codeTex.needsUpdate = true;
    };
    drawCode(0);
    const lapR = Math.min(10, orbitR(lap, 0));
    const tokens = new THREE.Group(); B.add(tokens);
    ['{ }', '</>', ';', '=>', '[]', 'git', '&&', '0x', 'go', '()', '#!', '//'].forEach((s, i) => {
      const sp = textSprite(s, i % 3 ? '#3be4a0' : '#E45B3B', 1.05); sp.material.opacity = .75;
      sp.userData = { a: i / 12 * Math.PI * 2, r: lapR + 1.2 + (i % 3) * 1.1, y: -1.5 + (i % 5) * 1.2, s: .12 + (i % 4) * .03 };
      tokens.add(sp);
    });
    animators.push((t, dt, p) => {
      if (Math.abs(p - .2143) < .1 && (frame++ % 3) === 0) drawCode(t);
      lap.position.y = Math.sin(t * .8) * .2; lap.rotation.y = Math.sin(t * .4) * .12;
      tokens.children.forEach(s => { const u = s.userData, a = u.a + t * u.s; s.position.set(Math.cos(a) * u.r, u.y + Math.sin(t * 1.2 + u.a) * .4, Math.sin(a) * u.r - 1); });
    });

    /* =========================================================
       STATION C — SPORTS  (-14, -1, -38)
       ========================================================= */
    const C = new THREE.Group(); C.position.set(-14, -1, -38); scene.add(C);
    C.add(pl(0x3b8be4, 110, 40, 1.7, 0, 5, 5));
    C.add(pl(0xE45B3B, 70, 30, 1.7, -5, 1, 3));
    const ball = new THREE.Group(); ball.add(MODELS.football.group); MODELS.football.group.scale.setScalar(23); C.add(ball);
    const cricket = new THREE.Group(); const cb = sub(MODELS.cricket, n => n.startsWith('ball')); cb.scale.setScalar(34); cricket.add(cb); C.add(cricket);
    const bat = new THREE.Group(); const bt = sub(MODELS.cricket, n => n.startsWith('bat')); bt.scale.setScalar(6.4); bt.position.y = -1.3; bat.add(bt); C.add(bat);
    const rings = [];
    for (let i = 0; i < 3; i++) { const r = mesh(new THREE.TorusGeometry(4.6 + i * 1.3, .018, 6, 96), new THREE.MeshBasicMaterial({ color: i % 2 ? 0x3b8be4 : 0xE45B3B, transparent: true, opacity: .5 })); r.rotation.set(1.2 + i * .4, i * .6, 0); C.add(r); rings.push(r); }
    C.add(mesh(new THREE.CylinderGeometry(7.5, 7.5, .15, 64), std(0x0f3a22, { roughness: .9, metalness: 0, flatShading: false }), 0, -4.6, 0));
    animators.push((t, dt, p) => {
      if (Math.abs(p - .3571) > .13) return;
      const bounce = Math.abs(Math.sin(t * 1.7));
      ball.position.set(0, -2.4 + bounce * 3.8, 0); ball.rotation.set(t * .9, t * .7, 0);
      const a = t * .9; cricket.position.set(Math.cos(a) * 5.6, 1.5 + Math.sin(t * 1.8) * 1.2, Math.sin(a) * 5.6); cricket.rotation.set(t * 2, t * 1.4, 0);
      bat.position.set(-4.4, Math.sin(t * 1.1) * .4, 2.6); bat.rotation.set(0, .5, Math.sin(t * 2.2) * .9 - .3);
      rings.forEach((r, i) => { r.rotation.z = t * (.3 + i * .15); });
    });

    /* =========================================================
       STATION P — POOL / SNOOKER  (13, -1, -58)
       ========================================================= */
    const P = new THREE.Group(); P.position.set(13, -1, -58); scene.add(P);
    P.add(pl(0xffe0a8, 190, 40, 1.5, 0, 9, 3)); P.add(pl(0x20c070, 50, 30, 1.7, -6, 2, 5)); P.add(pl(0xE45B3B, 40, 30, 1.7, 7, 3, -3));
    const poolG = new THREE.Group(); poolG.add(MODELS.pool.group); MODELS.pool.group.scale.setScalar(3.5); poolG.rotation.y = -.35; P.add(poolG);
    const pm = MODELS.pool.parts;
    const cueParts = Object.values(pm).filter(m => m.name.startsWith('cue_'));
    const rackFrame = pm.rack_frame;
    const BR = .0286, BX = .71, BZ = .33;
    const pockets = [[-.75, -.37], [-.75, .37], [.75, -.37], [.75, .37], [0, -.375], [0, .375]].map(([x, z], i) => ({ x, z, r: i < 4 ? .062 : .05 }));
    // each ball: pivot group so it can roll in place
    const balls = Object.values(pm).filter(m => /^ball_(\d+|cue)$/.test(m.name)).map(m => {
      const pv = m.userData.pivot, g = new THREE.Group(); g.position.set(pv[0], pv[1], pv[2]); m.position.set(-pv[0], -pv[1], -pv[2]);
      MODELS.pool.group.add(g); g.add(m);
      return { g, name: m.name, x0: pv[0], z0: pv[2], y0: pv[1], x: 0, z: 0, vx: 0, vz: 0, out: false, drop: 0 };
    });
    const cueB = balls.find(b => b.name === 'ball_cue');
    const resetPool = () => { balls.forEach(b => { b.x = b.x0; b.z = b.z0; b.vx = b.vz = 0; b.out = false; b.drop = 0; b.g.visible = true; b.g.position.set(b.x0, b.y0, b.z0); b.g.quaternion.identity(); }); };
    resetPool();
    const strike = () => { cueB.vx = 3.6; cueB.vz = .015; };
    const stepPool = h => {
      for (const b of balls) {
        if (b.out) continue;
        b.x += b.vx * h; b.z += b.vz * h;
        const sp = Math.hypot(b.vx, b.vz);
        if (sp > 0) { const ns = Math.max(0, sp - .42 * h); b.vx *= ns / sp; b.vz *= ns / sp; if (ns < .004) b.vx = b.vz = 0; }
        for (const p of pockets) if (Math.hypot(b.x - p.x, b.z - p.z) < p.r) { b.out = true; b.px = p.x; b.pz = p.z; b.vx = b.vz = 0; break; }
        if (b.out) continue;
        if (b.x > BX) { b.x = BX; b.vx = -Math.abs(b.vx) * .78; } else if (b.x < -BX) { b.x = -BX; b.vx = Math.abs(b.vx) * .78; }
        if (b.z > BZ) { b.z = BZ; b.vz = -Math.abs(b.vz) * .78; } else if (b.z < -BZ) { b.z = -BZ; b.vz = Math.abs(b.vz) * .78; }
      }
      for (let i = 0; i < balls.length; i++) for (let j = i + 1; j < balls.length; j++) {
        const a = balls[i], c = balls[j]; if (a.out || c.out) continue;
        const dx = c.x - a.x, dz = c.z - a.z, d = Math.hypot(dx, dz);
        if (d < 2 * BR && d > 1e-6) {
          const nx = dx / d, nz = dz / d, ov = 2 * BR - d;
          a.x -= nx * ov / 2; a.z -= nz * ov / 2; c.x += nx * ov / 2; c.z += nz * ov / 2;
          const rv = (c.vx - a.vx) * nx + (c.vz - a.vz) * nz;
          if (rv < 0) { const imp = -(1 + .96) * rv / 2; a.vx -= imp * nx; a.vz -= imp * nz; c.vx += imp * nx; c.vz += imp * nz; }
        }
      }
    };
    const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
    const CYC = 11, T_HIT = 3.2; let lastU = -1, simT = 0; const qa = new THREE.Quaternion(), ax = new THREE.Vector3();
    animators.push((t, dt, p) => {
      if (Math.abs(p - .5) > .1) return;
      const u = t % CYC;
      if (u < lastU) { resetPool(); simT = 0; }
      if (lastU < T_HIT && u >= T_HIT) strike();
      lastU = u;
      // rack lifts away first
      const lift = ss(.3, 1.6, u); rackFrame.visible = u < 1.8 || u > CYC - .01 ? true : false; if (u >= 1.6) rackFrame.visible = false;
      rackFrame.position.set(lift * .08, lift * .18, 0); rackFrame.rotation.z = lift * .15;
      if (u < .3) rackFrame.visible = true;
      // cue: rest -> draw back -> thrust -> follow through -> withdraw
      let pull;
      if (u < 1.8) pull = .04 * ss(.2, 1.8, u);
      else if (u < T_HIT - .35) pull = .04 + .2 * ss(1.8, T_HIT - .35, u) + Math.sin(t * 6) * .003;
      else if (u < T_HIT) pull = .24 - .27 * ss(T_HIT - .35, T_HIT, u) * ss(T_HIT - .35, T_HIT, u);
      else if (u < T_HIT + 1.5) pull = -.03 - .0 * ss(T_HIT, T_HIT + .2, u);
      else pull = -.03 + .35 * ss(T_HIT + 1.5, T_HIT + 3, u);
      const cd = new THREE.Vector3(-Math.cos(.14), Math.sin(.14), 0);
      cueParts.forEach(m => m.position.copy(cd).multiplyScalar(pull));
      // physics
      if (u >= T_HIT) { simT += Math.min(dt, .05); let n = Math.ceil(Math.min(dt, .05) / (1 / 300)); for (let k = 0; k < n; k++) stepPool(Math.min(dt, .05) / n); }
      balls.forEach(b => {
        if (b.out) { b.drop += dt * 2; const d = Math.min(1, b.drop); b.g.position.set(b.x + (b.px - b.x) * d * .6, b.y0 - d * .12, b.z + (b.pz - b.z) * d * .6); b.g.visible = d < 1; return; }
        const sp = Math.hypot(b.vx, b.vz);
        if (sp > .001) { ax.set(b.vz, 0, -b.vx).normalize(); qa.setFromAxisAngle(ax, sp * Math.min(dt, .05) / BR); b.g.quaternion.premultiply(qa); }
        b.g.position.set(b.x, b.y0, b.z);
      });
      poolG.rotation.y = -.35 + Math.sin(t * .35) * .12; poolG.position.y = Math.sin(t * .8) * .06;
    });

    /* =========================================================
       STATION G — PUBG props, shown around the pool table (same chapter)
       ========================================================= */
    const G = new THREE.Group(); G.position.set(13, -1, -58); scene.add(G);
    P.add(pl(0x30d0ff, 24, 30, 1.7, -7, 3, 3));
    const gm = MODELS.gaming;
    const pickG = (re) => { const g = new THREE.Group(); Object.values(gm.parts).filter(m => re.test(m.name)).forEach(m => g.add(m)); return g; };
    const mount = (inner, scale, cx) => { const h = new THREE.Group(); inner.position.set(-cx * scale, 0, 0); inner.scale.setScalar(scale); h.add(inner); return h; };
    const padG = mount(pickG(/^pad_/), 17, 0), helG = mount(pickG(/^helmet_/), 14, .4), panG = mount(pickG(/^pan_/), 9.5, -.38), dinG = mount(pickG(/^dinner_/), 12, .95);
    padG.position.set(-3.4, 4.8, -3.4); helG.position.set(-8, -.4, -2.6); panG.position.set(8, -.4, -3); dinG.position.set(7.2, -.8, 2.8);
    G.add(padG, helG, panG, dinG);
    const banner = new THREE.Sprite(new THREE.SpriteMaterial({ map: canvasTex(1024, 192, (g, w, h) => { g.font = '900 96px Satoshi,Arial,sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.shadowColor = '#ffb020'; g.shadowBlur = 30; g.fillStyle = '#ffd060'; g.fillText('WINNER WINNER', w / 2, 62); g.font = '900 70px Satoshi,Arial,sans-serif'; g.fillText('CHICKEN DINNER', w / 2, 140); }), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
    banner.scale.set(9, 1.7, 1); banner.position.set(0, 8.2, -6); G.add(banner);
    animators.push((t, dt, p) => {
      if (Math.abs(p - .5) > .1) return;
      padG.rotation.set(-.5 + Math.sin(t * .8) * .15, t * .5, Math.sin(t * .6) * .15); padG.position.y = Math.sin(t * 1.1) * .35 + 4.8;
      helG.rotation.set(-.15, -t * .6, 0); helG.position.y = -.4 + Math.sin(t * 1.3 + 1) * .3;
      panG.rotation.set(-.4, 0, Math.sin(t * 2.2) * .55); panG.position.y = -.4 + Math.sin(t * 1.2 + 2) * .3;
      dinG.rotation.set(-.55, t * .35, 0); dinG.position.y = -.8 + Math.sin(t * 1.0 + 4) * .25;
      banner.position.y = 8.2 + Math.sin(t * 1.5) * .25; banner.material.opacity = .85 + Math.sin(t * 6) * .15;
    });

    /* =========================================================
       STATION N — HIKING / NATURE  (14, -2, -98)
       ========================================================= */
    const N = new THREE.Group(); N.position.set(14, -2, -98); scene.add(N);
    N.add(pl(0xff8a30, 160, 34, 1.5, 0.5, 2.2, 2.2)); N.add(pl(0x6a8cff, 60, 44, 1.6, -6, 8, 4)); N.add(pl(0xffb060, 40, 16, 1.5, 1.2, 1.6, 2.4));
    const nm = MODELS.nature; const natG = new THREE.Group(); natG.add(nm.group); nm.group.scale.setScalar(1.15); natG.rotation.y = .12; N.add(natG);
    const flameTex = canvasTex(128, 256, (g, w, h) => { const gr = g.createRadialGradient(w / 2, h * .66, 4, w / 2, h * .62, h * .5); gr.addColorStop(0, 'rgba(255,250,200,1)'); gr.addColorStop(.25, 'rgba(255,170,40,.85)'); gr.addColorStop(.6, 'rgba(230,70,10,.35)'); gr.addColorStop(1, 'rgba(120,20,0,0)'); g.fillStyle = gr; g.beginPath(); g.moveTo(w / 2, 4); g.bezierCurveTo(w * .95, h * .5, w * .95, h * .92, w / 2, h - 4); g.bezierCurveTo(w * .05, h * .92, w * .05, h * .5, w / 2, 4); g.fill(); });
    const flames = [0, 1, 2, 3].map(i => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: flameTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); sp.position.set(.55 + (i - 1.5) * .03, .3, 1.15); sp.scale.set(.2, .34, 1); nm.group.add(sp); return sp; });
    const fireLight = N.children[0]; fireLight.position.set(.63, .7, 1.45);
    // fireflies
    const ffN = 60, ffPos = new Float32Array(ffN * 3), ffSeed = [];
    for (let i = 0; i < ffN; i++) { ffSeed.push(Math.random() * 6.28); ffPos.set([(Math.random() - .5) * 10, Math.random() * 3 + .2, (Math.random() - .3) * 6], i * 3); }
    const ffG = new THREE.BufferGeometry(); ffG.setAttribute('position', new THREE.BufferAttribute(ffPos, 3));
    const fireflies = new THREE.Points(ffG, new THREE.PointsMaterial({ color: 0xffe070, size: .12, transparent: true, opacity: .9, depthWrite: false, blending: THREE.AdditiveBlending })); N.add(fireflies);
    animators.push((t, dt, p) => {
      if (Math.abs(p - .6429) > .1) return;
      flames.forEach((f, i) => { const k = 1 + Math.sin(t * (9 + i * 3) + i) * .22 + Math.sin(t * 23 + i * 2) * .1; f.scale.set((.2 - i * .02) * (1 + Math.sin(t * 7 + i) * .12), (.34 - i * .03) * k, 1); f.position.x = .55 + (i - 1.5) * .03 + Math.sin(t * 5 + i) * .01; f.position.y = .12 + (.34 - i * .03) * k * .5; f.material.opacity = .85 + Math.sin(t * 13 + i) * .12; });
      fireLight.intensity = 150 + Math.sin(t * 17) * 25 + Math.sin(t * 31) * 15;
      natG.rotation.y = .12 + Math.sin(t * .25) * .1;
      const a = ffG.attributes.position.array; for (let i = 0; i < ffN; i++) { a[i * 3 + 1] += Math.sin(t * .8 + ffSeed[i]) * .004; a[i * 3] += Math.cos(t * .6 + ffSeed[i]) * .004; }
      ffG.attributes.position.needsUpdate = true;
    });

    /* =========================================================
       STATION E — GIVING BACK / ENVIRONMENT  (-14, 0, -118)
       ========================================================= */
    const E = new THREE.Group(); E.position.set(-14, 0, -118); scene.add(E);
    E.add(pl(0x70ffb0, 110, 40, 1.6, -4, 5, 6)); E.add(pl(0x80c0ff, 90, 40, 1.6, 6, 4, 4)); E.add(pl(0xfff0c0, 60, 30, 1.7, 0, 9, -2));
    const em = MODELS.earth, S = 4.2;
    const take = re => Object.values(em.parts).filter(m => re.test(m.name));
    // model coords map to three as (x, z, -y); pivotGroup re-centres meshes on a pivot so they can spin/tilt in place
    const pivotGroup = (meshes, pv) => { const g = new THREE.Group(), inner = new THREE.Group(); g.position.set(pv[0] * S, pv[1] * S, pv[2] * S); inner.scale.setScalar(S); meshes.forEach(m => { m.position.set(-pv[0], -pv[1], -pv[2]); inner.add(m); }); g.add(inner); return g; };
    const tiltG = new THREE.Group(); tiltG.position.set(0, .78 * S, 0); tiltG.rotation.z = -.4;
    const globeG = pivotGroup(take(/^globe$/), [0, .78, 0]); globeG.position.set(0, 0, 0); tiltG.add(globeG);
    const standG = pivotGroup(take(/^globe_stand$/), [0, 0, 0]);
    const sapG = pivotGroup(take(/^sapling_/), [-1.0, .04, 0]);
    const canG = pivotGroup(take(/^(watering_can|water_drops)$/), [1.0, .1, 0]); canG.rotation.y = Math.PI;
    E.add(tiltG, standG, sapG, canG);
    const leafTex = canvasTex(64, 64, (g) => { g.fillStyle = '#3be46a'; g.beginPath(); g.moveTo(8, 56); g.bezierCurveTo(4, 20, 30, 4, 58, 6); g.bezierCurveTo(58, 34, 36, 58, 8, 56); g.fill(); g.strokeStyle = '#0a5a20'; g.lineWidth = 2; g.beginPath(); g.moveTo(10, 54); g.lineTo(50, 14); g.stroke(); });
    const leaves = []; for (let i = 0; i < (mobile ? 16 : 34); i++) { const lf = new THREE.Sprite(new THREE.SpriteMaterial({ map: leafTex, transparent: true, depthWrite: false, opacity: .9 })); lf.scale.set(.7, .7, 1); lf.userData = { x: (Math.random() - .5) * 18, z: (Math.random() - .5) * 8, s: .5 + Math.random() * .8, ph: Math.random() * 6.28 }; E.add(lf); leaves.push(lf); }
    animators.push((t, dt, p) => {
      if (Math.abs(p - .7857) > .1) return;
      globeG.rotation.y = t * .35; tiltG.rotation.z = -.4 + Math.sin(t * .4) * .03;
      sapG.scale.setScalar(.92 + Math.sin(t * .6) * .06); sapG.rotation.z = Math.sin(t * 1.3) * .05;
      canG.rotation.z = Math.sin(t * .9) * .22 - .1; canG.position.y = .1 * S + Math.sin(t * 1.1) * .15;
      leaves.forEach(l => { const u = l.userData; const yy = 9 - ((t * u.s + u.ph * 2) % 12); l.position.set(u.x + Math.sin(t * .8 + u.ph) * 1.2, yy - 2, u.z); l.material.rotation = t * u.s + u.ph; });
    });

    /* =========================================================
       STATION D — GOTHAM NIGHT: bat-signal + the bat  (0, 0, -60)
       ========================================================= */
    const D = new THREE.Group(); D.position.set(0, 0, -140); scene.add(D);
    D.add(pl(0xE4C13B, 120, 50, 1.6, 0, 6, 8));
    const rim = pl(0x4a6cff, 160, 50, 1.6, -6, 3, -5); D.add(rim);
    const lightning = pl(0xbfd4ff, 0, 160, 1.2, 0, 25, -40); D.add(lightning);
    // same silhouette as the Blender emblem (tools/build_models.py BAT_R): pointed ears, scalloped wings
    const BAT_R = [[0, .242], [.053, .311], [.071, .180], [.12, .19], [.18, .20], [.237, .196], [.29, .26], [.334, .339], [1.0, .339], [.894, .288], [.802, .207], [.728, .104], [.691, 0], [.684, -.076], [.58, -.085], [.45, -.125], [.34, -.165], [.23, -.215], [.15, -.265], [.07, -.33], [0, -.369]];
    const BAT_PTS = BAT_R.concat(BAT_R.slice(1, -1).reverse().map(([x, y]) => [-x, y]));
    const batPath = (g, cx, cy, s) => { g.beginPath(); BAT_PTS.forEach(([x, y], i) => { const px = cx + x * s, py = cy - y * s; i ? g.lineTo(px, py) : g.moveTo(px, py); }); g.closePath(); };
    const signalTex = canvasTex(512, 512, (g, w, h) => {
      const gr = g.createRadialGradient(w / 2, h / 2, 20, w / 2, h / 2, w / 2); gr.addColorStop(0, '#fff7c2'); gr.addColorStop(.7, '#f3d84a'); gr.addColorStop(1, 'rgba(243,216,74,0)');
      g.fillStyle = gr; g.fillRect(0, 0, w, h); g.fillStyle = '#0a0a0c'; batPath(g, w / 2, h / 2 + 4, 190); g.fill();
    });
    const signal = mesh(new THREE.PlaneGeometry(26, 26), new THREE.MeshBasicMaterial({ map: signalTex, transparent: true, depthWrite: false, fog: false, blending: THREE.AdditiveBlending }), 0, 17, -44);
    D.add(signal);
    const beam = mesh(new THREE.ConeGeometry(11, 38, 32, 1, true), new THREE.MeshBasicMaterial({ color: 0xf3d84a, transparent: true, opacity: .07, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
    beam.rotation.x = -Math.PI / 2 + .1; beam.position.set(0, 1, -22); D.add(beam);
    const winTex = canvasTex(64, 128, (g, w, h) => { g.fillStyle = '#05060a'; g.fillRect(0, 0, w, h); for (let y = 4; y < h; y += 8) for (let x = 4; x < w; x += 8) if (Math.random() > .62) { g.fillStyle = Math.random() > .8 ? '#f3d84a' : '#ffcf75'; g.fillRect(x, y, 4, 5); } });
    winTex.wrapS = winTex.wrapT = THREE.RepeatWrapping;
    const rnd = (a, b) => a + Math.random() * (b - a);
    const n = mobile ? 40 : 70;
    for (let i = 0; i < n; i++) {
      const w = rnd(3, 7), h = rnd(8, 34), d = rnd(3, 6), row = i % 3;
      const x = (i / n - .5) * 120 + rnd(-2, 2), z = -34 - row * 9 - rnd(0, 4);
      if (Math.abs(x) < 9 && z > -42) continue;
      const tx = winTex.clone(); tx.needsUpdate = true; tx.repeat.set(w / 5, h / 9);
      const mat = new THREE.MeshStandardMaterial({ color: 0x0a0c12, roughness: .8, metalness: .3, emissive: 0xffffff, emissiveMap: tx, emissiveIntensity: .75 - row * .12 });
      D.add(mesh(new THREE.BoxGeometry(w, h, d), mat, x, h / 2 - 6, z));
    }
    D.add(mesh(new THREE.PlaneGeometry(150, 34), std(0x07080c, { roughness: .55, metalness: .15, flatShading: false, envMapIntensity: .15 }), 0, -3.01, -22)).rotation.x = -Math.PI / 2;
    // ---- bats: wings bend with a travelling wave in the vertex shader (shoulder fixed, tips lag), body bobs against the stroke
    const flapU = { uTime: { value: 0 } };
    const VARIANTS = 6, wingVar = [];
    const mkWingMat = (src, k) => {
      const c = src.clone(); const ph = (k * 1.07).toFixed(3), fr = (7.2 + k * .9).toFixed(3);
      c.onBeforeCompile = sh => {
        sh.uniforms.uTime = flapU.uTime;
        sh.vertexShader = 'uniform float uTime;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
          float d = abs(position.x);
          float w = sin(uTime * ${fr} + ${ph} - d * 5.0);
          transformed.y += w * d * d * 0.5 + 0.02 * d;
          transformed.x -= sign(position.x) * d * d * 0.1 * (0.5 - 0.5 * w);
          transformed.z -= d * d * 0.07 * w;`);
      };
      c.customProgramCacheKey = () => 'wingflap' + k; return c;
    };
    for (let k = 0; k < VARIANTS; k++) wingVar.push({ memb: mkWingMat(MODELS.bat.mats.wing_membrane, k), bone: mkWingMat(MODELS.bat.mats.wing_bone, k), f: 7.2 + k * .9, ph: k * 1.07 });
    const makeBat = (scale, k) => {
      const g = new THREE.Group(); const rest = new THREE.Group(); const v = wingVar[k % VARIANTS];
      MODELS.bat.group.children.forEach(c => { const m = c.clone(); if (c.name.startsWith('wing')) m.material = c.name.endsWith('membrane') ? v.memb : v.bone; (c.name.startsWith('wing') ? g : rest).add(m); });
      g.add(rest); g.scale.setScalar(scale); g.userData = { rest, v }; g.rotation.order = 'YXZ'; return g;
    };
    const hero = makeBat(6.5, 0); hero.position.set(0, 3.5, 4); D.add(hero);
    const bats = [];
    for (let i = 0; i < (mobile ? 22 : 46); i++) { const b = makeBat(rnd(1.5, 3.4), i + 1); Object.assign(b.userData, { base: b.scale.x, ph: Math.random(), a0: rnd(0, 6.28), r: rnd(7, 15), s: rnd(.035, .06), w: rnd(.7, 1.1), dir: i % 4 ? 1 : -1 }); D.add(b); bats.push(b); }
    // the emblem: glossy 3D bat logo hanging in the sky, lit by the signal
    const emb = MODELS.emblem.group; const embG = new THREE.Group(); emb.scale.setScalar(15); embG.add(emb); embG.position.set(0, 10.5, -20); D.add(embG);
    embG.add(pl(0xffd040, 220, 40, 1.4, 0, 0, 7));
    let nextBolt = 2, bolt = 0;
    const sstep = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
    const heroPath = τ => ({ x: Math.sin(τ) * 5.5, y: 3.4 + Math.sin(τ * 2) * 1.1, z: 1 + Math.sin(2 * τ + .6) * 2.6 });
    const headOf = τ => { const e = .02, a = heroPath(τ - e), b = heroPath(τ + e); return Math.atan2(b.x - a.x, b.z - a.z); };
    animators.push((t, dt, p) => {
      if (p < .74) return;
      flapU.uTime.value = t;
      const hv = hero.userData.v; hero.userData.rest.position.y = -Math.sin(t * hv.f + hv.ph) * .018;
      const τ = t * .42, hp = heroPath(τ); hero.position.set(hp.x, hp.y, hp.z);
      const h0 = headOf(τ), h1 = headOf(τ + .12); let dh = h1 - h0; dh = Math.atan2(Math.sin(dh), Math.cos(dh));
      hero.rotation.set(-.12 + Math.cos(t * hv.f * .5) * .05, h0, -Math.max(-.7, Math.min(.7, dh * 5)));
      // the swarm: a rising vortex that spirals up out of the city into the signal
      bats.forEach(b => { const u = b.userData, v = u.v, life = (t * u.s + u.ph) % 1;
        const a = u.a0 + u.dir * (t * u.w * .5 + life * 5), r = u.r * (.55 + .65 * Math.sin(life * Math.PI)), y = -3 + life * 30;
        b.position.set(Math.cos(a) * r, y, -14 + Math.sin(a) * r * .8);
        const dx = -Math.sin(a) * u.dir, dz = Math.cos(a) * .8 * u.dir;
        b.rotation.set(-.35, Math.atan2(dx, dz), -u.dir * .55 + Math.sin(t * 2 + u.a0) * .1);
        b.scale.setScalar(u.base * sstep(0, .1, life) * (1 - sstep(.88, 1, life)) + .001);
        u.rest.position.y = -Math.sin(t * v.f + v.ph) * .018; });
      embG.rotation.y = Math.sin(t * .35) * .35; embG.position.y = 10.5 + Math.sin(t * .8) * .4;
      signal.material.opacity = .9 + Math.sin(t * 2) * .1; beam.rotation.z = t * .08;
      if (p > .9) { if (t > nextBolt) { bolt = 1; nextBolt = t + rnd(2.2, 5); } }
      bolt *= Math.pow(.002, dt); lightning.intensity = bolt * 1800;
    });

    /* =========================================================
       Connecting path line + camera rail
       ========================================================= */
    const stops = [
      [V(0, 1.5, 15), V(0, 0, 0)],
      [V(4, 1, 7.5), V(0, .2, 0)],
      [V(-5.5, 2, 4), V(0, 0, 0)],
      [V(6, 3, -8), V(10, 1, -16)],
      [V(13, 3.5, -9), V(14, 2, -18)],
      [V(21, 4, -13), V(14, 1.4, -18)],
      [V(2, 3, -28), V(-10, -1, -36)],
      [V(-11, 2.5, -29), V(-14, -1, -38)],
      [V(-21, 1.5, -34), V(-14, -.5, -38)],
      [V(1, 4, -42), V(8, -1, -54)],
      [V(12, 5, -46.5), V(12.5, -.2, -58)],
      [V(25, 5.5, -46), V(12.5, -.2, -58)],
      [V(-4, 3, -88), V(8, 0, -95)],
      [V(8, 4, -87), V(14, -.8, -98)],
      [V(22, 5, -91), V(14, .5, -99)],
      [V(2, 4, -108), V(-8, 0, -116)],
      [V(-10, 3, -108), V(-14, .8, -118)],
      [V(-22, 3.5, -112), V(-14, .8, -118)],
      [V(-8, 3, -130), V(0, 1, -138)],
      [V(0, 2.5, -126), V(0, 2, -140)],
      [V(5, 4.5, -130), V(0, 3.5, -140)],
      [V(0, 90, -50), V(0, -6, -80)],
    ];
    const posCurve = new THREE.CatmullRomCurve3(stops.map(s => s[0]), false, 'catmullrom', .5);
    const lookCurve = new THREE.CatmullRomCurve3(stops.map(s => s[1]), false, 'catmullrom', .5);
    scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([V(0, -5.9, 0), V(14, -5.9, -18), V(-14, -5.9, -38), V(0, -5.9, -60)].reduce((acc, p, i, arr) => i ? acc.concat(new THREE.CatmullRomCurve3(arr.slice(Math.max(0, i - 1), i + 1).concat(p)).getPoints(1)) : acc, [])),
      new THREE.LineBasicMaterial({ color: 0xE45B3B, transparent: true, opacity: .0 })));

    /* ---------- scroll / loop ---------- */
    const scroller = $('.mg-scroll'), cap = $('.mg-cap'), bar = $('.mg-bar'), end = $('.mg-end'), hint = $('.mg-hint');
    let camK = 1, target = 0, smooth = 0, mx = 0, my = 0, smx = 0, smy = 0, running = false, raf = 0, curChap = -1;
    const resize = () => { const w = innerWidth, h = innerHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = w / h < .8 ? 68 : 55; if (typeof banner !== 'undefined') { const f = w / h < 1 ? .55 : 1; banner.scale.set(10 * f, 1.9 * f, 1); }
      camK = w / h < 1 ? 1 + (1 - w / h) * 1.15 : 1; camera.updateProjectionMatrix(); };
    addEventListener('resize', resize); resize();
    scroller.addEventListener('scroll', () => { const m = scroller.scrollHeight - scroller.clientHeight; target = m > 0 ? scroller.scrollTop / m : 0; hint.style.opacity = target > .02 ? 0 : 1; }, { passive: true });
    addEventListener('pointermove', e => { mx = e.clientX / innerWidth - .5; my = e.clientY / innerHeight - .5; }, { passive: true });
    const tmpP = new THREE.Vector3(), tmpL = new THREE.Vector3(), perf = { n: 0, t: 0 }, stations = [A, B, C, P, G, N, E, D];
    const tick = () => {
      raf = requestAnimationFrame(tick);
      const dt = Math.min(clock.getDelta(), .05), t = clock.elapsedTime;
      smooth += (target - smooth) * (reduce ? 1 : 1 - Math.pow(.02, dt));
      smx += (mx - smx) * .05; smy += (my - smy) * .05;
      const u = Math.min(.9999, Math.max(0, smooth));
      posCurve.getPoint(u, tmpP); lookCurve.getPoint(u, tmpL);
      tmpP.sub(tmpL).multiplyScalar(camK).add(tmpL);
      camera.position.copy(tmpP).add(V(smx * 1.6, -smy * 1.0 + Math.sin(t * .6) * .08, 0));
      camera.lookAt(tmpL);
      camera.rotateZ(Math.sin(u * 28) * .02 + smx * -.03);
      animators.forEach(f => f(t, dt, u));
      updateLights(dt, camera.position);
      stations.forEach(g => { g.visible = camera.position.distanceTo(g.position) < (g === D ? 120 : 80); });
      renderer.render(scene, camera);
      // adaptive resolution: if frames get slow (weak GPU / big screen), render fewer pixels; recover when there is headroom
      perf.n++; perf.t += dt;
      if (perf.n >= 40) { const ms = perf.t / perf.n * 1000; perf.n = 0; perf.t = 0;
        if (ms > 24 && curPR > .7) { curPR = Math.max(.7, curPR * .82); renderer.setPixelRatio(curPR); resize(); }
        else if (ms < 15 && curPR < maxPR) { curPR = Math.min(maxPR, curPR * 1.1); renderer.setPixelRatio(curPR); resize(); } }
      bar.style.transform = `scaleX(${u})`;
      let ci = -1; CHAPTERS.forEach((c, i) => { if (Math.abs(u - c.t) < .045) ci = i; });
      if (ci !== curChap) {
        curChap = ci; cap.classList.remove('on');
        if (ci >= 0) setTimeout(() => { if (curChap === ci) { cap.querySelector('.n').textContent = CHAPTERS[ci].n; cap.querySelector('h3').textContent = CHAPTERS[ci].h; cap.classList.toggle('long', CHAPTERS[ci].h.length > 13); cap.querySelector('p').textContent = CHAPTERS[ci].p; cap.classList.add('on'); } }, 220);
      }
      end.classList.toggle('on', u > .975); end.style.pointerEvents = u > .975 ? 'auto' : 'none';
      cap.classList.toggle('on', ci >= 0 && u <= .975 && cap.querySelector('h3').textContent !== '' && curChap === ci);
    };

    root.__three = { scene, camera, MODELS, THREE, jump: p => { target = smooth = p; } };
    return mkApi(root, {
      start() { if (running) return; running = true; clock.getDelta(); scroller.scrollTop = 0; target = smooth = 0; resize(); tick(); },
      stop() { running = false; cancelAnimationFrame(raf); },
    });
  }

  function mkApi(root, engine) {
    const close = () => closeIt();
    root.querySelectorAll('.mg-close').forEach(b => b.addEventListener('click', b.classList.contains('mg-back') ? () => { location.href = PORTFOLIO_URL; } : close));
    const o = {
      root, engine,
      open() { root.classList.add('open'); document.body.classList.add('mg-lock'); engine && engine.start(); root.querySelector('.mg-close').focus({ preventScroll: true }); },
      close() { root.classList.remove('open'); document.body.classList.remove('mg-lock'); engine && engine.stop(); btn.focus({ preventScroll: true }); },
    };
    return o;
  }
  function closeIt() { api && api.close(); }

  addEventListener('keydown', e => { if (e.key === 'Escape' && api && api.root.classList.contains('open')) closeIt(); });
  const openMagic = async seek => {
    if (!api) {
      if (matchMedia('(pointer: coarse)').matches) { /* touch: swipe hint set after init */ }
      if (started) return;
      started = true; btn.disabled = true; const label = btn.innerHTML; btn.innerHTML = '<span class="spark">✦</span> Summoning…';
      api = await init(); btn.disabled = false; btn.innerHTML = label; started = false;
    }
    api.open();
    if (seek != null) requestAnimationFrame(() => { const sc = api.root.querySelector('.mg-scroll'); sc.scrollTop = seek * (sc.scrollHeight - sc.clientHeight); });
  };
  btn.addEventListener('click', () => openMagic());
  // shareable deep link: /#magic or /#magic-0.6 (jump to a point in the journey)
  const m = /^#magic(?:-(\d*\.?\d+))?$/.exec(location.hash);
  if (m) addEventListener('load', () => openMagic(m[1] != null ? +m[1] : null), { once: true });
})();
