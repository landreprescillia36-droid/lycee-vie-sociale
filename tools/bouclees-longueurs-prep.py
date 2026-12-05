"""Prépare la planche des longueurs bouclées : étiquettes retirées, haut noir et perles d'oreilles effacés,
cheveux rouges passés en brun-noir (même luminosité : le jeu recolore les cheveux selon la luminosité)."""
import numpy as np, cv2, os
from PIL import Image
from scipy import ndimage
D = os.path.join(os.path.dirname(__file__), '..', 'docs/references/coiffures/bouclees-longueurs/')
a = np.array(Image.open(D + 'planche.png').convert('RGB')).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
pink = (r > 225) & (g > 180) & (g < 225) & (b > 185) & (b < 230) & (r - g > 15)
lab, n = ndimage.label(pink)
for sl in ndimage.find_objects(lab):
    if sl[0].stop - sl[0].start > 40 and sl[1].stop - sl[1].start > 80:
        y0, y1, x0, x1 = sl[0].start - 3, sl[0].stop + 3, sl[1].start - 3, sl[1].stop + 3
        a[y0:y1, x0:x1] = a[max(y0 - 6, 0), max(x0 - 6, 0)] if y0 > 6 else a[y1 + 6, x0]
BG = np.array([247, 235, 224])
EYES = [(316, 158), (942, 158), (316, 568), (944, 568), (317, 987), (944, 988)]
H, W = a.shape[:2]; yy, xx = np.mgrid[:H, :W]
L = a @ [.299, .587, .114]; sat = a.max(-1) - a.min(-1)
fix = np.zeros((H, W), bool); top = np.zeros((H, W), bool)
for ex, ey in EYES:
    cell = (np.abs(xx - ex) < 313) & (yy >= ey - 158) & (yy < ey + 260)
    top |= cell & (yy > ey + 105) & (sat < 20) & (L < 95) & (r - g < 12)        # haut noir (gris neutre ; les cheveux foncés restent rouges)
    fix |= cell & (np.abs(np.abs(xx - ex) - 75) < 16) & (yy > ey + 20) & (yy < ey + 62) & (L > 170) & (sat < 60)   # perles
top = ndimage.binary_closing(top, iterations=2) & ~(r - g > 14)
a[top] = BG
fix = ndimage.binary_dilation(fix, iterations=3)
a = cv2.inpaint(a.astype(np.uint8), fix.astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(float)
Image.fromarray(a.astype(np.uint8)).save(D + 'planche-propre.png')
r, g, b = a[..., 0], a[..., 1], a[..., 2]; L = a @ [.299, .587, .114]
hair = ((r - g > 35) & (g < 125) & (r < 235) & ~((r > 200) & (g > 150))) | ((L < 95) & (r > g + 12))
k = np.clip(L / 255, 0, 1)[..., None] * 255 * .62 * np.array([1.15, .92, .82])
a[hair] = k[hair]
# tout ce qui n'est pas cheveu (fond crème, peau, collier, haut) -> fond bleu clair des autres planches : l'outil retrouve mieux la transparence
hm = ndimage.binary_closing(hair, iterations=1)
soft = cv2.GaussianBlur(hm.astype(np.float32), (3, 3), 0)[..., None]
a = a * soft + np.array([232, 239, 250.]) * (1 - soft)
Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(D + 'planche-noire.png')
print('ok')
