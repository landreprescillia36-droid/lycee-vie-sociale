"""Bas de la planche « Tenues de plage » de Prescillia (docs/references/vetements/planche-plage-filles.png) :
détourage direct (fond bleuté, peau, chaussures retirés), mis à l'échelle des jeans, ajoutés à JEAN_ART (js/pantalons-art.js)."""
import json, os, re, numpy as np
from PIL import Image
from scipy import ndimage
R = os.path.join(os.path.dirname(__file__), '..')
IM = [np.array(Image.open(os.path.join(R, 'docs/references/vetements/' + f)).convert('RGB')).astype(float) for f in ('planche-plage-filles.png', 'planche-shorts-jean-filles.png')]
BG = np.array([232, 239, 250.])
# id, x0, x1, haut (taille), bas (ourlet), long ?
ITEMS = [('pplin', 972, 1214, 886, 1172, 1), ('ppblanc', 0, 243, 886, 1172, 1), ('ppbeige', 486, 729, 886, 1172, 1), ('ppfleurs', 729, 972, 886, 1172, 1),
         ('shjean', 0, 243, 244, 312, 0),
         # planche « Shorts en jean » (2e image, personnage 2,06 fois plus grand) : id, x0, x1, haut, bas, long, planche, bord de main à réparer
         ('shlong', 40, 400, 428, 622, 0, 1, 26), ('shdechire', 450, 810, 428, 608, 0, 1, 8), ('shfranc', 860, 1220, 433, 622, 0, 1, 26)]
K = 393 * .985 / (1172 - 886)          # échelle : pantalon long = hauteur des jeans
out = {}
for it in ITEMS:
    n, x0, x1, ya, yb, lg = it[:6]; pi = it[6] if len(it) > 6 else 0; fixw = it[7] if len(it) > 7 else 30
    a = IM[pi][ya:yb, x0:x1].copy(); H, W = a.shape[:2]; r, g, b = a[..., 0], a[..., 1], a[..., 2]
    L = a.mean(-1); sat = a.max(-1) - a.min(-1)
    bg = (np.linalg.norm(a - BG, axis=-1) < 16) | (((b > r + 4) & (L > 200) & (sat < 30)) if lg else False)
    skin = (L > 125) & (r > 110) & (r - b > 60) & ((r - g > 42) | ((r - g > 30) & (g - b > 47)))
    skin |= (L < 70) & (np.arange(H)[:, None] < 25)            # cheveux qui descendent jusqu'à la taille
    if pi == 1: skin |= (L < 62) & (sat < 30)                   # cheveux noirs derrière le short
    m = ~bg & ~skin
    if lg:   # chaussures (blanches, neutres) et leur ombre dans le bas
        yy = np.arange(H)[:, None]
        shoe = (yy > H - 30) & (((sat < 14) & (L > 222)) | (b > r))
        m &= ~shoe if n != 'ppblanc' else ~((yy > H - 34) & (L > 243) & (sat < 10))
    m = ndimage.binary_opening(m, iterations=2)
    lab, k = ndimage.label(m); m = lab == (np.argmax(ndimage.sum(m, lab, range(1, k + 1))) + 1)
    # bords du tissu : pris là où il n'y a ni main ni bras, lissés, puis tout l'intérieur est gardé (motifs bruns compris)
    Lx = np.array([np.where(m[y])[0].min() if m[y].any() else np.nan for y in range(H)]); Rx = np.array([np.where(m[y])[0].max() if m[y].any() else np.nan for y in range(H)])
    for E, f in ((Lx, np.maximum), (Rx, np.minimum)):
        v = np.nan_to_num(E, nan=np.nanmedian(E)); s = ndimage.median_filter(v, size=31 if lg else 11, mode='nearest')
        E[:] = ndimage.uniform_filter1d(s, 7, mode='nearest')
    top = np.where(m.any(1))[0].min(); bot = np.where(m.any(1))[0].max()
    full = np.zeros_like(m)
    for y in range(top, bot + 1):
        full[y, int(round(Lx[y])):int(round(Rx[y])) + 1] = True
    full &= ~bg | ~ndimage.binary_dilation(bg, iterations=0) if False else full
    # écart entre les jambes : le fond qui touche le bas reste transparent
    gapm = bg & full; gl, gk = ndimage.label(gapm)
    for g_ in range(1, gk + 1):
        ys_ = np.where(gl == g_)[0]
        if ys_.max() >= bot - 3 and ys_.size > 30: full &= gl != g_
    if lg: full &= ~(shoe if n != 'ppblanc' else ((yy > H - 34) & (L > 243) & (sat < 10)))
    # peau (mains) à l'intérieur du tissu : remplacée par le tissu voisin, ligne par ligne
    fix = full & skin & ((np.arange(W)[None, :] < Lx[:, None] + fixw) | (np.arange(W)[None, :] > Rx[:, None] - fixw))
    good = full & ~fix
    for y in np.where(fix.any(1))[0]:
        xs = np.where(good[y])[0]
        if len(xs):
            for xh in np.where(fix[y])[0]: a[y, xh] = a[y, xs[np.argmin(np.abs(xs - xh))]]
    m = full & ~(skin & ((np.arange(H)[:, None] < (14 if pi == 0 else 28)) | ((np.arange(H)[:, None] > H * .82) & (pi == 1))))
    m &= ~((np.arange(H)[:, None] < 14) & (L < 80)[:, :])      # mèches de cheveux sur la ceinture
    if not lg:   # short : trous de la ceinture bouchés, liseré de peau retiré sur le pourtour
        import cv2
        hole = ndimage.binary_fill_holes(m) & ~m
        hole |= ndimage.binary_fill_holes(m | ndimage.binary_closing(m, iterations=4)) & ~m & (np.arange(H)[:, None] < 16)
        m |= hole; src = a.clip(0, 255).astype(np.uint8)
        a = np.where(hole[..., None], cv2.inpaint(src, hole.astype(np.uint8), 4, cv2.INPAINT_TELEA).astype(float), a)
        rim = m & ~ndimage.binary_erosion(m, iterations=2); warm = (a[..., 0] - a[..., 2] > 55)
        m &= ~(rim & warm)
    rgba = np.dstack([a, m * 255.]).clip(0, 255).astype(np.uint8)
    ys, xs = np.where(m); bx0, bx1 = xs.min(), xs.max() + 1
    rgba = rgba[:, bx0:bx1]; Wc = rgba.shape[1]
    k_ = K if lg else 393 * .985 / 310 * (319 / 658 if pi == 1 else 1)
    img = Image.fromarray(rgba).resize((max(1, round(Wc * k_)), max(1, round(H * k_ * (1.02 if lg else 1)))), Image.LANCZOS)   # pantalons : un peu plus longs, le bas retombe sur les baskets
    if lg:   # finitions du bas (comme les bas de sport) : évasé, jambes séparées, ourlet arrondi sur la chaussure
        import importlib.util; sp = importlib.util.spec_from_file_location('sp', os.path.join(R, 'tools/sport-propre-lib.py')); lib = importlib.util.module_from_spec(sp); sp.loader.exec_module(lib)
        img = Image.fromarray(np.clip(lib.hem(np.array(img).astype(float), None, band=False, arc=.025, flare=-.10), 0, 255).astype(np.uint8))
    if n == 'ppblanc':   # pantalon blanc sur chaussures blanches : le bas des jambes prend la forme de celui en lin
        A = np.array(img); B = np.array(Image.open(os.path.join(R, 'assets/bas/jean-pplin.png')))
        hb = min(A.shape[0], B.shape[0]); y0 = int(hb * .8); W1 = A.shape[1]; W2 = B.shape[1]; d = (W2 - W1) // 2
        Bc = np.zeros_like(A[..., 3]); src = B[:, max(0, d):max(0, d) + W1, 3]; Bc[:src.shape[0], :src.shape[1]] = src
        import cv2
        tr = (A[..., 3] < 200).astype(np.uint8); A[..., :3] = cv2.inpaint(np.ascontiguousarray(A[..., :3]), tr, 6, cv2.INPAINT_TELEA)
        A[y0:, :, 3] = Bc[y0:]; img = Image.fromarray(A)
    img.save(os.path.join(R, 'assets/bas/jean-%s.png' % n))
    mm = np.array(img)[..., 3] > 128; h, w = mm.shape
    def half(y):
        xs = np.where(mm[min(h - 1, y)])[0]; return (xs.max() - xs.min()) / 2, (xs.max() + xs.min()) / 2
    wa, _ = half(4); hp, c0 = half(int(h * .12) if lg else int(h * .45))
    out[n] = {'w': w, 'h': h, 'cx': round(float(c0), 1), 'waist': round(float(wa), 1), 'hip': round(float(hp), 1)}
    print(n, out[n])
P = os.path.join(R, 'js/pantalons-art.js'); t = open(P).read()
old = json.loads(re.search(r'Object\.assign\(JEAN_ART,(\{.*\})\);', t, re.S).group(1)); old.update(out)
open(P, 'w').write('/* bas décalqués par tools/traceur-bas-garcons2.py (specs dans tools/specs) et tools/traceur-bas-plage.py — ne pas modifier à la main */\nObject.assign(JEAN_ART,' + json.dumps(old, separators=(',', ':')) + ');\n')
# --- shorts : la ceinture épouse la taille du corps. Profil de référence = le jean mom (ajusté au corps) :
#     chaque ligne du haut du short est élargie autour du centre jusqu'à la largeur relative du mom à cette hauteur.
import cv2
JA = json.loads(re.search(r'Object\.assign\(JEAN_ART,(\{.*\})\);', open(P).read(), re.S).group(1))
M = JA['mom']; mm = np.array(Image.open(os.path.join(R, 'assets/bas/jean-mom.png')))[..., 3] > 128
def hw(mask, y):
    xs = np.where(mask[y])[0]; return (xs.max() - xs.min() + 1) / 2 if len(xs) else 0
for n in [it[0] for it in ITEMS if not it[5]]:
    F = os.path.join(R, 'assets/bas/jean-%s.png' % n); a = np.array(Image.open(F)).astype(np.float32); H, W = a.shape[:2]; A_ = JA[n]
    al = a[..., 3] > 128; hipy = int(H * .45)
    # coin du haut entamé (cheveux derrière le short) : complété en miroir de l'autre côté
    c0 = A_['cx']
    for y in range(int(H * .3)):
        xs = np.where(al[y])[0]
        if not len(xs): continue
        dl, dr = c0 - xs.min(), xs.max() - c0
        for side, d1, d2 in ((-1, dl, dr), (1, dr, dl)):
            if d1 < d2 * .93:
                for x in range(W):
                    if (x - c0) * side > d1 - 2 and (x - c0) * side <= d2:
                        xm = int(round(2 * c0 - x))
                        if 0 <= xm < W: a[y, x] = a[y, xm]
    al = a[..., 3] > 128
    out_ = a.copy(); pad = 12; out_ = np.pad(out_, ((0, 0), (pad, pad), (0, 0))); Wn = W + 2 * pad; cx = A_['cx'] + pad
    for y in range(min(H, hipy)):
        cur = hw(al, y); tgt = hw(mm, min(y, mm.shape[0] - 1)) / M['hip'] * A_['hip'] + 2.5
        if cur <= 0 or tgt <= cur: continue
        k = tgt / cur; xs = np.arange(Wn, dtype=np.float32); src = (cx + (xs - cx) / k) - pad
        row = np.stack([np.interp(src, np.arange(W), a[y, :, c], left=0, right=0) for c in range(4)], -1)
        out_[y] = row
    for y in range(int(H * .3)):   # points de peau restés sur la ceinture : teinte du jean de la ligne
        row = out_[y]; op = row[:, 3] > 128; warm = op & (row[:, 0] - row[:, 2] > 40)
        ok = op & ~warm
        if warm.any() and ok.any(): row[warm, :3] = np.median(row[ok, :3], 0)
    Image.fromarray(out_.clip(0, 255).astype(np.uint8)).save(F)
    JA[n] = {**A_, 'w': Wn, 'cx': round(cx, 1)}
    print(n, 'taille ajustée')
open(P, 'w').write('/* bas décalqués par tools/traceur-bas-garcons2.py (specs dans tools/specs) et tools/traceur-bas-plage.py — ne pas modifier à la main */\nObject.assign(JEAN_ART,' + json.dumps(JA, separators=(',', ':')) + ');\n')
