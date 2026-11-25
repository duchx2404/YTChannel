"""Vẽ bộ tạo hình nhân vật Sơn Hải Đồ Lục: bảng xoay 4 góc (trước, trái, sau, phải) + ảnh cận mặt.

   python -I -X utf8 tools/nhan_vat.py [--only truong_sinh,ong_noi] [--skip-face]

Mỗi nhân vật: 1 ảnh bảng xoay (1536×768 → 3072×1536, cùng một người đứng 4 lần cạnh nhau trên nền xám)
→ tự cắt 4 dáng thành front/left/back/right; cắt đầu ở dáng trước, phóng lên rồi vẽ đè (denoise 0.5)
thành face.png. Kết quả: D:/AI/film/sonhai_thu/nhan_vat/<khoá>/. Mô tả lấy từ kịch bản tập 1
(series/kich-ban/vu-01/tap-01.md, mục "Nhân vật xuất hiện trong tập").
"""
import argparse
import json
import random
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import render_thu as R  # noqa: E402  (dùng lại KF, cc, hq, CONFIG)

OUT = R.OUT / "nhan_vat"
ART = ("Hyper-detailed semi-realistic digital painting in the style of top-tier Chinese game character art and high-end "
       "donghua key visuals, refined realistic proportions, rich material detail on clothes and skin, not flat anime, "
       "not cel shading, not photograph")
HANDSOME = ("idealized extremely handsome face with smooth luminous unscarred skin, bright expressive eyes, straight nose, "
            "clean sharp jawline")

# Mô tả cố định theo kịch bản tập 1 (đổi ở đây là đổi cho mọi lần vẽ sau).
CHARS = {
    "truong_sinh": ("Trường Sinh (hiện tại)",
                    f"an East Asian young man of 18 or 19, tall with broad shoulders, {HANDSOME}, short neat modern "
                    "haircut, wearing a worn faded grey cotton jacket over a plain dark t-shirt, dark trousers, worn dark "
                    "sneakers, no jewelry"),
    "truong_sinh_1990": ("Trường Sinh (1990)",
                         f"the same East Asian young man of 18, tall with the broad muscular shoulders of a dock porter, "
                         f"{HANDSOME}, very short military buzz cut shaved close to the scalp, wearing one faded beige "
                         "short-sleeved button-up shirt, plain grey cloth trousers and cheap plastic sandals, clean bare "
                         "forearms with plain skin, early 1990s; the same shirt in all four views"),
    "nguoi_dan_ong_1": ("Người đàn ông 1",
                        "a stern East Asian man about 35 years old, cold expressionless face, short neat black hair, "
                        "plain dark jacket over a dark shirt, dark trousers, black leather shoes, holding a small leather "
                        "ID badge wallet in one hand"),
    "nguoi_dan_ong_2": ("Người đàn ông 2",
                        "a tense East Asian man about 30 years old, tense raised muscular shoulders, short black hair, "
                        "plain dark jacket, dark trousers, black shoes, a small watch-like device on his wrist with a tiny "
                        "glowing green screen"),
    "nguoi_tham_van": ("Người thẩm vấn",
                       "a tired middle-aged East Asian man of 45, fit build, short black hair greying only at the temples, "
                       "dark circles under his eyes, "
                       "white dress shirt with sleeves rolled up to the elbows, dark trousers with a belt, worn leather shoes"),
    "ga_xam_ho": ("Gã xăm hổ",
                  "a rough East Asian thug about 25 years old, shirtless and muscular, a crude amateurish blue-black ink "
                  "tattoo of a tiger on his upper arm, short spiky hair, cheap dark trousers, flip-flops"),
    "ong_noi": ("Ông nội (Quân Thủ Nhất)",
                "a thin elderly East Asian man about 70 years old, white hair combed straight back, calm sharp eyes, "
                "upright posture, wearing a faded grey Zhongshan tunic suit (Mao suit) fully buttoned up to a closed "
                "stand-up collar, four flap pockets, no shirt visible underneath, matching trousers and black cloth shoes"),
    "hau_tu": ("Hầu Tử",
               "a skinny wiry East Asian young man of 18 with adult proportions and an adult face, light and nimble, "
               "messy tousled black hair, lively mischievous eyes, wearing a white sleeveless cotton undershirt, loose "
               "cotton trousers rolled up at the ankles and plastic sandals, early 1990s"),
    "giao_hang": ("Thằng giao hàng",
                  "a gaunt scrawny underweight East Asian man about 30 years old, thin bony arms, hollow cheeks, shifty "
                  "darting eyes, sweat-soaked sleeveless undershirt, worn trousers, cheap mesh plastic sandals, dirty "
                  "black fingernails"),
    "co_dieu": ("Gã cao gầy (Cổ Điêu)",
                "a very tall gaunt East Asian man in his late thirties with short slicked black hair, long narrow face, "
                "hooked nose, thin lips, cold eyes, short-sleeved dark shirt, dark trousers, worn shoes; on the skin of "
                "his left forearm only, a small dark ink drawing of a hawk with a hooked beak and one small horn"),
}

VIEWS = ["front", "left", "back", "right"]


def sheet_prompt(desc: str) -> str:
    return (f"{ART}. Character turnaround reference sheet on a plain flat light grey background: the same single "
            "character drawn four times standing in one row, full body from head to shoes, evenly spaced, from left to "
            "right: front view facing the viewer, left side profile view, back view, right side profile view. Neutral "
            f"relaxed standing pose, arms down. The character: {desc}. Soft even studio lighting, no text, no labels, "
            "no borders, no frames.")


def face_prompt(desc: str) -> str:
    return (f"{ART}. Close-up head and shoulders portrait facing the viewer, plain flat light grey background, soft even "
            f"studio lighting, sharp detailed face. The character: {desc}.")


def run_wf(wf: dict, label: str, dst: Path) -> Path:
    files = R.cc.run(wf, label=label)
    img = [f for f in files if f.suffix.lower() == ".png"][-1]
    shutil.move(str(img), str(dst))
    return dst


KHUON = OUT / "_khuon" / "canny.png"   # khuôn viền 4 góc (tools/khuon_dang.py từ truong_sinh/sheet_xep.png)
CANNY_LORA = "flux1-canny-dev-lora.safetensors"


def draw_sheet(desc: str, seed: int, dst: Path, khuon: Path = None, lora_w: float = 0.8) -> Path:
    if khuon:
        # FLUX Canny LoRA: khuôn viền giữ đúng 4 góc theo thứ tự, prompt quyết định mặt/tóc/quần áo.
        wf = R.hq(R.KF.build(sheet_prompt(desc), seed, 1536, 768, faces=[], extra=[{"name": CANNY_LORA, "strength": lora_w}]))
        wf["60"] = {"class_type": "LoadImage", "inputs": {"image": R.cc.upload_input(khuon)}}
        wf["63"] = {"class_type": "InstructPixToPixConditioning",
                    "inputs": {"positive": ["15", 0], "negative": ["7", 0], "vae": ["3", 0], "pixels": ["60", 0]}}
        wf["15"]["inputs"]["guidance"] = 30.0
        wf["6"]["inputs"].update({"positive": ["63", 0], "negative": ["63", 1], "latent_image": ["63", 2]})
    else:
        wf = R.hq(R.KF.build(sheet_prompt(desc), seed, 1536, 768, faces=[]))
    wf["9"]["inputs"]["filename_prefix"] = "aifilm/sonhai_nv_sheet"
    return run_wf(wf, "bảng xoay", dst)


def draw_face(desc: str, seed: int, src: Path, dst: Path) -> Path:
    wf = R.hq(R.KF.build(face_prompt(desc), seed, 1024, 1024, faces=[]))
    wf["80"] = {"class_type": "LoadImage", "inputs": {"image": R.cc.upload_input(src)}}
    wf["81"] = {"class_type": "ImageScale", "inputs": {"image": ["80", 0], "upscale_method": "lanczos", "width": 1024, "height": 1024, "crop": "center"}}
    wf["82"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["81", 0], "vae": ["3", 0]}}
    wf["6"]["inputs"]["latent_image"] = ["82", 0]
    wf["6"]["inputs"]["denoise"] = 0.5
    wf["9"]["inputs"]["filename_prefix"] = "aifilm/sonhai_nv_face"
    return run_wf(wf, "cận mặt", dst)


def find_figures(im: Image.Image):
    """Tìm các dáng người trên nền xám: trả về list (x0, x1, top, bottom) theo thứ tự trái → phải."""
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    h, w, _ = a.shape
    # Nền xám có chuyển sáng và bóng đổ dưới chân: so mỗi điểm với màu nền của chính hàng đó
    # (trung vị theo hàng; người chiếm < nửa bề ngang nên trung vị vẫn là nền).
    bg = np.median(a, axis=1, keepdims=True)
    fg = np.abs(a - bg).max(axis=2) > 38
    col = fg.mean(axis=0) > 0.03
    # Lấp khe hẹp (khe giữa hai chân, nếp áo) để mỗi người là một khối liền.
    gap = max(8, w // 150)
    runs, x = [], 0
    while x < w:
        if col[x]:
            x0 = x
            while x < w and (col[x] or col[x:x + gap].any()):
                x += 1
            runs.append([x0, x])
        x += 1
    runs = [r for r in runs if r[1] - r[0] > w // 40]
    while len(runs) > 4:   # gộp cặp kề nhau có khe nhỏ nhất
        gaps = [runs[i + 1][0] - runs[i][1] for i in range(len(runs) - 1)]
        i = int(np.argmin(gaps))
        runs[i] = [runs[i][0], runs[i + 1][1]]
        del runs[i + 1]
    figs = []
    for x0, x1 in runs:
        rows = np.where(fg[:, x0:x1].sum(axis=1) > 3)[0]
        figs.append((x0, x1, int(rows.min()), int(rows.max())))
    return figs, fg


def head_skin(a: np.ndarray, fg: np.ndarray, fig):
    """Đo da vùng đầu của một dáng: (tỉ lệ da, độ lệch tâm da so với tâm đầu, chia cho bề ngang đầu)."""
    x0, x1, t, b = fig
    hb = int((b - t) * 0.13)
    reg, m = a[t:t + hb, x0:x1], fg[t:t + hb, x0:x1]
    r, g, bl = reg[..., 0], reg[..., 1], reg[..., 2]
    skin = m & (r > 95) & (r > g + 8) & (g > bl) & (r - bl > 22)
    xs_all = np.where(m.any(axis=0))[0]
    if skin.sum() < 20 or len(xs_all) == 0:
        return 0.0, 0.0
    sx = np.where(skin)[1].mean()
    head_c = (xs_all.min() + xs_all.max()) / 2
    width = max(1, xs_all.max() - xs_all.min())
    return skin.sum() / max(1, m.sum()), (sx - head_c) / width


def label_views(a, fg, figs):
    """Gán góc cho 4 dáng: sau = ít da nhất; trước = da cân giữa nhất; còn lại theo phía da lệch.
    'left' = nhân vật nhìn sang trái khung hình, 'right' = nhìn sang phải khung hình."""
    m = [head_skin(a, fg, f) for f in figs]
    idx = list(range(4))
    back = min(idx, key=lambda i: m[i][0])
    rest = [i for i in idx if i != back]
    front = min(rest, key=lambda i: abs(m[i][1]))
    sides = [i for i in rest if i != front]
    left, right = sorted(sides, key=lambda i: m[i][1])
    return {"front": front, "left": left, "back": back, "right": right}, m


def split_sheet(sheet: Path, d: Path, fixed: bool = False):
    """fixed=True: bảng vẽ theo khuôn nên thứ tự trái→phải chắc chắn là trước–trái–sau–phải."""
    im = Image.open(sheet).convert("RGB")
    w, h = im.size
    figs, fg = find_figures(im)
    ok = len(figs) == 4
    if not ok:
        figs = [(i * w // 4, (i + 1) * w // 4, 0, h - 1) for i in range(4)]
    a = np.asarray(im).astype(np.int16)
    if ok and not fixed:
        order, meas = label_views(a, fg, figs)
    else:
        order, meas = {v: i for i, v in enumerate(VIEWS)}, []
    crops = {}
    for v in VIEWS:
        x0, x1, t, b = figs[order[v]]
        cx = (x0 + x1) // 2
        fh = b - t
        half = max((x1 - x0) // 2, int(fh * 0.28)) + 24
        box = (max(0, cx - half), max(0, t - 30), min(w, cx + half), min(h, b + 30))
        crops[v] = im.crop(box)
        crops[v].save(d / f"{v}.png")
    # Bảng xếp lại đúng thứ tự trước – trái – sau – phải, cùng chiều cao.
    H = max(c.height for c in crops.values())
    row = Image.new("RGB", (sum(c.width for c in crops.values()), H), tuple(int(v) for v in np.median(a[:8, :8].reshape(-1, 3), axis=0)))
    x = 0
    for v in VIEWS:
        row.paste(crops[v], (x, H - crops[v].height)); x += crops[v].width
    row.save(d / "sheet_xep.png")
    # Vùng đầu ở dáng trước: tâm theo phần thân trên cùng, cạnh vuông = 30% chiều cao người.
    x0, x1, t, b = figs[order["front"]]
    fh = b - t
    top_rows = fg[t:t + max(4, int(fh * 0.08)), x0:x1]
    xs = np.where(top_rows.any(axis=0))[0]
    cx = x0 + int(xs.mean()) if len(xs) else (x0 + x1) // 2
    s = int(fh * 0.30)
    cy = t + int(fh * 0.13)
    box = (max(0, cx - s // 2), max(0, cy - s // 2), min(w, cx + s // 2), min(h, cy + s // 2))
    im.crop(box).save(d / "head_crop.png")
    return ok, {v: figs[order[v]] for v in VIEWS}, meas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--skip-face", action="store_true")
    ap.add_argument("--reuse-sheet", action="store_true", help="dùng lại sheet.png đã có, chỉ tách lại + vẽ cận mặt")
    ap.add_argument("--khuon", action="store_true", help="vẽ bảng xoay theo khuôn viền 4 góc (Canny LoRA)")
    ap.add_argument("--lora-w", type=float, default=0.8, help="độ bám khuôn của Canny LoRA")
    a = ap.parse_args()
    keys = a.only.split(",") if a.only else list(CHARS)
    R.cc.require_alive()
    for i, k in enumerate(keys, 1):
        name, desc = CHARS[k]
        d = OUT / k
        d.mkdir(parents=True, exist_ok=True)
        if a.reuse_sheet and (d / "sheet.png").exists():
            sheet = d / "sheet.png"
            old = json.loads((d / "info.json").read_text(encoding="utf-8")) if (d / "info.json").exists() else {}
            seed = old.get("sheet_seed", 0)
            print(f"[{i}/{len(keys)}] {name}: dùng lại bảng xoay đã vẽ", flush=True)
        else:
            seed = random.randint(1, 2**31)
            print(f"[{i}/{len(keys)}] {name}: vẽ bảng xoay 4 góc, seed {seed}", flush=True)
            khuon = KHUON if a.khuon else None
            sheet = draw_sheet(desc, seed, d / f"sheet_{seed}.png", khuon, a.lora_w)
            shutil.copy(sheet, d / "sheet.png")
        ok, figs, meas = split_sheet(sheet, d, fixed=a.khuon)
        print(f"  → {sheet} | tách {'được 4 dáng' if ok else 'KHÔNG ra 4 dáng, đã chia đều 4 phần'}: {figs}", flush=True)
        print(f"    đo da vùng đầu (tỉ lệ, độ lệch) theo thứ tự trái→phải trên bảng gốc: {[(round(x, 3), round(y, 2)) for x, y in meas]}", flush=True)
        info = {"name": name, "desc": desc, "sheet_seed": seed, "sheet_prompt": sheet_prompt(desc), "split_ok": ok}
        if not a.skip_face:
            fseed = random.randint(1, 2**31)
            print(f"[{i}/{len(keys)}] {name}: vẽ cận mặt từ dáng trước, seed {fseed}", flush=True)
            draw_face(desc, fseed, d / "head_crop.png", d / "face.png")
            info.update({"face_seed": fseed, "face_prompt": face_prompt(desc)})
            print(f"  → {d / 'face.png'}", flush=True)
        (d / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Xong.", flush=True)


if __name__ == "__main__":
    main()
