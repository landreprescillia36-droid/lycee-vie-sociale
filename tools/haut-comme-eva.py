"""Haut des coiffures bouclées (longueurs) repris de la coiffure d'Eva (Carré bouclé, bcarre) : dôme du crâne, raie et
ligne des cheveux sur le front et les tempes identiques ; dessous et sur les côtés, les boucles de la planche restent.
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
        au = np.abs(UU - 200)[..., None]
        # au centre (crâne et front) : Eva remplace ; vers l'extérieur : Eva posée par-dessus les boucles de la planche
        core = np.clip((112 - au) / 14, 0, 1) * w
        # dans le fondu, sur les côtés, Eva n'est posée que sur des cheveux (pas de voile gris dans le vide)
        keep = ((VV < V0) | (a[..., 3] > 40) | (au[..., 0] < 112)).astype(np.float32)[..., None]
        B[..., 3:] *= keep
        ab = B[..., 3:] / 255
        over_rgb = B[..., :3] * ab + a[..., :3] * (1 - ab); over_a = B[..., 3:] + a[..., 3:] * (1 - ab)
        top_rgb = core * B[..., :3] + (1 - core) * over_rgb; top_a = core * B[..., 3:] + (1 - core) * over_a
        a[..., :3] = w * top_rgb + (1 - w) * a[..., :3]; a[..., 3:] = w * top_a + (1 - w) * a[..., 3:]
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(P)
    print(hid, 'haut repris de', SRC)
