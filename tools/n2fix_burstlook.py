import os, sys
ROOT = r'C:\Users\ohama\orca\workspaces\2DGP-HAZE\n2-boss-blade-fx'
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import numpy as np
from PIL import Image, ImageDraw
import fxkit as fx
import fx_n2 as N
out = sys.argv[1]; nf = int(sys.argv[2]) if len(sys.argv) > 2 else 7
frames = fx.render(N.BURST_META, N._burst_create)
bg = np.array((14, 12, 22), np.float32)
tiles = []
for i, (c, l) in enumerate(frames[:nf]):
    c = np.asarray(c.convert('RGBA'), np.float32); l = np.asarray(l.convert('RGBA'), np.float32); l = l[..., :3] * (l[..., 3:4] / 255.0)
    a = c[..., 3:4] / 255.0
    img = bg * (1 - a) + c[..., :3] * a
    img = np.clip(img + l * 0.85, 0, 255).astype(np.uint8)
    on = a[..., 0] > 0
    white = on & (c[..., 0] > 235) & (c[..., 1] > 215) & (c[..., 2] > 215)
    pinkish = on & (c[..., 1] > 150)
    t = Image.fromarray(img).resize((img.shape[1] * 2, img.shape[0] * 2), Image.NEAREST)
    d = ImageDraw.Draw(t)
    d.text((6, 6), f'f{i} t{i/30:.3f}s white {white.sum()/max(1,on.sum())*100:.1f}% pale {pinkish.sum()/max(1,on.sum())*100:.0f}% area {on.sum()}', fill=(255, 255, 255))
    tiles.append(t)
W, H = tiles[0].size
cols = min(4, len(tiles))
sheet = Image.new('RGB', (W * cols, H * ((len(tiles) + cols - 1) // cols)))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * W, (i // cols) * H))
sheet.save(out)
print(sheet.size)
