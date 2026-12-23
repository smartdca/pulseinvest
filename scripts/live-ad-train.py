#!/usr/bin/env python3
"""Build a sponsor-wrapped train for Live (station-test) from the standard train pictures.

The wrap is a template: a new sponsor only needs its own logo (SVG), link and body colour.
The body is black, white or a brand colour (#rrggbb, logo drawn white unless --ink is given); on a white body --ink colours the logo.

    python3 scripts/live-ad-train.py --name tv \
        --logo media/live/ads/tradingview/full-logo-white.svg \
        --url "https://www.tradingview.com/?aff_id=1173907" --body black

    python3 scripts/live-ad-train.py --name kraken \
        --logo media/live/ads/kraken/full-logo-black.svg \
        --url "https://dcacafe.com/go/kraken" --body white --ink "#2824B6" --qr-edge shadow

Output: station-test/trains/<name>/  seg0 w0..w5 door rear (each with a _b motion-blur twin), at --scale times the
standard size. w0..w5 are the six window sections of a car, left to right as seen when the train has stopped:
  w0 plain wrap | w1 destination sign kept | w2-w4 the big logo | w5 the QR sticker (with a small "AD")
--color keeps the logo's own colours (a two-colour logo such as DCAcafe's candle + D): the colours are painted with the same
perspective and light as a one-colour logo. Without it the logo is one flat colour (--ink, white on a dark body).
Pick a body the colours show up on (white suits most; a colour that is also in the logo disappears into the body).
Needs: numpy scipy pillow qrcode cairosvg
"""
import argparse, io, os
import numpy as np
import cairosvg, qrcode
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates, uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument('--name', required=True)
ap.add_argument('--logo', required=True, help='full logo (mark + name) as SVG, one colour')
ap.add_argument('--url', required=True)
ap.add_argument('--body', default='black', help='black, white, or a brand colour as #rrggbb (logo drawn white)')
ap.add_argument('--scale', type=int, default=2)
ap.add_argument('--root', default=os.path.join(os.path.dirname(__file__), '..', 'station-test', 'trains'))
ap.add_argument('--ink', default=None, help='logo colour on a white body as #rrggbb (default near-black)')
ap.add_argument('--logo-h', type=float, default=0.056, help='big logo height (raise it for a compact logo, e.g. a tall mark beside short letters)')
ap.add_argument('--color', action='store_true', help="keep the logo's own colours instead of painting it one colour")
ap.add_argument('--mark-frac', type=float, default=None, help='the mark for the train front = this fraction of the logo width from the left (default: found from the widest gap)')
ap.add_argument('--logo-dy', type=float, default=0.0, help='move the big logo down (v units); the room below the window band can be used')
ap.add_argument('--logo-dx', type=float, default=0.0, help='move the big logo along the car (G units, + = toward the QR)')
ap.add_argument('--qr-side', type=float, default=0.074, help='QR sticker side (v units)')
ap.add_argument('--qr-dy', type=float, default=0.0, help='move the QR sticker down (v units)')
ap.add_argument('--cab-h', type=float, default=0.050, help='logo height on the cab side (v units)')
ap.add_argument('--qr-edge', choices=['none', 'frame', 'shadow'], default='none', help='set the QR sticker off a light body')
ap.add_argument('--sprite', default=None, help='a character sprite (png, with a .json of scale/x/y beside it) placed on the stopped view of sections w0-w2')
A = ap.parse_args()
SRC = os.path.join(A.root, 'standard'); OUT = os.path.join(A.root, A.name); os.makedirs(OUT, exist_ok=True)
SC = A.scale
TINT = np.array([int(A.body[i:i+2], 16) for i in (1, 3, 5)], float) if A.body.startswith('#') else None
DARK = A.body == 'black' or TINT is not None
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'

# ---- geometry of the standard pictures (car-image pixels) ----
V2x = -1672.0                      # vanishing point the page uses to chain sections
VPx, VPy = -1722.0, 356.0          # where the car side's horizontal lines meet, in the pictures themselves
AB = (-0.135-0.145)/(-0.1198-0.13) # vertical stretch the page applies to the pictures
LW = np.log((600-V2x)/(345-V2x))   # one window section, in log units
BAND0, BAND1 = 0.047, 0.127        # body band below the windows (v = t*AB)
BC = (BAND0+BAND1)/2

# ---- artwork laid out flat: x = G (log units along the car), y = v ----
R = 5000; VMIN, VMAX = -0.16, 0.16
GW, GH = int(6*LW*R)+2, int((VMAX-VMIN)*R)
gx = lambda G: int(round(G*R)); gy = lambda v: int(round((v-VMIN)*R))

def svg_cov(path, width):
    png = cairosvg.svg2png(url=path, output_width=width)
    im = Image.open(io.BytesIO(png)).convert('RGBA')
    a = np.asarray(im).astype(float); cov = a[..., 3]/255
    ys, xs = np.where(cov > 0.02)
    box = (xs.min(), ys.min(), xs.max()+1, ys.max()+1)
    pre = (a[..., :3]*cov[..., None]).astype('uint8')       # colour x coverage (premultiplied), so resizing keeps clean edges
    return Image.fromarray((cov*255).astype('uint8')).crop(box), Image.fromarray(pre).crop(box)

def fit(im, h, wmax):
    """scale to height h (v units), or narrower so it is no wider than wmax (G units)"""
    w = im.width*h/im.height
    if w > wmax: h *= wmax/w; w = wmax
    return im.resize((max(1, int(w*R)), max(1, int(h*R))), Image.LANCZOS)

lock, lock_c = svg_cov(A.logo, 4000)
# the mark alone = everything left of the widest empty column gap
la = np.asarray(lock) > 20; cols = la.any(0)
gaps, run = [], None
for x, c in enumerate(cols):
    if not c and run is None: run = x
    if c and run is not None: gaps.append((x-run, run, x)); run = None
mark = lock.crop((0, 0, int(lock.width*A.mark_frac), lock.height)) if A.mark_frac else (lock.crop((0, 0, max(gaps)[1], lock.height)) if gaps else lock)
mark_c = lock_c.crop((0, 0, mark.width, lock.height))

def layer(): return Image.new('L', (GW, GH), 0)
art, panel, qrl, adl, edge = layer(), layer(), layer(), layer(), layer()
artc = Image.new('RGB', (GW, GH), (0, 0, 0))               # the logo's colours x coverage, for --color
def paste(L, im, cxG, cyv, anchor='c'):
    x = gx(cxG) - (im.width if anchor == 'r' else im.width//2)
    L.paste(255, (x, gy(cyv)-im.height//2), im)

# big logo: between the destination sign and the QR, as large as the band allows, kept clear of the sign
lk = fit(lock, A.logo_h, 0.36)
paste(art, lk, 3.5*LW + 0.007 + A.logo_dx, BC + A.logo_dy)
lkc = lock_c.resize(lk.size, Image.LANCZOS); artc.paste(lkc, (gx(3.5*LW + 0.007 + A.logo_dx) - lk.width//2, gy(BC + A.logo_dy) - lk.height//2))
# QR sticker on the section nearest the camera
q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=0, box_size=1)
q.add_data(A.url); q.make(fit=True)
mods = np.array(q.get_matrix(), dtype=bool); n = mods.shape[0]
SIDE = A.qr_side; QC = BC + A.qr_dy; quiet = SIDE*2/(n+4); ps = int(SIDE*R)
pan = Image.new('L', (ps, ps), 0); ImageDraw.Draw(pan).rounded_rectangle((0, 0, ps-1, ps-1), radius=int(ps*0.06), fill=255)
paste(panel, pan, 5.5*LW, QC)
if A.qr_edge == 'frame':      # thin grey ring hugging the sticker
    bw = max(2, int(ps*0.03)); ring = Image.new('L', (ps+2*bw, ps+2*bw), 0); d = ImageDraw.Draw(ring)
    d.rounded_rectangle((0, 0, ring.width-1, ring.height-1), radius=int(ps*0.06)+bw, fill=255)
    d.rounded_rectangle((bw, bw, bw+ps-1, bw+ps-1), radius=int(ps*0.06), fill=0)
    paste(edge, ring, 5.5*LW, QC)
elif A.qr_edge == 'shadow':   # soft shadow a little below the sticker
    from PIL import ImageFilter
    pad = int(ps*0.25); sh = Image.new('L', (ps+2*pad, ps+2*pad), 0)
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad, pad+ps-1, pad+ps-1), radius=int(ps*0.06), fill=255)
    sh = sh.filter(ImageFilter.GaussianBlur(ps*0.06)); paste(edge, sh, 5.5*LW, QC + SIDE*0.06)
qs = int((SIDE-2*quiet)*R)
paste(qrl, Image.fromarray((mods*255).astype('uint8')).resize((qs, qs), Image.NEAREST), 5.5*LW, QC)
# "AD" just above the sticker, right-aligned to it
f = ImageFont.truetype(FONT, int(0.0105*R)); t = Image.new('L', (int(0.05*R), int(0.016*R)), 0)
ImageDraw.Draw(t).text((t.width, t.height//2), 'AD', font=f, fill=255, anchor='rm')
paste(adl, t, 5.5*LW + SIDE/2, BAND0 - 0.0115, anchor='r')
LAY = [np.asarray(x).astype(float)/255 for x in (art, panel, qrl, adl, edge)]
LAYC = np.asarray(artc).astype(float)

# QR click area in w5 picture pixels (1x), for the page
qx = (345 - V2x)*np.exp(0.5*LW) - (345 - V2x)                 # centre of the section in G -> picture x
qcar = 345 + qx; qt = QC/AB; qy = VPy + qt*(qcar - VPx)
hw = (qcar - V2x)*SIDE/2; hh = SIDE/AB/2*(qcar - VPx)
print('QR hit box (w5, 1x px): x=%d y=%d w=%d h=%d' % (qx-hw, qy-hh, 2*hw, 2*hh))

def sample(L, G, v):
    return map_coordinates(L, [(v-VMIN)*R, G*R], order=1, mode='constant', cval=0)

# ---- painting ----
def load(name):
    im = Image.open(os.path.join(SRC, name+'.webp')).convert('RGBA')
    big = im.resize((im.width*SC, im.height*SC), Image.LANCZOS)
    return np.asarray(big).astype(float), im.size

def rrect_mask(px, py, rects):
    m = np.zeros(px.shape, bool)
    for x0, y0, x1, y1, r in rects:
        dx = np.maximum(np.maximum(x0+r-px, px-(x1-r)), 0); dy = np.maximum(np.maximum(y0+r-py, py-(y1-r)), 0)
        m |= (px >= x0) & (px <= x1) & (py >= y0) & (py <= y1) & (dx*dx+dy*dy <= r*r)
    return m

def win_mask(px, t, rects):   # rounded rects in (picture x, t*2100) space, follows the car's perspective
    return rrect_mask(px, t*2100, [(x0, a*2100, x1, b*2100, r) for x0, x1, a, b, r in rects])

def poly_mask(shape, polys):
    m = Image.new('L', (shape[1], shape[0]), 0); d = ImageDraw.Draw(m)
    for p in polys: d.polygon([(x*SC, y*SC) for x, y in p], fill=255)
    return np.asarray(m) > 0

def recolor(rgb):
    L = rgb @ [0.299, 0.587, 0.114]
    if TINT is not None:   # brand colour: keep the steel's light and seams as shading, highlights stay a little bright
        k = np.clip(0.52 + 0.48*L/165, 0.35, 1.25)[..., None]
        return L, TINT*k + 0.45*np.maximum(0, L-215)[..., None]
    base = (7 + 0.12*L + 0.55*np.maximum(0, L-205)) if DARK else (150 + 0.42*L)
    return L, np.repeat(base[..., None], 3, -1)

def logo_fg(L, shape, col=None):
    """paint colour of the logo for each pixel: one flat colour, or (--color) the logo's own colours lit like the body"""
    if A.color and col is not None:
        return col*np.clip(0.86+0.14*L/165, 0.78, 1.04)[..., None]
    return (255*np.clip(0.8+0.2*L/165, 0.75, 1.0))[..., None].repeat(3, -1) if DARK and not A.ink else np.broadcast_to(np.array([int(A.ink[i:i+2], 16) for i in (1, 3, 5)], float) if A.ink else np.full(3, 18.0), shape+(3,))

def blur_rgba(rgba, blur=41):
    res = np.clip(rgba, 0, 255).astype('uint8')
    a = res[..., 3:].astype(float)/255; pre = res[..., :3]*a; k = blur*SC
    pb = uniform_filter1d(pre, k, axis=1, mode='nearest'); ab = uniform_filter1d(a, k, axis=1, mode='nearest')
    rb = np.where(ab > 1e-3, pb/np.maximum(ab, 1e-3), 0)
    return np.dstack([np.clip(rb, 0, 255), a*255]).astype('uint8')

def save(name, rgba, blur=41, blurred=None):
    res = np.clip(rgba, 0, 255).astype('uint8')
    Image.fromarray(res).save(os.path.join(OUT, name+'.webp'), quality=90, method=6)
    bl = blur_rgba(rgba, blur) if blurred is None else np.clip(blurred, 0, 255).astype('uint8')
    Image.fromarray(bl).save(os.path.join(OUT, name+'_b.webp'), quality=86, method=6)

# a sprite is drawn once in the stopped view (1600x900, the page's own layout) and cut into the section pictures it covers.
# Per section: where the picture's corner lands on screen (X, Y) and its size on screen (sk, per car-image unit) in that view.
SPRITE_VIEW = {'w3': (711.677, 1.038, 1.07999), 'w2': (467.188, 49.174, 0.95878), 'w1': (250.140, 91.908, 0.85117), 'w0': (57.453, 129.846, 0.75564)}   # w3: only the motion blur reaches it
AC = -0.000716573

def add_sprite(out, rgb_a, rgb=None, kmask=None, hole=None, px=None, t=None, blur=0):
    from scipy.ndimage import map_coordinates as mc
    if not A.sprite or out not in SPRITE_VIEW: return rgb_a
    meta = __import__('json').load(open(os.path.splitext(A.sprite)[0] + '.json'))
    sp = np.asarray(Image.open(A.sprite).convert('RGBA')).astype(float)
    a_ = sp[..., 3:]/255; pm = np.dstack([sp[..., :3]*a_, a_*255])          # premultiplied
    X, Y, sk = SPRITE_VIEW[out]; a = sk/SC
    if blur:    # motion blur along the car, done on the whole character so it carries across the section edges
        kb = max(1, int(round(blur*SC*a*meta['scale'])))
        pm = np.pad(pm, ((0, 0), (kb, kb), (0, 0))); pm = uniform_filter1d(pm, kb, axis=1, mode='constant')
        meta = dict(meta, x=meta['x'] - kb/meta['scale'])      # the padded picture starts kb pixels further left
    H, W = rgb_a.shape[:2]
    j, i = np.mgrid[0:H, 0:W].astype(float); u = i+0.5; v = j+0.5
    sx = X + a*u; sy = Y + a*(AC*u + AB*v)
    cx = (sx - meta['x'])*meta['scale'] - 0.5; cy = (sy - meta['y'])*meta['scale'] - 0.5
    inside = (cx > -1) & (cx < pm.shape[1]) & (cy > -1) & (cy < pm.shape[0])
    if not inside.any(): return rgb_a
    # the sprite is larger than the picture's pixels on screen, so average it down first (about scale*a pixels per picture pixel)
    from scipy.ndimage import uniform_filter
    k = max(1, int(round(meta['scale']*a)))
    chans = [mc(uniform_filter(pm[..., c], k) if k > 1 else pm[..., c], [cy, cx], order=1, mode='constant', cval=0) for c in range(4)]
    pr = np.stack(chans, -1)
    al = pr[..., 3:]/255
    # the character is printed on the car, so the car's own lines run across it: the horizontal fold lines (read from the steel
    # along lines of constant t, so they follow the car's perspective) and the panel seams at the section edges.
    # Nothing is read from windows or the sign, and the window part takes the same row light as the steel beside it, so there is no step at the window edge (opaque, no reflections).
    if rgb is not None:
        from scipy.ndimage import gaussian_filter, gaussian_filter1d, median_filter
        L = rgb.astype(float) @ [0.299, 0.587, 0.114]
        bad = (gaussian_filter(kmask.astype(float), 6*SC) > 0.02)
        if hole is not None and hole.any(): bad |= gaussian_filter(hole.astype(float), 6*SC) > 0.02
        Hh, Ww = L.shape
        # rows: bin by t (fine), median of the valid steel in the middle of the section
        tb = np.round((t - t.min())/(t.max() - t.min())*(Hh-1)).astype(int)
        mid = (px > 20) & (px < 235) & ~bad & (rgb.sum(-1) > 60)
        prof = np.zeros(Hh); cnt = np.zeros(Hh)
        np.add.at(prof, tb[mid], L[mid]); np.add.at(cnt, tb[mid], 1)
        ok = cnt > 8; prof = np.where(ok, prof/np.maximum(cnt, 1), np.nan)
        idx = np.arange(Hh); prof = np.interp(idx, idx[ok], prof[ok])        # rows with no steel (window, sign) are carried across
        smooth = gaussian_filter1d(prof, 40*SC, mode='nearest')
        rowk = np.clip(prof/np.maximum(smooth, 20), 0.6, 1.15)
        broad = np.clip(0.82+0.18*smooth/165, 0.75, 1.05)
        rel = (rowk*broad)[tb]
        # seams: columns near the section edges, relative to the rows
        edge = (px < 6) | (px > 248)
        colr = np.ones(Ww)
        for u in np.where(edge[0])[0]:
            v_ = ~bad[:, u] & (rgb[:, u].sum(-1) > 60)
            if v_.sum() > 50: colr[u] = np.clip(np.median(L[v_, u]/np.maximum(prof[tb[v_, u]], 20)), 0.7, 1.1)
        k_ = rel          # no vertical lines on the character: the seams between sections are left out
        # the window frame shows through as a crease, like the fold line below it: only thin light and shade along the frame's edges,
        # nothing laid over the character. Light from the upper left: edges facing it catch light, the far edges fall into shade.
        if kmask.any():
            from scipy.ndimage import distance_transform_edt as edt
            dout = edt(~kmask)
            def crease(m, sig):
                g = gaussian_filter(m.astype(float), sig*SC, mode='nearest')
                gy, gx = np.gradient(g)
                e = -gy                                         # horizontal edges only (+ where the edge faces up); no vertical lines
                return e/np.maximum(np.abs(e).max(), 1e-9)
            c = 0.08*crease(kmask, 0.9) + 0.05*crease(dout < 7*SC, 0.9)
            k_ = k_*(1 + c*2.2)
        col = pr[..., :3]/np.maximum(al, 1e-3)*k_[..., None]
        pr = np.dstack([col*al, al*255])
    res = rgb_a.astype(float)
    res[..., :3] = res[..., :3]*(1-al) + pr[..., :3]
    res[..., 3:] = np.maximum(res[..., 3:], pr[..., 3:])
    return np.clip(res, 0, 255).astype('uint8')

def paint(name, out, x0, keep, G0=None, extra=None, blur=41):
    im, _ = load(name)
    H, W = im.shape[:2]
    py, px = np.mgrid[0:H, 0:W].astype(float); px = (px+0.5)/SC; py = (py+0.5)/SC
    cx = x0 + px; t = (py - VPy)/(cx - VPx)
    rgb = im[..., :3]; L, body_c = recolor(rgb)
    body = (im[..., 3] > 0) & ~keep(px, py, t, rgb)
    if G0 is not None:
        G = G0 + np.log((cx - V2x)/(345 - V2x)); v = t*AB
        a, pn, qq, ad, ed = (sample(Lr, G, v) for Lr in LAY)
        col = np.stack([sample(LAYC[..., k]/255, G, v) for k in range(3)], -1)*255/np.maximum(a, 1e-3)[..., None] if A.color else None
        fg = logo_fg(L, L.shape, col)
        body_c = body_c*(1-a[..., None]) + fg*a[..., None]
        if A.qr_edge == 'shadow': body_c = body_c*(1-0.30*ed[..., None])
        sticker = 250*np.clip(L/170, 0.85, 1.05)*(1-qq) + 12*qq
        body_c = body_c*(1-pn[..., None]) + sticker[..., None]*pn[..., None]
        if A.qr_edge == 'frame': body_c = body_c*(1-ed[..., None]) + (150*np.clip(L/170, 0.85, 1.05))[..., None]*ed[..., None]
        adc = 150 if DARK else 90
        body_c = body_c*(1-ad[..., None]) + adc*ad[..., None]
    if extra is not None: body_c = extra(body_c, px, py, L)
    out_rgb = rgb.copy(); out_rgb[body] = body_c[body]
    km = win_mask(px, t, WIN) if A.sprite and out in SPRITE_VIEW else None
    hl = (keep(px, py, t, rgb) & ~km) if km is not None else None
    base = np.dstack([out_rgb, im[..., 3]])
    if km is not None:
        save(out, add_sprite(out, base, rgb, km, hl, px, t), blur,
             blurred=add_sprite(out, blur_rgba(base, blur), rgb, km, hl, px, t, blur=blur))
    else:
        save(out, base, blur)

def yellow(rgb, py, y_min=560):
    """the yellow door threshold strips (kept); flags and stickers higher up are wrapped over"""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (r > b + 40) & (g > 0.55*r) & (r - b > 0.25*r) & (py > y_min)

WIN = [(12, 175, -0.0732, 0.0242, 15)]
SIGN = [[(2, 455), (254, 465), (254, 543), (2, 526)]]
for p in range(6):
    src = 'wins' if p == 1 and not A.sprite else 'win'      # with a character on the car the destination sign is left off
    def keep(px, py, t, rgb, p=p):
        k = win_mask(px, t, WIN)
        if p == 1 and not A.sprite: k |= poly_mask(px.shape, SIGN)
        return k
    paint(src, 'w%d' % p, 345, keep, G0=p*LW)

if A.sprite:   # plain wrap for the windows that are not part of a full car (w0 carries part of the character)
    paint('win', 'wp', 345, lambda px, py, t, rgb: win_mask(px, t, WIN), G0=0)

DOOR = [(68, 151, -0.0745, 0.0255, 13), (186, 277, -0.0745, 0.0255, 13)]
paint('door', 'door', 600, lambda px, py, t, rgb: win_mask(px, t, DOOR) | yellow(rgb, py))

REAR = [(76, 200, 132, 402, 12), (140, 200, 202, 402, 12)]
paint('rear', 'rear', 80, lambda px, py, t, rgb: rrect_mask(px, py, REAR) | yellow(rgb, py))

# cab: side windows, windscreen with headlights and the undercarriage stay as photographed
CAB_RECTS = [(63, 197, 228, 410, 16), (374, 174, 461, 419, 12), (496, 167, 589, 419, 12), (782, 151, 883, 419, 10)]
CAB_POLYS = [[(992, 58), (1250, 92), (1385, 138), (1455, 250), (1482, 430), (1466, 528), (1300, 574), (1180, 566),
              (1102, 494), (1086, 400), (1026, 196)],
             [(860, 688), (1510, 640), (1510, 840), (980, 840)]]
cab_lock = fit(lock, A.cab_h, 0.33)
cab_lock_c = lock_c.resize(cab_lock.size, Image.LANCZOS)
cab_layer = layer()
# the cab side runs from picture x 30 to 850 (car x 320..1140); centre the logo there
g_lo = np.log((290+30-V2x)/(345-V2x)); g_hi = np.log((290+850-V2x)/(345-V2x))
cab_art = Image.new('L', (int((g_hi-g_lo+0.2)*R), GH), 0)
cab_art.paste(255, (int(((g_hi-g_lo)/2+0.1)*R)-cab_lock.width//2, gy(BC)-cab_lock.height//2), cab_lock)
CAB = np.asarray(cab_art).astype(float)/255
cab_artc = Image.new('RGB', cab_art.size, (0, 0, 0)); cab_artc.paste(cab_lock_c, (int(((g_hi-g_lo)/2+0.1)*R)-cab_lock.width//2, gy(BC)-cab_lock.height//2))
CABC = np.asarray(cab_artc).astype(float)
markF = mark.resize((int(mark.width*58*SC/mark.height), 58*SC), Image.LANCZOS)
markFc = mark_c.resize(markF.size, Image.LANCZOS)
def cab_extra(body_c, px, py, L):
    H, W = px.shape
    # side logo
    G = np.log((290+px - V2x)/(345 - V2x)) - g_lo + 0.1; v = (py - VPy)/(290+px - VPx)*AB
    a = map_coordinates(CAB, [(v-VMIN)*R, G*R], order=1, mode='constant', cval=0)
    a[px > 870] = 0
    col = np.stack([map_coordinates(CABC[..., k]/255, [(v-VMIN)*R, G*R], order=1, mode='constant', cval=0) for k in range(3)], -1)*255/np.maximum(a, 1e-3)[..., None] if A.color else None
    fg = logo_fg(L, L.shape, col)
    body_c = body_c*(1-a[..., None]) + fg*a[..., None]
    # front face: the mark on the panel between the windscreen and the bumper
    m = Image.new('L', (W, H), 0)
    m.paste(255, (int(1250*SC - markF.width/2), int(616*SC - markF.height/2)), markF)
    b = np.asarray(m).astype(float)/255
    if A.color:
        mc = Image.new('RGB', (W, H), (0, 0, 0)); mc.paste(markFc, (int(1250*SC - markF.width/2), int(616*SC - markF.height/2)))
        fg = logo_fg(L, L.shape, np.asarray(mc).astype(float)/np.maximum(b, 1e-3)[..., None])
    return body_c*(1-b[..., None]) + fg*b[..., None]
paint('seg0', 'seg0', 290, lambda px, py, t, rgb: rrect_mask(px, py, CAB_RECTS) | poly_mask(px.shape, CAB_POLYS) | yellow(rgb, py),
      extra=cab_extra, blur=20)
print('done ->', OUT)
