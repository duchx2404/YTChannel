"""Tạo mặt nạ inpaint: vẽ các dải trắng (vùng cần vẽ lại) lên nền đen, làm mờ mép.

   python make_mask.py OUT.png W H "x1,y1,x2,y2,day" ["x1,y1,x2,y2,day" ...] [--blur 6]

Mỗi dải là một đoạn thẳng có bề dày `day` (pixel, theo cỡ W×H). Chạy bằng Python có Pillow
(vd. E:/ComfyUI_windows_portable/python_embeded/python.exe).
"""
import sys
from PIL import Image, ImageDraw, ImageFilter

args = sys.argv[1:]
blur = 6
if "--blur" in args:
    i = args.index("--blur"); blur = int(args[i + 1]); del args[i:i + 2]
out, w, h, *segs = args
w, h = int(w), int(h)
m = Image.new("L", (w, h), 0)
d = ImageDraw.Draw(m)
for s in segs:
    x1, y1, x2, y2, t = (float(v) for v in s.split(","))
    d.line([(x1, y1), (x2, y2)], fill=255, width=int(t))
    r = t / 2
    d.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=255)
    d.ellipse([x2 - r, y2 - r, x2 + r, y2 + r], fill=255)
if blur:
    m = m.filter(ImageFilter.GaussianBlur(blur))
m.save(out)
print("ok", out)
