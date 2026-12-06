"""Bouclés longueurs : supprime le creux sur les côtés, là où le haut (forme d'Eva) rejoint les boucles plus larges.
De haut en bas jusqu'à la ligne la plus large, le bord de chaque côté ne peut que s'écarter (enveloppe), puis on lisse ;
les pixels ajoutés reprennent la texture des boucles voisines (en miroir). Usage : python3 tools/bouclees-sans-creux.py <coiffure>..."""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(R)
import re, json
js = open('js/coiffures-art.js').read()
for hid in sys.argv[1:]:
    ix, iy, iw, ih = json.loads(re.search(r'"' + hid + r'":\{"img":(\[[^\]]*\])', js).group(1))
    A = np.array(Image.open('assets/coiffures/%s.png' % hid).convert('RGBA')).astype(np.float32)
    D = np.array(Image.open('assets/coiffures/%s-dos.png' % hid).convert('RGBA')).astype(np.float32)
    H, W = A.shape[:2]; U = ix + (np.arange(W) + .5) * iw / W; V = iy + (np.arange(H) + .5) * ih / H
    m = (A[..., 3] > 128) | (D[..., 3] > 128); cx = np.argmin(np.abs(U - 200))
    add = np.zeros((H, W), bool)
    for side in (-1, 1):
        xs = np.arange(W); sel = (xs - cx) * side > 0
        ext = np.array([np.abs(xs[m[y] & sel] - cx).max() if (m[y] & sel).any() else 0 for y in range(H)], float)
        rows = np.where(ext > 0)[0]
        if not len(rows): continue
        lim = rows[(V[rows] < 330)]; ywide = lim[np.argmax(ext[lim])]
        env = ext.copy(); top = rows.min()
        env[top:ywide + 1] = np.maximum.accumulate(ext[top:ywide + 1])
        env[top:ywide + 1] = np.maximum(env[top:ywide + 1], ndimage.uniform_filter1d(env[top:ywide + 1], 9))
        for y in range(top, ywide + 1):
            if env[y] > ext[y]:
                add[y] |= sel & (np.abs(xs - cx) <= env[y]) & (np.abs(xs - cx) > ext[y] - 1) & ~m[y]
    if add.any():
        hair = A[..., 3] >= 200
        _, (iy_, ix_) = ndimage.distance_transform_edt(~hair, return_indices=True)
        ys, xs_ = np.where(add); qy, qx = iy_[ys, xs_], ix_[ys, xs_]
        my_ = np.clip(2 * qy - ys, 0, H - 1); mx_ = np.clip(2 * qx - xs_, 0, W - 1)
        ok = hair[my_, mx_]; my_ = np.where(ok, my_, qy); mx_ = np.where(ok, mx_, qx)
        A[ys, xs_, :3] = A[my_, mx_, :3]; A[ys, xs_, 3] = 255
        Image.fromarray(A.clip(0, 255).astype(np.uint8)).save('assets/coiffures/%s.png' % hid)
    print(hid, 'creux comblés', int(add.sum()))
