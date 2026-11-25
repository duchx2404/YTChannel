"""Đánh lại ánh sáng cho ảnh: một nguồn sáng dạng thanh (đèn tuýp) là nguồn duy nhất.

   python relight.py IN.png OUT.png "x1,y1,x2,y2" [--r 520] [--ambient 0.22] [--gain 1.25] [--keep 40]

Toạ độ đoạn đèn tính theo cỡ ảnh IN. Mỗi điểm ảnh được nhân với
ambient + gain * exp(-(d/r)^1.3), d = khoảng cách tới đoạn đèn; ánh sáng hơi ngả vàng ấm.
--keep: bề dày (px) quanh thân đèn giữ nguyên điểm ảnh gốc (đèn vẫn sáng chói).
Chạy bằng Python có Pillow + numpy (vd. E:/ComfyUI_windows_portable/python_embeded/python.exe).
"""
import sys
import numpy as np
from PIL import Image, ImageFilter

args = sys.argv[1:]
opt = {"--r": 520.0, "--ambient": 0.22, "--gain": 1.25, "--keep": 40.0}
for k in list(opt):
    if k in args:
        i = args.index(k); opt[k] = float(args[i + 1]); del args[i:i + 2]
src, out, seg = args
x1, y1, x2, y2 = (float(v) for v in seg.split(","))

im = Image.open(src).convert("RGB")
a = np.asarray(im).astype(np.float32) / 255.0
h, w = a.shape[:2]
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

# Khoảng cách từ mỗi điểm tới đoạn thẳng (x1,y1)-(x2,y2).
dx, dy = x2 - x1, y2 - y1
t = ((xx - x1) * dx + (yy - y1) * dy) / (dx * dx + dy * dy)
t = np.clip(t, 0.0, 1.0)
d = np.hypot(xx - (x1 + t * dx), yy - (y1 + t * dy))

light = np.exp(-(d / opt["--r"]) ** 1.3)
gain = opt["--ambient"] + opt["--gain"] * light
tint = np.stack([gain * 1.06, gain * 0.98, gain * 0.86], axis=-1)  # ánh vàng ấm
res = np.clip(a * tint, 0.0, 1.0)

# Giữ nguyên thân đèn (mép mờ dần).
keep = (d < opt["--keep"]).astype(np.float32)
keep = np.asarray(Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(opt["--keep"] / 3))) / 255.0
res = res * (1 - keep[..., None]) + a * keep[..., None]

Image.fromarray((res * 255).astype(np.uint8)).save(out)
print("ok", out, (w, h))
