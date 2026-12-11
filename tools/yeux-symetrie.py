"""Rend les deux yeux symétriques : l'œil gauche (g) est copié en miroir pour l'œil droit (d).
Images assets/yeux/<k>-g.png et <k>-iris-g.png + coordonnées EYE_ART de js/yeux-art.js.
Usage : python3 tools/yeux-symetrie.py amandelong sortants grands  (puis python3 tools/webp.py)"""
import sys, re, json
from PIL import Image, ImageOps
P = 'js/yeux-art.js'; t = open(P).read()
m = re.search(r'const EYE_ART=(\{.*?\});\n', t); A = json.loads(m.group(1))
for k in sys.argv[1:]:
    for n in (f'{k}', f'{k}-iris'):
        ImageOps.mirror(Image.open(f'assets/yeux/{n}-g.png')).save(f'assets/yeux/{n}-d.png')
    g = A[k]['g']; x, y, w, h, icx, icy, ir = g[:7]
    A[k]['d'] = [round(-(x + w), 2), y, w, h, round(-icx, 2), icy, ir] + [[round(-px, 2), py] for px, py in g[7:]]
    print(k, 'symétrique')
t = t[:m.start(1)] + json.dumps(A, separators=(',', ':')) + t[m.end(1):]
open(P, 'w').write(t)
