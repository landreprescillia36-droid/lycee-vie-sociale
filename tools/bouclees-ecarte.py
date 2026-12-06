"""Bouclés longs : sous le menton, les boucles s'écartent du cou vers les épaules (comme sur la planche) :
chaque côté est décalé vers l'extérieur, de 0 au menton jusqu'à S unités plus bas (texture gardée, le cou et le haut du buste se voient).
Usage : python3 tools/bouclees-ecarte.py S <coiffure>..."""
import sys, os, re, json, numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(R)
S = float(sys.argv[1]); js = open('js/coiffures-art.js').read()
for hid in sys.argv[2:]:
    ix, iy, iw, ih = json.loads(re.search(r'"' + hid + r'":\{"img":(\[[^\]]*\])', js).group(1))
    for s in ('', '-dos', '-peau', '-dos-peau'):
        P = 'assets/coiffures/%s%s.png' % (hid, s)
        if not os.path.exists(P): continue
        a = np.array(Image.open(P).convert('RGBA')).astype(np.float32); H, W = a.shape[:2]
        U = ix + (np.arange(W) + .5) * iw / W; V = iy + (np.arange(H) + .5) * ih / H; px = iw / W
        out = a.copy()
        for y in range(H):
            sh = S * np.clip((V[y] - 292) / 95, 0, 1) ** 1.3 / px     # décalage en pixels
            if sh <= 0: continue
            src = np.where(U < 200, np.arange(W) + sh, np.arange(W) - sh)   # on va chercher plus près du centre
            src_u = ix + (src + .5) * px
            ok = ((U < 200) & (src_u < 200)) | ((U >= 200) & (src_u >= 200))
            for c in range(4):
                out[y, :, c] = np.where(ok, np.interp(src, np.arange(W), a[y, :, c], left=0, right=0), 0)
        Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(P)
    print(hid, 'écarté de', S)
