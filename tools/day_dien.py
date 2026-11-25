"""Vẽ một sợi dây điện (cáp đen) treo từ điểm A trên trần xuống điểm B, có ánh sáng hắt ở một bên.

   python day_dien.py IN.png OUT.png "ax,ay" "bx,by" [--width 5] [--sag 14] [--light left|right]
        [--hl 150,165,140] [--wob 0.6] [--wrap "dài,góc_xà,số_vòng"] [--loop]

Đường dây là đường cong Bezier hơi võng/xoắn; vẽ ở độ phân giải 4× rồi thu nhỏ cho mép mịn.
--light: phía dây quay về nguồn sáng; vệt sáng mạnh dần về phía B (gần đèn).
--loop: vẽ một vòng dây quấn quanh chỗ buộc ở A.
Chạy bằng Python có Pillow + numpy.
"""
import sys
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

args = sys.argv[1:]
opt = {"--width": "5", "--sag": "14", "--light": "left", "--hl": "150,165,140", "--wob": "0.6", "--wrap": ""}
loop = "--loop" in args
if loop:
    args.remove("--loop")
for k in list(opt):
    if k in args:
        i = args.index(k); opt[k] = args[i + 1]; del args[i:i + 2]
src, out, A, B = args
ax, ay = (float(v) for v in A.split(","))
bx, by = (float(v) for v in B.split(","))
wid, sag = float(opt["--width"]), float(opt["--sag"])
hl = tuple(int(v) for v in opt["--hl"].split(","))
side = -1 if opt["--light"] == "left" else 1

im = Image.open(src).convert("RGB")
S = 4
W, H = im.size
dark = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
lite = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
dd, dl = ImageDraw.Draw(dark), ImageDraw.Draw(lite)

# Bezier hơi võng sang một bên + gợn xoắn nhẹ.
dx, dy = bx - ax, by - ay
L = math.hypot(dx, dy)
nx, ny = -dy / L, dx / L
p1 = (ax + dx * 0.33 + nx * sag, ay + dy * 0.33 + ny * sag)
p2 = (ax + dx * 0.66 + nx * sag * 0.5, ay + dy * 0.66 + ny * sag * 0.5)
pts = []
N = 400
for i in range(N + 1):
    t = i / N
    x = (1 - t) ** 3 * ax + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t ** 2 * p2[0] + t ** 3 * bx
    y = (1 - t) ** 3 * ay + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t ** 2 * p2[1] + t ** 3 * by
    wob = float(opt["--wob"]) * math.sin(t * 9) * math.sin(t * math.pi)
    pts.append((x + nx * wob, y + ny * wob, t))

big = [(x * S, y * S) for x, y, _ in pts]
dd.line(big, fill=(28, 27, 24, 255), width=int(wid * S), joint="curve")
# Vệt sáng một bên, mạnh dần về phía B.
for (x0, y0, t0), (x1, y1, t1) in zip(pts[:-1], pts[1:]):
    off = side * wid * 0.28
    a = int(255 * min(1.0, 0.15 + 0.95 * t0 ** 1.4))
    dl.line([((x0 + off) * S, (y0) * S), ((x1 + off) * S, (y1) * S)], fill=hl + (a,), width=int(wid * 0.35 * S))
if opt["--wrap"]:
    # Vài vòng quấn chặt quanh xà: "dài,góc_xà_độ,số_vòng" — các nét vắt ngang thân xà.
    wl, ang, cnt = (float(v) for v in opt["--wrap"].split(","))
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))   # hướng xà
    px_, py_ = -uy, ux                                                     # vuông góc xà
    for j in range(int(cnt)):
        o = (j - (cnt - 1) / 2) * wid * 1.15
        cx, cy = ax + ux * o, ay + uy * o
        sl = 0.35   # nét quấn hơi chéo
        x0, y0 = cx - px_ * wl / 2 - ux * wl * sl / 2, cy - py_ * wl / 2 - uy * wl * sl / 2
        x1, y1 = cx + px_ * wl / 2 + ux * wl * sl / 2, cy + py_ * wl / 2 + uy * wl * sl / 2
        dd.line([(x0 * S, y0 * S), (x1 * S, y1 * S)], fill=(30, 29, 25, 255), width=int(wid * 0.95 * S))
        dl.line([((x0 - 1) * S, (y0 - 1) * S), ((x1 - 1) * S, (y1 - 1) * S)], fill=hl + (70,), width=int(wid * 0.3 * S))
if loop:
    r = wid * 2.6
    dd.ellipse([(ax - r * 1.6) * S, (ay - r) * S, (ax + r * 1.6) * S, (ay + r) * S], outline=(28, 27, 24, 255), width=int(wid * 0.9 * S))

dark = dark.resize((W, H), Image.LANCZOS)
lite = lite.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
res = Image.alpha_composite(im.convert("RGBA"), dark)
res = Image.alpha_composite(res, lite)
res.convert("RGB").save(out)
print("ok", out)
