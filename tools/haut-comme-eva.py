"""Haut des coiffures bouclées (longueurs) : FORME reprise de la coiffure d'Eva (Carré bouclé, bcarre) — dôme du crâne
et ligne des cheveux sur le front et les tempes ; la TEXTURE reste partout celle des boucles de la planche.
Usage : python3 tools/haut-comme-eva.py <coiffure>..."""
import sys, os, re, json, numpy as np, cv2
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(R)
js = open('js/coiffures-art.js').read()
box = lambda h: json.loads(re.search(r'"' + h + r'":\{"img":(\[[^\]]*\])', js).group(1))
SRC = 'bcarre'; sx, sy, sw, sh = box(SRC)
V0, V1 = 178, 206        # au-dessus de V0 : haut d'Eva ; fondu jusqu'à V1
def load(f): return np.array(Image.open(f).convert('RGBA')).astype(np.float32) if os.path.exists(f) else None
for hid in sys.argv[1:]:
    ix, iy, iw, ih = box(hid)
    for s in ('', '-dos', '-peau', '-dos-peau'):
        P = 'assets/coiffures/%s%s.png' % (hid, s); a = load(P)
        if a is None: continue
        b = load('assets/coiffures/%s%s.png' % (SRC, s))
        H, W = a.shape[:2]
        if b is None: b = np.zeros((10, 10, 4), np.float32)
        Hb, Wb = b.shape[:2]
        U = ix + (np.arange(W) + .5) * iw / W; V = iy + (np.arange(H) + .5) * ih / H; UU, VV = np.meshgrid(U, V)
        mx = ((UU - sx) / sw * Wb - .5).astype(np.float32); my = ((VV - sy) / sh * Hb - .5).astype(np.float32)
        B = np.dstack([cv2.remap(b[..., c], mx, my, cv2.INTER_LINEAR, borderValue=0) for c in range(4)])
        w = np.clip((V1 - VV) / (V1 - V0), 0, 1)[..., None]           # 1 en haut, 0 en bas
        # FORME seulement : la silhouette (transparence) vient d'Eva ; la TEXTURE reste celle des boucles de la planche.
        # Là où Eva a des cheveux et la planche non, la texture des boucles voisines est prolongée (inpaint).
        hole = (a[..., 3] < 128) & (B[..., 3] > 0) & (w[..., 0] > 0)
        if hole.any():   # texture des boucles « en miroir » : le pixel de cheveux le plus proche, reflété vers l'intérieur
            from scipy import ndimage
            hair = a[..., 3] >= 200
            _, (iy_, ix_) = ndimage.distance_transform_edt(~hair, return_indices=True)
            ys, xs = np.where(hole); qy, qx = iy_[ys, xs], ix_[ys, xs]
            my_ = np.clip(2 * qy - ys, 0, H - 1); mx_ = np.clip(2 * qx - xs, 0, W - 1)
            ok = hair[my_, mx_]; my_ = np.where(ok, my_, qy); mx_ = np.where(ok, mx_, qx)
            a[ys, xs, :3] = a[my_, mx_, :3]
        # contour net : on mélange les DISTANCES au bord des deux formes (morphing), pas les transparences
        from scipy import ndimage
        def sdf(m): return ndimage.distance_transform_edt(m) - ndimage.distance_transform_edt(~m)
        sa, sb = sdf(a[..., 3] > 128), sdf(B[..., 3] > 128)
        d = w[..., 0] * sb + (1 - w[..., 0]) * sa
        edge = np.clip(d + .5, 0, 1) * 255
        inner = (a[..., 3] > 128) & (B[..., 3] > 128)
        al = np.where(w[..., 0] <= 0, a[..., 3], np.where(w[..., 0] >= 1, B[..., 3], np.where(inner, np.maximum(a[..., 3], B[..., 3]), edge)))
        a[..., 3] = al
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(P)
    print(hid, 'haut repris de', SRC)
