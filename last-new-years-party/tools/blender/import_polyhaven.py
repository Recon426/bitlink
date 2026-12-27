"""Repacks downloaded Poly Haven glTFs (CC0) for this project.
usage: import_polyhaven.py <download dir> [asset ...]
 - geometry -> assets/polyhaven/<id>.glb, pivots at the base of each variant, plants capped in triangle count
 - textures -> <id>[_n]_a.webp (albedo, alpha = metallic) and _n.webp (normal xy, roughness, AO)"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from PIL import Image
from mathutils import Matrix
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")); OUT = ROOT + "/assets/polyhaven"; MAT = ROOT + "/assets/materials"
PLANT = "fern_02 dandelion_01 nettle_plant weed_plant_02 shrub_01 shrub_02 shrub_03 shrub_04 shrub_sorrel_01 periwinkle_plant flower_empodium flower_gazania".split()
SPLIT = PLANT + "rock_moss_set_01 rock_moss_set_02 dry_branches_medium_01 throw_pillows_01 pine_roots book_encyclopedia_set_01".split()
CAP = dict(fern_02=1600, shrub_02=7000, dandelion_01=1400, nettle_plant=2600, weed_plant_02=1500, shrub_01=2600, shrub_03=2600, shrub_04=4000, periwinkle_plant=2600, flower_empodium=1500, flower_gazania=1500, rock_moss_set_01=6000, rock_moss_set_02=6000, dead_tree_trunk=14000, root_cluster_01=26000, single_root=16000, pine_roots=20000, tree_stump_01=16000)
PICK = dict(metal_trash_can='_rust', fire_hydrant='aged', vintage_suitcase='_02_')   # keep one variant of multi-part sets
def tex(src, uri): return Image.open(os.path.join(src, uri)).convert("RGB") if uri else None
def one(a):
    src = os.path.join(sys.argv[1], a); g = json.load(open(f"{src}/{a}.gltf")); im = lambda t: g["images"][g["textures"][t["index"]]["source"]]["uri"] if t else None; plant = a in PLANT; info = []
    for i, m in enumerate(g.get("materials", [])):
        p = m.get("pbrMetallicRoughness", {}); n = f"ph_{a}" + (f"_{i}" if len(g["materials"]) > 1 else ""); d, r, nm = tex(src, im(p.get("baseColorTexture"))), tex(src, im(p.get("metallicRoughnessTexture"))), tex(src, im(m.get("normalTexture"))); f = p.get("baseColorFactor", [1, 1, 1, 1])
        size = (d or nm or r).size if (d or nm or r) else (8, 8); size = tuple(min(1024, e) for e in size)
        A = lambda x, v: np.asarray(x.resize(size), np.uint8) if x else np.full((size[1], size[0], 3), v, np.uint8)
        dd, rr, nn = A(d, 200).astype(float), A(r, [255, 180, 0]), A(nm, [128, 128, 255]); 
        if not d: dd = dd * 0 + 255 * np.array(f[:3]) ** (1 / 2.2)
        q = lambda *c: Image.fromarray(np.dstack(c).clip(0, 255).astype(np.uint8), "RGBA")
        q(dd, rr[..., 2] if not plant else np.full(dd.shape[:2], 255)).save(f"{OUT}/{n}_a.webp", quality=86, method=4, exact=True); q(nn[..., 0], nn[..., 1], rr[..., 1], rr[..., 0]).save(f"{OUT}/{n}_n.webp", quality=88, method=4, exact=True)
        glass = m.get("alphaMode") == "BLEND" or "KHR_materials_transmission" in m.get("extensions", {}); sh = "leaf_geo" if plant else "aged"; info.append((m["name"], n, glass))
        L = ['[gd_resource type="ShaderMaterial" load_steps=4 format=3]\n', f'[ext_resource type="Shader" path="res://shaders/{sh}.gdshader" id="s"]', f'[ext_resource type="Texture2D" path="res://assets/polyhaven/{n}_a.webp" id="a"]', f'[ext_resource type="Texture2D" path="res://assets/polyhaven/{n}_n.webp" id="n"]', '\n[resource]\nshader = ExtResource("s")\nshader_parameter/base_a = ExtResource("a")\nshader_parameter/base_n = ExtResource("n")']
        if not plant:
            L[0] = L[0].replace("4", "6", 1); L.insert(4, '[ext_resource type="Texture2D" path="res://assets/textures/moss_a.webp" id="m"]\n[ext_resource type="Texture2D" path="res://assets/textures/moss_n.webp" id="o"]'); outdoor = any(k in a for k in ("rock", "root", "trunk", "stump", "branches", "stone", "planter", "bench", "picnic", "hydrant", "gnome", "lamp_01", "trash_can", "covered", "monobloc", "pole"))
            L.append(f'shader_parameter/moss_a = ExtResource("m")\nshader_parameter/moss_n = ExtResource("o")\nshader_parameter/moss = {1.0 if outdoor else .12}\nshader_parameter/dust = {.35 if outdoor else .8}')
        open(f"{MAT}/{n}.tres", "w").write("\n".join(L) + "\n")
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{src}/{a}.gltf"); names = {o[0]: (o[1] if not o[2] else "glass_clear") for o in info}
    obs = [o for o in bpy.data.objects if o.type == 'MESH']; bpy.context.view_layer.update(); W = {o: o.matrix_world.copy() for o in obs}
    for m in bpy.data.materials:
        b = m.name.rsplit(".", 1)[0] if m.name not in names else m.name; m.name = names.get(b, m.name)
        if m.node_tree: m.node_tree.nodes.clear()
    for o in obs: o.parent = None; o.data = o.data.copy() if o.data.users > 1 else o.data; o.data.transform(W[o]); o.matrix_world = Matrix()
    for o in list(bpy.data.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    if a in PICK:
        for o in [o for o in obs if PICK[a] not in o.name]: bpy.data.objects.remove(o)
        obs = [o for o in bpy.data.objects if o.type == 'MESH']
    if a not in SPLIT and len(obs) > 1:
        bpy.context.view_layer.objects.active = obs[0]; [o.select_set(True) for o in obs]; bpy.ops.object.join(); obs = [obs[0]]; obs[0].name = a
    res = {}
    for o in sorted(obs, key=lambda o: o.name):
        tri = sum(len(p.vertices) - 2 for p in o.data.polygons); cap = CAP.get(a)
        if cap and tri > cap: md = o.modifiers.new("d", 'DECIMATE'); md.ratio = cap / tri; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier="d")
        co = np.array([v.co for v in o.data.vertices]); lo, hi = co.min(0), co.max(0)
        if a in SPLIT or a in PICK: o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
        res[o.name] = [round(float(e), 3) for e in hi - lo] + [round(float(lo[2]), 3)]
    bpy.ops.export_scene.gltf(filepath=f"{OUT}/{a}.glb", export_format='GLB', export_materials='EXPORT', export_image_format='NONE', export_animations=False); return a, res
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); names = sys.argv[2:]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex: r = dict(ex.map(one, names))
    p = OUT + "/index.json"; old = json.load(open(p)) if os.path.exists(p) else {}; old.update(r); json.dump(old, open(p, "w"), indent=0)
    for k, v in r.items(): print(k, v if len(v) < 14 else list(v.items())[:14])
