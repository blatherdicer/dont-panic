import numpy as np, cv2, random
from PIL import Image, ImageFilter

random.seed(7); np.random.seed(7)
src = np.array(Image.open('src.jpg').convert('RGB')).astype(np.float32)

W, H = 603, 1307          # working canvas (source pixel scale)
OUT = (1290, 2796)        # iPhone 15 Pro Max

# ---------- 1. texture synthesis (image quilting) from clean yellow areas ----------
clean_rects = [  # x0,y0,x1,y1 in source
    (55, 455, 86, 1095), (60, 1066, 640, 1100), (412, 292, 468, 455),
    (48, 290, 86, 440), (452, 470, 462, 720), (95, 262, 640, 282),
    (600, 560, 652, 735), (95, 1214, 640, 1242), (452, 740, 462, 1050),
]
P, O = 28, 8
pool = []
for (x0, y0, x1, y1) in clean_rects:
    for y in range(y0, y1 - P + 1, 3):
        for x in range(x0, x1 - P + 1, 3):
            p = src[y:y + P, x:x + P]
            pool.append(p); pool.append(p[:, ::-1])
pool = np.stack(pool)
lum = pool.mean(axis=3)
keep = (np.percentile(lum.reshape(len(pool),-1),2,axis=1) > 75) & (np.percentile(lum.reshape(len(pool),-1),99,axis=1) < 215)
pool = pool[keep]
# normalise brightness of pool toward common mean so quilt is even
target = np.median(pool.reshape(-1, 3), axis=0)
pm = pool.mean(axis=(1, 2), keepdims=True)
pool = np.clip(pool - pm + (0.6 * pm + 0.4 * target), 0, 255)
print('pool', pool.shape, 'target', target)

step = P - O
ny, nx = (H + 4 * step) // step + 1, (W + 4 * step) // step + 1
Q = np.zeros((ny * step + O, nx * step + O, 3), np.float32)

def mincut_v(err):  # err: h x O, returns path (col per row)
    h, w = err.shape; E = err.copy()
    for i in range(1, h):
        for j in range(w):
            E[i, j] += E[i - 1, max(j - 1, 0):min(j + 2, w)].min()
    path = [int(np.argmin(E[-1]))]
    for i in range(h - 2, -1, -1):
        j = path[-1]; lo = max(j - 1, 0)
        path.append(lo + int(np.argmin(E[i, lo:min(j + 2, w)])))
    return path[::-1]

for iy in range(ny):
    for ix in range(nx):
        y, x = iy * step, ix * step
        if iy == 0 and ix == 0:
            Q[y:y + P, x:x + P] = pool[np.random.randint(len(pool))]; continue
        cost = np.zeros(len(pool))
        if ix > 0:
            cost += ((pool[:, :, :O] - Q[y:y + P, x:x + O]) ** 2).sum(axis=(1, 2, 3))
        if iy > 0:
            cost += ((pool[:, :O, :] - Q[y:y + O, x:x + P]) ** 2).sum(axis=(1, 2, 3))
        k = np.argsort(cost)[:12]
        cand = pool[np.random.choice(k)]
        mask = np.ones((P, P), bool)
        if ix > 0:
            e = ((cand[:, :O] - Q[y:y + P, x:x + O]) ** 2).sum(2)
            for i, c in enumerate(mincut_v(e)): mask[i, :c] = False
        if iy > 0:
            e = ((cand[:O, :] - Q[y:y + O, x:x + P]) ** 2).sum(2).T
            for j, c in enumerate(mincut_v(e)): mask[:c, j] = False
        reg = Q[y:y + P, x:x + P]
        reg[mask] = cand[mask]
bg = Q[2 * step:2 * step + H, 2 * step:2 * step + W].copy()

# gentle large-scale variation + edge vignette like the original case
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
noise = cv2.GaussianBlur(np.random.rand(H // 40 + 2, W // 40 + 2).astype(np.float32), (0, 0), 1)
noise = cv2.resize(noise, (W, H), interpolation=cv2.INTER_CUBIC)
bg *= (0.92 + 0.16 * noise)[..., None]
dx = np.minimum(xx, W - 1 - xx) / 40.0
dy = np.minimum(yy, H - 1 - yy) / 40.0
edge = np.clip(np.minimum(dx, dy), 0, 1) ** 0.6
bg *= (0.55 + 0.45 * edge)[..., None]
bg *= (1.0 - 0.10 * (yy / H))[..., None]   # slight top-lit falloff

canvas = bg.copy()
WM = np.zeros((H, W), np.float32)
BOXES = []

# ---------- 2. widgets ----------
def cut_rect(x0, y0, x1, y1, rot=True):
    img = src[y0:y1, x0:x1].copy()
    a = np.ones(img.shape[:2], np.float32)
    f = 4
    a[:f, :] *= np.linspace(0, 1, f)[:, None]; a[-f:, :] *= np.linspace(1, 0, f)[:, None]
    a[:, :f] *= np.linspace(0, 1, f)[None]; a[:, -f:] *= np.linspace(1, 0, f)[None]
    if rot:
        img = np.rot90(img, -1).copy(); a = np.rot90(a, -1).copy()
    return img, a

def cut_circle(cx, cy, r, feather=5, rot=True):
    img = src[cy - r:cy + r, cx - r:cx + r].copy()
    yy, xx = np.mgrid[0:2 * r, 0:2 * r]
    d = np.sqrt((xx - r + .5) ** 2 + (yy - r + .5) ** 2)
    a = np.clip((r - d) / feather, 0, 1).astype(np.float32)
    if rot:
        img = np.rot90(img, -1).copy(); a = np.rot90(a, -1).copy()
    return img, a

def place(w, x, y, scale=1.0, shadow=False):
    img, a = w
    if scale != 1.0:
        sz = (int(img.shape[1] * scale), int(img.shape[0] * scale))
        img = cv2.resize(img, sz, interpolation=cv2.INTER_AREA)
        a = cv2.resize(a, sz, interpolation=cv2.INTER_AREA)
    h, wd = a.shape
    if shadow:
        sh = np.zeros((H, W), np.float32)
        sh[y + 5:y + 5 + h, x + 4:x + 4 + wd] = a[:H - y - 5, :W - x - 4]
        sh = cv2.GaussianBlur(sh, (0, 0), 6)
        canvas[:] *= (1 - 0.35 * sh)[..., None]
    WM[y:y + h, x:x + wd] = np.maximum(WM[y:y + h, x:x + wd], a)
    BOXES.append((x, y, wd, h))
    reg = canvas[y:y + h, x:x + wd]
    reg[:] = reg * (1 - a[..., None]) + img * a[..., None]
    return wd, h

# measured from the source (portrait-held image, widgets lying on their side)
screen  = cut_rect(86, 458, 450, 1064)          # bezel + DON'T PANIC screen
bolts   = cut_rect(84, 279, 414, 442)           # 3x3 bolt panel
plate42 = cut_rect(468, 286, 550, 472)          # 42=? plate
push    = cut_circle(551, 621, 92, 4)
knob    = cut_circle(598, 355, 40, 4)
hole1   = cut_circle(599, 440, 36, 4)
screwA  = cut_circle(500, 515, 22, 3)
screwB  = cut_circle(598, 515, 22, 3)
smalld  = cut_rect(460, 722, 594, 1042)         # small display (social icons left out)
gauge1  = cut_circle(150, 1160, 56, 4)
gauge2  = cut_circle(285, 1160, 56, 4)
label   = cut_rect(340, 1110, 364, 1214)
port    = cut_circle(453, 1158, 76, 5)
hole2   = cut_circle(596, 1160, 46, 4)

# layout v2 — clear zone at top for clock/status bar, rows evenly spaced
TOP = 85
BEV = 32
place(screwA, 18, 84, 0.8); place(screwB, W - 18 - 35, 84, 0.8)
def wh(w, sc=1.0):
    return int(w[1].shape[1]*sc), int(w[1].shape[0]*sc)
GS = 1.0   # bolt/PUSH group scale
rows_h = [wh(screen,0.9)[1], wh(smalld)[1], wh(port,0.9)[1], int(330*GS)]
gap = 35   # fixed so widget positions match the app geometry
print('gap', gap, rows_h)
y = TOP + gap
# row 1: main screen
place(screen, (W - wh(screen,0.9)[0])//2, y, 0.9); y += rows_h[0] + gap
# row 2: small display + label + socket
rh = rows_h[1]
place(smalld, 36, y)
place(label, 372, y + (rh - 24)//2)
place(hole2, 474, y + (rh - wh(hole2)[1])//2)
y += rh + gap
# row 3: gauges, porthole, screws
rh = rows_h[2]
for w_, x_, sc in [(gauge1,40,.9),(gauge2,160,.9),(port,292,.9),(screwA,468,.9),(screwB,528,.9)]:
    place(w_, x_, y + (rh - wh(w_,sc)[1])//2, sc)
y += rh + gap
# row 4: bolt panel group (formerly above the screen)
cx = W/2
for w_, ox, oy, sc in [(bolts,38,0,1),(plate42,232,12,1),(knob,440,4,1),(hole1,518,10,1),
                       (push,288,120,1),(screwA,236,120,.9),(screwB,506,266,.9)]:
    place(w_, int(cx + (ox - cx)*GS), int(y + oy*GS), sc*GS)

place(screwA, 14, H - BEV - 38, 0.8); place(screwB, W - 14 - 28, H - BEV - 38, 0.8)   # bottom corner screws
np.save('bg.npy', bg); np.save('comp.npy', canvas); np.save('wm.npy', WM); np.save('boxes.npy', np.array(BOXES))
work = np.clip(canvas, 0, 255).astype(np.uint8)
Image.fromarray(work).save('work.png')
big = Image.fromarray(work).resize(OUT, Image.LANCZOS)
big = big.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
big.save('Dont_Panic_full_raw.png')
print('done')
