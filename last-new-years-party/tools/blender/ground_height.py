"""Shared terrain function (Blender coordinates: x east, y north, z up)."""
import math
from mathutils import noise, Vector
FOUNTAIN = (-3.5, 15.5); SPRING = (-12.4, 23.6); OAK = (15.6, -13.2)
def ss(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def fbm(x, y, s, o=4): return noise.fractal(Vector((x * s, y * s, 3.7)), 1.0, 2.0, o)
def drive_z(y): return -.33 - .42 * ss(-8.5, -23.5, y) if y > -23.5 else -.75
def drive_z(y): return -.33 - .42 * (1 - ss(-23.5, -8.5, y))
def rill(t):                                                       # channel centre line, 0 at the spring, 1 at the basin rim
    a = math.atan2(SPRING[1] - FOUNTAIN[1], SPRING[0] - FOUNTAIN[0]); ex, ey = FOUNTAIN[0] + math.cos(a) * 2.45, FOUNTAIN[1] + math.sin(a) * 2.45
    x = SPRING[0] + (ex - SPRING[0]) * t; y = SPRING[1] + (ey - SPRING[1]) * t; w = math.sin(t * 6.283) * .55 * (1 - t * .3); return x + w * .65, y + w * .75
RZ0, RZ1 = 1.05, .235                                              # water level along the rill (falls onto the .40 basin level via its lip)
def rill_z(t): return RZ0 + (RZ1 - RZ0) * t
RP = [rill(i / 60) for i in range(61)]
def rill_near(x, y):
    d, k = min((math.hypot(x - p[0], y - p[1]), i) for i, p in enumerate(RP)); return d, k / 60
def height(x, y):
    dh = max(max(-9.6 - x, x - 14, 0), max(-9 - y, y - 11, 0)); far = ss(0, 14, dh)
    z = -.45 + .05 * fbm(x, y, .35) + far * .22 * fbm(x + 40, y, .09) + .02 * fbm(x, y, 1.3, 3)
    z += 2.6 * ss(17, 40, y) * (.75 + .5 * ss(8, -22, x)) + 1.1 * ss(24, 48, x) + 1.4 * ss(-20, -46, x)
    fd = math.hypot(x - FOUNTAIN[0], y - FOUNTAIN[1]); z += (-.40 - z) * (1 - ss(2.7, 5.2, fd))
    if y > 10:                                                     # dug-in channel
        d, t = rill_near(x, y); 
        if d < 2.4: z += (rill_z(t) - .16 - z) * (1 - ss(.36, 2.2, d))
    m = (1 - ss(2.7, 4.2, abs(x - 10.2))) * ss(-26, -23, y) * (1 - ss(-7.4, -6.4, y)); z += (drive_z(y) - .13 - z) * m
    r = 1 - ss(3.7, 7.5, abs(y + 27.7)); z += (-.84 - z) * r
    z += 1.5 * ss(-33, -52, y); 
    if -9.2 < x < 13.6 and -7.7 < y < 6.2: z = min(z, -.52)
    return z
