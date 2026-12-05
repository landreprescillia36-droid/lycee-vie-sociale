"""Coiffures bouclées longueurs : derrière le visage (image -dos), le trou du visage est rempli de cheveux jusqu'au menton,
pour qu'aucun vide ne reste entre la joue du jeu et les boucles. Usage : python3 tools/bouclees-dos.py <coiffure>..."""
import sys, os, re, json, numpy as np, cv2
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(R)
js = open('js/coiffures-art.js').read()
for hid in sys.argv[1:]:
    ix, iy, iw, ih = json.loads(re.search(r'"' + hid + r'":\{"img":(\[[^\]]*\])', js).group(1))
    P = 'assets/coiffures/%s-dos.png' % hid; a = np.array(Image.open(P).convert('RGBA')).astype(np.float32); H, W = a.shape[:2]
    V = iy + (np.arange(H) + .5) * ih / H; U = ix + (np.arange(W) + .5) * iw / W; UU, VV = np.meshgrid(U, V)
    # visage + menton du jeu (large) : ellipse centrée (200, 215), demi-axes 104 × 125, coupée sous v = 318
    face = (((UU - 200) / 104) ** 2 + ((VV - 215) / 125) ** 2 < 1) & (VV < 318) & (VV > 120)
    al = a[..., 3] > 128; both = np.zeros_like(al)
    for y in range(H):   # seulement les lignes où il y a des cheveux des deux côtés du visage (sinon : sous les boucles courtes)
        l = al[y] & (U < 200 - 60); r = al[y] & (U > 200 + 60)
        if l.any() and r.any(): both[y] = True
    hole = face & (a[..., 3] < 200) & both
    rgb = np.ascontiguousarray(a[..., :3].clip(0, 255).astype(np.uint8))
    inp = cv2.inpaint(rgb, (a[..., 3] < 200).astype(np.uint8), 15, cv2.INPAINT_TELEA).astype(np.float32)
    a[..., :3] = np.where(hole[..., None], np.minimum(inp, 70), a[..., :3]); a[..., 3] = np.where(hole, 255, a[..., 3])
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(P); print(hid, 'dos rempli', int(hole.sum()))
