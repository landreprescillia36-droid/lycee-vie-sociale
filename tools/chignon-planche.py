"""Chignon (ou partie de coiffure) repris pixel par pixel dans une zone de la planche : les pixels sombres (cheveux) de la case
   sont recopiés tels quels, opaques, dans l'image de la coiffure (et -dos), dans un rectangle du repère de tête.
   Usage : python3 tools/chignon-planche.py <coiffure> <planche> <xg yg xd yd> <u0 u1 v0 v1> [seuil=105]"""
import sys, os, re, json, numpy as np, cv2
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(R)
hid, cap = sys.argv[1], sys.argv[2]; xg, yg, xd, yd, u0, u1, v0, v1 = map(float, sys.argv[3:11]); TH = float(sys.argv[11]) if len(sys.argv) > 11 else 105
ref = cv2.imread(cap)[:, :, ::-1].astype(np.float32)
k = np.hypot(xd - xg, yd - yg) / 104; ex, ey = (xg + xd) / 2, (yg + yd) / 2
js = open('js/coiffures-art.js').read(); ix, iy, iw, ih = json.loads(re.search(r'"' + hid + r'":\{"img":(\[[^\]]*\])', js).group(1))
for s in ('', '-dos'):
    P = 'assets/coiffures/' + hid + s + '.png'; a = np.array(Image.open(P).convert('RGBA')).astype(np.float32); H, W = a.shape[:2]
    U = ix + (np.arange(W) + .5) * iw / W; V = iy + (np.arange(H) + .5) * ih / H; UU, VV = np.meshgrid(U, V)
    X = (ex + (UU - 200) * k).astype(np.float32); Y = (ey + (VV - 205) * k).astype(np.float32)
    C = cv2.remap(ref, X, Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 255)
    L = C @ [.299, .587, .114]; sk = (C[..., 0] - C[..., 2] > 45) & (L > 95)
    zone = (UU >= u0) & (UU <= u1) & (VV >= v0) & (VV <= v1)
    hair = zone & (L < TH) & ~sk
    hair = cv2.morphologyEx(hair.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    al = np.clip((TH + 25 - L) / 25, 0, 1) * 255
    m = hair | (zone & ~sk & (L < TH + 25) & cv2.dilate(hair.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool))
    a[..., :3] = np.where(m[..., None], C, a[..., :3]); a[..., 3] = np.where(m, np.maximum(a[..., 3], al), a[..., 3])
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(P)
    print(hid + s, int(m.sum()), 'px repris')
