"""把 ai/raw/ 的 AI 圖放大 2 倍到 img/（短邊 2048 ≥ 1819，組書時不會被判定會糊）。"""
import glob
import os

from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(os.path.dirname(HERE), "img")

for p in sorted(glob.glob(os.path.join(HERE, "raw", "*.png"))):
    im = Image.open(p).convert("RGB")
    big = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
    big = big.filter(ImageFilter.UnsharpMask(radius=2, percent=40, threshold=2))
    big.save(os.path.join(IMG, os.path.basename(p)), dpi=(300, 300))
    print(os.path.basename(p), im.size, "->", big.size)
