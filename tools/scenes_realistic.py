# Realistic rebuilds of the pool, hiking and gaming models. exec()'d from build_models.py (shares its helpers).

# ---------------------------------------------------------------- shared: images, noise
def make_image(name, w, h, rows_bottom_up):
    img = bpy.data.images.new(name, w, h); img.pixels.foreach_set(rows_bottom_up); img.pack(); return img

def hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 2147483647) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0

def vnoise(x, y, seed=1):
    ix, iy = math.floor(x), math.floor(y); fx, fy = x - ix, y - iy
    u, v = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = hash2(ix, iy, seed), hash2(ix + 1, iy, seed), hash2(ix, iy + 1, seed), hash2(ix + 1, iy + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

def fbm(x, y, octs=5, seed=1):
    s, a, f, n = 0.0, .5, 1.0, 0.0
    for o in range(octs):
        s += a * vnoise(x * f, y * f, seed + o * 17); n += a; a *= .5; f *= 2.03
    return s / n

# ---------------------------------------------------------------- POOL (realistic)
FONT = {'0': ["111", "101", "101", "101", "111"], '1': ["010", "110", "010", "010", "111"], '2': ["111", "001", "111", "100", "111"], '3': ["111", "001", "111", "001", "111"],
        '4': ["101", "101", "111", "001", "001"], '5': ["111", "100", "111", "001", "111"], '6': ["111", "100", "111", "101", "111"], '7': ["111", "001", "001", "001", "001"],
        '8': ["111", "101", "111", "101", "111"], '9': ["111", "101", "111", "001", "111"]}

def ball_image(n, col):
    W, H = 512, 256; white = (.94, .92, .86); px = []
    txt = str(n) if n else ''
    cell = 6; tw = len(txt) * 3 * cell + max(0, len(txt) - 1) * cell; th = 5 * cell
    for j in range(H):
        v = j / H
        for i in range(W):
            u = i / W
            if n == 0: c = white
            elif n <= 8: c = col
            else: c = white if abs(v - .5) > .21 else col
            for uc in (.25, .75):
                dx, dy = (u - uc) * W, (v - .5) * H
                r = math.hypot(dx, dy)
                if n and r < 38:
                    c = white
                    gx, gy = int(dx + tw / 2), int(th / 2 - dy)
                    if 0 <= gx < tw and 0 <= gy < th:
                        k, rem = divmod(gx, 4 * cell)
                        if k < len(txt) and rem < 3 * cell and FONT[txt[k]][gy // cell][rem // cell] == '1': c = (.02, .02, .02)
                elif n == 0 and r < 5: c = (.8, .1, .1)
            px += [c[0], c[1], c[2], 1.0]
    return make_image('ball_tex_%d' % n, W, H, px)

def build_pool():
    reset()
    L, Wd = 1.52, .76; R = .0286
    felt = mat('felt', (.03, .3, .17), rough=1.0)
    wood = mat('rail_wood', (.1, .035, .016), rough=.28, coat=.9, coat_rough=.08)
    cush = mat('cushion', (.025, .24, .14), rough=.95)
    pocketm = mat('pocket_leather', (.01, .008, .008), rough=.8)
    brass = mat('brass', (.85, .65, .25), metal=1, rough=.28)
    pearl = mat('pearl', (.93, .92, .86), metal=.25, rough=.18, coat=.8)
    bed = mat('table_bed', (.06, .025, .012), rough=.5, coat=.5)
    clothb = B('table_felt', felt, .001, 2); clothb.cube((L + .2, Wd + .2, .02), (0, 0, -.01)); clothb.build()
    bb = B('table_body', bed, .01, 4); bb.cube((L + .4, Wd + .4, .12), (0, 0, -.11)); bb.build()
    rails = B('table_rails', wood, .012, 6)
    seg = (L / 2 - .12 - .035) / 1  # long-rail segment half-length around centre of each half
    for sy in (-1, 1):
        for sx in (-1, 1):
            c = sx * (.035 + L / 4 + .0) ; ln = L / 2 - .09 - .043
            rails.cube((ln, .1, .056), (sx * (.043 + ln / 2), sy * (Wd / 2 + .05), .022))
    for sx in (-1, 1): rails.cube((.1, Wd - .09, .056), (sx * (L / 2 + .05), 0, .022))
    for sx in (-1, 1):
        for sy in (-1, 1): rails.cube((.12, .12, .058), (sx * (L / 2 + .05), sy * (Wd / 2 + .05), .022))
    rails.build()
    cu = B('table_cushions', cush, .006, 3)
    for sy in (-1, 1):
        for sx in (-1, 1): ln = L / 2 - .09 - .043; cu.cube((ln, .04, .034), (sx * (.043 + ln / 2), sy * (Wd / 2 - .002), .017))
    for sx in (-1, 1): cu.cube((.04, Wd - .09, .034), (sx * (L / 2 - .002), 0, .017))
    cu.build()
    pk = B('table_pockets', pocketm, .002, 2)
    for sx in (-1, 1):
        for sy in (-1, 1): pk.cyl(.05, .05, .12, (sx * (L / 2 - .01), sy * (Wd / 2 - .01), -.03), segs=40)
        pk.cyl(.042, .042, .12, (0, sx * (Wd / 2 + .008), -.03), segs=40)
    pk.build()
    br = B('table_brass', brass, .002, 3)
    for sx in (-1, 1):
        for sy in (-1, 1): br.torus(.052, .005, (sx * (L / 2 - .01), sy * (Wd / 2 - .01), .052), (0, 0, 0), 48, 8)
        br.torus(.044, .004, (0, sx * (Wd / 2 + .008), .052), (0, 0, 0), 48, 8)
        for sy in (-1, 1): br.cube((.11, .11, .004), (sx * (L / 2 + .05), sy * (Wd / 2 + .05), .052), (0, 0, math.radians(45 * sx * sy)))
    br.build()
    dm = B('table_diamonds', pearl, .0005, 1)
    for i in (.2, .4, .6):
        for s_ in (-1, 1): dm.cube((.014, .014, .003), (s_ * (.04 + i), Wd / 2 + .05, .0515), (0, 0, .785)); dm.cube((.014, .014, .003), (s_ * (.04 + i), -Wd / 2 - .05, .0515), (0, 0, .785))
    for y in (-.2, 0, .2):
        for s_ in (-1, 1): dm.cube((.014, .014, .003), (s_ * (L / 2 + .05), y, .0515), (0, 0, .785))
    dm.build()
    lg = B('table_legs', wood, .01, 5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            lg.cyl(.05, .036, .72, (sx * (L / 2 - .02), sy * (Wd / 2 - .02), -.47), segs=32)
            lg.cyl(.06, .06, .05, (sx * (L / 2 - .02), sy * (Wd / 2 - .02), -.17), segs=32)
            lg.cyl(.044, .044, .03, (sx * (L / 2 - .02), sy * (Wd / 2 - .02), -.83), segs=32)
    lg.build()
    # balls
    colors = {1: (.9, .7, .02), 2: (.02, .05, .55), 3: (.75, .03, .02), 4: (.25, .03, .35), 5: (.9, .25, .02), 6: (.02, .35, .08), 7: (.3, .02, .02), 8: (.005, .005, .006)}
    def ball(n, loc):
        col = colors[n if n <= 8 else n - 8] if n else (1, 1, 1)
        m = mat('ball_%s' % (n if n else 'cue'), (1, 1, 1), rough=.08, coat=1, coat_rough=.02, image=ball_image(n, col))
        bm = bmesh.new(); bm.loops.layers.uv.verify()
        bmesh.ops.create_uvsphere(bm, u_segments=44, v_segments=22, radius=R, calc_uvs=True)
        for f in bm.faces: f.smooth = True
        obj_from_bm('ball_%s' % (n if n else 'cue'), bm, [m], True, loc=loc)
    ball(0, (-.5, 0, R))
    d = 2 * R + .0006
    rows = [[1], [9, 2], [10, 8, 3], [11, 4, 12, 5], [13, 6, 14, 7, 15]]
    for i, row in enumerate(rows):
        for j, n in enumerate(row): ball(n, (.3 + i * d * .866, (j - i / 2) * d, R))
    # rack frame
    S = 4 * d + 2 * R + .006; xa = .3 - 2 * R - .004
    P = [Vector((xa, 0)), Vector((xa + S * .866, S / 2)), Vector((xa + S * .866, -S / 2))]
    rk = B('rack_frame', mat('rack_wood', (.45, .26, .13), rough=.35, coat=.7), .003, 3)
    for a_, b_ in ((0, 1), (1, 2), (2, 0)):
        p, q = P[a_], P[b_]; mid = (p + q) / 2; ang = math.atan2(q.y - p.y, q.x - p.x)
        rk.cube(((q - p).length + .018, .016, .022), (mid.x, mid.y, .014), (0, 0, ang))
    rk.build()
    # chalk
    ch = B('chalk', mat('chalk', (.1, .3, .7), rough=1), .002, 2); ch.cube((.026, .026, .022), (.55, -(Wd / 2 + .06), .062)); ch.build()
    # cue (leather wrap, rings, bumper)
    tip = Vector((-.5 - R - .03, 0, R + .004)); back = Vector((-math.cos(.14), 0, math.sin(.14))); rot = (0, -(math.pi / 2 - .14), 0)
    cm = {'tip': mat('cue_tip', (.1, .3, .75), rough=.9), 'fer': mat('cue_ferrule', (.92, .9, .85), rough=.25, coat=.6), 'shaft': mat('cue_shaft', (.82, .64, .4), rough=.28, coat=.9, coat_rough=.1),
          'butt': mat('cue_butt', (.05, .02, .014), rough=.28, coat=.9, coat_rough=.08), 'ring': brass, 'wrap': mat('cue_wrap', (.02, .02, .025), rough=.95), 'inlay': pearl}
    def cseg(a, b, r0, r1, key):
        bb = B('cue_%s_%d' % (key, int(a * 1000)), cm[key], .0002, 1); mid = tip + back * ((a + b) / 2)
        bb.cyl(r0, r1, b - a, tuple(mid), rot, 32); bb.build()
    cseg(0, .012, .0052, .0052, 'tip'); cseg(.012, .034, .0058, .0063, 'fer'); cseg(.034, .66, .0064, .0092, 'shaft'); cseg(.66, .672, .0102, .0102, 'ring')
    cseg(.672, .86, .0100, .0118, 'butt'); cseg(.86, 1.12, .0121, .0123, 'wrap'); cseg(1.12, 1.135, .0128, .0128, 'ring'); cseg(1.135, 1.46, .0128, .0158, 'butt'); cseg(1.46, 1.48, .0162, .0162, 'ring'); cseg(1.48, 1.5, .0152, .0152, 'inlay')
    export('pool')


# ---------------------------------------------------------------- HIKING / NATURE (realistic diorama)
import random as _rnd

def build_nature():
    reset(); rnd = _rnd.Random(7)
    HS, N = 3.0, 120                       # half size, grid cells
    FIRE = (.55, -1.15); TENT = (1.75, -1.0); LAKE = (-1.45, -.75)
    def sstep(a, b, x):
        t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
    def H(x, y):
        m = sstep(-.6, 2.4, y)
        gs = [((.8, 2.2), 2.7, 1.25), ((-1.9, 2.0), 2.1, 1.1), ((2.6, 1.3), 1.5, 1.0), ((-.5, 1.2), .6, 1.4)]
        h = 0
        for (cx, cy), a, r in gs: h += a * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * (r * .62) ** 2))
        ridge = 1 - abs(2 * fbm(x * 1.1 + 3, y * 1.1 + 9, 4, 5) - 1)
        h *= (.5 + .6 * ridge) * .78
        h += .1 + .13 * fbm(x * .9, y * .9, 4, 2) + m * .32 * fbm(x * 3.2, y * 3.2, 4, 3)
        d = math.hypot(x - LAKE[0], y - LAKE[1])
        h -= .5 * math.exp(-(d / .95) ** 2)
        df = math.hypot(x - .95, y + 1.1)
        h = h + (.15 - h) * sstep(1.45, .7, df)
        return h
    n1 = N + 1
    Hs = [[H(-HS + HS * 2 * i / N, -HS + HS * 2 * j / N) for i in range(n1)] for j in range(n1)]
    def hs_at(x, y):
        fi = (x + HS) / (2 * HS) * N; fj = (y + HS) / (2 * HS) * N
        i = min(N - 1, max(0, int(fi))); j = min(N - 1, max(0, int(fj))); a, b = fi - i, fj - j
        return (Hs[j][i] * (1 - a) * (1 - b) + Hs[j][i + 1] * a * (1 - b) + Hs[j + 1][i] * (1 - a) * b + Hs[j + 1][i + 1] * a * b)
    def slope(x, y):
        e = .05; return math.hypot(H(x + e, y) - H(x - e, y), H(x, y + e) - H(x, y - e)) / (2 * e)
    # baked ground colour
    TS = 512; px = []
    for j in range(TS):
        y = -HS + 2 * HS * j / TS
        for i in range(TS):
            x = -HS + 2 * HS * i / TS
            h = hs_at(x, y); sl = math.hypot(hs_at(x + .06, y) - hs_at(x - .06, y), hs_at(x, y + .06) - hs_at(x, y - .06)) / .12
            n1_ = fbm(x * 9, y * 9, 3, 11); n2_ = fbm(x * 2.2 + 5, y * 2.2, 3, 12)
            g = (.04 + .07 * n1_, .15 + .17 * n1_ + .05 * n2_, .035 + .04 * n1_)
            if n2_ > .56: g = (g[0] * 1.5 + .05, g[1] * 1.1, g[2] * 1.1)
            c = g
            rock = (.27 + .1 * n1_, .28 + .1 * n1_, .3 + .1 * n1_)
            rk = sstep(.55, 1.0, sl + (fbm(x * 5, y * 5, 3, 21) - .5) * .5) + sstep(1.35, 1.75, h + (n1_ - .5) * .5)
            rk = min(1, rk); c = tuple(c[k] + (rock[k] - c[k]) * rk for k in range(3))
            sn = sstep(1.85, 2.15, h + (n2_ - .5) * .6) * (1 - sstep(.9, 1.5, sl))
            c = tuple(c[k] + ((.86, .9, .96)[k] - c[k]) * sn for k in range(3))
            sd = sstep(.1, .0, h) ; c = tuple(c[k] + ((.28, .23, .15)[k] - c[k]) * sd * .85 for k in range(3))
            dd = math.hypot(x - FIRE[0], y - FIRE[1]); dirt = sstep(1.0, .35, dd + (n1_ - .5) * .4)
            c = tuple(c[k] + ((.2, .14, .08)[k] - c[k]) * dirt * .9 for k in range(3))
            px += [c[0], c[1], c[2], 1.0]
    ground = mat('ground', (1, 1, 1), rough=.96, image=make_image('ground_tex', TS, TS, px))
    soil = mat('soil', (.07, .045, .028), rough=1)
    # terrain mesh
    bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
    V = [[bm.verts.new((-HS + 2 * HS * i / N, -HS + 2 * HS * j / N, Hs[j][i])) for i in range(n1)] for j in range(n1)]
    for j in range(N):
        for i in range(N):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for l in f.loops: l[uv].uv = ((l.vert.co.x + HS) / (2 * HS), (l.vert.co.y + HS) / (2 * HS))
    for f in bm.faces: f.smooth = True
    obj_from_bm('terrain', bm, [ground])
    sb = bmesh.new(); BOT = -.55
    def skirt(pts):
        for a, b in zip(pts, pts[1:]):
            va, vb = sb.verts.new(a), sb.verts.new(b); wa, wb = sb.verts.new((a[0], a[1], BOT)), sb.verts.new((b[0], b[1], BOT))
            sb.faces.new((va, wa, wb, vb))
    e = [(-HS + 2 * HS * i / N, -HS) for i in range(n1)]; skirt([(x, y, Hs[0][i]) for i, (x, y) in enumerate(e)])
    skirt([(x, HS, Hs[N][i]) for i, (x, y) in enumerate(e)][::-1])
    skirt([(HS, -HS + 2 * HS * j / N, Hs[j][N]) for j in range(n1)])
    skirt([(-HS, -HS + 2 * HS * j / N, Hs[j][0]) for j in range(n1)][::-1])
    bt = [sb.verts.new(p) for p in ((-HS, -HS, BOT), (HS, -HS, BOT), (HS, HS, BOT), (-HS, HS, BOT))]; sb.faces.new(bt)
    obj_from_bm('soil_block', sb, [soil], smooth=False)
    # lake / water
    wm = mat('water', (.02, .11, .15), metal=0, rough=.03, coat=1, coat_rough=.02, ior=1.33)
    wb = B('water', wm, 0, 1); wb.cube((HS * 2 - .02, HS * 2 - .02, .01), (0, 0, .012)); wb.build()
    # trees (jagged tiered conifers)
    fol = [mat('pine_a', (.012, .06, .03), rough=.9), mat('pine_b', (.02, .085, .035), rough=.9), mat('pine_c', (.03, .11, .045), rough=.9)]
    fb = [B('pine_%d' % k, fol[k], 0, 1, smooth=False, wn=False) for k in range(3)]
    trunk = B('trunks', mat('bark', (.1, .06, .035), rough=.95), 0, 1, smooth=False, wn=False)
    def free(x, y, r): return math.hypot(x - FIRE[0], y - FIRE[1]) > r + .6 and math.hypot(x - TENT[0], y - TENT[1]) > r + .8 and math.hypot(x - 1.05, y + 1.9) > r + .4
    placed = []; tries = 0
    while len(placed) < 58 and tries < 6000:
        tries += 1; x, y = rnd.uniform(-HS + .2, HS - .2), rnd.uniform(-HS + .2, HS - .2); h = hs_at(x, y)
        if h < .1 or h > 1.65 or slope(x, y) > .85 or not free(x, y, .3): continue
        if fbm(x * 1.6 + 7, y * 1.6, 3, 31) < .46 and rnd.random() < .85: continue
        if any(math.hypot(x - a, y - b) < .3 for a, b, _ in placed): continue
        placed.append((x, y, h))
    for x, y, h in placed:
        sc = rnd.uniform(.5, .85) * (1.1 - .3 * min(1, h / 1.6)); k = rnd.randrange(3)
        th = .36 * sc; trunk.cyl(.028 * sc, .04 * sc, th, (x, y, h + th / 2 - .02), segs=7)
        tiers = 6; hh = h + .1 * sc
        for t in range(tiers):
            r = (.3 - t * .042) * sc; ht = .26 * sc
            z = hh + t * .15 * sc + .1 * sc
            r_ = bmesh.ops.create_cone(fb[(k + t % 2) % 3].bm, cap_ends=False, segments=11, radius1=r, radius2=.01 * sc, depth=ht, matrix=M((x, y, z + ht / 2), (0, 0, rnd.uniform(0, 6.28))))
            for v in r_['verts']:
                if v.co.z < z + ht / 2 - ht * .4: 
                    dx, dy = v.co.x - x, v.co.y - y; s = rnd.uniform(.82, 1.12); v.co.x = x + dx * s; v.co.y = y + dy * s; v.co.z -= rnd.uniform(0, .03) * sc
    for b in fb: b.build()
    trunk.build()
    # rocks
    rockm = [mat('rock_a', (.3, .29, .28), rough=.92), mat('rock_b', (.2, .2, .21), rough=.9)]
    def rock(name, m, c, r, sq=.6, seed=0, stretch=(1, 1)):
        bmr = bmesh.new(); bmesh.ops.create_icosphere(bmr, subdivisions=3, radius=r)
        for v in bmr.verts:
            n = fbm(v.co.x * 5 / r + seed, v.co.y * 5 / r + seed * 2, 3, 41 + seed) - .5
            v.co *= 1 + n * .8; v.co.z *= sq; v.co.x *= stretch[0]; v.co.y *= stretch[1]
        for f in bmr.faces: f.smooth = True
        obj_from_bm(name, bmr, [m], loc=(c[0], c[1], c[2] + r * sq * .45), rot=(0, 0, seed))
    rcount = 0
    while rcount < 26:
        x, y = rnd.uniform(-HS + .3, HS - .3), rnd.uniform(-HS + .3, HS - .3)
        h = hs_at(x, y)
        if not free(x, y, .1) or (h < -.05): continue
        near_lake = math.hypot(x - LAKE[0], y - LAKE[1]) < 1.2
        if not (near_lake or slope(x, y) > .5 or rnd.random() < .12): continue
        rock('rock_%d' % rcount, rockm[rcount % 2], (x, y, h - .02), rnd.uniform(.07, .22), seed=rcount); rcount += 1
    # campfire: stone ring, logs, embers
    fz = hs_at(*FIRE)
    for i in range(11):
        a = i / 11 * math.tau; rock('fire_stone_%d' % i, rockm[i % 2], (FIRE[0] + math.cos(a) * .24, FIRE[1] + math.sin(a) * .24, fz - .01), .065, .75, i + 50, (1.1, .9))
    logm = mat('log', (.13, .07, .035), rough=.95); charm = mat('charcoal', (.03, .025, .02), rough=1)
    lb = B('logs', logm, .004, 2, wn=False); cb = B('log_ends', charm, .003, 2, wn=False)
    for i in range(6):
        a = i / 6 * math.tau + .3
        lb.cyl(.03, .034, .42, (FIRE[0] + math.cos(a) * .07, FIRE[1] + math.sin(a) * .07, fz + .06), (math.pi / 2 - .45, 0, a - math.pi / 2), segs=14)
    lb.cyl(.034, .034, .4, (FIRE[0], FIRE[1], fz + .04), (0, math.pi / 2, .6), segs=14)
    lb.build(); cb.cyl(.09, .1, .02, (FIRE[0], FIRE[1], fz + .015), segs=16); cb.build()
    emb = B('embers', mat('ember', (1, .25, .03), rough=.6, emit=(1, .3, .04), emit_s=4), 0, 1, smooth=True, wn=False)
    for i in range(9): emb.sphere(.025 + rnd.random() * .012, (FIRE[0] + rnd.uniform(-.07, .07), FIRE[1] + rnd.uniform(-.07, .07), fz + .03 + rnd.random() * .04), (1.3, 1, .6), 12, 8)
    emb.build()
    # tent (dome)
    tz = hs_at(*TENT)
    tm = mat('tent_fly', (.9, .38, .06), rough=.55, coat=.2); tin = mat('tent_dark', (.04, .045, .05), rough=.8); polem = mat('tent_pole', (.55, .56, .6), metal=1, rough=.35)
    bt_ = bmesh.new(); bmesh.ops.create_uvsphere(bt_, u_segments=40, v_segments=20, radius=1, calc_uvs=False)
    bmesh.ops.delete(bt_, geom=[v for v in bt_.verts if v.co.z < -1e-4], context='VERTS')
    for v in bt_.verts: v.co = Vector((v.co.x * .72, v.co.y * .55, v.co.z * .48))
    for f in bt_.faces: f.smooth = True
    obj_from_bm('tent', bt_, [tm], loc=(TENT[0], TENT[1], tz), rot=(0, 0, math.radians(-25)), solid=.006)
    db = B('tent_door', tin, .002, 2); db.cube((.01, .28, .26), (TENT[0] - .72 * math.cos(math.radians(25)) + .02, TENT[1] + .7 * 0, tz + .13), (0, 0, math.radians(-25))); db.build()
    pb = B('tent_poles', polem, .002, 2)
    for yy in (-.55, .55): pb.cyl(.008, .008, .02, (TENT[0], TENT[1] + yy * .0, tz + .005))
    pb.build()
    # backpack
    bpz = hs_at(1.05, -1.9)
    pk = B('backpack', mat('pack', (.04, .2, .24), rough=.85), .02, 3, wn=False); pk.cube((.2, .14, .34), (1.05, -1.9, bpz + .17), (0, 0, .5)); pk.cube((.17, .06, .18), (1.05 + .05, -1.9 - .09, bpz + .12), (0, 0, .5)); pk.build()
    pk2 = B('backpack_top', mat('pack_acc', (.75, .3, .08), rough=.8), .012, 3, wn=False); pk2.cube((.21, .15, .08), (1.05, -1.9, bpz + .36), (0, 0, .5)); pk2.cube((.2, .02, .3), (1.05 - .04, -1.9 + .08, bpz + .17), (0, 0, .5)); pk2.build()
    # log seats
    sb_ = B('seats', logm, .006, 2, wn=False)
    for ang, d in ((.4, .85), (2.6, .9)):
        sx, sy = FIRE[0] + math.cos(ang) * d, FIRE[1] + math.sin(ang) * d; z_ = hs_at(sx, sy)
        sb_.cyl(.075, .075, .55, (sx, sy, z_ + .075), (0, math.pi / 2, ang + math.pi / 2), segs=18)
    sb_.build()
    # lantern
    lz = hs_at(FIRE[0] + math.cos(.4) * .85, FIRE[1] + math.sin(.4) * .85) + .17
    lx, ly = FIRE[0] + math.cos(.4) * .85, FIRE[1] + math.sin(.4) * .85
    lm = B('lantern_body', mat('lantern_metal', (.05, .05, .055), metal=.9, rough=.4), .003, 2); lm.cyl(.035, .035, .008, (lx, ly, lz)); lm.cyl(.03, .036, .008, (lx, ly, lz + .105)); lm.torus(.028, .003, (lx, ly, lz + .125), (math.pi / 2, 0, 0), 24, 8); lm.build()
    lg_ = B('lantern_glass', mat('lantern_glow', (1, .75, .35), rough=.2, emit=(1, .62, .22), emit_s=6), 0, 1); lg_.cyl(.026, .026, .09, (lx, ly, lz + .054), segs=20); lg_.build()
    # trekking poles leaning on tent
    tp = B('poles', mat('pole', (.1, .1, .12), metal=.8, rough=.4), .002, 2)
    for k, (ox, oy) in enumerate(((1.28, -1.75), (1.38, -1.72))):
        z0 = hs_at(ox, oy); tp.cyl(.008, .008, 1.1, (ox, oy, z0 + .5), (.25, .05 * k, 0)); 
    tp.build()
    export('nature')


# ---------------------------------------------------------------- GAMING / PUBG
def camo_image():
    S = 256; px = []
    for j in range(S):
        for i in range(S):
            a = fbm(i / 38, j / 38, 3, 61); b = fbm(i / 25 + 9, j / 25, 3, 62)
            c = (.1, .12, .05)
            if a > .52: c = (.16, .15, .08)
            if b > .58: c = (.06, .07, .035)
            if a < .38: c = (.2, .17, .1)
            f = .88 + .24 * hash2(i, j, 5); px += [c[0] * f, c[1] * f, c[2] * f, 1.0]
    return make_image('camo_tex', S, S, px)

def lathe(name, pts, material, loc=(0, 0, 0), rot=(0, 0, 0), steps=72, smooth=True):
    bm = bmesh.new(); vs = [bm.verts.new((r, 0, z)) for r, z in pts]; es = [bm.edges.new((a, b)) for a, b in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), dvec=(0, 0, 0), angle=math.tau, steps=steps)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = smooth
    return obj_from_bm(name, bm, [material], loc=loc, rot=rot)

def build_gaming():
    reset()
    OXP, OXH, OXN, OXD = 0, .4, -.5, .95
    # ---- gamepad: fused ellipsoids -> voxel remesh = one smooth shell
    shell = mat('pad_shell', (.9, .9, .92), rough=.32, coat=.6, coat_rough=.15); blk = mat('pad_black', (.012, .012, .016), rough=.28, coat=.5)
    rub = mat('pad_rubber', (.02, .02, .022), rough=.85); glow = mat('pad_light', (.1, .4, 1), rough=.3, emit=(.1, .45, 1), emit_s=5)
    sbm = bmesh.new()
    for loc, sc_, u, v in [((0, 0, 0), (.06, .036, .02), 48, 28), ((.05, -.04, -.004), (.032, .07, .022), 48, 28), ((-.05, -.04, -.004), (.032, .07, .022), 48, 28), ((.03, 0, 0), (.04, .045, .02), 32, 20), ((-.03, 0, 0), (.04, .045, .02), 32, 20)]:
        bmesh.ops.create_uvsphere(sbm, u_segments=u, v_segments=v, radius=1, matrix=M(loc, (0, 0, 0), sc_))
    ob = obj_from_bm('pad_shell', sbm, [shell]); rm = ob.modifiers.new('rm', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = .0021; rm.use_smooth_shade = True
    bk = B('pad_black', blk, .001, 2); bk.sphere(1, (0, .008, .008), (.034, .034, .014), 32, 16)
    for sx in (-1, 1): bk.sphere(1, (sx * .05, -.04, .0045), (.027, .06, .016), 32, 16)
    ob2 = bk.build()
    lt = B('pad_lightbar', glow, 0, 1); lt.torus(.026, .0016, (0, .008, .0146), (0, 0, 0), 48, 8); lt.build()
    st = B('pad_sticks', rub, .0012, 3)
    for sx in (-1, 1):
        st.cyl(.0105, .0105, .0075, (sx * .033, -.028, .02)); st.cyl(.0145, .0128, .006, (sx * .033, -.028, .0245), segs=40)
    st.build()
    ds = B('pad_dpad', mat('pad_dpad_m', (.93, .93, .95), rough=.3, coat=.5), .0008, 2); ds.cube((.0095, .028, .005), (-.056, .02, .019)); ds.cube((.028, .0095, .005), (-.056, .02, .019)); ds.build()
    bt_ = [('pad_btn_g', (.1, .75, .45), 0, 1), ('pad_btn_r', (.9, .15, .2), 1, 0), ('pad_btn_b', (.2, .5, 1), 0, -1), ('pad_btn_p', (1, .45, .75), -1, 0)]
    for nm, col, bx, by in bt_:
        b = B(nm, mat(nm + '_m', col, rough=.3, coat=.6, emit=col, emit_s=.6), .0005, 2); b.cyl(.0072, .0072, .006, (.056 + bx * .0185, .02 + by * .0185, .0205), segs=28); b.build()
    tb = B('pad_trig', mat('pad_trig_m', (.9, .9, .92), rough=.35, coat=.4), .002, 3, wn=False)
    for sx in (-1, 1): tb.cube((.042, .018, .014), (sx * .074, .042, -.004), (0, 0, -sx * .22)); 
    tb.build()
    tp_ = B('pad_touch', mat('pad_touch_m', (.02, .02, .03), rough=.2, coat=1, coat_rough=.02), .001, 2); tp_.cube((.06, .028, .003), (0, .0, .0165)); tp_.build()
    for o in [o for o in bpy.context.scene.objects if o.name.startswith('pad_')]: o.location.x += OXP
    # ---- level 3 helmet
    camo = mat('helmet_camo', (1, 1, 1), rough=.82, image=camo_image()); strap = mat('helmet_strap', (.03, .03, .03), rough=.9); metalm = mat('helmet_metal', (.07, .07, .08), metal=1, rough=.4)
    hb = bmesh.new(); bmesh.ops.create_uvsphere(hb, u_segments=64, v_segments=32, radius=1, calc_uvs=True)
    bmesh.ops.delete(hb, geom=[v for v in hb.verts if v.co.z < -.04], context='VERTS')
    for v in hb.verts:
        v.co = Vector((v.co.x * .12, v.co.y * .145, v.co.z * .12))
        if v.co.z < .004: v.co.x *= 1.0; v.co.y *= 1.0
        v.co.y += (.02 * v.co.z / .1) * 0; v.co.y -= .01 * (v.co.y > 0) * (v.co.z / .1)
    for f in hb.faces: f.smooth = True
    obj_from_bm('helmet_dome', hb, [camo], loc=(OXH, 0, .0), solid=.004)
    rim = B('helmet_rim', strap, .001, 2); rim.torus(.12, .004, (OXH, -.003, -.036), (0, 0, 0), 64, 8); 
    rim.build()
    mt = B('helmet_mount', metalm, .002, 3); mt.cube((.04, .01, .036), (OXH, .142, .06), (0, 0, 0)); mt.cube((.026, .018, .016), (OXH, .152, .062)); mt.build()
    sp = B('helmet_strap', strap, .0015, 2)
    for sx in (-1, 1): sp.cube((.006, .02, .09), (OXH + sx * .115, .0, -.085), (0, .12 * sx, 0)); 
    sp.build()
    # ---- frying pan
    iron = mat('pan_iron', (.045, .045, .05), metal=.75, rough=.42); inner = mat('pan_inner', (.02, .02, .022), metal=.55, rough=.3, coat=.25)
    pan_pts = [(0, 0), (.095, 0), (.105, .004), (.12, .026), (.123, .033), (.121, .036), (.116, .034), (.11, .028), (.096, .01), (0, .008)]
    lathe('pan_body', pan_pts, iron, loc=(OXN, 0, 0), steps=96)
    hb2 = B('pan_handle', iron, .003, 3); hb2.cyl(.013, .009, .21, (OXN + .24, 0, .028), (0, math.pi / 2, 0), segs=24); hb2.cube((.04, .03, .008), (OXN + .126, 0, .025)); hb2.torus(.0075, .003, (OXN + .353, 0, .028), (math.pi / 2, 0, 0), 24, 8); hb2.build()
    # ---- roast chicken dinner (fused blobs + planar-UV skin texture)
    plate = mat('plate', (.95, .94, .9), rough=.2, coat=.9, coat_rough=.04)
    lathe('dinner_plate', [(0, .002), (.1, .002), (.12, .008), (.13, .018), (.128, .019), (.118, .011), (.1, .006), (0, .006)], plate, loc=(OXD, 0, 0), steps=72)
    SKS = 256; spx = []
    for j in range(SKS):
        for i in range(SKS):
            a = fbm(i / 40, j / 40, 3, 71); f = fbm(i / 6, j / 6, 2, 73)
            k = max(0.0, min(1.0, (a - .3) * 1.6)); base = (.64 - .16 * k, .3 - .13 * k, .075 - .035 * k)
            m = .92 + .16 * f; c = (base[0] * m, base[1] * m, base[2] * m)
            spx += [c[0], c[1], c[2], 1.0]
    chick = mat('chicken_skin', (1, 1, 1), rough=.42, coat=.28, coat_rough=.25, image=make_image('skin_tex', SKS, SKS, spx))
    cbm = bmesh.new()
    def blob(loc, scl, rot=(0, 0, 0)): bmesh.ops.create_uvsphere(cbm, u_segments=40, v_segments=24, radius=1, matrix=M(loc, rot, scl))
    cx, z0 = OXD, .052
    blob((cx, 0, z0), (.112, .08, .058)); blob((cx + .028, 0, z0 + .03), (.082, .06, .038)); blob((cx - .092, 0, z0 - .004), (.05, .048, .042))
    for sy in (-1, 1):
        blob((cx - .03, sy * .066, z0 - .002), (.062, .038, .04), (0, 0, sy * .5))
        blob((cx - .09, sy * .1, z0 + .002), (.044, .025, .025), (0, 0, sy * .85))
        blob((cx - .128, sy * .12, z0 + .002), (.026, .014, .014), (0, 0, sy * .85))
        blob((cx + .055, sy * .072, z0 + .018), (.04, .016, .022), (0, 0, -sy * .4))
    tmp = obj_from_bm('tmp_chicken', cbm, [chick]); rmm = tmp.modifiers.new('rm', 'REMESH'); rmm.mode = 'VOXEL'; rmm.voxel_size = .0036; rmm.use_smooth_shade = True
    dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); bpy.data.objects.remove(tmp)
    bm2 = bmesh.new(); bm2.from_mesh(me2); uvl = bm2.loops.layers.uv.verify()
    for f in bm2.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for l in f.loops:
            c_ = l.vert.co; l[uvl].uv = ((c_.y * 6, c_.z * 6) if nx >= ny and nx >= nz else (c_.x * 6, c_.z * 6) if ny >= nz else (c_.x * 6, c_.y * 6))
        f.smooth = True
    obj_from_bm('dinner_chicken', bm2, [chick])
    bonec = mat('chicken_bone', (.92, .88, .78), rough=.45)
    bn = B('dinner_bones', bonec, .0006, 2)
    for sy in (-1, 1):
        bn.cyl(.006, .0065, .05, (cx - .165, sy * .135, z0 + .002), (0, math.pi / 2, sy * .85 * 0 + 0), segs=14) if False else None
        d_ = Vector((-math.cos(.85), sy * math.sin(.85), 0)); p0 = Vector((cx - .135, sy * .125, z0 + .002)); p1 = p0 + d_ * .045
        bone(bn, tuple(p0), tuple(p1), .0062, .0055, 14); bn.sphere(.0095, tuple(p1 + d_ * .004), (1, 1, 1), 14, 8); bn.sphere(.0082, tuple(p1 + d_ * .004 + Vector((0, sy * .008, .008)) * 1), (1, 1, 1), 12, 8)
    bn.build()
    herb = mat('herb', (.04, .3, .05), rough=.55, coat=.2); gb = B('dinner_garnish', herb, 0, 1, wn=False)
    for i in range(9): a = i * 2.4; gb.sphere(1, (cx + .09 + math.cos(a) * .03, -.07 + math.sin(a) * .035, .016 + .003 * i), (.022, .0095, .003), 12, 6)
    gb.build()
    pot = mat('potato', (.78, .5, .16), rough=.55, coat=.2); pb = B('dinner_potatoes', pot, 0, 1, wn=False)
    for k, (px_, py_) in enumerate(((.07, .075), (.1, .035), (.085, .095), (-.02, -.11), (.05, -.095))): pb.sphere(1, (cx + px_, py_, .02), (.024 + .004 * (k % 2), .018, .016), 16, 10)
    pb.build()
    lem = mat('lemon', (.95, .78, .08), rough=.4, coat=.5); lb = B('dinner_lemon', lem, 0, 1, wn=False); lb.sphere(1, (cx + .1, -.03, .026), (.03, .018, .02), 20, 12); lb.build()
    export('gaming')
