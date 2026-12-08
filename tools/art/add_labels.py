"""Paint small stencil labels onto the device art: SCAN above the label strip, a thumbs-up above the left gauge, a teacup above the right gauge.
Style matches the 42=? plate: heavy, rounded-square strokes in worn black paint.
Usage: python3 add_labels.py in.png out.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

src, dst = sys.argv[1], sys.argv[2]
img = Image.open(src).convert('RGB')
W, H = img.size
K = 4                                   # draw the mask at 4x, then shrink for smooth edges
mask = Image.new('L', (W * K, H * K), 0)
d = ImageDraw.Draw(mask)

def stroke(pts, w):
    pts = [(x * K, y * K) for x, y in pts]
    d.line(pts, fill=255, width=int(w * K), joint='curve')
    r = w * K / 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)

# --- "SCAN": letters on a 3 x 5 grid, squarish with rounded joins, like the 42 ---
def letter(ch, ox, oy, u, w):
    P = lambda pts: [(ox + a * u, oy + b * u) for a, b in pts]
    if ch == 'S': stroke(P([(3, 0), (0, 0), (0, 2.5), (3, 2.5), (3, 5), (0, 5)]), w)
    if ch == 'C': stroke(P([(3, 0), (0, 0), (0, 5), (3, 5)]), w)
    if ch == 'A': stroke(P([(0, 5), (0, 0), (3, 0), (3, 5)]), w); stroke(P([(0, 2.6), (3, 2.6)]), w)
    if ch == 'N': stroke(P([(0, 5), (0, 0), (3, 5), (3, 0)]), w)

u, w = 6.8, 6.5                         # grid unit and stroke width (device px): ~34 px tall letters
text = 'SCAN'
adv = 3 * u + 13
total = len(text) * adv - 13
x0, y0 = (795 + 1017) / 2 - total / 2, 1100
for i, ch in enumerate(text):
    letter(ch, x0 + i * adv, y0, u, w)

# --- thumbs-up above the left gauge (centre x 188) ---
cx, cy, s = 188, 1380, 1.45
def R(x, y): return (cx + x * s) * K, (cy + y * s) * K
# fist: a rounded block with three finger grooves cut in from the right, like a stencil
d.rounded_rectangle(R(-13, 2) + R(24, 31), radius=8 * K, fill=255)
for gy in (10, 17, 24):
    d.line((R(9, gy), R(25, gy)), fill=0, width=int(2.4 * K))
# thumb pointing up, broad and rounded at the tip, separated from the fist by a thin stencil gap
d.rounded_rectangle(R(-13, -30) + R(5, 3), radius=9 * K, fill=255)
d.line((R(-13, 3.5), R(9, 3.5)), fill=0, width=int(2.2 * K))
# cuff
d.rounded_rectangle(R(-24, 1) + R(-17, 31), radius=2 * K, fill=255)

# --- teacup above the right-hand gauge (centre x 440), same stencil style ---
cx, cy, s = 440, 1384, 1.45
def C(x, y): return (cx + x * s) * K, (cy + y * s) * K
# cup body: a rounded, slightly tapered bowl
d.polygon([C(-20, -4), C(20, -4), C(17, 16), C(10, 23), C(-10, 23), C(-17, 16)], fill=255)
d.rounded_rectangle(C(-20, -6) + C(20, 2), radius=2 * K, fill=255)
# handle: a thick ring with its hole left unpainted
d.ellipse(C(14, 0) + C(30, 16), fill=255); d.ellipse(C(18.5, 4.5) + C(25.5, 11.5), fill=0)
# saucer, separated from the cup by a thin stencil gap
d.rounded_rectangle(C(-27, 25) + C(27, 30), radius=2.5 * K, fill=255)
# steam: two short wavy wisps
for ox in (-7, 6):
    pts = [C(ox + 3.2 * __import__('math').sin(k * .9), -10 - k * 2.3) for k in range(9)]
    d.line(pts, fill=255, width=int(3.2 * K * s / 1.45), joint='curve')

mask = mask.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.5))
m = np.asarray(mask).astype(np.float32) / 255

# wear: chip the paint with fine noise so it matches the rest of the panel
rng = np.random.default_rng(3)
n = rng.random((H // 4 + 1, W // 4 + 1)).astype(np.float32)
n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
wear = 1 - .75 * np.clip((.13 - n) * 14, 0, 1) - .12 * (1 - n)   # mostly intact, small chips
a = m * wear * .9

px = np.asarray(img).astype(np.float32)
paint = np.array([24, 15, 7], np.float32)
out = px * (1 - a[..., None]) + paint * a[..., None]
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(dst)
print('labels painted')
