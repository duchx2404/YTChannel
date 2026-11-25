"""Cắt một vùng ảnh (và mặt nạ) ra để vẽ chi tiết hơn, rồi dán vùng đã vẽ trở lại.

   python cat_dan.py cut IMG MASK x1,y1,x2,y2 OUT_IMG OUT_MASK
   python cat_dan.py paste IMG PART x1,y1,x2,y2 OUT [MASK_CROP]

Toạ độ theo cỡ IMG. MASK được phóng theo cỡ IMG trước khi cắt.
paste: PART được thu/phóng về đúng khung; nếu có MASK_CROP thì chỉ dán vùng trắng (mép mờ).
Chạy bằng Python có Pillow.
"""
import sys
from PIL import Image, ImageFilter

mode = sys.argv[1]
if mode == "cut":
    img_p, mask_p, box, out_i, out_m = sys.argv[2:7]
    box = tuple(int(v) for v in box.split(","))
    im = Image.open(img_p).convert("RGB")
    m = Image.open(mask_p).convert("L").resize(im.size, Image.BILINEAR)
    im.crop(box).save(out_i)
    m.crop(box).save(out_m)
    print("ok", out_i, out_m)
else:
    img_p, part_p, box, out = sys.argv[2:6]
    box = tuple(int(v) for v in box.split(","))
    size = (box[2] - box[0], box[3] - box[1])
    im = Image.open(img_p).convert("RGB")
    part = Image.open(part_p).convert("RGB").resize(size, Image.LANCZOS)
    if len(sys.argv) > 6:
        m = Image.open(sys.argv[6]).convert("L").resize(size, Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
    else:
        m = Image.new("L", size, 255)
    im.paste(part, box[:2], m)
    im.save(out)
    print("ok", out)
