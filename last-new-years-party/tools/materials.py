"""Writes the shared material library (assets/materials/*.tres). Names match the Blender material slots."""
import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/materials"); os.makedirs(OUT, exist_ok=True)
def fmt(v):
    if isinstance(v, (tuple, list)): return ("Color(%g, %g, %g, 1)" if len(v) == 3 else "Color(%g, %g, %g, %g)") % tuple(v)
    if isinstance(v, bool): return str(v).lower()
    return repr(float(v))
def write(name, shader, tex, **p):
    L = [f'[ext_resource type="Shader" path="res://shaders/{shader}.gdshader" id="s"]']; P = []
    for i, (k, t) in enumerate(tex.items()):
        L.append(f'[ext_resource type="Texture2D" path="res://assets/textures/{t}.webp" id="t{i}"]'); P.append(f'shader_parameter/{k} = ExtResource("t{i}")')
    P += [f"shader_parameter/{k} = {fmt(v)}" for k, v in p.items()]
    open(f"{OUT}/{name}.tres", "w").write(f'[gd_resource type="ShaderMaterial" load_steps={len(L)+1} format=3]\n\n' + "\n".join(L) + '\n\n[resource]\nrender_priority = 0\nshader = ExtResource("s")\n' + "\n".join(P) + "\n")
def surf(name, base, under="wood_weathered", kind="surface", **p):
    write(name, kind, dict(base_a=base + "_a", base_n=base + "_n", under_a=under + "_a", under_n=under + "_n", moss_a="moss_a", moss_n="moss_n"), **p)
def wall(name, base, **p):
    write(name, "wall", dict(base_a=base + "_a", base_n=base + "_n", under_a="plaster_a", under_n="plaster_n"), **p)
W = (1, 1, 1)
# architecture
surf("siding", "paint", tint=(.80, .765, .65), under_tint=(1.55, 1.45, 1.30), wear=.86, edge_wear=.8, moss=.75, dirt=.7, base_scale=.9, under_scale=.9, variation=.14)
surf("trim", "paint", tint=(.93, .91, .85), wear=.8, edge_wear=.9, moss=.12, dirt=.6, base_scale=1.1, under_scale=1.1)
surf("shutter", "paint", tint=(.23, .33, .29), wear=.9, edge_wear=1.1, moss=.2, dirt=.6)
surf("door_front", "paint", tint=(.50, .13, .11), wear=.75, edge_wear=1.1, dirt=.55, base_scale=.9)
surf("door_paint", "paint", tint=(.80, .77, .68), wear=.4, edge_wear=.8, dirt=.75, base_scale=2.6, normal_strength=.45)
surf("plywood", "wood_raw", tint=(.62, .55, .46), base_scale=.5, moss=.3, dirt=.9)
surf("wood_raw", "wood_raw", tint=(.80, .74, .66), base_scale=.8, moss=.15, dirt=.75, variation=.25)
surf("floorboard", "floor_wood", under="wood_weathered", base_scale=.8, under_scale=.8, wear=.8, edge_wear=.5, moss=.5, dirt=.95, variation=.3, rough_mul=1.15)
surf("deckboard", "wood_weathered", base_scale=.8, moss=1.1, dirt=.5, variation=.25)
surf("shingle", "shingle", tint=(.95, .88, .82), base_scale=1.6, moss=1.15, dirt=.3, variation=.35)
surf("concrete", "concrete", kind="surface_tri", base_scale=.42, moss=1.1, dirt=.7)
surf("stone", "stone", under="lichen", kind="surface_tri", base_scale=.7, under_scale=1.1, wear=.95, moss=1.15, dirt=.6, normal_strength=1.4)
surf("brick", "brick", kind="surface_tri", base_scale=.93, moss=1.0, dirt=.6)
surf("brick_single", "brick_plain", kind="surface_tri", base_scale=1.6, moss=.8, dirt=.7, variation=.5)
surf("mortar", "plaster", kind="surface_tri", tint=(.62, .58, .52), base_scale=1.0, dirt=.7, moss=.5)
surf("soot", "plaster", kind="surface_tri", tint=(.07, .065, .06), base_scale=1)
surf("tile_floor", "tile_floor", base_scale=.6, dirt=1.0, moss=.25); surf("lino", "lino", under="wood_raw", base_scale=.55, under_scale=.8, wear=.55, dirt=1.0, moss=.3)
surf("carpet_master", "carpet", tint=(.62, .56, .50), base_scale=.6, dirt=.9, moss=.9); surf("carpet_kid", "carpet", tint=(.38, .46, .58), base_scale=.6, dirt=.95, moss=.25)
surf("drywall_chunk", "plaster", tint=(.86, .83, .78), base_scale=1.4, dirt=.7, moss=.35)
surf("metal_rust", "rust", kind="surface_tri", base_scale=1.6, metal=.35, dirt=.3, moss=.15)
surf("garage_metal", "paint", under="rust", tint=(.80, .78, .70), base_scale=.8, under_scale=1.2, wear=.72, edge_wear=.8, dirt=.7, moss=.35)
surf("alu", "carpaint", under="lichen", tint=(.62, .62, .60), metal=.7, wear=.35, dirt=.7, rough_mul=1.1); surf("brass", "carpaint", under="rust", tint=(.70, .52, .25), metal=.85, wear=.5, dirt=.7)
surf("bark", "bark", base_scale=.9, moss=.9, dirt=.2, variation=.2, normal_strength=1.6); surf("asphalt", "asphalt", under="dirt", kind="surface_tri", base_scale=.42, under_scale=.5, wear=.8, moss=1.0, dirt=.5)
wall("wallpaper_living", "wallpaper_living", base_scale=.75, paper=1, tint=(.86, .80, .70)); wall("wallpaper_dining", "wallpaper_dining", base_scale=.95, paper=1, tint=(.95, 1, .95)); wall("wallpaper_kid", "wallpaper_kid", base_scale=.8, paper=1)
for n, t in (("hall", (.86, .80, .66)), ("master", (.70, .72, .70)), ("kitchen", (.86, .79, .55)), ("garage", (.80, .78, .73))): wall("paint_" + n, "paint", tint=t, base_scale=.6)
wall("ceiling", "plaster", tint=(.95, .94, .9), base_scale=.45, peel=.6); wall("tile_wall", "tile_wall", base_scale=.75, peel=.66, hole=.95)
write("glass_dirty", "glass", {}); write("glass_bottle", "glass", {}, tint=(.10, .22, .09), film=.4); write("glass_clear", "glass", {}, tint=(.75, .80, .78), film=.28); write("glass_car", "glass", {}, tint=(.40, .46, .43), film=.30)
# remains and clothing
surf("bone", "stone", under="dirt", kind="surface_tri", tint=(.93, .86, .70), under_tint=(1.5, 1.3, 1.0), base_scale=2.2, under_scale=1.5, wear=.5, edge_wear=0, dirt=1.1, moss=.12, normal_strength=.45, variation=.1)
surf("tooth", "paint", kind="surface_tri", tint=(.86, .79, .62), base_scale=3, dirt=.9, normal_strength=.3)
def cloth(name, tint, **p): write(name, "cloth", dict(base_a="fabric_a", base_n="fabric_n"), tint=tint, **p)
cloth("cloth_charcoal", (.20, .20, .22)); cloth("cloth_white", (.86, .82, .72)); cloth("cloth_navy", (.16, .20, .32)); cloth("cloth_khaki", (.58, .49, .34)); cloth("cloth_blue", (.40, .50, .62)); cloth("cloth_wool", (.46, .26, .20))
cloth("cloth_red", (.52, .09, .10)); cloth("cloth_sequin", (.42, .36, .46), sparkle=.8)
for n, t in (("black", (.12, .11, .11)), ("brown", (.34, .21, .13))): surf("leather_" + n, "carpaint", under="dirt", tint=t, base_scale=3, under_scale=2, wear=.6, edge_wear=.3, dirt=.9, moss=.3, rough_mul=1.6)
# vehicles
for n, t in (("green", (.16, .27, .22)), ("maroon", (.34, .10, .10)), ("blue", (.35, .47, .55))): surf("car_" + n, "carpaint", under="rust", tint=t, base_scale=.8, under_scale=1.3, wear=1.05, edge_wear=.35, moss=.42, dirt=.7, rough_mul=1.15, specular=.55, under_metal=.2)
surf("car_rust", "rust", kind="surface_tri", base_scale=1.1, metal=.25, dirt=.5, moss=.8); surf("car_inner", "carpaint", under="rust", tint=(.09, .085, .08), wear=.6, dirt=.8, base_scale=1.5)
surf("rubber", "carpaint", under="dirt", tint=(.13, .13, .125), wear=.35, dirt=.8, moss=.3, rough_mul=1.7, base_scale=1.5); surf("tyre", "asphalt", under="dirt", kind="surface_tri", tint=(.42, .42, .42), base_scale=2.2, wear=.5, dirt=.9, moss=.55)
surf("wheel_rust", "carpaint", under="rust", kind="surface_tri", tint=(.5, .5, .48), metal=.6, wear=1.3, dirt=.6, moss=.2); surf("chrome", "carpaint", under="rust", tint=(.75, .75, .74), metal=.95, wear=.4, dirt=.4, rough_mul=.55); surf("chrome_rust", "carpaint", under="rust", tint=(.62, .62, .60), metal=.9, wear=1.0, edge_wear=.5, dirt=.6, rough_mul=.8)
surf("lens_red", "carpaint", under="dirt", tint=(.40, .03, .025), wear=.25, dirt=.6, rough_mul=.6); surf("lens_amber", "carpaint", under="dirt", tint=(.70, .27, .05), wear=.25, dirt=.6, rough_mul=.6); surf("lens_clear", "carpaint", under="dirt", tint=(.55, .55, .50), wear=.25, dirt=.6, rough_mul=.5); surf("plate", "paint", under="rust", tint=(.85, .87, .84), base_scale=2, wear=.6, dirt=.7)
surf("seat_cloth", "fabric", under="dirt", tint=(.42, .39, .36), base_scale=2.2, wear=.5, dirt=.9, moss=.35); surf("vinyl", "leather" if False else "carpaint", under="dirt", tint=(.22, .205, .19), base_scale=2, wear=.45, dirt=.95, moss=.3, rough_mul=1.8); surf("carpet_car", "carpet", under="dirt", tint=(.20, .19, .18), wear=.9, dirt=1, moss=.8)
# party, paper and plastics
A = dict(atlas="print_atlas")
write("print", "print", A, age=.75); write("banner", "print", A, age=.62, sway=.05)
def paper(name, tint): write(name, "cloth", dict(base_a="fabric_a", base_n="fabric_n"), tint=tint, decay=.9)
paper("streamer_red", (.62, .15, .17)); paper("streamer_gold", (.76, .60, .26)); paper("streamer_blue", (.20, .27, .50))
for n, t in (("red", (.50, .07, .07)), ("gold", (.66, .47, .14)), ("blue", (.12, .18, .42))): surf("balloon_" + n, "carpaint", under="dirt", tint=t, base_scale=6, wear=.25, dirt=.75, rough_mul=1.5, normal_strength=.6)
surf("string", "fabric", tint=(.70, .66, .56), base_scale=8); surf("foil_gold", "carpaint", under="rust", tint=(.76, .58, .25), metal=.9, base_scale=5, wear=.4, dirt=.6, rough_mul=.9)
surf("cork", "wood_raw", tint=(.95, .78, .58), base_scale=6); surf("wine_residue", "dirt", tint=(.55, .30, .16), base_scale=4, rough_mul=.4)
surf("china", "paint", under="dirt", tint=(.92, .90, .84), base_scale=4, wear=.42, dirt=.75, rough_mul=.55); surf("china_rim", "carpaint", under="dirt", tint=(.68, .52, .24), metal=.8, base_scale=4, wear=.4)
surf("rot", "dirt", tint=(.78, .62, .46), base_scale=5, dirt=.4, kind="surface_tri"); surf("mould", "lichen", tint=(.62, .72, .62), base_scale=6, kind="surface_tri", dirt=.4); surf("silver", "carpaint", under="rust", tint=(.66, .64, .58), metal=.95, base_scale=5, wear=.55, dirt=.7, rough_mul=.9); surf("wax", "paint", tint=(.92, .86, .72), base_scale=5, dirt=.8)
surf("wood_dark", "wood_dark", under="wood_weathered", base_scale=1.6, under_scale=1.6, wear=.55, edge_wear=.5, dirt=.9, moss=.12); surf("cardboard", "wood_raw", tint=(.85, .74, .58), base_scale=2, normal_strength=.3); surf("newsprint", "plaster", tint=(.86, .80, .64), base_scale=3, dirt=.6, normal_strength=.3)
for n, t in (("black", (.075, .073, .07)), ("grey", (.36, .355, .34)), ("cream", (.72, .65, .48))): surf("plastic_" + n, "carpaint", under="dirt", tint=t, base_scale=2.5, under_scale=1.5, wear=.35, dirt=.95, moss=.10, rough_mul=1.3)
surf("crt_glass", "carpaint", under="dirt", tint=(.055, .062, .058), base_scale=1.2, wear=.28, dirt=.55, rough_mul=.35, specular=.6, normal_strength=.2); surf("vhs_window", "carpaint", under="dirt", tint=(.05, .045, .04), base_scale=3, wear=.3, dirt=.5, rough_mul=.5); surf("cd_foil", "carpaint", under="dirt", tint=(.78, .80, .82), metal=.95, base_scale=3, wear=.3, dirt=.5, rough_mul=.4)
# fountain
write("stone_wet", "stone_wet", dict(base_a="stone_a", base_n="stone_n", under_a="lichen_a", under_n="lichen_n", moss_a="moss_a", moss_n="moss_n"), base_scale=.7, under_scale=1.1, wear=.9, moss=.55, dirt=.4, normal_strength=1.4)
write("water_basin", "water_basin", dict(flow_map="basin_flow")); write("water_bowl", "water_bowl", {}); write("water_fall", "water_fall", {})
# vegetation and grounds
surf("bark_oak", "scan_oak", kind="surface", base_scale=.55, moss=.95, dirt=.1, variation=.12, normal_strength=1.5); surf("bark_maple", "scan_maple", kind="surface", base_scale=.55, moss=.75, dirt=.1, variation=.12, normal_strength=1.4)
F = dict(leaf_a="foliage_a", leaf_n="foliage_n")
write("foliage", "foliage", F, tint=(.92, .92, .92)); write("ivy", "foliage", F, ivy=1.0, sway=0.0, flutter=.006, cutoff=.4, tint=(.88, .92, .88)); write("grass_blade", "grass", {}); write("fallen_leaf", "fallen_leaf", {})
surf("vine_stem", "scan_maple", base_scale=2, moss=.3, dirt=.2, tint=(.8, .72, .62)); surf("asphalt", "scan_asphalt", under="scan_ground", kind="surface_tri", base_scale=.33, under_scale=.45, wear=.42, moss=.8, dirt=.35, tint=(.72, .74, .78))
write("terrain", "terrain", dict(soil_a="scan_ground_a", soil_n="scan_ground_n", leaf_a="scan_leaves_a", leaf_n="scan_leaves_n", moss_a="moss_a", moss_n="moss_n")); write("water_rill", "water_rill", {})
surf("enamel", "paint", under="rust", tint=(.90, .89, .84), base_scale=1.1, under_scale=1.4, wear=.55, edge_wear=.9, dirt=.75, moss=.08, rough_mul=.55); surf("bath_scum", "dirt", under="moss", tint=(.20, .19, .12), wear=.5, moss=.7, rough_mul=.25); surf("steel_sink", "carpaint", under="rust", tint=(.55, .55, .54), metal=.85, wear=.6, dirt=.8, rough_mul=1.6)
surf("cabinet", "wood_dark", under="wood_weathered", tint=(1.45, 1.15, .85), base_scale=1.3, wear=.45, edge_wear=.7, dirt=.8, moss=.05); surf("laminate", "paint", under="plywood" if False else "wood_raw", tint=(.72, .62, .47), base_scale=1.2, wear=.3, edge_wear=.8, dirt=.9, rough_mul=.7)
surf("mirror", "carpaint", under="dirt", tint=(.80, .82, .82), metal=.95, wear=.6, dirt=.55, rough_mul=.35); surf("road_paint", "paint", under="scan_asphalt", tint=(.78, .62, .22), wear=1.25, dirt=.7, moss=.3)
def drapery(n, base, tint, **p): write(n, "cloth", dict(base_a=base, base_n="fabric_n"), tint=tint, **p)
drapery("curtain_red", "fabric_a", (.36, .10, .085)); drapery("curtain_cream", "fabric_a", (.66, .59, .44)); drapery("curtain_plastic", "fabric_a", (.70, .74, .70)); drapery("quilt", "wallpaper_kid_a", (.85, .85, .9), decay=.8); drapery("rug", "wallpaper_living_a", (.62, .26, .20), decay=.85); write("confetti", "confetti", {})
import json
imp = json.load(open(os.path.join(OUT, "../generated/fountain_impacts.json"))); f = OUT + "/water_basin.tres"
open(f, "a").write("shader_parameter/impacts = PackedVector2Array(%s)\n" % ", ".join("%g, %g" % (x, -y) for x, y in imp))
print(len(os.listdir(OUT)), "materials")

import re                                                               # overrides for library assets
def ph(name, **p):
    f = f"{OUT}/ph_{name}.tres"
    if not os.path.exists(f): return
    t = open(f).read()
    for k, v in p.items(): t = re.sub(rf"shader_parameter/{k} = .*\n", "", t) + f"shader_parameter/{k} = {fmt(v)}\n"
    open(f, "w").write(t)
ph("CoffeeTable_01", tint=(1.0, .60, .42))
