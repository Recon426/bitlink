"""Paints the 1999 paper ephemera into one 2048px atlas."""
import os, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
A = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0)); r = random.Random(12)
import subprocess
def F(fam, sz):
    p = subprocess.run(["fc-match", "-f", "%{file}", fam], capture_output=True, text=True).stdout; return ImageFont.truetype(p, sz)
def panel(x, y, w, h, bg): im = Image.new("RGBA", (w, h), bg + (255,)); return im, ImageDraw.Draw(im), lambda: A.paste(im, (x, y))
def ctext(d, xy, t, f, c): d.text(xy, t, font=f, fill=c, anchor="mm")
# banner: metallic foil letters on midnight blue pennants
im = Image.new("RGBA", (2048, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im); msg = "HAPPY NEW YEAR 2000"; w = 2048 / len(msg); fnt = F("DejaVu Serif:bold", 118)
for i, ch in enumerate(msg):
    if ch == " ": d.ellipse((i * w + 34, 96, i * w + 74, 136), fill=(196, 160, 70, 255)); continue
    c = (26, 32, 74, 255) if i % 2 == 0 else (118, 22, 34, 255); d.polygon([(i * w + 3, 8), ((i + 1) * w - 3, 8), ((i + 1) * w - 3, 200), ((i + .5) * w, 246), (i * w + 3, 200)], fill=c); d.line([(i * w + 9, 14), ((i + 1) * w - 9, 14), ((i + 1) * w - 9, 196), ((i + .5) * w, 236), (i * w + 9, 196), (i * w + 9, 14)], fill=(204, 172, 88, 255), width=3); ctext(d, ((i + .5) * w, 108), ch, fnt, (228, 198, 112, 255))
A.paste(im, (0, 0))
# calendar: December 1999 began on a Wednesday
im, d, put = panel(0, 256, 512, 640, (238, 232, 216)); 
for y in range(280): t = y / 280; d.line((0, y, 512, y), fill=(int(60 + 120 * t), int(84 + 110 * t), int(128 + 70 * t)))
d.polygon([(0, 280), (90, 150), (170, 230), (270, 90), (380, 220), (450, 160), (512, 230), (512, 280)], fill=(226, 230, 236)); d.polygon([(0, 280), (0, 235), (512, 262), (512, 280)], fill=(200, 208, 218))
for i in range(16): x = r.randint(0, 512); h = r.randint(40, 90); d.polygon([(x, 280 - h), (x - h // 4, 280), (x + h // 4, 280)], fill=(38, 58, 48))
ctext(d, (256, 312), "DECEMBER 1999", F("Caladea:bold", 44), (140, 28, 30)); 
for i, n in enumerate("SMTWTFS"): ctext(d, (40 + i * 72, 354), n, F("Inter:bold", 22), (60, 60, 60))
f = F("Caladea:bold", 28)
for k in range(1, 32):
    c = (k + 2) % 7; rr = (k + 2) // 7; x, y = 40 + c * 72, 392 + rr * 50; d.rectangle((x - 34, y - 23, x + 34, y + 23), outline=(170, 160, 140)); ctext(d, (x - 14, y - 6), str(k), f, (150, 30, 30) if k in (25, 31) else (40, 40, 40))
    if k < 31: d.line((x - 26, y + 18, x + 28, y - 18), fill=(60, 60, 130), width=2)
x, y = 40 + 5 * 72, 392 + 4 * 50; d.ellipse((x - 38, y - 27, x + 38, y + 27), outline=(200, 20, 30), width=5); d.text((x - 6, y + 2), "PARTY!", font=F("Caladea:bold italic", 14), fill=(200, 20, 30)); put()
# clock face (hands are geometry)
im, d, put = panel(512, 256, 384, 384, (0, 0, 0)); im.putalpha(0); d.ellipse((4, 4, 380, 380), fill=(236, 228, 206, 255)); d.ellipse((16, 16, 368, 368), outline=(90, 70, 50, 255), width=3)
for i in range(60): a = i / 60 * 6.2832; q = 150 if i % 5 else 142; d.line((192 + 164 * math.sin(a), 192 - 164 * math.cos(a), 192 + q * math.sin(a), 192 - q * math.cos(a)), fill=(40, 34, 30, 255), width=2 if i % 5 else 6)
for i, n in enumerate("XII I II III IV V VI VII VIII IX X XI".split()): a = i / 12 * 6.2832; ctext(d, (192 + 116 * math.sin(a), 192 - 116 * math.cos(a)), n, F("Caladea:bold", 34), (40, 32, 28, 255))
ctext(d, (192, 250), "QUARTZ", F("Caladea", 13), (90, 80, 70, 255)); put()
# newspaper
im, d, put = panel(896, 256, 512, 704, (226, 220, 202)); ctext(d, (256, 38), "The Valley Courier", F("Caladea:bold", 46), (25, 25, 25)); d.line((14, 68, 498, 68), fill=(30, 30, 30), width=3); ctext(d, (256, 80), "FRIDAY, DECEMBER 31, 1999   ·   50 CENTS", F("Caladea", 14), (40, 40, 40)); d.line((14, 92, 498, 92), fill=(30, 30, 30), width=1)
ctext(d, (256, 128), "WORLD COUNTS DOWN", F("Caladea:bold", 47), (20, 20, 20)); ctext(d, (256, 166), "Officials: systems ready for Y2K rollover at midnight", F("Caladea:italic", 20), (30, 30, 30))
for y in range(150): v = int(50 + 60 * y / 150); d.line((14, 188 + y, 330, 188 + y), fill=(v, v, v))
for i in range(26): x, y = r.randint(30, 315), r.randint(200, 290); [d.line((x, y, x + 15 * math.cos(a), y + 15 * math.sin(a)), fill=(200, 200, 196)) for a in [k * .7 for k in range(9)]]
def cols(x0, x1, y0, y1):
    for y in range(y0, y1, 8):
        x = x0
        while x < x1 - 8: l = r.randint(8, 30); e = min(x + l, x1); d.line((x, y, e, y), fill=(70, 68, 64), width=3); x = e + 5
cols(344, 498, 190, 690); cols(14, 166, 372, 690); cols(178, 330, 400, 690); ctext(d, (172, 354), "Families gather to welcome 2000", F("Caladea:italic", 16), (40, 40, 40)); ctext(d, (254, 384), "UNUSUAL LIGHTS", F("Caladea:bold", 17), (25, 25, 25)); put()
# family photographs, faded colour prints
def photo(x, y, sky, ground, people, extra=None):
    im, d, put = panel(x, y, 320, 240, (240, 234, 220)); g = Image.new("RGB", (296, 216)); q = ImageDraw.Draw(g)
    for k in range(216): t = k / 216; q.line((0, k, 296, k), fill=tuple(int(a + (b - a) * t) for a, b in zip(*sky)))
    q.rectangle((0, 158, 296, 216), fill=ground)
    if extra: extra(q)
    for (px, h, top, legs, hair, skin) in people:
        b = 210; hd = h * .13; w = h * .17; q.rounded_rectangle((px - w * .7, b - h * .48, px + w * .7, b), 5, fill=legs); q.rounded_rectangle((px - w, b - h * .82, px + w, b - h * .42), 9, fill=top); q.rectangle((px - hd * .4, b - h * .88, px + hd * .4, b - h * .80), fill=skin); q.ellipse((px - hd * .8, b - h, px + hd * .8, b - h + hd * 2), fill=skin); q.pieslice((px - hd * .95, b - h - 3, px + hd * .95, b - h + hd * 1.9), 175, 365, fill=hair)
    g = g.filter(ImageFilter.GaussianBlur(1.3)); im.paste(g, (12, 12)); put()
sk = (206, 160, 128)
photo(1408, 256, ((150, 180, 200), (205, 205, 180)), (120, 130, 74), [(90, 150, (60, 90, 130), (90, 80, 66), (50, 36, 26), sk), (150, 138, (176, 80, 76), (70, 74, 110), (110, 70, 40), sk), (205, 92, (214, 180, 80), (60, 80, 120), (90, 60, 36), sk), (244, 74, (120, 160, 120), (120, 80, 70), (120, 84, 50), sk)], lambda q: (q.rectangle((190, 80, 296, 160), fill=(214, 206, 178)), q.polygon([(180, 84), (243, 40), (300, 70), (300, 84)], fill=(96, 78, 70))))
photo(1728, 256, ((190, 170, 150), (150, 120, 100)), (104, 74, 54), [(120, 160, (30, 30, 36), (30, 30, 36), (40, 30, 24), sk), (180, 148, (238, 234, 226), (238, 234, 226), (120, 84, 50), sk)])
photo(1408, 496, ((120, 170, 205), (200, 220, 225)), (214, 196, 150), [(110, 96, (220, 90, 80), (60, 110, 160), (100, 66, 40), sk), (170, 78, (90, 160, 150), (200, 120, 70), (130, 90, 50), sk)], lambda q: q.rectangle((0, 128, 296, 160), fill=(86, 140, 160)))
photo(1728, 496, ((70, 50, 44), (120, 80, 60)), (90, 60, 46), [(80, 120, (150, 60, 60), (60, 60, 70), (200, 196, 190), sk), (140, 126, (90, 110, 90), (70, 64, 60), (206, 202, 198), sk), (205, 88, (200, 60, 60), (60, 80, 120), (90, 60, 36), sk)], lambda q: (q.polygon([(250, 20), (212, 160), (290, 160)], fill=(40, 90, 56)), [q.ellipse((x, y, x + 6, y + 6), fill=c) for x, y, c in ((246, 60, (240, 200, 80)), (236, 100, (220, 60, 60)), (258, 118, (80, 120, 220)), (242, 136, (240, 200, 80)))]))
# handwritten VHS spine labels
for i, t in enumerate(("Xmas '98", "Sarah's recital 6/97", "SUPERBOWL XXXIII", "Wedding - MASTER", "Beach '96 / Grandma", "New Years 99 -> 2000")): im, d, put = panel(1408, 736 + i * 40, 400, 38, (232, 226, 206)); d.rectangle((0, 0, 400, 7), fill=((170, 40, 40), (40, 70, 140), (40, 110, 70))[i % 3]); d.text((12, 9), t, font=F("Caladea:bold italic", 23), fill=(26, 30, 80)); put()
# CD labels
for i, (t, s_, c0, c1) in enumerate((("PARTY MIX", "DISC 2 · 1999", (196, 60, 40), (240, 180, 60)), ("Midnight", "BURNED 12.30.99", (210, 212, 216), (170, 176, 184)), ("DANCE 99", "20 HITS", (40, 50, 120), (120, 60, 150)))):
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(im); [d.ellipse((k, k, 255 - k, 255 - k), fill=tuple(int(a + (b - a) * k / 100) for a, b in zip(c0, c1)) + (255,)) for k in range(2, 100, 2)]; ctext(d, (128, 62), t, F("Inter:bold", 28), (20, 20, 24, 255) if i == 1 else (250, 244, 230, 255)); ctext(d, (128, 196), s_, F("Inter", 15), (20, 20, 24, 255) if i == 1 else (250, 244, 230, 255)); d.ellipse((108, 108, 148, 148), fill=(190, 194, 198, 255)); d.ellipse((118, 118, 138, 138), fill=(0, 0, 0, 0)); A.paste(im, (i * 256, 896))
for i, t in enumerate(("mix tape - summer 94", "for the drive home")): im, d, put = panel(768 + i * 256, 970, 256, 160, (222, 214, 190) if i == 0 else (90, 100, 150)); d.rectangle((0, 100, 256, 160), fill=(200, 90, 50) if i == 0 else (40, 46, 90)); d.text((14, 14), t, font=F("Caladea:italic", 22), fill=(30, 30, 60)); [d.line((12, y, 244, y), fill=(140, 134, 120)) for y in (44, 70, 92)]; ctext(d, (26, 130), "AB"[i], F("Inter:bold", 38), (240, 236, 220)); put()
im, d, put = panel(1280, 980, 512, 150, (234, 186, 40)); d.polygon([(0, 90), (512, 40), (512, 150), (0, 150)], fill=(30, 110, 80)); ctext(d, (190, 46), "FunShot 27", F("Inter:bold italic", 46), (170, 26, 30)); ctext(d, (330, 112), "SINGLE-USE CAMERA  ·  FLASH", F("Inter:bold", 20), (246, 240, 220)); put()
# party-hat wraps
im, d, put = panel(0, 1152, 512, 256, (160, 34, 44)); [d.polygon([(x, 256), (x + 34, 256), (x + 290, 0), (x + 256, 0)], fill=(214, 184, 90)) for x in range(-280, 540, 68)]; put()
im, d, put = panel(512, 1152, 512, 256, (34, 44, 104)); [d.ellipse((x - s, y - s, x + s, y + s), fill=c) for x, y, s, c in [(r.randint(0, 512), r.randint(0, 256), r.randint(5, 15), r.choice([(222, 190, 90), (190, 60, 80), (200, 206, 214)])) for _ in range(90)]]; ctext(d, (256, 128), "2000", F("Inter:bold", 90), (226, 200, 110)); put()
im, d, put = panel(1024, 1152, 256, 190, (232, 222, 190)); d.rectangle((8, 8, 247, 181), outline=(170, 134, 50), width=4); ctext(d, (128, 58), "Maison Delorme", F("Caladea:bold italic", 27), (60, 40, 20)); ctext(d, (128, 98), "BRUT", F("Caladea:bold", 34), (120, 24, 30)); ctext(d, (128, 142), "Cuvée du Millénaire", F("Caladea:italic", 19), (60, 40, 20)); put()
im, d, put = panel(1024, 1344, 256, 128, (226, 230, 226)); d.rounded_rectangle((4, 4, 251, 123), 10, outline=(40, 60, 120), width=4); ctext(d, (128, 70), "3KD·718", F("Inter:bold", 48), (30, 46, 110)); d.rectangle((196, 12, 236, 30), fill=(190, 60, 40)); ctext(d, (216, 21), "DEC 99", F("Inter:bold", 9), (250, 250, 240)); put()
im, d, put = panel(1280, 1152, 384, 512, (24, 28, 62)); d.rectangle((14, 14, 369, 497), outline=(214, 180, 90), width=3); [ctext(d, (192, y), t, F(f, s), (232, 208, 140)) for y, t, f, s in ((70, "You're Invited!", "Caladea:bold italic", 42), (128, "to ring in the", "Caladea:italic", 24), (200, "2000", "DejaVu Serif:bold", 92), (278, "Friday, December 31, 1999", "Caladea", 24), (314, "8 pm until next century", "Caladea:italic", 24), (370, "Bring a dish & a wish", "Caladea", 23), (440, "Regrets only — Linda & Tom", "Caladea:italic", 21))]; put()
im, d, put = panel(1664, 1152, 256, 256, (246, 226, 120)); [d.text((16, 14 + i * 38), t, font=F("Caladea:bold italic", 25), fill=(30, 40, 110)) for i, t in enumerate(("Y2K list:", "- water (20 gal)", "- batteries D/AA", "- fill bathtub", "- cash $$", "- CHAMPAGNE!!"))]; [d.line((10, 14 + i * 38 + 17, 200, 14 + i * 38 + 15), fill=(30, 40, 110), width=2) for i in (1, 2, 3, 5)]; put()
im, d, put = panel(1664, 1408, 384, 288, (240, 236, 224)); d.line((10, 236, 374, 230), fill=(60, 140, 60), width=9); d.rectangle((220, 140, 320, 232), outline=(170, 60, 50), width=6); d.line([(208, 144), (270, 84), (332, 144)], fill=(90, 60, 40), width=7); d.ellipse((24, 20, 74, 70), outline=(230, 180, 30), width=8)
for x, h, c in ((60, 90, (40, 70, 170)), (104, 82, (190, 50, 110)), (146, 54, (50, 130, 70)), (182, 42, (220, 120, 30))): d.ellipse((x - 11, 232 - h - 22, x + 11, 232 - h), outline=c, width=4); d.line((x, 232 - h, x, 206), fill=c, width=5); d.line((x - 16, 232 - h * .6, x + 16, 232 - h * .6), fill=c, width=4); d.line([(x - 10, 232), (x, 206), (x + 10, 232)], fill=c, width=4)
d.text((92, 246), "my famly in the yeer 2000", font=F("Caladea:bold", 23), fill=(120, 40, 140)); put()
im, d, put = panel(0, 1408, 384, 540, (16, 18, 44)); [d.point((r.randint(0, 383), r.randint(0, 400)), fill=(230, 230, 220)) for _ in range(260)]; d.ellipse((190, 40, 330, 180), fill=(190, 186, 170)); d.ellipse((214, 70, 244, 100), fill=(160, 156, 142)); d.ellipse((270, 110, 300, 140), fill=(166, 162, 148)); d.polygon([(110, 420), (136, 200), (160, 160), (184, 200), (210, 420)], fill=(226, 224, 216)); d.polygon([(60, 420), (126, 300), (126, 420)], fill=(190, 60, 50)); d.polygon([(260, 420), (194, 300), (194, 420)], fill=(190, 60, 50)); d.polygon([(126, 420), (160, 520), (194, 420)], fill=(240, 160, 50)); ctext(d, (192, 490), "NEXT STOP: THE FUTURE", F("Inter:bold", 26), (236, 200, 90)); put()
d = ImageDraw.Draw(A); d.rectangle((1920, 1152, 2047, 1279), fill=(214, 184, 90, 255)); d.rectangle((1920, 1280, 2047, 1407), fill=(236, 232, 222, 255)); d.rectangle((1824, 736, 2047, 1130), fill=(30, 30, 32, 255))
A.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/textures/print_atlas.webp"), quality=92, method=4, exact=True); A.convert("RGB").resize((1024, 1024)).save("/tmp/claude-0/s/682762653167/scratchpad/atlas.jpg")
