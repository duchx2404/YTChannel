"""Sửa mặt trong các ảnh toàn thân của bộ tạo hình (mặt nhỏ trên bảng xoay bị nhoè, méo).

   python -I -X utf8 tools/sua_mat.py [--only truong_sinh,hau_tu] [--views front,left,right]
        [--denoise 0.5] [--face-only] [--remake-face truong_sinh_1990:truong_sinh]

Với mỗi góc có mặt: cắt vùng đầu → phóng 1024 → vẽ đè (Flux dev fp8, 28 bước) có PuLID khoá theo
face.png của chính nhân vật (hoặc nhân vật khác ghi trong ID_FROM) → thu về, dán lại với mép mờ.
Ảnh góc gốc được giữ ở <góc>_goc.png (chỉ lưu lần đầu); sheet_xep.png được ghép lại.
--remake-face A:B  vẽ lại face.png của A, khoá nhân dạng theo face.png của B (vd. hai thời của một người).
"""
import argparse
import random
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import nhan_vat as NV  # noqa: E402
R = NV.R

# Nhân vật dùng chung một gương mặt với nhân vật khác.
ID_FROM = {"truong_sinh_1990": "truong_sinh"}
VIEW_TXT = {
    "front": "head and face facing the viewer",
    "left": "head and face in side profile turned to the left of the image",
    "right": "head and face in side profile turned to the right of the image",
}
PULID_W = {"front": 0.9, "left": 0.6, "right": 0.6}


def head_box(im: Image.Image):
    """Hộp vuông quanh đầu trong ảnh một dáng người đứng trên nền xám."""
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    h, w, _ = a.shape
    bg = np.median(a, axis=1, keepdims=True)
    fg = np.abs(a - bg).max(axis=2) > 38
    rows = np.where(fg.sum(axis=1) > 3)[0]
    t, b = int(rows.min()), int(rows.max())
    fh = b - t
    top = fg[t:t + max(4, int(fh * 0.09))]
    xs = np.where(top.any(axis=0))[0]
    cx = int(xs.mean()) if len(xs) else w // 2
    s = int(fh * 0.21)
    cy = t + int(fh * 0.085)
    x0 = min(max(0, cx - s // 2), w - s)
    y0 = max(0, cy - s // 2)
    return (x0, y0, x0 + s, y0 + s)


def redraw(src: Path, prompt: str, id_face: Path, pulid_w: float, denoise: float, dst: Path, size: int = 1024) -> Path:
    seed = random.randint(1, 2**31)
    K = R.CONFIG["keyframe"]
    old_w = K.get("pulid_weight")
    K["pulid_weight"] = pulid_w
    try:
        wf = R.KF.build(prompt, seed, size, size, faces=[([id_face], (0.0, 1.0))])
    finally:
        K["pulid_weight"] = old_w
    wf["1"] = {"class_type": "UNETLoader", "inputs": {"unet_name": "flux1-dev-fp8-e4m3fn.safetensors", "weight_dtype": "fp8_e4m3fn"}}
    wf["6"]["inputs"]["steps"] = 28
    wf["80"] = {"class_type": "LoadImage", "inputs": {"image": R.cc.upload_input(src)}}
    wf["81"] = {"class_type": "ImageScale", "inputs": {"image": ["80", 0], "upscale_method": "lanczos", "width": size, "height": size, "crop": "center"}}
    wf["82"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["81", 0], "vae": ["3", 0]}}
    wf["6"]["inputs"]["latent_image"] = ["82", 0]
    wf["6"]["inputs"]["denoise"] = denoise
    wf["9"]["inputs"]["filename_prefix"] = "aifilm/sonhai_nv_mat"
    return NV.run_wf(wf, "sửa mặt", dst)


def paste_back(view: Image.Image, fixed: Path, box) -> Image.Image:
    x0, y0, x1, y1 = box
    s = x1 - x0
    part = Image.open(fixed).convert("RGB").resize((s, y1 - y0), Image.LANCZOS)
    m = Image.new("L", (s, y1 - y0), 0)
    pad = int(s * 0.12)
    ImageDraw.Draw(m).ellipse([pad, pad, s - pad, (y1 - y0) - pad], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(s * 0.06))
    out = view.copy()
    out.paste(part, (x0, y0), m)
    return out


def rebuild_sheet(d: Path):
    crops = [Image.open(d / f"{v}.png").convert("RGB") for v in NV.VIEWS]
    H = max(c.height for c in crops)
    bg = tuple(int(v) for v in np.median(np.asarray(crops[0])[:8, :8].reshape(-1, 3), axis=0))
    row = Image.new("RGB", (sum(c.width for c in crops), H), bg)
    x = 0
    for c in crops:
        row.paste(c, (x, H - c.height)); x += c.width
    row.save(d / "sheet_xep.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--views", default="front,left,right")
    ap.add_argument("--denoise", type=float, default=0.5)
    ap.add_argument("--face-only", action="store_true")
    ap.add_argument("--remake-face", help="A:B — vẽ lại face.png của A theo nhân dạng face.png của B")
    a = ap.parse_args()
    R.cc.require_alive()
    tmp = NV.OUT / "_tam"; tmp.mkdir(parents=True, exist_ok=True)

    if a.remake_face:
        ka, kb = a.remake_face.split(":")
        d = NV.OUT / ka
        if not (d / "face_goc.png").exists():
            shutil.copy(d / "face.png", d / "face_goc.png")
        name, desc = NV.CHARS[ka]
        print(f"Vẽ lại cận mặt {name} theo nhân dạng {NV.CHARS[kb][0]}", flush=True)
        redraw(d / "face_goc.png", NV.face_prompt(desc), NV.OUT / kb / "face.png", 0.95, 0.62, d / "face.png")
        print(f"  → {d / 'face.png'}", flush=True)
        if a.face_only:
            return

    keys = a.only.split(",") if a.only else list(NV.CHARS)
    views = a.views.split(",")
    total = len(keys) * len(views)
    n = 0
    for k in keys:
        name, desc = NV.CHARS[k]
        d = NV.OUT / k
        id_face = NV.OUT / ID_FROM.get(k, k) / "face.png"
        for v in views:
            n += 1
            goc = d / f"{v}_goc.png"
            if not goc.exists():
                shutil.copy(d / f"{v}.png", goc)
            view = Image.open(goc).convert("RGB")
            box = head_box(view)
            crop = tmp / f"{k}_{v}_dau.png"
            view.crop(box).save(crop)
            print(f"[{n}/{total}] {name} · {v}: sửa mặt (vùng đầu {box[2] - box[0]}px)", flush=True)
            prompt = f"{NV.ART}. Close-up of the {VIEW_TXT[v]}, sharp detailed realistic face, plain light grey background. The character: {desc}."
            fixed = redraw(crop, prompt, id_face, PULID_W[v], a.denoise, tmp / f"{k}_{v}_mat.png")
            paste_back(view, fixed, box).save(d / f"{v}.png")
        rebuild_sheet(d)
        for f in d.glob("head_crop.png"):
            f.unlink()
    print("Xong.", flush=True)


if __name__ == "__main__":
    main()
