"""Bas des boucles très longues : la planche s'arrête net au bord de la case ; on découpe un bas en boucles irrégulières
(au lieu d'une ligne droite). Usage : python3 tools/bouclees-pointes.py <coiffure>..."""
import sys, os, numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); os.chdir(R)
for hid in sys.argv[1:]:
    for s in ('', '-dos', '-peau', '-dos-peau'):
        P = 'assets/coiffures/%s%s.png' % (hid, s)
        if not os.path.exists(P): continue
        a = np.array(Image.open(P).convert('RGBA')).astype(np.float32); H, W = a.shape[:2]
        rows = np.where((a[..., 3] > 100).any(1))[0]
        if not len(rows): continue
        bot = rows.max(); x = np.arange(W)
        rng = np.random.default_rng(7)
        wave = .5 + .5 * np.sin(x * .11) * np.sin(x * .037 + 1.3)
        end = bot - 4 - H * .05 * wave ** 1.5 - rng.random(W) * 0          # chaque mèche s'arrête à une hauteur différente
        yy = np.arange(H)[:, None]
        a[..., 3] *= np.clip((end[None, :] - yy) / 3 + .5, 0, 1)
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(P)
    print(hid, 'pointes')
