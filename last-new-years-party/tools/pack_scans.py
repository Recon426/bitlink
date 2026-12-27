"""Packs Poly Haven texture scans (CC0) into the project's _a/_n layout. usage: pack_scans.py <tex dir>"""
import sys, os, numpy as np; from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/textures")
def L(d, n, m="RGB"):
    for e in ("jpg", "png"):
        p = f"{sys.argv[1]}/{d}/{n}.{e}"
        if os.path.exists(p): return np.asarray(Image.open(p).convert(m).resize((1024, 1024)), float)
for d, o in dict(forest_leaves_03="scan_leaves", leaves_forest_ground="scan_litter", forrest_ground_01="scan_ground", road_damaged="scan_asphalt", jolcham_oak_bark_01="scan_oak", japanese_zelkova_bark="scan_maple", mossy_rock="scan_mossrock").items():
    a, n, r, h = L(d, "Diffuse"), L(d, "nor_gl"), L(d, "arm"), L(d, "Displacement", "L"); h = (h - h.min()) / max(np.ptp(h), 1) * 255
    f = lambda *c: Image.fromarray(np.dstack(c).clip(0, 255).astype(np.uint8), "RGBA"); f(a, h).save(f"{OUT}/{o}_a.webp", quality=88, method=4, exact=True); f(n[..., 0], n[..., 1], r[..., 1], r[..., 0]).save(f"{OUT}/{o}_n.webp", quality=90, method=4, exact=True)
