"""Vẽ lại một ống đèn tuýp cũ thay cho thanh sáng phẳng trong ảnh.

   python ong_den.py IN.png OUT.png "x1,y1,x2,y2" [--color 214,224,196] [--glow 196,214,190]

"x1,y1,x2,y2": đoạn ước lượng thân đèn (theo cỡ ảnh). Script dò các điểm rất sáng quanh đoạn này,
khớp trục ống (PCA), rồi vẽ: ống thủy tinh tròn (giữa sáng, mép tối), độ sáng lốm đốm dọc thân,
hai đầu ám đen, quầng sáng trắng ngả xanh; quầng cam cũ quanh ống được khử màu.
Chạy bằng Python có Pillow + numpy.
"""
import sys
import numpy as np
from PIL import Image, ImageFilter

args = sys.argv[1:]
opt = {"--color": "214,224,196", "--glow": "196,214,190"}
for k in list(opt):
    if k in args:
        i = args.index(k); opt[k] = args[i + 1]; del args[i:i + 2]
src, out, seg = args
x1, y1, x2, y2 = (float(v) for v in seg.split(","))
col = np.array([float(v) for v in opt["--color"].split(",")]) / 255.0
glow_col = np.array([float(v) for v in opt["--glow"].split(",")]) / 255.0

a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32) / 255.0
h, w = a.shape[:2]
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = np.clip(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(px - (ax + t * dx), py - (ay + t * dy))

lum = a.mean(axis=2)
near = seg_dist(xx, yy, x1, y1, x2, y2) < 70
thr = 0.88 * np.percentile(lum[near], 99.5)          # ngưỡng tương đối: sáng gần bằng lõi đèn
bright = near & (lum > thr)
pts = np.stack([xx[bright], yy[bright]], axis=1)
c = pts.mean(axis=0)
_, _, vt = np.linalg.svd(pts - c, full_matrices=False)
u = vt[0]                      # hướng trục ống
if u[1] < 0:
    u = -u
n = np.array([-u[1], u[0]])    # pháp tuyến
t_all = (pts - c) @ u
d_all = np.abs((pts - c) @ n)
t0, t1 = np.percentile(t_all, 0.5), np.percentile(t_all, 99.5)
hw = np.percentile(d_all, 97) + 1.5
print(f"trục ống: tâm {c.round(1)}, hướng {u.round(3)}, dài {t1 - t0:.0f}px, nửa bề ngang {hw:.1f}px")

T = (xx - c[0]) * u[0] + (yy - c[1]) * u[1]
D = (xx - c[0]) * n[0] + (yy - c[1]) * n[1]
L = t1 - t0
s = np.clip((T - t0) / L, 0, 1)                    # 0..1 dọc thân
inside_len = (T >= t0) & (T <= t1)

# 1) Khử quầng cam cũ quanh ống: giảm bão hoà, kéo về xám sáng ngả xanh.
dd = np.where(inside_len, np.abs(D), np.hypot(np.minimum(np.abs(T - t0), np.abs(T - t1)), D))
ring = np.clip(1 - (dd - hw) / 90.0, 0, 1) * (dd > hw * 0.6)
gray = a.mean(axis=2, keepdims=True)
desat = gray * np.array([0.97, 1.0, 0.95]) * 0.92
a = a * (1 - 0.75 * ring[..., None]) + desat * (0.75 * ring[..., None])

# 2) Thân ống: mặt cắt tròn, lốm đốm dọc thân, hai đầu ám đen.
rng = np.random.default_rng(7)
k = rng.normal(0, 1, 40)
k = np.convolve(k, np.ones(5) / 5, mode="same")
along = 0.93 + 0.05 * np.interp(s, np.linspace(0, 1, 40), k / (np.abs(k).max() + 1e-6))
end = np.minimum(s, 1 - s)
blacken = np.where(end < 0.07, 0.30 + 0.70 * (end / 0.07) ** 1.5, 1.0)
r = np.clip(np.abs(D) / hw, 0, 1)
profile = 1.0 - 0.28 * r ** 2 - 0.25 * np.clip((r - 0.82) / 0.18, 0, 1)
body = col[None, None, :] * (profile * along * blacken)[..., None]
core = np.clip(1 - r / 0.35, 0, 1) * blacken * 0.10      # lõi sáng hơn một chút
body = np.clip(body + core[..., None], 0, 1)
alpha = np.clip((hw - np.abs(D)) / 1.5, 0, 1) * inside_len
a = a * (1 - alpha[..., None]) + body * alpha[..., None]

# 3) Quầng sáng mới (trắng ngả xanh), mạnh ở giữa thân, yếu ở hai đầu.
src_m = (alpha * blacken * 255).astype(np.uint8)
g1 = np.asarray(Image.fromarray(src_m).filter(ImageFilter.GaussianBlur(18))).astype(np.float32) / 255.0
g2 = np.asarray(Image.fromarray(src_m).filter(ImageFilter.GaussianBlur(70))).astype(np.float32) / 255.0
glow = (0.55 * g1 + 0.35 * g2) * (1 - alpha)
a = 1 - (1 - a) * (1 - glow[..., None] * glow_col[None, None, :])   # cộng kiểu screen

Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(out)
print("ok", out)
