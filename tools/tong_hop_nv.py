"""Ghép ảnh tổng hợp bộ tạo hình: mỗi nhân vật một hàng = cận mặt + bảng 4 góc (trước, trái, sau, phải).

   python tong_hop_nv.py [THU_MUC_NHAN_VAT] [OUT.png]

Mặc định đọc D:/AI/film/sonhai_thu/nhan_vat/*/ (bỏ thư mục bắt đầu bằng "_"), ghi tong_hop.png.
Tên nhân vật (tiếng Việt) lấy từ info.json, in bằng font Arial có dấu. Chạy bằng Python có Pillow.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\AI\film\sonhai_thu\nhan_vat")
out = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "tong_hop.png"
H = 520
rows = []
for d in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("_")):
    if not (d / "sheet_xep.png").exists():
        continue
    name = json.loads((d / "info.json").read_text(encoding="utf-8")).get("name", d.name) if (d / "info.json").exists() else d.name
    parts = []
    if (d / "face.png").exists():
        f = Image.open(d / "face.png").convert("RGB"); parts.append(f.resize((H, H)))
    s = Image.open(d / "sheet_xep.png").convert("RGB"); parts.append(s.resize((int(s.width * H / s.height), H)))
    rows.append((name, parts))
W = max(sum(p.width for p in parts) + 20 * len(parts) for _, parts in rows) + 20
LB = 60
sheet = Image.new("RGB", (W, len(rows) * (H + LB + 20) + 20), (24, 24, 24))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 40)
except Exception:
    font = ImageFont.load_default()
y = 20
for name, parts in rows:
    d.text((20, y + 8), name, fill=(255, 220, 0), font=font)
    x = 20
    for p in parts:
        sheet.paste(p, (x, y + LB)); x += p.width + 20
    y += H + LB + 20
sheet.save(out)
print("ok", out, sheet.size, len(rows), "nhân vật")
