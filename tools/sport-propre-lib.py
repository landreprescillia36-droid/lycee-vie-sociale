"""Fonction hem() de tools/sport-propre.py, réutilisée par tools/traceur-bas-plage.py."""
import numpy as np, cv2
def hem(a, c, band=True, arc=.055, flare=.07):
    # finitions du bas : bande sombre (ombre des chaussures) remplacée par le tissu, jambes légèrement évasées,
    # écart entre les jambes, ourlet arrondi qui retombe sur la chaussure, petit pli d'ombre au bord
    H, W = a.shape[:2]; y0 = int(H * .86)
    for y in (range(y0, H) if band else []): a[y, :, :3] = np.where((a[y, :, 3:] > 0), a[y0 - 1, :, :3] * (1 - .05 * (y - y0) / (H - y0)), a[y, :, :3])
    yy, xx = np.mgrid[:H, :W].astype(np.float32); t = np.clip((yy - H * .55) / (H * .45), 0, 1)
    k = 1 + flare * t ** 1.5; mx = (W / 2 + (xx - W / 2) / k).astype(np.float32)
    a = np.dstack([cv2.remap(a[..., i].astype(np.float32), mx, yy, cv2.INTER_LINEAR, borderValue=0) for i in range(4)])
    al = a[..., 3] > 128; cx = W / 2
    # écart entre les jambes (à partir des genoux), en pointe vers le bas
    gw = np.clip((yy - H * .62) / (H * .38), 0, 1) ** 1.3 * W * .06
    a[..., 3] = np.where(np.abs(xx - cx) < gw, 0, a[..., 3])
    # ourlet : bord du bas en arc par jambe (les côtés descendent plus bas que le milieu de la jambe)
    for side in (-1, 1):
        cols = np.where(al.any(0) & ((xx[0] - cx) * side > 0))[0]
        if not len(cols): continue
        l, r = cols.min(), cols.max(); lc = (l + r) / 2; hw = (r - l) / 2
        xs = np.arange(l, r + 1); yb = H - 1 - H * arc * (1 - ((xs - lc) / hw) ** 2) - H * .025 * np.abs((xs - lc) / hw) ** 10
        for x, yv in zip(xs, yb):
            a[int(yv) + 1:, x, 3] = 0
            for d in range(0, 4):          # pli d'ombre le long de l'ourlet
                y = int(yv) - d
                if 0 <= y < H and a[y, x, 3] > 0: a[y, x, :3] *= (.72 + .07 * d)
            y = int(yv) - 7                # léger reflet au-dessus du pli
            if 0 <= y < H and a[y, x, 3] > 0: a[y, x, :3] = np.minimum(a[y, x, :3] * 1.08 + 4, 255)
    return a
