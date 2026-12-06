# écart des yeux du jeu mesuré sur le rendu : ~122 unités (les cheveux gardent leur taille par rapport aux yeux)
# 6 longueurs de cheveux bouclés : planche docs/references/coiffures/bouclees-longueurs/planche.png (Prescillia)
# planche-propre = étiquettes retirées ; planche-noire = cheveux rouges passés en brun-noir (le jeu recolore selon la luminosité)
set -e
cd "$(dirname "$0")/.."
P=docs/references/coiffures/bouclees-longueurs/planche-noire.png
run(){ id=$1; xg=$2; yg=$3; xd=$4; yd=$5; shift 5
 E=$(python3 -c "cx=($xg+$xd)/2;cy=($yg+$yd)/2;k=104/121.7;print(cx-($xd-$xg)/2*k,cy-($yd-$yg)/2*k,cx+($xd-$xg)/2*k,cy+($yd-$yg)/2*k)")
 python3 tools/coiffure-depuis-planche.py $id $P $E "$@" | tail -1; cp assets/coiffures/$id.png assets/coiffures/$id-dos.png; }
run bbtcourt 260.0 159.1 371.8 157.3 4 4 623 414
run bbcourtb 887.6 158.8 997.4 156.6 631 4 1250 414
run bbmilong 259.6 569.4 372.0 566.5 4 422 623 832
run bblongb 887.9 568.8 1000.1 566.3 631 422 1250 832
run bbtlong 261.5 988.2 371.9 985.9 4 840 623 1250
run bbtlong2 888.9 988.7 999.4 987.2 631 840 1250 1250
python3 tools/bouclees-dos.py bbtcourt bbcourtb bbmilong bblongb bbtlong bbtlong2
python3 tools/haut-comme-eva.py bbtcourt bbcourtb bbmilong bblongb bbtlong bbtlong2
python3 tools/bouclees-pointes.py bbtlong2
python3 tools/bouclees-sans-creux.py bbtcourt bbcourtb bbmilong bblongb bbtlong bbtlong2
python3 tools/bouclees-dos2.py bbcourtb bbmilong bblongb bbtlong bbtlong2
python3 tools/bouclees-pointes.py bbtlong2
