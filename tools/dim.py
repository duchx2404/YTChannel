"""Làm ánh sáng mờ, tối, xỉn như đèn tuýp đời cũ: hạ phơi sáng, nén vùng chói, ngả màu vàng xỉn.

   python dim.py IN.png OUT.png [--exp 0.68] [--hi 0.78] [--tint 0.96,1.0,0.84] [--gamma 1.12]

--exp: nhân độ sáng toàn ảnh; --hi: trần vùng chói (đèn không còn trắng chói);
--gamma > 1 làm vùng tối sâu hơn. Chạy bằng Python có Pillow + numpy.
"""
import sys
import numpy as np
from PIL import Image

args = sys.argv[1:]
opt = {"--exp": "0.68", "--hi": "0.78", "--tint": "0.96,1.0,0.84", "--gamma": "1.12"}
for k in list(opt):
    if k in args:
        i = args.index(k); opt[k] = args[i + 1]; del args[i:i + 2]
src, out = args
a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32) / 255.0
a = a ** float(opt["--gamma"])
a = a * float(opt["--exp"])
hi = float(opt["--hi"])
# Nén mềm phần vượt ngưỡng 0.6*hi về dưới trần hi.
knee = 0.6 * hi
over = np.clip(a - knee, 0, None)
a = np.where(a > knee, knee + (hi - knee) * (1 - np.exp(-over / (hi - knee))), a)
tint = np.array([float(v) for v in opt["--tint"].split(",")], dtype=np.float32)
a = np.clip(a * tint, 0, 1)
Image.fromarray((a * 255).astype(np.uint8)).save(out)
print("ok", out)
