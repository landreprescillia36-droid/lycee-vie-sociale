"""Nettoyage des bas de sport (planche « Bas de sport ») après tools/traceur-bas-garcons2.py :
bords lissés, bandes blanches des pantalons et liseré blanc des mini shorts redessinés nets (la planche est petite et floue)."""
import numpy as np, cv2, os
from PIL import Image
from scipy import ndimage
R = os.path.join(os.path.dirname(__file__), '..')
COL = {'noir': (31, 33, 39), 'gris': (185, 186, 188), 'marine': (38, 49, 79)}
WHITE = np.array([238, 238, 236], float)
def smooth(v, k=9):
    v = np.array(v, float); ok = ~np.isnan(v)
    if ok.sum() < 3: return v
    v = np.interp(np.arange(len(v)), np.where(ok)[0], v[ok])
    return ndimage.uniform_filter1d(ndimage.median_filter(v, size=k, mode='nearest'), 15, mode='nearest')
def kill_warm(a):
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    a[..., 3] = np.where((r > g + 12) & (r > b + 25), 0, a[..., 3])
def clean(a, c, gap):
    # taches claires (bandes floues, fond) remplacées par le tissu voisin ; on garde le cordon (en haut au centre)
    H, W = a.shape[:2]; rgb = np.clip(a[..., :3], 0, 255).astype(np.uint8); L = a[..., :3].mean(-1)
    base = np.array(COL[c], float).mean(); al = a[..., 3] > 128
    yy, xx = np.mgrid[:H, :W]; cord = (yy < H * (.3 if gap else .55)) & (np.abs(xx - W / 2) < W * .2)
    light = al & (L > base + (40 if c != 'gris' else 30)) & ~cord
    bg = al & (a[..., 2] > a[..., 0] + 8) & (L > 205)
    if gap:   # fond visible entre les jambes : transparent
        a[..., 3] = np.where(bg & (np.abs(xx - W / 2) < W * .12) & (yy > H * .35), 0, a[..., 3]); light &= ~(bg & (np.abs(xx - W / 2) < W * .12))
    light = ndimage.binary_dilation(light, iterations=2) & al & ~cord
    inp = cv2.inpaint(rgb, light.astype(np.uint8), 6, cv2.INPAINT_TELEA)
    a[..., :3] = np.where(light[..., None], inp, a[..., :3])
def hem(a, c):
    # finitions du bas : bande sombre (ombre des chaussures) remplacée par le tissu, jambes légèrement évasées,
    # écart entre les jambes, ourlet arrondi qui retombe sur la chaussure, petit pli d'ombre au bord
    H, W = a.shape[:2]; y0 = int(H * .86)
    for y in range(y0, H): a[y, :, :3] = np.where((a[y, :, 3:] > 0), a[y0 - 1, :, :3] * (1 - .05 * (y - y0) / (H - y0)), a[y, :, :3])
    yy, xx = np.mgrid[:H, :W].astype(np.float32); t = np.clip((yy - H * .55) / (H * .45), 0, 1)
    k = 1 + .07 * t ** 1.5; mx = (W / 2 + (xx - W / 2) / k).astype(np.float32)
    a = np.dstack([cv2.remap(a[..., i].astype(np.float32), mx, yy, cv2.INTER_LINEAR, borderValue=0) for i in range(4)])
    al = a[..., 3] > 128; cx = W / 2
    # écart entre les jambes (à partir des genoux), en pointe vers le bas
    gw = np.clip((yy - H * .62) / (H * .38), 0, 1) ** 1.3 * W * .06
    a[..., 3] = np.where(np.abs(xx - cx) < gw, 0, a[..., 3])
    # ourlet : bord du bas en arc par jambe (les côtés descendent plus bas que le milieu de la jambe)
    for side in (-1, 1):
        cols = np.where(al.any(0) & ((xx[0] - cx) * side > 0))[0]
        if not len(cols): continue
        l, r = cols.min(), cols.max(); lc = (l + r) / 2; hw = (r - l) / 2
        xs = np.arange(l, r + 1); yb = H - 1 - H * .055 * (1 - ((xs - lc) / hw) ** 2) - H * .025 * np.abs((xs - lc) / hw) ** 10
        for x, yv in zip(xs, yb):
            a[int(yv) + 1:, x, 3] = 0
            for d in range(0, 4):          # pli d'ombre le long de l'ourlet
                y = int(yv) - d
                if 0 <= y < H and a[y, x, 3] > 0: a[y, x, :3] *= (.72 + .07 * d)
            y = int(yv) - 7                # léger reflet au-dessus du pli
            if 0 <= y < H and a[y, x, 3] > 0: a[y, x, :3] = np.minimum(a[y, x, :3] * 1.08 + 4, 255)
    return a
for c in COL:
    # pantalon long : silhouette extérieure lissée + bande blanche le long du bord extérieur de chaque jambe
    P = os.path.join(R, 'assets/bas/jean-sp%s.png' % c); a = np.array(Image.open(P).convert('RGBA')).astype(float)
    kill_warm(a); H, W = a.shape[:2]; cx = W / 2
    clean(a, c, gap=True); al = a[..., 3] > 128
    L = [np.where(al[y])[0].min() if al[y].any() else np.nan for y in range(H)]
    Rr = [np.where(al[y])[0].max() if al[y].any() else np.nan for y in range(H)]
    L = smooth(L, 41); Rr = smooth(Rr, 41)
    base = np.array(COL[c], float)
    sw = max(4, round(W * .045))
    for y in range(H):
        if not al[y].any(): continue
        l, r = int(round(L[y])), int(round(Rr[y]))
        row = a[y]
        row[:max(l, 0), 3] = 0; row[r + 1:, 3] = 0
        # remplir jusqu'au bord lissé avec la couleur du tissu
        for x in list(range(l, min(l + sw + 3, W))) + list(range(max(r - sw - 2, 0), r + 1)):
            if row[x, 3] < 200: row[x, :3] = base; row[x, 3] = 255
        t = y / H; sh = 1 - .08 * abs(t - .4)
        for x0, d in ((l, 1), (r, -1)):
            row[x0, :3] = base * .7; row[x0, 3] = 255                       # trait du bord
            for k in range(1, sw + 1):
                x = x0 + d * k
                if 0 <= x < W: row[x, :3] = WHITE * sh * (.93 if k in (1, sw) else 1); row[x, 3] = 255
    a = hem(a, c)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(P)
    # mini short : contour lissé, liseré blanc sur les côtés et en bas
    P = os.path.join(R, 'assets/bas/jean-ms%s.png' % c); a = np.array(Image.open(P).convert('RGBA')).astype(float)
    kill_warm(a); H, W = a.shape[:2]
    clean(a, c, gap=False)
    m = (a[..., 3] > 128).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); m = cv2.GaussianBlur(m.astype(float), (11, 11), 0) > .5
    lab, k = ndimage.label(m); m = lab == (np.argmax(ndimage.sum(m, lab, range(1, k + 1))) + 1)
    m = ndimage.binary_fill_holes(m)
    base = np.array(COL[c], float)
    inner = ndimage.binary_erosion(m, iterations=3)
    edge = m & ~inner; ys = np.arange(H)[:, None]
    edge &= ys > H * .22                                                      # pas sur la ceinture
    old = a[..., 3] > 128
    a[..., :3] = np.where((m & ~old)[..., None], base, a[..., :3])
    a[..., :3] = np.where(edge[..., None], WHITE, a[..., :3])
    out = m & ~ndimage.binary_erosion(m, iterations=1) & (ys > H * .22)
    a[..., :3] = np.where(out[..., None], WHITE * .72, a[..., :3])
    a[..., 3] = np.where(m, 255, 0)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(P)
print('ok')
