# Reprise de Pompon bas, Petit chignon haut, Chignon bas plaqué sur la planche crepus-face (yeux du jeu = 112 unités)
set -e
cd /home/claude/lycee-vie-sociale
P=docs/references/coiffures/crepus-face/planche-crane.png
run(){ id=$1; shift; python3 tools/coiffure-depuis-planche.py $id $P "$@" | tail -1
python3 - $id <<'Q'
import sys,numpy as np,re,json
from PIL import Image
hid=sys.argv[1];P='assets/coiffures/'+hid+'.png'
js=open('js/coiffures-art.js').read();ix,iy,iw,ih=json.loads(re.search(r'"'+hid+r'":\{[^\[]*?"img":(\[[^\]]*\])',js).group(1))
a=np.array(Image.open(P).convert('RGBA')).astype(float);H,W=a.shape[:2]
V=iy+(np.arange(H)+.5)*ih/H;U=ix+(np.arange(W)+.5)*iw/W;UU,VV=np.meshgrid(U,V)
r,g,b=a[...,0],a[...,1],a[...,2];L=(r+g+b)/3;sat=a[...,:3].max(-1)-a[...,:3].min(-1)
silver=(VV>200)&(L>120)&(sat<45)&(np.abs(UU-200)>70)
import cv2
silver=cv2.dilate(silver.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)&(VV>200)&(np.abs(UU-200)>70)
a[...,3]=np.where(silver,0,a[...,3])
Image.fromarray(a.astype(np.uint8)).save(P)
Image.fromarray(a.astype(np.uint8)).save('assets/coiffures/'+hid+'-dos.png')
import os
for s in ('-peau','-dos-peau'):
    f='assets/coiffures/'+hid+s+'.png'
    if os.path.exists(f):os.remove(f)
print(hid,'boucles d oreilles retirées',int(silver.sum()))
Q
}
run bpomponbas 842.6 582.3 922.0 581.5 712 392 1062 762
run bchignonpetit 1195.4 582.6 1273.4 581.8 1066 392 1416 762 attache
run bchignonbasc 1547.8 582.3 1629.3 581.4 1422 392 1774 762 attache
python3 tools/cheveux-peau.py
for h in bpomponbas bchignonpetit bchignonbasc; do python3 tools/crane-coiffure.py $h; done
python3 tools/webp.py >/dev/null
