import numpy as np, cv2, sys
from PIL import Image
out = sys.argv[1]
im = np.array(Image.open(sys.argv[2] if len(sys.argv) > 2 else 'Dont_Panic_app.png').convert('RGB')).astype(np.float32)
Image.fromarray(im.astype(np.uint8)).save(f'{out}/device.jpg', quality=88, optimize=True, progressive=True)
cx, cy, R = 812, 2211, 146
crop = im[cy-R:cy+R, cx-R:cx+R].copy()
yy, xx = np.mgrid[0:2*R, 0:2*R]
d = np.sqrt((xx-R+.5)**2 + (yy-R+.5)**2)
a = np.clip((R-4-d)/4, 0, 1)
def save(rgb, name):
    Image.fromarray(np.dstack([np.clip(rgb,0,255), a*255]).astype(np.uint8), 'RGBA').save(f'{out}/{name}', optimize=True)
save(crop, 'cap.png')
L = crop.mean(2)/255
inner = np.clip(1 - d/(R*1.05), 0, 1)**0.7
base = 0.35 + 0.65*inner
letters = np.clip((L-0.55)/0.3, 0, 1)
lit = np.stack([255*np.clip(base + 0.4*L, 0, 1), 255*np.clip(base*0.10 + 0.15*L + 0.75*letters, 0, 1), 255*np.clip(base*0.06 + 0.10*L + 0.70*letters, 0, 1)], -1)
glow = cv2.GaussianBlur(letters.astype(np.float32), (0,0), 6)
lit[...,0] += 60*glow; lit[...,1] += 40*glow; lit[...,2] += 40*glow
lit *= (0.85 + 0.3*(L - L.mean()))[...,None]
save(lit, 'cap_lit.png')
