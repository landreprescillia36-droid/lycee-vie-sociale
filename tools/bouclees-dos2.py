"""Bouclés longueurs : derrière le cou (image -dos), tout l'espace entre les boucles de gauche et de droite est rempli
de boucles (texture en miroir), pour qu'aucun trou clair ou zone plate n'apparaisse à côté du cou.
Usage : python3 tools/bouclees-dos2.py <coiffure>..."""
import sys, os, re, json, numpy as np
from PIL import Image
from scipy import ndimage
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(R)
js = open('js/coiffures-art.js').read()
for hid in sys.argv[1:]:
    ix, iy, iw, ih = json.loads(re.search(r'"' + hid + r'":\{"img":(\[[^\]]*\])', js).group(1))
    A = np.array(Image.open('assets/coiffures/%s.png' % hid).convert('RGBA')).astype(np.float32)
    P = 'assets/coiffures/%s-dos.png' % hid; D = np.array(Image.open(P).convert('RGBA')).astype(np.float32); H, W = D.shape[:2]
    U = ix + (np.arange(W) + .5) * iw / W; V = iy + (np.arange(H) + .5) * ih / H
    m = (A[..., 3] > 128) | (D[..., 3] > 128)
    fill = np.zeros((H, W), bool)
    for y in range(H):
        if V[y] < 250: continue
        l = np.where(m[y] & (U < 200 - 40))[0]; r = np.where(m[y] & (U > 200 + 40))[0]
        if len(l) and len(r): fill[y, l.min():r.max() + 1] = True
    fill &= D[..., 3] < 250
    # texture : boucles de l'image de devant + celles de derrière, reflétées depuis le bord le plus proche
    src = np.where(A[..., 3:] > 128, A, D); hair = (src[..., 3] > 200) & (V[:, None] > 200)
    _, (iy_, ix_) = ndimage.distance_transform_edt(~hair, return_indices=True)
    ys, xs = np.where(fill); qy, qx = iy_[ys, xs], ix_[ys, xs]
    my_ = np.clip(2 * qy - ys, 0, H - 1); mx_ = np.clip(2 * qx - xs, 0, W - 1)
    ok = hair[my_, mx_]; my_ = np.where(ok, my_, qy); mx_ = np.where(ok, mx_, qx)
    D[ys, xs, :3] = src[my_, mx_, :3] * .8; D[ys, xs, 3] = 255     # un peu plus sombre : derrière
    Image.fromarray(D.clip(0, 255).astype(np.uint8)).save(P); print(hid, 'dos du cou rempli', int(fill.sum()))
