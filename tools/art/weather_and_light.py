import numpy as np, cv2
from PIL import Image

rng = np.random.default_rng(42)
OW, OH = 1290, 2616
bg = np.load('bg.npy'); comp = np.load('comp.npy'); wm = np.load('wm.npy'); boxes = np.load('boxes.npy')
h0, w0 = wm.shape
k = OW / w0

def up(a):
    return cv2.resize(a, (OW, OH), interpolation=cv2.INTER_LANCZOS4)

bg = up(bg); comp = up(comp); M = np.clip(up(wm), 0, 1)
B = (boxes * k).astype(int)
yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)

def fnoise(octaves=(4, 8, 16, 32, 64), weights=None):
    out = np.zeros((OH, OW), np.float32); tot = 0
    for i, o in enumerate(octaves):
        w = 1.0 / (i + 1) if weights is None else weights[i]
        n = rng.random((o * 2 + 2, o + 2)).astype(np.float32)
        out += w * cv2.resize(n, (OW, OH), interpolation=cv2.INTER_CUBIC); tot += w
    out /= tot
    return (out - out.min()) / (out.max() - out.min())

def blend(base, color, a):
    return base * (1 - a[..., None]) + np.array(color, np.float32) * a[..., None]

dil = cv2.dilate((M > 0.5).astype(np.uint8), np.ones((5, 5), np.uint8))
near_w = cv2.GaussianBlur(dil.astype(np.float32), (0, 0), 25)          # proximity to widgets
dx = np.minimum(xx, OW - 1 - xx); dy = np.minimum(yy, OH - 1 - yy)
near_edge = np.clip(1 - np.minimum(dx, dy) / 120, 0, 1)                 # proximity to case edge

# ---------------- weathering on the painted case ----------------
# grime: dirt settles near edges, around widgets and toward the bottom
g = fnoise()
grime = np.clip((g - 0.35) * 1.6, 0, 1) * (0.25 + 0.45 * near_edge + 0.35 * near_w + 0.25 * yy / OH)
bg = blend(bg, (70, 48, 22), np.clip(grime * 0.45, 0, 0.5))

# chipped paint: exposed dark steel with a lighter primer rim
c = fnoise((14, 30, 70, 150), (1, .8, .6, .5))
chip_p = c + 0.20 * near_edge + 0.15 * near_w
chips = (chip_p > 0.83).astype(np.uint8)
chips = cv2.morphologyEx(chips, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
rim = cv2.dilate(chips, np.ones((5, 5), np.uint8)) - chips
chips_f = cv2.GaussianBlur(chips.astype(np.float32), (0, 0), 0.8)
rim_f = cv2.GaussianBlur(rim.astype(np.float32), (0, 0), 0.8)
metal = fnoise((30, 60, 120)) * 40
steel = np.stack([60 + metal, 52 + metal * .9, 44 + metal * .7], -1)
bg = blend(bg, (225, 200, 140), rim_f * 0.55)
bg = bg * (1 - chips_f[..., None]) + steel * chips_f[..., None]
rust_in = cv2.GaussianBlur(chips.astype(np.float32), (0, 0), 4) * chips_f
bg = blend(bg, (125, 58, 22), np.clip(rust_in * 0.6, 0, 1))

# rust streaks running down from screws, sockets and panel bottoms
streak = np.zeros((OH, OW), np.float32)
for (x, y, w, h) in B:
    n = max(2, w // 45)
    for _ in range(n):
        sx = int(x + rng.uniform(0.1, 0.9) * w)
        sy = y + h - int(h * 0.08)
        L = int(rng.uniform(40, 260) * (1.4 if w < 120 else 1))
        thick = int(rng.integers(2, 7))
        a0 = rng.uniform(0.35, 0.8)
        px = sx
        for t in range(0, L, 4):
            px += rng.normal(0, 0.6)
            a = a0 * (1 - t / L) ** 1.5 * rng.uniform(0.6, 1)
            cv2.line(streak, (int(px), sy + t), (int(px), sy + t + 4), float(a), thick)
streak = cv2.GaussianBlur(streak, (0, 0), sigmaX=1.6, sigmaY=4)
streak *= (1 - M)
bg = blend(bg, (118, 52, 20), np.clip(streak, 0, 0.75))

# scratches: concentrated where hands go (PUSH button, bolt panel, lower edge)
scr_l = np.zeros((OH, OW), np.float32); scr_d = np.zeros((OH, OW), np.float32)
hot = []
for (x, y, w, h) in B:
    if w > 300 and h > 300 and w < 420: hot.append((x + w / 2, y + h / 2, w))  # PUSH-sized
hot += [(OW * .5, OH * .93, 600)]
for i in range(1100):
    if i < 600 and hot:
        cx, cy, r = hot[rng.integers(len(hot))]
        x0 = cx + rng.normal(0, r * .55); y0 = cy + rng.normal(0, r * .45)
    else:
        x0 = rng.uniform(0, OW); y0 = rng.uniform(0, OH)
    L = rng.uniform(6, 45); ang = rng.normal(0.3, 0.9)
    x1, y1 = x0 + L * np.cos(ang), y0 + L * np.sin(ang)
    tgt = scr_l if rng.random() < 0.85 else scr_d
    cv2.line(tgt, (int(x0), int(y0)), (int(x1), int(y1)), float(rng.uniform(.25, .8)), 1, cv2.LINE_AA)
bg = blend(bg, (235, 222, 185), np.clip(scr_l * 0.55, 0, 1))
bg = blend(bg, (60, 40, 20), np.clip(scr_d * 0.6, 0, 1))

# ---------------- lighting: widgets "pop" ----------------
key = (14, 26)    # light from upper-left -> shadows fall down-right
def shift(a, dx, dy):
    return cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (OW, OH))
soft = cv2.GaussianBlur(shift(M, *key), (0, 0), 22)
contact = cv2.GaussianBlur(shift(M, 3, 6), (0, 0), 4)
ao = cv2.GaussianBlur(M, (0, 0), 40)
shade = 1 - (0.55 * soft + 0.45 * contact + 0.22 * ao) * (1 - M)
bg *= np.clip(shade, 0.25, 1)[..., None]

# widgets: local contrast, a little grime/dust, rim light on lit edges, darker far edges
wid = comp.copy()
blur = cv2.GaussianBlur(wid, (0, 0), 6)
wid = np.clip(wid + 0.6 * (wid - blur), 0, 255)
wid = blend(wid, (80, 60, 35), np.clip(grime * 0.25, 0, 0.3))
lit = np.clip(M - shift(M, 4, 6), 0, 1); lit = cv2.GaussianBlur(lit, (0, 0), 1.5)
dark = np.clip(M - shift(M, -4, -6), 0, 1); dark = cv2.GaussianBlur(dark, (0, 0), 2)
wid = wid + 70 * lit[..., None]
wid = wid * (1 - 0.45 * dark)[..., None]
wid = blend(wid, (235, 222, 185), np.clip(scr_l * 0.25, 0, 1))
img = bg * (1 - M[..., None]) + wid * M[..., None]

# ---------------- lower bevel ----------------
BH = 68; y0 = OH - BH
ys = np.arange(OH, dtype=np.float32)
f = np.ones(OH, np.float32)
f[y0 - 4:y0 - 1] = 0.6                          # groove where panel meets the lip
f[y0:y0 + 4] = 1.7                             # lit top edge of the lip
t = np.clip((ys - (y0 + 4)) / (BH - 16), 0, 1)
face = (1.05 - 0.45 * t)                        # chamfer turning away from the light
f = np.where((ys >= y0 + 4) & (ys < OH - 12), face, f)
f[OH - 12:] = 0.3                              # underside in shadow
img = img * f[:, None, None]
img[y0:y0 + 4] += 45
# rounded lower corners
R = 70
for cx in (R, OW - 1 - R):
    yy2, xx2 = np.mgrid[OH - R:OH, 0:OW].astype(np.float32)
    d = np.sqrt((xx2 - cx) ** 2 + (yy2 - (OH - R)) ** 2)
    side = (xx2 < R) if cx == R else (xx2 > OW - 1 - R)
    out_m = np.clip(d - R + 1, 0, 1) * side
    img[OH - R:] = img[OH - R:] * (1 - out_m[..., None]) + np.array([5, 4, 3], np.float32) * out_m[..., None]

# ---------------- diorama grade ----------------
# raking key light from upper-left plus vignette
light = 1.12 - 0.22 * np.clip((xx / OW * 0.4 + yy / OH * 0.8), 0, 1.2)
vig = 1 - 0.28 * np.clip(((xx - OW / 2) / (OW * .62)) ** 2 + ((yy - OH * .48) / (OH * .62)) ** 2, 0, 1)
img *= (light * vig)[..., None]
# contrast S-curve and saturation
x = np.clip(img / 255, 0, 1)
x = x + 0.6 * x * (1 - x) * (2 * x - 1)   # mild S
x = np.clip(0.5 + (x - 0.5) * 1.12, 0, 1)
hsv = cv2.cvtColor((x * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.15, 0, 255)
x = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
# tilt-shift: soft focus falloff at the very top and bottom
bl = cv2.GaussianBlur(x, (0, 0), 5)
t = np.clip((OH * 0.07 - yy) / (OH * 0.07), 0, 1)[..., None]
x = x * (1 - t) + bl * t
# dust specks + fine grain
dust = (rng.random((OH, OW)) > 0.9993).astype(np.float32)
dust = cv2.GaussianBlur(cv2.dilate(dust, np.ones((2, 2))), (0, 0), 0.7)
x = blend(x, (215, 205, 180), np.clip(dust * 0.6, 0, 1))
x += rng.normal(0, 3.2, x.shape).astype(np.float32)
out = Image.fromarray(np.clip(x, 0, 255).astype(np.uint8))
out.save('Dont_Panic_app.png')
out.resize((OW // 2, OH // 2), Image.LANCZOS).save('preview_app.png')
out.crop((300, 1700, 1290, 2796)).save('crop.png')
print('ok')
