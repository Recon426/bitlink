"""Shared placements (Blender coordinates): vehicles and trees. Writes tools/layout.json for the world builder."""
import bpy, json, os, random, math, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender"))
import ground_height as gh
r = random.Random(12); T = []
def t(k, x, y, s=1.0, z=None): T.append([k, x, y, round(gh.height(x, y) - .02 if z is None else z, 3), round(r.uniform(0, 360)), round(s * r.uniform(.94, 1.06), 3)])
t("oak_a", *gh.OAK, 1.05); t("maple_a", -9.8, -14.2, .9); t("oak_b", 6.5, 21.5, 1.0); t("maple_b", -11.2, 13.6, .85); t("maple_a", -14.2, 6.0, .95); t("beech_a", 1.8, -17.6, .9); t("dead_a", 14.8, 9.5, .9); t("beech_b", 14.9, 3.4, .9); t("beech_b", -7.75, 4.45, .92, -.3); t("beech_b", -10.6, -3.4, .55); t("beech_a", -15.2, 19.8, .9); t("oak_b", -15.0, -7.0, .9); t("beech_b", 4.4, 13.9, .5)
n = 0
while n < 118:
    x, y = r.uniform(-64, 64), r.uniform(-58, 66)
    if (-18.5 < x < 21.5 and -21 < y < 28.5) or -33 < y < -21.5: continue
    if math.hypot(x, y) > 70 or min(math.hypot(x - q[1], y - q[2]) for q in T) < 4.4: continue
    k = r.choice(("oak_a", "oak_b", "maple_a", "maple_b", "maple_a", "beech_a", "beech_a", "beech_b", "dead_a" if r.random() < .3 else "maple_b")); t(k, round(x, 2), round(y, 2), r.uniform(.8, 1.12)); n += 1
V = dict(sedan=[9.1, -12.4, gh.drive_z(-12.4) + .03, -91.5, 0, 0], pickup=[11.45, -18.3, gh.drive_z(-18.3) + .03, 88, 0, 0], wagon=[-5.6, -25.15, -.72, 3, 0, 0])   # x y z yaw
json.dump(dict(trees=T, cars=V, fountain=gh.FOUNTAIN), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout.json"), "w"))
