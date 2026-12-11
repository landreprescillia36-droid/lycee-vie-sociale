"""Yeux décalqués (tools/traceur-yeux.py) : le blanc et l'iris sont recalés sous la paupière du jeu (les 9 points de EYE_ART).
Au-dessus de la paupière : rien (plus de dents ni de taches qui dépassent). Entre la paupière et le bas de l'œil : blanc plein
(plus de trou de peau), trou de l'iris = cercle de l'iris, iris complété jusqu'à la paupière.
Usage : python3 tools/yeux-propres.py <forme>...   (traite <forme>-g/-d et <forme>-iris-g/-d dans assets/yeux)"""
import sys, os, re, json, numpy as np, cv2
from PIL import Image
from scipy import ndimage
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(R)
ART = json.loads(re.search(r'const EYE_ART=(\{.*?\});', open('js/yeux-art.js').read(), re.S).group(1))
def lid(P, n=64):   # même courbe que lidCurve() du jeu (Catmull-Rom)
    o = []
    for k in range(n + 1):
        q = k / n * (len(P) - 1); j = min(len(P) - 2, int(q)); t = q - j
        p0, p1, p2, p3 = (np.array(P[max(0, j - 1)]), np.array(P[j]), np.array(P[j + 1]), np.array(P[min(len(P) - 1, j + 2)]))
        o.append(.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return np.array(o)
def sm(v, k):
    ok = ~np.isnan(v)
    v = np.interp(np.arange(len(v)), np.where(ok)[0], v[ok])
    return ndimage.uniform_filter1d(ndimage.median_filter(v, size=k, mode='nearest'), max(3, k // 2), mode='nearest')
for n in sys.argv[1:]:
    for s in 'gd':
        A = ART[n][s]; x, y, w, h, icx, icy, ir = A[:7]; P = A[7:]
        Wp = 'assets/yeux/%s-%s.png' % (n, s); Ip = 'assets/yeux/%s-iris-%s.png' % (n, s)
        a = np.array(Image.open(Wp).convert('RGBA')).astype(np.float32); b = np.array(Image.open(Ip).convert('RGBA')).astype(np.float32)
        H, W = a.shape[:2]; sx, sy = W / w, H / h
        C = lid(P); C = C[np.argsort(C[:, 0])]
        X = (np.arange(W) + .5) / sx + x
        ly = np.interp(X, C[:, 0], C[:, 1], left=np.nan, right=np.nan)
        Ylid = (ly - y) * sy                                   # rangée de la paupière, colonne par colonne
        L = a[..., :3].mean(-1); al = a[..., 3] > 60
        white = al & (L > 165); line = al & (L < 120); a0 = a.copy(); line0 = line.copy()
        # bas de l'œil : le trait du bas du dessin, lissé
        bot = np.array([np.where(line[:, c])[0].max() if line[:, c].any() else (np.where(white[:, c])[0].max() if white[:, c].any() else np.nan) for c in range(W)], float)
        okc = ~np.isnan(bot) & ~np.isnan(Ylid)
        cols = np.where(okc)[0]; c0, c1 = cols.min(), cols.max()
        bot = sm(bot, 9)
        # coins : la paupière et le bas se rejoignent en pointe (plus de bord vertical)
        lc = np.where(~np.isnan(Ylid))[0]; c0, c1 = max(c0, lc.min()), min(c1, lc.max())
        span = c1 - c0; xsI = np.arange(W)
        for c in range(c0, c1 + 1):
            u = min(c - c0, c1 - c) / max(1, span)
            k_ = np.clip(u / .14, 0, 1); k_ = k_ * k_ * (3 - 2 * k_)
            if not np.isnan(Ylid[c]): bot[c] = Ylid[c] + (max(bot[c], Ylid[c]) - Ylid[c]) * (.15 + .85 * k_)
        wc = np.array([np.median(a[r, white[r], :3], 0) if white[r].sum() > 3 else [np.nan] * 3 for r in range(H)], float)
        for c in range(3): wc[:, c] = sm(wc[:, c], 31)
        yy = np.arange(H)[:, None]; xx = np.arange(W)[None, :]
        cx, cy, rr = (icx - x) * sx, (icy - y) * sy, ir * sx
        inI = (xx - cx) ** 2 + ((yy - cy) * sx / sy) ** 2 <= (rr * .985) ** 2
        Yl = np.where(np.isnan(Ylid), 1e9, Ylid)[None, :]
        Yb = np.where(np.isnan(bot), -1e9, bot)[None, :]
        open_ = (yy >= Yl - .5) & (yy <= Yb) & (xx >= c0) & (xx <= c1)
        # blanc : plein entre la paupière et le bas, sauf dans l'iris ; on garde les pixels du dessin qui sont déjà du blanc ou le trait du bas
        lw = 4
        fillw = open_
        # blanc refait propre : couleur du blanc du dessin ligne par ligne, un peu d'ombre vers les coins et sous la paupière
        u = np.clip((xx - c0) / max(1, c1 - c0), 0, 1); corner = 1 - .07 * (np.abs(u - .5) * 2) ** 2.2
        under = 1 - .06 * np.exp(-np.clip(yy - Yl, 0, None) / 3)
        col = wc[:, None, :] * (corner * under)[..., None]
        a[..., :3] = np.where(fillw[..., None], col, a[..., :3]); a[..., 3] = np.where(fillw, 255, a[..., 3])
        a[..., 3] = np.where(open_ & ~inI, a[..., 3], 0)
        edge = np.clip(yy - (Yl - .5), 0, 1); a[..., 3] *= np.where(open_, edge, 1)
        dist = np.sqrt((xx - cx) ** 2 + ((yy - cy) * sx / sy) ** 2)
        a[..., 3] *= np.clip((dist - rr * .955) / 1.8, 0, 1)      # bord de l'iris adouci (plus d'escaliers)
        # sous le trait du bas : rien
        a[..., 3] = np.where(yy > Yb + 1, 0, a[..., 3])
        # trait du bas redessiné le long du bord (couleur du dessin), plus fin aux coins
        dark = np.median(a0[line0][:, :3], 0) if line0.any() else np.array([70, 50, 45.])
        for c in range(c0, c1 + 1):
            if np.isnan(bot[c]): continue
            u = min(c - c0, c1 - c) / max(1, c1 - c0); th = 1.0 + 1.6 * np.clip(u / .3, 0, 1)
            for r in range(int(bot[c] - th - 1), int(bot[c] + 2)):
                if 0 <= r < H:
                    cov = np.clip(min(r + 1, bot[c] + .6) - max(r, bot[c] + .6 - th), 0, 1)
                    if cov > 0 and not ((c - cx) ** 2 + ((r - cy) * sx / sy) ** 2 <= (rr * .96) ** 2 and r < bot[c] - th):
                        a[r, c, :3] = a[r, c, :3] * (1 - cov) * (a[r, c, 3] / 255) + dark * cov if a[r, c, 3] > 0 else dark
                        a[r, c, 3] = max(a[r, c, 3], 255 * cov)
        # iris : complété dans son cercle jusqu'à la paupière, rien au-dessus
        biris = b[..., 3] > 128; need = inI & open_ & ~biris
        if need.any():
            inp = cv2.inpaint(np.ascontiguousarray(b[..., :3].clip(0, 255).astype(np.uint8)), (~biris).astype(np.uint8), 6, cv2.INPAINT_TELEA).astype(np.float32)
            b[..., :3] = np.where(need[..., None], inp, b[..., :3]); b[..., 3] = np.where(need, 255, b[..., 3])
        # iris : sans son liseré clair du bord (le blanc le recouvre en fondu)
        inp2 = cv2.inpaint(np.ascontiguousarray(b[..., :3].clip(0, 255).astype(np.uint8)), ((dist > rr * .9) | (b[..., 3] < 128)).astype(np.uint8), 4, cv2.INPAINT_TELEA).astype(np.float32)
        ring = (dist > rr * .9) & (dist <= rr * 1.02)
        b[..., :3] = np.where(ring[..., None], inp2, b[..., :3])
        b[..., 3] = np.where(open_ & (dist <= rr * 1.02), 255, 0) * np.where(open_, edge, 1)
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(Wp); Image.fromarray(b.clip(0, 255).astype(np.uint8)).save(Ip)
    print(n, 'recalé sous la paupière')
