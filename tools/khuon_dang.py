"""Làm khuôn dáng 4 góc (ảnh đường viền Canny) từ một bảng xoay đã đúng thứ tự trước–trái–sau–phải.

   python khuon_dang.py SHEET_XEP.png OUT.png [--blur 3] [--lo 30] [--hi 90]

Ảnh được đệm nền thành tỉ lệ 2:1, thu về 1536×768, làm mờ để bỏ chi tiết vải rồi lấy viền
(nét trắng trên nền đen) — dùng làm ảnh điều khiển cho FLUX Canny LoRA.
Chạy bằng Python có Pillow + numpy + opencv (python_embeded của ComfyUI).
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

args = sys.argv[1:]
opt = {"--blur": "3", "--lo": "30", "--hi": "90"}
for k in list(opt):
    if k in args:
        i = args.index(k); opt[k] = args[i + 1]; del args[i:i + 2]
src, out = args
im = Image.open(src).convert("RGB")
w, h = im.size
W = max(w, 2 * h)
H = W // 2
bg = tuple(int(v) for v in np.median(np.asarray(im)[:10, :10].reshape(-1, 3), axis=0))
pad = Image.new("RGB", (W, H), bg)
pad.paste(im, ((W - w) // 2, H - h))
small = pad.resize((1536, 768), Image.LANCZOS).filter(ImageFilter.GaussianBlur(float(opt["--blur"])))
g = cv2.cvtColor(np.asarray(small), cv2.COLOR_RGB2GRAY)
edges = cv2.Canny(g, int(opt["--lo"]), int(opt["--hi"]))
Image.fromarray(edges).convert("RGB").save(out)
print("ok", out, "điểm viền:", int((edges > 0).sum()))
