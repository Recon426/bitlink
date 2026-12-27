"""Three-tier carved stone fountain, its water surfaces, falling streams, and the spring-fed rill that keeps it alive."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import *
NS = 12; DRY = {2, 7}                                            # two scallops have silted up
W0, W1, W2 = .40, 1.205, 1.875                                   # water levels: basin, great bowl, small bowl
st = Mesh("fountain_column"); ba = Mesh("fountain_basin"); wet = Mesh("fountain_wet")
def col(m, v): return (max(0, .35 + .5 * v), m, .5, .5)
def weather(mesh, amp=.006, f=3.2, moss=lambda v: .4):
    for i, v in enumerate(mesh.V):
        n = fbm((v.x * f, v.y * f, v.z * f), 4); d = Vector((v.x, v.y, 0)); d = d.normalized() if d.length > .01 else Vector((0, 0, 1)); mesh.V[i] = v + d * n * amp + Vector((0, 0, n * amp * .5)); mesh.C[i] = (max(0, min(1, .42 + .6 * n)), max(0, min(1, moss(v) + .5 * n)), .45, .5)
# basin: 12-sided moulded wall with raised panels, rim coping
S = 96
poly = lambda a, i=0, r=1: r * (math.cos(math.pi / NS) / math.cos((a % (2 * math.pi / NS)) - math.pi / NS)) * .55 + r * .45
ba.lathe("stone", [(2.46, -.25), (2.46, .03), (2.42, .07), (2.38, .08), (2.30, .11), (2.27, .15), (2.27, .40), (2.30, .44), (2.38, .47), (2.47, .50), (2.50, .525), (2.505, .56), (2.48, .595), (2.42, .61), (2.10, .61), (2.04, .595), (2.02, .56), (2.02, .50)], sides=S, mod=poly)
wet.lathe("stone_wet", [(2.02, .50), (2.01, .30), (1.98, .06), (1.85, -.02), (1.2, -.04), (.55, -.04), (.40, .0)], sides=S, mod=lambda a, i, r: poly(a, i, r) if i < 3 else r)
for k in range(NS):                                              # carved panel + rosette per face, pilaster per corner
    a = (k + .5) * 2 * math.pi / NS; R = rot(0, 0, math.degrees(a)); c = R @ Vector((2.225, 0, .275)); 
    ba.box("stone", c, (.05, .92, .20), R, .018); ba.box("stone", R @ Vector((2.255, 0, .275)), (.02, .80, .13), R, .008)
    ba.lathe("stone", [(.0, .030), (.018, .026), (.024, .012), (.05, .022), (.058, .004), (.062, 0)][::-1], R @ Vector((2.262, 0, .275)), 24, r=R @ rot(0, 90, 0), mod=lambda t, i, r: r * (1 + .22 * math.cos(t * 6)) if i in (1, 2) else r)
    for s in (-1, 1):
        pts = [R @ Vector((2.268, s * (.09 + .045 * q + .0), .275 + .032 * math.sin(q * 1.25))) for q in np.linspace(0, 6, 14)]; ba.tube("stone", pts, [.011 - .0006 * q for q in range(14)], 7)
    b = k * 2 * math.pi / NS; R = rot(0, 0, math.degrees(b)); ba.box("stone", R @ Vector((2.30, 0, .27)), (.10, .20, .33), R, .022); ba.box("stone", R @ Vector((2.345, 0, .27)), (.03, .11, .22), R, .012)
# plinth, fluted column with acanthus, great bowl
flute = lambda n, d: (lambda a, i, r: r * (1 - d * max(0, math.cos(a * n)) ** 2))
wet.lathe("stone_wet", [(.62, -.05), (.62, .10), (.58, .14), (.50, .16), (.44, .22), (.42, .30), (.36, .36), (.33, .42)], sides=48)
st.lathe("stone", [(.33, .42), (.30, .46), (.24, .49), (.215, .52)], sides=48)
st.lathe("stone", [(.215, .52), (.205, .60), (.185, .78), (.18, .88)], sides=96, mod=flute(16, .09))
st.lathe("stone", [(.18, .88), (.22, .90), (.235, .925), (.22, .95), (.19, .965)], sides=48)
def leaf(base, a, L, w, curl, lean=.0, z=0):
    R = rot(0, 0, math.degrees(a)); n = 12; V_, F_ = [], []
    for i in range(n + 1):
        t = i / n; ang = lean + curl * t * t; y = base + L * .55 * math.sin(ang) * t; h = z + L * t * math.cos(ang * .75); lob = w * (math.sin(math.pi * min(1, t * .93 + .07)) ** .6) * (1 + .16 * math.cos(t * 26))
        for s in (-1, -.5, 0, .5, 1): V_.append(R @ Vector((y + .012 * (1 - abs(s)) + .014 * (abs(s) == .5), s * lob, h)))
    for i in range(n):
        for j in range(4): q = i * 5 + j; F_.append([q, q + 1, q + 6, q + 5])
    V2 = [v - R @ Vector((.012, 0, .004)) for v in V_]; o = len(V_)
    st.add("stone", V_ + V2, [f[::-1] for f in F_] + [[i + o for i in f] for f in F_])
for k in range(8): leaf(.20, k * math.pi / 4, .20, .062, 1.5, .1, .50)
for k in range(8): leaf(.185, (k + .5) * math.pi / 4, .24, .055, 1.7, .15, .84)
sc = lambda amt: (lambda a, i, r: r * (1 + amt * abs(math.cos(a * NS / 2)) ** .7 * min(1, r / .6) ** 2))
st.lathe("stone", [(.18, .955), (.26, .97), (.42, 1.00), (.62, 1.055), (.80, 1.125), (.92, 1.19), (.965, 1.225), (.965, 1.25), (.94, 1.255)], sides=144, mod=sc(.06))
wet.lathe("stone_wet", [(.94, 1.255), (.91, 1.235), (.86, 1.18), (.70, 1.11), (.45, 1.06), (.17, 1.05)], sides=144, mod=sc(.05))
for i, v in enumerate(st.V):                                     # rim dips where water pours out
    r = math.hypot(v.x, v.y)
    if .88 < r < 1.1 and v.z > 1.2: v.z -= .042 * max(0, math.cos(math.atan2(v.y, v.x) * NS)) ** 6
for i, v in enumerate(wet.V):
    r = math.hypot(v.x, v.y)
    if .88 < r < 1.1 and v.z > 1.2: v.z -= .042 * max(0, math.cos(math.atan2(v.y, v.x) * NS)) ** 6
# upper column, small bowl, pinecone finial
st.lathe("stone", [(.17, 1.05), (.16, 1.22), (.125, 1.28), (.105, 1.34), (.10, 1.50), (.125, 1.54), (.135, 1.57), (.11, 1.60)], sides=72, mod=lambda a, i, r: r * (1 - .10 * max(0, math.cos(a * 12)) ** 2) if 2 < i < 5 else r)
for k in range(6): leaf(.105, k * math.pi / 3, .15, .045, 1.6, .15, 1.53)
sc2 = lambda a, i, r: r * (1 + .07 * abs(math.cos(a * 4)) ** .7 * min(1, r / .35) ** 2)
st.lathe("stone", [(.11, 1.60), (.18, 1.625), (.30, 1.68), (.42, 1.765), (.49, 1.85), (.505, 1.885), (.50, 1.905), (.48, 1.905)], sides=112, mod=sc2); wet.lathe("stone_wet", [(.48, 1.905), (.46, 1.88), (.40, 1.81), (.26, 1.745), (.09, 1.73)], sides=112, mod=sc2)
wet.lathe("stone_wet", [(.09, 1.73), (.085, 1.90), (.075, 1.94), (.10, 1.965), (.105, 1.985), (.07, 2.0)], sides=40)
for row in range(9):                                             # pinecone scales in phyllotaxis
    for k in range(10):
        t = (row * 10 + k) / 90; a = (row * 10 + k) * 2.39996; r = .088 * math.sin(math.pi * (.18 + .80 * t)) ** .8 + .006; R = rot(0, 0, math.degrees(a)) @ rot(0, 38 - 60 * t, 0); wet.lathe("stone_wet", [(.004, -.030), (.026, -.012), (.030, .004), (.018, .017), (0, .022)], Vector((math.cos(a) * r, math.sin(a) * r, 2.0 + t * .26)), 7, r=R @ rot(0, 62, 0))
wet.lathe("stone_wet", [(.05, 2.0), (.082, 2.06), (.085, 2.13), (.06, 2.22), (.02, 2.27)], sides=24)
weather(ba, .007, 3.0, lambda v: .30 + (.35 if v.z > .55 else 0) + (.3 if v.z < .12 else 0)); weather(st, .007, 3.0, lambda v: .30 + (.35 if v.z > .55 and v.z < .7 else 0) + (.25 if v.z < .12 else 0)); weather(wet, .005, 3.4, lambda v: .15)
# a cracked-off section of the coping lying in the grass
br = Mesh("fountain_fragment"); br.box("stone", (0, 0, .055), (.62, .40, .11), None, .02, segs=6, warp=.012); br.box("stone", (.55, .25, .04), (.16, .12, .08), rot(12, 20, 40), .02); br.box("stone", (-.4, .42, .03), (.09, .13, .06), rot(-12, 8, 10), .02)
# --- water ---------------------------------------------------------------------------------------
wa = Mesh("water_basin"); V_, F_, U_, rings = [Vector((0, 0, W0))], [], [], 40
for i in range(1, rings + 1):
    for k in range(S): a = 2 * math.pi * k / S; r = 2.03 * i / rings; r = poly(a, 0, 2.02) * i / rings; V_.append(Vector((math.cos(a) * r, math.sin(a) * r, W0)))
uv = lambda v: (v.x / 4.2 + .5, v.y / 4.2 + .5)
for k in range(S): F_.append([0, 1 + k, 1 + (k + 1) % S])
for i in range(rings - 1):
    for k in range(S): a, b = 1 + i * S + k, 1 + i * S + (k + 1) % S; F_.append([a, a + S, b + S, b])
wa.add("water_basin", V_, F_, [[uv(V_[i]) for i in f] for f in F_])
wb = Mesh("water_bowls")
for (R0, z, r0, md) in ((.93, W1, .16, sc(.05)), (.47, W2, .08, sc2)):
    n = 14; b = []; f = []
    for i in range(n + 1):
        for k in range(S): a = 2 * math.pi * k / S; r = r0 + (md(a, 0, R0) - r0) * i / n; b.append(Vector((math.cos(a) * r, math.sin(a) * r, z + .006 - .012 * (i / n) ** 6)))
    for i in range(n):
        for k in range(S): p, q = i * S + k, i * S + (k + 1) % S; f.append([p, p + S, q + S, q])
    wb.add("water_bowl", b, f, [[(b[i].x, b[i].y) for i in g] for g in f])
fall = Mesh("water_falls"); IMP = []
def stream(a, r0, z0, z1, v0, w0, w1, wob):
    n = 22; T = math.sqrt(2 * (z0 - z1) / 9.8); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); V_, F_, U_ = [], [], []; m = 7; L = 0; last = None; Ls = []
    for i in range(n + 1):
        t = T * i / n; p = d * (r0 + v0 * t) + Vector((0, 0, z0 - 4.9 * t * t)); L += (p - last).length if last else 0; last = p; Ls.append(L); w = w0 + (w1 - w0) * (i / n) ** .5
        for j in range(m + 1): u = j / m * 2 - 1; V_.append(p + s * u * w / 2 + d * (.018 * (1 - u * u)) + s * wob * .012 * math.sin(i * .5 + a * 3))
    for i in range(n):
        for j in range(m): q = i * (m + 1) + j; F_.append([q, q + 1, q + m + 2, q + m + 1]); U_.append([(j / m, Ls[i]), ((j + 1) / m, Ls[i]), ((j + 1) / m, Ls[i + 1]), (j / m, Ls[i + 1])])
    fall.add("water_fall", V_, F_, U_, (0, 0, 0, a / 6.3)); return d * (r0 + v0 * T)
for k in range(NS):                                              # spout angle k*2pi/12 matches rim dips
    if k in DRY: continue
    a = 2 * math.pi * k / NS; p = stream(a, 1.005, 1.205, W0, .55 + .1 * rnd.random(), .105, .055, rnd.uniform(-1, 1)); IMP.append((round(p.x, 3), round(p.y, 3)))
for k in range(8): a = 2 * math.pi * k / 8; stream(a, .525, 1.885, W1, .42, .10, .05, rnd.uniform(-1, 1))
sk = [(.012, 2.285), (.034, 2.29), (.056, 2.265), (.090, 2.20), (.115, 2.10), (.118, 2.02), (.135, 1.97), (.150, 1.90), (.160, W2)]
fall.lathe("water_fall", sk[::-1], sides=36, uvs=None)
def clearhi(): pass
if __name__ == "__main__":
    _T = Matrix.Translation((2.7, -1.9, .02)) @ rot(8, 0, 40).to_4x4(); br.V = [_T @ v for v in br.V]
    export("fountain", [ba, st, wet, br]); export("fountain_water", [wa, wb, fall]); json.dump(IMP, open(OUT + "/fountain_impacts.json", "w")); print(IMP)
    # flow map: velocity field of the basin (RG), foam likelihood (B), depth (A)
    from PIL import Image
    n = 512; g = (np.arange(n) + .5) / n * 4.2 - 2.1; X, Y = np.meshgrid(g, g); vx = np.zeros((n, n)); vy = np.zeros((n, n)); foam = np.zeros((n, n)); r = np.hypot(X, Y) + 1e-6
    for (x, y) in IMP:
        dx, dy = X - x, Y - y; d = np.hypot(dx, dy) + 1e-4; f = np.exp(-d / .28) * np.minimum(1, d / .05); vx += dx / d * f * 1.6; vy += dy / d * f * 1.6; foam += np.exp(-(d / .13) ** 2) + .35 * np.exp(-((d - .24) / .06) ** 2)
    sw = .35 * np.exp(-((r - 1.6) / .5) ** 2); vx += -Y / r * sw; vy += X / r * sw                                              # slow rotation set up by the inlet
    ox, oy = 2.0 * math.cos(2.36), 2.0 * math.sin(2.36); d = np.hypot(X - ox, Y - oy) + .05; vx += (ox - X) / d * np.exp(-d / .7) * -.9; vy += (oy - Y) / d * np.exp(-d / .7) * -.9; foam += .5 * np.exp(-(d / .25) ** 2); foam += .30 * np.clip((r - 1.9) / .1, 0, 1)
    wall = np.clip((2.02 - r) / .22, 0, 1); rad = (vx * X + vy * Y) / r; vx -= X / r * np.maximum(rad, 0) * (1 - wall); vy -= Y / r * np.maximum(rad, 0) * (1 - wall)
    dep = np.clip((1.98 - r) / .25, 0, 1); im = np.stack([vx * .5 + .5, vy * .5 + .5, np.clip(foam, 0, 1), dep], -1); Image.fromarray((np.clip(im, 0, 1)[::-1] * 255).astype(np.uint8), "RGBA").save(OUT + "/../textures/basin_flow.webp", lossless=True, exact=True)
