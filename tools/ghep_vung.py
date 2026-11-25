"""Ghép một vùng từ ảnh B sang ảnh A theo mặt nạ (hai ảnh cùng gốc, cùng cỡ).

   python ghep_vung.py A.png B.png MASK.png OUT.png

MASK: trắng = lấy từ B, đen = giữ A. Mặt nạ được phóng theo cỡ ảnh A.
Chạy bằng Python có Pillow (vd. E:/ComfyUI_windows_portable/python_embeded/python.exe).
"""
import sys
from PIL import Image

a_p, b_p, m_p, out = sys.argv[1:5]
a = Image.open(a_p).convert("RGB")
b = Image.open(b_p).convert("RGB").resize(a.size, Image.LANCZOS)
m = Image.open(m_p).convert("L").resize(a.size, Image.BILINEAR)
Image.composite(b, a, m).save(out)
print("ok", out, a.size)
