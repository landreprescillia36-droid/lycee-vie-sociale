# Reprise du Pompon bas sur docs/references/coiffures/crepus-face/planche-crane.png : forme des pompons, cou dégagé, tempes nettoyées
set -e
cd /home/claude/lycee-vie-sociale
S=/tmp/claude-0/-home-claude/188c02e2-7576-5cbc-a5dc-25186038a661/scratchpad
bash $S/pipe4.sh >/dev/null 2>&1
P=docs/references/coiffures/crepus-face/planche-crane.png; E="842.6 582.3 922.0 581.5"
for z in "30 112 215 360" "112 128 270 360" "288 370 215 360" "272 288 270 360"; do python3 tools/chignon-planche.py bpomponbas $P $E $z >/dev/null; done
python3 - <<'Q'
import numpy as np,re,json,cv2
from PIL import Image
p='js/coiffures-art.js';js=open(p).read();hid='bpomponbas'
js=re.sub(r',"nz":\[[0-9,]*\]','',js)
m=re.search(r'"'+hid+r'":\{"img":(\[[^\]]*\])',js);ix,iy,iw,ih=json.loads(m.group(1))
js=js[:m.end()]+',"nz":[172,228]'+js[m.end():];open(p,'w').write(js)
for s in ('','-dos','-peau','-dos-peau'):
  P='assets/coiffures/'+hid+s+'.png'
  a=np.array(Image.open(P).convert('RGBA')).astype(float);H,W=a.shape[:2];V=iy+(np.arange(H)+.5)*ih/H;U=ix+(np.arange(W)+.5)*iw/W;UU,VV=np.meshgrid(U,V)
  r,g,b=a[...,0],a[...,1],a[...,2];L=(r+g+b)/3
  kill=((VV>290)&(np.abs(UU-200)<28))|((VV>330)&(np.abs(UU-200)<28))
  temple=(VV>180)&(VV<230)&(np.abs(np.abs(UU-200)-77)<18)&((L>42)|(a[...,3]<235))
  kill|=(VV>336)&(L>58)
  if 'peau' in s: kill|=(VV>300)|((VV>178)&(np.abs(UU-200)<104))
  if s=='': kill|=((VV>343)&(np.abs(UU-200)<114))|((VV>186)&(VV<330)&(np.abs(UU-200)<90))
  a[...,3]=np.where(kill|temple,0,a[...,3])
  if s=='-dos':
    hole=(((VV>232)&(np.abs(np.abs(UU-200)-77)<23))|((VV>280)&(np.abs(np.abs(UU-200)-64)<36)))&(VV<356)&(a[...,3]<200)&~kill
    rgb=np.clip(a[...,:3],0,255).astype(np.uint8);inp=cv2.inpaint(rgb,(hole|(a[...,3]<100)).astype(np.uint8),9,cv2.INPAINT_TELEA)
    a[...,:3]=np.where(hole[...,None],np.minimum(inp,60),a[...,:3]);a[...,3]=np.where(hole,255,a[...,3])
  Image.fromarray(a.astype(np.uint8)).save(P)
Q
python3 tools/webp.py >/dev/null
node $S/hair5c.js
python3 - <<'Q'
from PIL import Image
S='/tmp/claude-0/-home-claude/188c02e2-7576-5cbc-a5dc-25186038a661/scratchpad/'
M=Image.open('/mnt/user-data/attachments/188c02e2-7576-5cbc-a5dc-25186038a661/16c6b3a4-image.png').convert('RGB')
R=Image.open(S+'hair5c.png').convert('RGB')
a,b=(839.6,582.3),(925.0,581.5);k=154/(b[0]-a[0]);mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2
m=M.resize((int(M.width*k),int(M.height*k)));lay=Image.new('RGB',(600,660),'white');lay.paste(m,(int(299-mx*k),int(364.5-my*k)))
W=Image.new('RGB',(1200,660),'white');W.paste(lay,(0,0));W.paste(R.crop((1200,0,1800,660)),(600,0));W.save(S+'pompon.png')
Q
