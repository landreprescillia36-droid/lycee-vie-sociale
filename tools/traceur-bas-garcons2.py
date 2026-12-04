"""Décalque des bas des garçons (jean droit, jean baggy, chino) sur docs/references/vetements/planche-bas-vestes-garcons.jpg
(copie de tools/traceur-pantalons.py)
(même méthode que tools/traceur-jeans.py) : chaque pièce est découpée telle qu'elle est dessinée (pixels de la planche ;
fond, peau, haut blanc et chaussures retirés) dans assets/bas/jean-<id>.png, à l'échelle des jeans,
et ses repères sont ajoutés à JEAN_ART dans js/pantalons-art.js."""
import json, os, re
import numpy as np, cv2
from scipy import ndimage
R = os.path.join(os.path.dirname(__file__), '..')
import sys
SPEC = json.load(open(sys.argv[1]))          # {"planche": ..., "ref": [x0,x1,ya,yb], "items": [[id,x0,x1,ya,yb], ...], "hem": {id: demi-largeur}}
im = cv2.imread(os.path.join(R, SPEC['planche']))
_r = im[..., 2].astype(int); _g = im[..., 1].astype(int); _b = im[..., 0].astype(int)
red = (_r > 140) & (_g < 100) & (_b < 100) & (_r - _g > 70)   # traits rouges de Prescillia : remplacés par le fond
red = ndimage.binary_dilation(red, iterations=3); im[red] = (239, 233, 228)
HSV = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(float)
# (id, x0, x1, y haut, y bas) : 2e ligne = pantalons, 1re ligne dernière case = jupe en jean
LONG = set(SPEC.get('long', []))   # pantalons longs : hauteur ramenée à celle des jeans (taille → chaussures)
PALE = SPEC.get('pale', {})   # pantalon presque couleur du fond : silhouette d'un autre pantalon de la planche
P = [('ref', *SPEC['ref'])] + [tuple(x) for x in SPEC['items']]
SP = os.environ.get('SP', '/tmp')
ART = json.loads(re.search(r'const JEAN_ART=(\{.*?\});', open(os.path.join(R, 'js/jeans-art.js')).read(), re.S).group(1))
art = {}; masks = {}; store = {}
for n, x0, x1, ya, yb in P:
    a = im[ya:yb, x0:x1]; h, w = a.shape[:2]; hs = HSV[ya:yb, x0:x1]
    B, G, Rr = [a[..., i].astype(float) for i in range(3)]
    L = (B + G + Rr) / 3; sat = hs[..., 1] / 255; hue = hs[..., 0]
    bg = ((L > 222) & (sat < .12) & (B - Rr > 5)) if not SPEC.get('bgwarm') else ((L > 214) & (sat < .16) & (Rr > B))   # fond bleuté (garçons) ou beige (filles) ; les bandes blanches neutres restent
    skin = (sat > .38) & (hue < 22) & (L < 185) & (Rr > G + 18)
    white = (L > 232)
    gm = np.full((h, w), cv2.GC_PR_FGD, np.uint8)
    gm[bg | skin] = cv2.GC_BGD
    gm[:, :3] = cv2.GC_BGD; gm[:, -3:] = cv2.GC_BGD
    # centre de chaque jambe : premier plan sûr
    cx = w // 2
    gm[int(h * .1):int(h * .85), cx - 30:cx - 8][~(bg | skin)[int(h * .1):int(h * .85), cx - 30:cx - 8]] = cv2.GC_FGD
    gm[int(h * .1):int(h * .85), cx + 8:cx + 30][~(bg | skin)[int(h * .1):int(h * .85), cx + 8:cx + 30]] = cv2.GC_FGD
    bgd = np.zeros((1, 65), np.float64); fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(a, gm, None, bgd, fgd, 6, cv2.GC_INIT_WITH_MASK)
    m = (gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)
    m &= ~skin
    if n in SPEC.get('stripe', {}):   # bandes blanches sur les côtés (presque couleur du fond) : on élargit vers l'extérieur
        S = SPEC['stripe'][n]; m = ndimage.binary_dilation(m, structure=np.ones((1, 2 * S + 1))) & ~skin
    if n in SPEC.get('liseré', {}):   # liseré blanc tout autour (shorts) : on élargit dans tous les sens
        S = SPEC['liseré'][n]; m = ndimage.binary_dilation(m, structure=np.ones((2 * S + 1, 2 * S + 1))) & ~skin
    m = ndimage.binary_opening(m, iterations=1)
    lab, k = ndimage.label(m); sz = ndimage.sum(m, lab, range(1, k + 1)); m = lab == (np.argmax(sz) + 1)
    m = ndimage.binary_fill_holes(m)
    # --- silhouette pleine : chaque ligne remplie d'un bord à l'autre ; en haut (hanches, où passent les mains) on prend
    #     le côté le plus large et on le reporte en miroir ; puis on recreuse l'espace entre les jambes (fond de la planche)
    ys = np.where(m.any(1))[0]; t, bt = ys.min(), ys.max()
    cx = int(round(np.median([(np.where(m[y])[0].min() + np.where(m[y])[0].max()) / 2 for y in range(t + 2, t + 12)])))
    full = np.zeros_like(m)
    # bords gauche et droit ligne par ligne ; là où une main ou un bras touche le bord, le bord est recalculé
    # par interpolation entre le dessus et le dessous de la main (le pantalon passe sous la main)
    rows = [y for y in range(t, bt + 1) if m[y].any()]
    EL = {y: np.where(m[y])[0].min() for y in rows}; ER = {y: np.where(m[y])[0].max() for y in rows}
    # en haut (jusqu'à l'entrejambe) : seulement le morceau continu qui contient le centre (les bras, séparés par le fond, sont exclus)
    yc = t + int((bt - t) * (.3 if n != 'jupejean' else 1))
    md = ndimage.binary_closing(m, structure=np.ones((1, 3)))
    for y in rows:
        if y > yc or not md[y, cx]: continue
        l = cx
        while l > 0 and md[y, l - 1]: l -= 1
        r = cx
        while r < w - 1 and md[y, r + 1]: r += 1
        EL[y], ER[y] = l, r
    top_ok = {y for y in rows if y <= yc}
    skd = ndimage.binary_dilation(skin, iterations=2)
    for E in (EL, ER):
        bad = np.zeros(h, bool)
        for y in rows:
            x = E[y]; lo, hi = max(0, x - 10), min(w, x + 10)
            if y not in top_ok and skd[y, lo:hi].sum() >= 2 and y < t + (bt - t) * .75: bad[y] = True
        bad = ndimage.binary_dilation(bad, iterations=8)
        lab_, nb = ndimage.label(bad)
        for i in range(1, nb + 1):
            yy = np.where(lab_ == i)[0]; y0, y1 = yy.min() - 1, yy.max() + 1
            a1 = E.get(y1); a0 = E.get(y0, a1)
            if a1 is None: continue
            for y in yy:
                if y in E: E[y] = int(round(a0 + (a1 - a0) * (y - y0) / max(1, y1 - y0)))
    ry = np.array(rows)
    el = ndimage.median_filter(np.array([EL[y] for y in rows], float), size=5); er = ndimage.median_filter(np.array([ER[y] for y in rows], float), size=5)
    for k_, y in enumerate(rows):
        l, r = el[k_], er[k_]
        full[y, int(max(0, l)):int(min(w - 1, r)) + 1] = True
    sk_ = np.zeros_like(skin); sk_[:t + 14] = (skin & (L < 150))[:t + 14]
    sl, sn = ndimage.label(sk_)
    for i in range(1, sn + 1):
        if (np.where(sl == i)[0].min() <= t + 1): full[ndimage.binary_dilation(sl == i, iterations=1)] = False
    medL = np.median(L[m]) if m.any() else 128
    lt_ = np.zeros_like(full); lt_[bt - 24:] = ((L > max(medL + 35, 150)) if n not in PALE else (L > 236))[bt - 24:]
    ll, ln = ndimage.label(lt_)
    for i in range(1, ln + 1):
        pass   # chaussures : le cadre s'arrête au-dessus (rien à retirer)   # chaussures (blanches, touchent le bas)
    full = ndimage.binary_fill_holes(full)
    bgc = np.median(a[bg], axis=0) if bg.any() else np.array([217, 229, 239])
    dbg = np.sqrt(((a.astype(float) - bgc) ** 2).sum(2))
    gap = (dbg < 12) | skin | (white & (np.arange(h)[:, None] > bt - 30) & (n in LONG)) | (~m & (dbg < 22))
    crotch = t + int((bt - t) * (.18 if n != 'jupejean' else 1.1))
    gl, gk = ndimage.label(gap & full)
    for i in range(1, gk + 1):
        c = gl == i; yy, xx = np.where(c)
        if yy.min() > crotch - 10 and (yy.max() >= bt - (bt - t) * .1 or (n not in PALE and c.sum() > 30 and dbg[c].mean() < 14 and abs(xx.mean() - cx) < w * .12)):
            full[c] = False
    full = ndimage.binary_opening(full, iterations=1)
    lab, k = ndimage.label(full); sz = ndimage.sum(full, lab, range(1, k + 1)); full = lab == (np.argmax(sz) + 1)
    # couleurs des zones ajoutées (sous les mains) : reprises en miroir
    out = a.copy()
    add = full & ~m
    yy, xx = np.where(add)
    xm = np.clip(2 * cx - xx, 0, w - 1); ok = m[yy, xm]
    out[yy[ok], xx[ok]] = a[yy[ok], xm[ok]]
    # fond de la planche resté entre les jambes (près du centre) : repeint avec le tissu autour
    band = np.abs(np.arange(w)[None, :] - cx) < 12
    yy_ = np.arange(h)[:, None]; zone = (yy_ > t + (bt - t) * .1) & (yy_ < t + (bt - t) * .45)
    hole = (full & band & zone & (dbg < (9 if n in PALE else 24))).astype(np.uint8)
    hole = ndimage.binary_dilation(hole, iterations=1).astype(np.uint8) & full.astype(np.uint8)
    if hole.any(): out = cv2.inpaint(out, hole, 4, cv2.INPAINT_TELEA)
    if n in PALE:
        # pantalon presque couleur du fond : silhouette d'un autre pantalon de la même planche, posée au même endroit de la case
        T_ = masks[PALE[n]]; full = np.zeros_like(full); hh, ww = min(h, T_.shape[0]), min(w, T_.shape[1])
        dx_ = (w - T_.shape[1]) // 2; tmp = np.zeros_like(full)
        tmp[:hh, max(0, dx_):max(0, dx_) + min(ww, w - max(0, dx_))] = T_[:hh, :min(ww, w - max(0, dx_))]
        full = tmp
    hl, hn = ndimage.label(~full)
    for i in range(1, hn + 1):
        c = hl == i
        if c.sum() < 40 and not (c[0].any() or c[-1].any() or c[:, 0].any() or c[:, -1].any()): full[c] = True
    if n not in LONG:
        # shorts : le bas (bandes blanches, ourlet) est gardé tel que dessiné — tout ce qui n'est ni fond ni peau, sous l'ourlet repéré
        ys2 = np.nonzero(full.any(1))[0]; xs2 = np.nonzero(full.any(0))[0]
        zone2 = np.zeros_like(full); zone2[max(0, ys2.max() - 25):, xs2.min():xs2.max() + 1] = True
        cloth = ~bg & ~ndimage.binary_dilation(skin, iterations=1) & (dbg > 18)
        full = full | (zone2 & cloth)
        lab2, n2 = ndimage.label(full); full = lab2 == (np.argmax(ndimage.sum(full, lab2, range(1, n2 + 1))) + 1)
    m = full; a = out
    masks[n] = m
    cv2.imwrite(f'{SP}/mask-{n}.png', np.dstack([a, (m * 255).astype(np.uint8)]))
    store[n] = (a.copy(), m.copy())

# --- ajustement au corps de l'avatar (fille, corpulence moyenne : tools/fille-corps.json) :
#     1) la ceinture et les hanches épousent la taille (chaque ligne du haut est élargie ou resserrée jusqu'au bord du corps) ;
#     2) chaque jambe du pantalon est recentrée sur la jambe de l'avatar, pour que les pieds sortent bien du bas.
BODY = json.load(open(os.path.join(R, 'tools/fille-corps.json')))
def bodyAt(key, y):
    ks = sorted(int(k) for k in BODY[key]); y = min(max(y, ks[0]), ks[-1])
    return float(np.interp(y, ks, [BODY[key][str(k)] for k in ks]))
def runs(row):
    q = np.where(row)[0]
    if not len(q): return []
    cut = np.where(np.diff(q) > 1)[0]
    return [(int(a[0]), int(a[-1])) for a in np.split(q, cut + 1)]
def smooth(v, sig=5):
    v = np.array(v, float); ok = ~np.isnan(v)
    if not ok.any(): return np.zeros_like(v)
    idx = np.arange(len(v)); v = np.interp(idx, idx[ok], v[ok])
    return ndimage.gaussian_filter1d(v, sig, mode='nearest')
DEG = {k: 1 for k in SPEC.get('hem', {})}
HEM = dict(SPEC.get('hem', {}))   # demi-largeur à l'ourlet (unités de l'avatar)
def straighten(n, img, sv, sh):
    """jambes droites : les 4 bords des jambes (extérieur et intérieur, gauche et droite) suivent une droite
    (une courbe douce pour les joggings) ; chaque ligne est réétirée entre ces bords : plus de zigzag."""
    if n not in DEG: return img
    al = img[..., 3] > 127; H_, W_ = al.shape
    ys = [y for y in range(H_) if al[y].any()]; t, bt = ys[0], ys[-1]
    y0 = int(((445 if n in HEM else 500) - 376) / sv)            # sous les hanches
    yb = bt - 3
    E = {k: [] for k in ('l1', 'r1', 'l2', 'r2')}; Y2 = []; Y1 = []; EO = []
    for y in range(y0, yb):
        rr = [r_ for r_ in runs(al[y]) if r_[1] - r_[0] >= 4]
        if len(rr) >= 2: E['l1'].append(rr[0][0]); E['r1'].append(rr[0][1]); E['l2'].append(rr[-1][0]); E['r2'].append(rr[-1][1]); Y2.append(y)
        if rr: Y1.append(y); EO.append((rr[0][0], rr[-1][1]))
    if len(Y1) < 10: return img
    Y1 = np.array(Y1); EO = np.array(EO, float)
    d = DEG[n]
    fo_l = np.polyfit(Y1, EO[:, 0], d); fo_r = np.polyfit(Y1, EO[:, 1], d)
    # entrejambe : première ligne à partir de laquelle les deux jambes sont séparées la plupart du temps
    two = np.zeros(H_, bool); two[Y2] = True
    crotch = next((y for y in range(y0, yb) if two[y:y + 20].mean() > .6), H_)
    sel = [k for k, y in enumerate(Y2) if y >= crotch]
    if len(sel) > 10:
        Y2a = np.array(Y2)[sel]; fi_l = np.polyfit(Y2a, np.array(E['r1'])[sel], d); fi_r = np.polyfit(Y2a, np.array(E['l2'])[sel], d)
    else: fi_l = fi_r = None
    top_ = [np.where(al[y])[0] for y in range(t + 6, t + 50) if al[y].any()]; CX = float(np.median([(q.min() + q.max()) / 2 for q in top_]))
    out = img.copy(); xs = np.arange(W_, dtype=np.float32)
    def put(row, a0, a1, b0, b1, y):
        m_ = (xs >= b0) & (xs <= b1)
        src = a0 + (xs[m_] - b0) * (a1 - a0) / max(1e-3, b1 - b0)
        for c in range(4): row[m_, c] = np.interp(src, xs, img[y, :, c])
    for y in range(y0, bt + 1):
        rr = [r_ for r_ in runs(al[y]) if r_[1] - r_[0] >= 2]
        if not rr: continue
        w = min(1, (y - y0) / 25)          # transition douce sous les hanches
        L, R = np.polyval(fo_l, y), np.polyval(fo_r, y)
        hw_ = (R - L) / 2
        if n in HEM:   # jambes droites et collées : le bord extérieur va en ligne droite des hanches jusqu'à l'ourlet, posé sur les pieds
            h0 = (np.polyval(fo_r, y0) - np.polyval(fo_l, y0)) / 2; u = (y - y0) / max(1, bt - y0)
            hw_ = h0 + (HEM[n] / sh - h0) * u
        L, R = CX - hw_, CX + hw_   # les deux jambes symétriques
        L = rr[0][0] + (L - rr[0][0]) * w; R = rr[-1][1] + (R - rr[-1][1]) * w
        row = np.zeros((W_, 4), np.float32)
        if n in HEM and len(rr) >= 2 and rr[-1][0] - rr[0][1] > 1 and y >= crotch:
            # jambes collées : même au-dessus de l'entrejambe, le fond visible entre les jambes de la planche disparaît
            put(row, rr[0][0], rr[0][1] - 2.5, L, CX, y); put(row, rr[-1][0] + 2.5, rr[-1][1], CX, R, y)
        elif fi_l is not None and y >= crotch:
            IL, IR = np.polyval(fi_l, y), np.polyval(fi_r, y)
            gw_ = (IR - IL) / 2; IL, IR = CX - gw_, CX + gw_
            if n in HEM: IL = IR = CX   # jambes collées
            if IL >= IR - 1: IL = IR = (IL + IR) / 2
            wg = min(1, (y - crotch) / 30); mg = (IL + IR) / 2; IL = mg + (IL - mg) * wg; IR = mg + (IR - mg) * wg   # l'entrejambe s'ouvre en douceur
            if len(rr) >= 2 and rr[-1][0] - rr[0][1] > 3 and y > crotch + 15:
                tr = 2.5 if n in HEM else 0   # on enlève le liseré clair du bord intérieur (fond de la planche)
                sl, sr = (rr[0][0], rr[0][1] - tr), (rr[-1][0] + tr, rr[-1][1])
            else: mid = (rr[0][0] + rr[-1][1]) / 2; sl, sr = (rr[0][0], mid), (mid, rr[-1][1])
            put(row, sl[0], sl[1], L, IL, y); put(row, sr[0], sr[1], IR, R, y)
        else:
            put(row, rr[0][0], rr[-1][1], L, R, y)
        out[y] = row
    if n in HEM:
        # jambes collées : plus aucun jour entre les jambes (repeint avec le tissu autour)
        al2 = out[..., 3] > 127; band = np.abs(xs[None, :] - CX) < 14
        lft = np.maximum.accumulate(al2, axis=1); rgt = np.maximum.accumulate(al2[:, ::-1], axis=1)[:, ::-1]
        hole = (~al2) & band & lft & rgt; hole[:y0] = False
        # bande centrale sous l'entrejambe : le jour clair de la planche entre les jambes est repeint
        c0 = max(y0, crotch - 30); cb = np.abs(xs[None, :] - CX) < 5
        hole[c0:] |= (cb & lft & rgt)[c0:]
        if hole.any():
            rgb_ = np.clip(out[..., :3], 0, 255).astype(np.uint8)
            rgb_ = cv2.inpaint(rgb_, hole.astype(np.uint8), 5, cv2.INPAINT_TELEA)
            out[..., :3] = np.where(hole[..., None], rgb_, out[..., :3]); out[..., 3] = np.where(hole, 255, out[..., 3])
        # couture entre les deux jambes (léger trait foncé)
        ci = int(round(CX)); st0 = max(crotch, y0)
        for y in range(st0, H_):
            if out[y, ci, 3] > 127:
                # léger espace entre les jambes : s'ouvre depuis l'entrejambe (0 → 1,6 px), bords ombrés
                g = min(1.6, (y - st0) / 40 * 1.6)
                for x in range(ci - 3, ci + 4):
                    dd = abs(x + .5 - CX)
                    if dd < g / 2 + .5: out[y, x, 3] *= float(np.clip(dd - g / 2, 0, 1))
                    elif dd < g / 2 + 2.5: out[y, x, :3] *= .86
    return out

def fit_body(n, img):
    al = img[..., 3] > 127; al = ndimage.binary_opening(al, iterations=1)
    lb_, nl_ = ndimage.label(al); al = lb_ == (np.argmax(ndimage.sum(al, lb_, range(1, nl_ + 1))) + 1)
    img = img.copy(); img[..., 3] *= al; H_, W_ = al.shape
    top = [np.where(al[y])[0] for y in range(6, 50) if al[y].any()]
    cx = float(np.median([(q.min() + q.max()) / 2 for q in top]))
    ref_y = int(round(ART['mom']['h'] * .12))
    q = np.where(al[min(ref_y, H_ - 1)])[0]; hip = (q.max() - q.min()) / 2
    sh = BODY['hip'] / hip; sv = (856 - 376) / ART['mom']['h']
    K1, C0, DL, DR = [], [], [], []
    for y in range(H_):
        yav = 376 + y * sv; rr = runs(al[y]); big_ = [r_ for r_ in rr if r_[1] - r_[0] >= 4]
        if big_:
            l, r = big_[0][0], big_[-1][1]
            K1.append((r - l) / 2 / (bodyAt('side', yav) / sh + .5)); C0.append((l + r) / 2)
        else: K1.append(np.nan); C0.append(np.nan)
        Ls = [r_ for r_ in big_ if (r_[0] + r_[1]) / 2 < cx]; Rs = [r_ for r_ in big_ if (r_[0] + r_[1]) / 2 >= cx]
        lc = cx - ((bodyAt('legO', yav) + bodyAt('legI', yav)) / 2) / sh; rc = cx + ((bodyAt('legO', yav) + bodyAt('legI', yav)) / 2) / sh
        sep = len(Ls) and len(Rs)
        DL.append(lc - (Ls[0][0] + Ls[-1][1]) / 2 if sep else np.nan); DR.append(rc - (Rs[0][0] + Rs[-1][1]) / 2 if sep else np.nan)
    K1, C0, DL, DR = smooth(K1, 3), smooth(C0, 3), smooth(DL, 6), smooth(DR, 6)
    out = np.zeros_like(img); xs = np.arange(W_, dtype=np.float32)
    for y in range(H_):
        yav = 376 + y * sv; src = xs.copy()
        w1 = 1 if yav <= 450 else max(0, 1 - (yav - 450) / 70)
        if w1 > 0: k = 1 + (K1[y] - 1) * w1; src = C0[y] + (xs - C0[y]) * k
        w2 = 0 if (yav < 560 or (n != 'joggajust' and n not in SPEC.get('follow', []))) else min(1, (yav - 560) / 100)   # seul le jogging ajusté (chevillères) suit la jambe ; les autres gardent leur forme, les pieds restent sous l'ourlet
        if w2 > 0: src = np.where(xs < cx, src - DL[y] * w2, src - DR[y] * w2)
        for c in range(4): out[y, :, c] = np.interp(src, xs, img[y, :, c], left=0, right=0)
    out = straighten(n, out, sv, sh)
    # contour lissé (les marches d'escalier du détourage disparaissent)
    A_ = out[..., 3] / 255.
    B_ = cv2.GaussianBlur(A_.astype(np.float32), (0, 0), 1.6)
    A2 = np.clip((B_ - .35) / .3, 0, 1)
    # couleur des pixels qui deviennent visibles au bord : celle du voisin opaque le plus proche
    inside = A_ > .5
    if (~inside).any():
        idx = ndimage.distance_transform_edt(~inside, return_distances=False, return_indices=True)
        for c in range(3): out[..., c] = np.where(inside, out[..., c], out[..., c][idx[0], idx[1]])
    out[..., 3] = A2 * 255
    return out

# --- sortie à l'échelle des jeans : la hauteur du pantalon droit (taille → ourlet) = celle du jean mom
ref = None
ys_ = np.where(store['ref'][1].any(1))[0]; ref = ys_.max() - ys_.min() + 1
K = ART['mom']['h'] / ref
for n, (a, m) in store.items():
    if n == 'ref': continue
    ys, xs = np.where(m); t, bt, l, rr = ys.min(), ys.max(), xs.min(), xs.max()
    edge = m & ~ndimage.binary_erosion(m, iterations=1)
    al = np.where(m, 1.0, 0.0); al[edge] = .6
    al = np.minimum(al, cv2.GaussianBlur(al.astype(np.float32), (0, 0), .6) + .15) * m + cv2.GaussianBlur(al.astype(np.float32), (0, 0), .6) * (~m) * .5   # bords adoucis
    rgba = np.dstack([a[..., ::-1], al * 255]).astype(np.float32)[t:bt + 1, l:rr + 1]
    big = cv2.resize(rgba, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    PAD = 40
    big = np.pad(np.clip(big, 0, 255), ((0, 0), (PAD, PAD), (0, 0)))
    if n in LONG: big = cv2.resize(big, (big.shape[1], int(ART['mom']['h'] * SPEC.get('lenk', {}).get(n, 1.035))), interpolation=cv2.INTER_CUBIC)   # pantalons longs : l'ourlet tombe sur les chaussures   # pantalons longs : de la taille aux chaussures
    big = fit_body(n, big)
    cols = np.where((big[..., 3] > 0).any(0))[0]; c0_ = max(0, cols.min() - 1); big = big[:, c0_:cols.max() + 2]
    shift = PAD - c0_
    if n not in LONG:
        # shorts : trous dans le tissu (entre les bandes) bouchés
        Ah = big[..., 3] > 100; Af = Ah.copy()
        for y in range(Af.shape[0]):
            q = np.nonzero(Ah[y])[0]
            if len(q): Af[y, q.min():q.max() + 1] = True
        holes = Af & ~Ah
        if holes.any():
            rgb5 = np.clip(big[..., :3], 0, 255).astype(np.uint8); rgb5 = cv2.inpaint(rgb5, holes.astype(np.uint8), 3, cv2.INPAINT_TELEA)
            big[..., :3] = np.where(holes[..., None], rgb5, big[..., :3]); big[..., 3] = np.where(holes, 255, big[..., 3])
        # shorts : les deux jambes se rejoignent au milieu (elles couvrent l'intérieur des cuisses), couture fine au centre
        A0 = big[..., 3] > 128; H2, W2 = A0.shape; cxs = W2 / 2; gap = np.zeros(A0.shape, bool)
        for y in range(H2):
            q = np.nonzero(A0[y])[0]
            if len(q) < 4: continue
            L_ = q[q < cxs]; R_ = q[q >= cxs]
            if len(L_) and len(R_):
                l1, r0 = L_.max(), R_.min()
                if r0 - l1 > 1: gap[y, l1 + 1:r0] = True
        # bande claire restée au centre (fond de la planche entre les jambes) : repeinte avec le tissu
        Lc = big[..., :3].mean(-1); yy0 = int(H2 * .25)
        for y in range(yy0, H2):
            q = np.nonzero(A0[y])[0]
            if not len(q): continue
            c0, c1 = int(cxs) - 7, int(cxs) + 7
            ref_ = np.median(Lc[y, max(0, c0 - 14):c0][A0[y, max(0, c0 - 14):c0]]) if A0[y, max(0, c0 - 14):c0].any() else None
            if ref_ is None: continue
            gap[y, c0:c1] |= (Lc[y, c0:c1] > ref_ + 30) | ~A0[y, c0:c1]
        gap = ndimage.binary_dilation(gap, iterations=1)
        gap[:, :int(cxs) - 9] = False; gap[:, int(cxs) + 9:] = False
        if gap.any():
            rgb4 = np.clip(big[..., :3], 0, 255).astype(np.uint8); rgb4 = cv2.inpaint(rgb4, gap.astype(np.uint8), 5, cv2.INPAINT_TELEA)
            big[..., :3] = np.where(gap[..., None], rgb4, big[..., :3]); big[..., 3] = np.where(gap, 255, big[..., 3])
            ci = int(round(cxs)); rows_ = np.nonzero(gap.any(1))[0]
            for y in rows_: big[y, ci - 1:ci + 1, :3] *= .8   # couture
        # shorts : bas net — sous chaque jambe, ligne droite d'un coin à l'autre de l'ourlet, bord adouci sur 1 px
        A_ = big[..., 3] > 128; H2, W2 = A_.shape; cx2 = W2 / 2
        for side in (0, 1):
            xs_ = np.arange(W2)[(np.arange(W2) < cx2) if side == 0 else (np.arange(W2) >= cx2)]
            bots = [(x, np.nonzero(A_[:, x])[0].max()) for x in xs_ if A_[:, x].any()]
            if len(bots) < 6: continue
            bx = np.array([b[0] for b in bots]); by = np.array([b[1] for b in bots], float)
            lo = np.percentile(by, 35)   # ligne d'ourlet : la partie haute des bords (les franges qui pendent sont coupées)
            k_ = np.polyfit(bx, np.minimum(by, lo + 2), 1)
            xc_, hw_ = (bx.min() + bx.max()) / 2, max(1, (bx.max() - bx.min()) / 2)
            for x in bx:
                yl = (lo - 10 + 12 * np.sqrt(max(0, 1 - ((x - xc_) / hw_) ** 2))) if n != 'gshortbandes' else (np.percentile(by, 40) - 2 + 4 * np.sqrt(max(0, 1 - ((x - xc_) / hw_) ** 2)))   # short à bandes : coupé sous la bande noire du bas, les deux bandes blanches restent entières
                # bord net : les 4 px au-dessus du bord prennent la couleur du tissu juste au-dessus (plus de liseré clair ni de franges)
                y4 = int(yl) - 6
                if 0 <= y4 < H2:
                    for y in range(y4 + 1, min(H2, int(yl) + 2)):
                        if not (n == 'gshortbandes'): big[y, x, :3] = big[y4, x, :3] * .92 + big[y, x, :3] * .08   # bas arrondi : plus bas au milieu de la jambe, remonte sur les côtés
                yi = int(yl)
                src_y = max(0, yi - 7)
                for y in range(max(0, yi - 5), min(H2, yi + 2)):   # bord du bas propre : tissu repris juste au-dessus (plus de franges)
                    if big[src_y, x, 3] > 200 and n != 'gshortbandes': big[y, x, :3] = big[src_y, x, :3] * .93   # (short à bandes : les bandes du bas restent)
                full_ = big[src_y, x, 3] > 200
                if n == 'gshortbandes' and full_:   # trous dans la bande du bas : bouchés avec la couleur au-dessus
                    for y in range(max(0, yi - 8), min(H2, yi + 2)):
                        if big[y, x, 3] < 200: big[y, x, :3] = big[y - 1, x, :3]
                for y in range(max(0, yi - 5), H2):   # alpha recalculé : plein jusqu'au bord, bord anti-crénelé, rien dessous
                    big[y, x, 3] = 255 * float(np.clip(yl - y + .5, 0, 1)) if full_ else big[y, x, 3] * float(np.clip(yl - y + .5, 0, 1))
            if n == 'gshortbandes':
                # bas à bandes : profil propre (noir / blanc / noir / blanc / noir) pris au milieu de la jambe, recopié sur toute la largeur en suivant l'arrondi
                D = int(SPEC.get('bandes', 24))
                yls = {x: (np.percentile(by, 40) - 2 + 4 * np.sqrt(max(0, 1 - ((x - xc_) / hw_) ** 2))) for x in bx}
                mid = [x for x in bx if abs(x - xc_) < hw_ * .35]
                prof = np.median(np.array([[big[int(yls[x]) - d, x, :3] for d in range(D)] for x in mid]), 0)
                for x in bx:
                    yi = int(yls[x])
                    for d in range(D):
                        y = yi - d
                        if 0 <= y < H2 and (big[y, x, 3] > 0 or d > 0):
                            big[y, x, :3] = prof[d]
                            if d > 0: big[y, x, 3] = 255
    if n not in LONG:
        rr_ = np.nonzero((big[..., 3] > 20).any(1))[0]; big = big[:rr_.max() + 1]   # plus de lignes vides sous l'ourlet
    else:
        # bas des pantalons : reste clair des chaussures de la planche (traînées à l'ourlet) repeint avec le tissu au-dessus
        H3 = big.shape[0]; y9 = int(H3 * .9); A3 = big[..., 3] > 128; Lb = big[..., :3].mean(-1)
        med = np.median(Lb[:y9][A3[:y9]]); stripe = (Lb[int(H3 * .4):y9] > med + 60).mean(0) > .5   # colonnes des bandes (claires sur toute la hauteur)
        bad = np.zeros(A3.shape, bool); bad[y9:] = (Lb[y9:] > med + 45) & A3[y9:] & ~stripe[None, :]
        bad = ndimage.binary_dilation(bad, iterations=1) & A3
        if bad.any():
            rgb3 = np.clip(big[..., :3], 0, 255).astype(np.uint8); rgb3 = cv2.inpaint(rgb3, bad.astype(np.uint8), 4, cv2.INPAINT_TELEA)
            big[..., :3] = np.where(bad[..., None], rgb3, big[..., :3])
        if SPEC.get('cleanhem'):
            # ourlet net : ligne d'ourlet droite, les 9 px du bas reprennent le tissu juste au-dessus (plus de restes de chaussures)
            A4 = big[..., 3] > 128; cols4 = [x for x in range(A4.shape[1]) if A4[:, x].any()]
            bots = np.array([np.nonzero(A4[:, x])[0].max() for x in cols4]); bots = bots[bots > A4.shape[0] * .8]; hem = int(np.percentile(bots, 30))
            for x in cols4:
                big[hem + 1:, x, 3] = 0
                src = big[max(0, hem - 22), x, :3].copy()
                if big[max(0, hem - 22), x, 3] < 128: continue
                for y in range(hem - 17, hem + 1): big[y, x, :3] = src * (.93 if y >= hem - 1 else 1)
                big[hem + 1:, x, 3] = 0; big[hem, x, 3] = min(big[hem, x, 3], 255)
            # haut de la ceinture : lignes trop claires (reste du haut blanc de la planche) repeintes avec la ceinture juste en dessous
            A6 = big[..., 3] > 128; ys6 = np.nonzero(A6.any(1))[0]; t6 = ys6.min(); Lr = big[..., :3].mean(-1)
            refL = np.median(Lr[t6 + 6:t6 + 14][A6[t6 + 6:t6 + 14]])
            big[:t6, :, 3] = 0
            for y in range(t6 + 5, t6 - 1, -1):
                if np.median(Lr[y][A6[y]]) > refL + 25: big[y, :, :3] = big[y + 1, :, :3]
            # ceinture : les coins qui dépassent en haut sont ramenés à la largeur juste en dessous
            # la taille ne s'élargit jamais vers le haut : de la hanche à la ceinture, chaque ligne est au plus aussi large que celle du dessous
            A5 = big[..., 3] > 128; ys5 = np.nonzero(A5.any(1))[0]; t5 = ys5.min(); yh5 = t5 + int(big.shape[0] * .14)
            q = np.nonzero(A5[yh5])[0]; lp, rp = q.min(), q.max()
            for y in range(yh5 - 1, t5 - 1, -1):
                q = np.nonzero(A5[y])[0]
                if not len(q): continue
                l_, r_ = max(q.min(), lp), min(q.max(), rp)
                big[y, :max(0, l_), 3] = 0; big[y, r_ + 1:, 3] = 0; lp, rp = l_, r_
    big = np.clip(big, 0, 255).astype(np.uint8)
    from PIL import Image
    Image.fromarray(big, 'RGBA').save(os.path.join(R, f'assets/bas/jean-{n}.png'), optimize=True)
    mm = m[t:bt + 1, l:rr + 1]
    top = [np.where(mm[y])[0] for y in range(2, 8)]
    cx = float(np.median([(q.min() + q.max()) / 2 for q in top]))
    hw = float(np.median([(q.max() - q.min()) / 2 for q in top]))
    yh = min(bt - t, int(round(ref * .12)))   # hanches : même hauteur sous la ceinture pour toutes les pièces
    hip = (np.where(mm[yh])[0].max() - np.where(mm[yh])[0].min()) / 2
    art[n] = dict(w=int(big.shape[1]), h=int(big.shape[0]), cx=round(float(cx) * K + shift, 1), waist=round(float(hw) * K, 1), hip=round(float(hip) * K, 1))
    print(n, art[n])
out_ = SPEC['out']; old = {}
if os.path.exists(out_):
    mm_ = re.search(r'Object.assign\(JEAN_ART,(\{.*\})\);', open(out_).read(), re.S); old = json.loads(mm_.group(1)) if mm_ else {}
old.update(art)
open(out_, 'w').write('/* bas décalqués par tools/traceur-bas-garcons2.py (specs dans tools/specs) — ne pas modifier à la main */\nObject.assign(JEAN_ART,' + json.dumps(old, separators=(',', ':')) + ');\n')
