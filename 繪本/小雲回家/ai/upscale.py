"""把 ai/raw/ 的 AI 圖放大 2 倍到 img/。
LIFT 裡的頁面：角色站得太低會被字壓到，先把整張圖縮小、貼齊上方，下方用原圖底部草地鏡射補滿，左右用邊緣鏡射補滿。
"""
import glob
import os

from PIL import Image, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(os.path.dirname(HERE), "img")
RATIO = 216 / 154          # 含出血的版面比例
LIFT = {f"p{i}": 0.86 for i in range(3, 14)}   # 頁名: 縮放比例
LIFT["p11"] = 0.7   # 重產的 p11 動物站得特別低


def lift(im, s):
    w, h = im.size
    H = h
    W = round(H * RATIO)
    sw, sh = round(w * s), round(h * s)
    small = im.resize((sw, sh), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H))
    x0 = (W - sw) // 2
    canvas.paste(small, (x0, 0))
    # 下方：只取原圖最底下 10% 的純草地，正反交替重複補滿（不會倒映到角色）
    band = small.crop((0, sh - round(sh * 0.10), sw, sh))
    y, flip = sh, True
    while y < H:
        piece = ImageOps.flip(band) if flip else band
        canvas.paste(piece, (x0, y))
        y += band.height
        flip = not flip
    # 左右：把最外側 4 px 拉寬補滿（天空、草地是漸層，看不出接縫）
    if x0 > 0:
        canvas.paste(canvas.crop((x0, 0, x0 + 4, H)).resize((x0, H)), (0, 0))
        rw = W - x0 - sw
        canvas.paste(canvas.crop((x0 + sw - 4, 0, x0 + sw, H)).resize((rw, H)), (x0 + sw, 0))
    return canvas


for p in sorted(glob.glob(os.path.join(HERE, "raw", "*.png"))):
    name = os.path.splitext(os.path.basename(p))[0]
    im = Image.open(p).convert("RGB")
    if name in LIFT:
        im = lift(im, LIFT[name])
    big = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
    big = big.filter(ImageFilter.UnsharpMask(radius=2, percent=40, threshold=2))
    big.save(os.path.join(IMG, name + ".png"), dpi=(300, 300))
    print(name, im.size, "->", big.size, "(上移)" if name in LIFT else "")
