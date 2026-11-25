"""Dựng thử vài cảnh kịch bản Sơn Hải Đồ Lục bằng pipeline AIFilm (Flux dev → Wan 2.2 5B) qua ComfyUI.

   python -I -X utf8 tools/render_thu.py kf  [--only 001,002]   # vẽ khung hình
   python -I -X utf8 tools/render_thu.py vid [--only 001]       # khung đã chọn → clip

Prompt lấy từ series/kich-ban/vu-01/prompt-thu-001-003.md (chép vào SHOTS bên dưới).
Kết quả: D:/AI/film/sonhai_thu/{keyframes,clips}. Mỗi lần chạy là seed mới.
"""
import argparse, importlib.util, random, shutil, sys
from pathlib import Path

AIFILM_TOOLS = Path(r"E:\Project\AIFilm\tools")
sys.path.insert(0, str(AIFILM_TOOLS))
import comfy_client as cc  # noqa: E402
from common import CONFIG  # noqa: E402


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, AIFILM_TOOLS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


KF = _load("kf_mod", "02_keyframes.py")
VID = _load("vid_mod", "03_video.py")

OUT = Path(r"D:\AI\film\sonhai_thu")
STYLE = ("Hyper-detailed semi-realistic digital painting in the style of top-tier Chinese game splash art and high-end donghua "
         "key visuals: idealized beautiful faces with smooth luminous skin, bright expressive eyes and sharp refined features, "
         "rich dense environment detail with many small objects, warm golden lantern-like light with soft glow and gentle bloom, "
         "deep warm shadows, cinematic composition, 16:9, not flat anime, not cel shading, not photograph. Plain walls with no "
         "writing, no letters, no signs, no posters with text")
NEG = ("text, watermark, subtitles, Chinese characters, logo, extra limbs, extra fingers, deformed hands, cartoon, anime, "
       "3d render, blurry, camera shake")
STATIC = "Static camera, no camera movement. Fixed camera locked on a tripod, no shake."

SHOTS = {
    "001": {
        "image": ("Medium wide shot from eye level of a small trashed tattoo parlor: a long fluorescent tube light fixture that was "
                  "mounted flush on the low ceiling has been torn loose at one end; its upper end is still attached to the ceiling and "
                  "the tube slants down diagonally, its lower end resting on the floor among broken glass, hanging from its exposed "
                  "electric cable, glowing and flickering; this single tube is the only light in the room, no other lamp on the ceiling. "
                  "Around it the furniture is wrecked after a fight: a red leatherette reclining tattoo chair knocked over on its side, "
                  "a small wooden work table overturned with a tattoo machine and its coiled cord spilled on the floor, two metal "
                  "stools tipped over, a glass display cabinet with its glass smashed, ink bottles rolling on the concrete floor, inside a wrecked small 1990s tattoo parlor in an old Chinese city "
                  "at night: below it, glass shards and overturned ink bottles glitter on the dry bare concrete floor, no people. " + STYLE),
        "motion": ("The old fluorescent tube hanging diagonally, its upper end still fixed to the ceiling and its lower end held up by "
                   "a black electrical cable from the torn ceiling, flickers like a dying tube: it goes dark, buzzes, stutters on with a "
                   "dim greenish-white light, dims, sputters, goes dark again and flashes back on, plunging the wrecked tattoo parlor in "
                   "and out of darkness; the tube and its cable sway very slightly; the torn red tattoo bed, the torn red reclining chair, "
                   "the cabinets and the debris on the floor stay completely still. " + STATIC),
        "neg": "",
    },
    "002a": {
        "image": ("Extreme close-up of a strong young man's hand clamped tightly around a gaunt man's throat, the strong hand entering "
                  "from the left edge of the frame; the gaunt man's own thin bare forearm is raised in the right half of the frame, his "
                  "fingers clawing at the strong wrist; on that thin forearm is a dark ink tattoo of a hook-beaked bird of prey with a "
                  "single sharp horn on top of its head, a thin line of blood running from the tattooed bird's eye. Inside a wrecked small "
                  "1990s tattoo parlor in an old Chinese city at night, background dark and blurred. " + STYLE),
        "motion": ("The gaunt man's fingers scratch and claw at the strong wrist; the strong hand stays perfectly still, squeezing; "
                   "blood slowly runs from the tattooed bird's eye; the light flickers. " + STATIC),
        "neg": "",
    },
    "002b": {
        "image": ("Low-angle shot at floor level: a man's two feet in worn leather shoes dangle and kick in the air about thirty "
                  "centimeters above a bare concrete floor covered with broken glass shards and overturned ink bottles; only the legs "
                  "from the knees down are visible, dark trousers; inside a wrecked small 1990s tattoo parlor in an old Chinese city at "
                  "night, a flickering fluorescent light above. " + STYLE),
        "motion": ("The dangling feet kick wildly in the air above the glass-covered floor, one shoe slips off and falls onto the glass; "
                   "the light flickers. " + STATIC),
        "neg": "",
    },
    "003": {
        # Mặt vẽ bình thường; hiệu ứng "mặt bị xoá" làm ở hậu kỳ (Flux cfg 1 bỏ qua negative).
        "image": ("Close-up portrait of an extremely handsome 18-year-old East Asian young man with a very short military buzz cut, a "
                  "straight nose, a clean jawline and bright eyes, shirtless with broad shoulders; his skin is completely clean and "
                  "unmarked, no tattoos anywhere, no ink, no necklace, no jewelry; sweat on his skin, staring blankly straight into the "
                  "camera with an empty expressionless face. Inside a small wrecked shop in an old Chinese city at night, the background "
                  "dark and blurred, harsh flickering light from directly above casting deep shadows under his brows. No other people. "
                  + STYLE + ", unsettling atmosphere"),
        "motion": ("The young man stands completely still and does not blink; his chest rises slowly with breath; the flickering "
                   "light pulses across his face. " + STATIC),
        "neg": "",
    },
}


def hq(wf: dict) -> dict:
    """Chất ảnh cao: Flux dev fp8 bản đầy đủ thay Q6, 30 bước, phóng 4× bằng RealESRGAN rồi thu về 2× (2560×1440)."""
    wf["1"] = {"class_type": "UNETLoader", "inputs": {"unet_name": "flux1-dev-fp8-e4m3fn.safetensors", "weight_dtype": "fp8_e4m3fn"}}
    wf["6"]["inputs"]["steps"] = 30
    wf["90"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": "RealESRGAN_x4plus.pth"}}
    wf["91"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["90", 0], "image": ["8", 0]}}
    wf["92"] = {"class_type": "ImageScaleBy", "inputs": {"image": ["91", 0], "upscale_method": "lanczos", "scale_by": 0.5}}
    wf["9"]["inputs"]["images"] = ["92", 0]
    return wf


def img2img(sid: str, src: Path, denoise: float, count: int, prompt: str = ""):
    """Vẽ đè lên một khung có sẵn (giữ bố cục), thêm chi tiết theo prompt SHOTS[sid]["image"]
    (hoặc STYLE + prompt riêng nếu truyền vào); chất cao + phóng 2×."""
    K = CONFIG["keyframe"]
    w, h = int(K.get("width", 1280)), int(K.get("height", 720))
    d = OUT / "keyframes"; d.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        seed = random.randint(1, 2**31)
        print(f"[{i + 1}/{count}] Vẽ đè cảnh {sid} từ {src.name}, denoise {denoise}, seed {seed}", flush=True)
        text = (STYLE + ". " + prompt) if prompt else SHOTS[sid]["image"]
        wf = hq(KF.build(text, seed, w, h, faces=[]))
        wf["80"] = {"class_type": "LoadImage", "inputs": {"image": cc.upload_input(src)}}
        wf["81"] = {"class_type": "ImageScale", "inputs": {"image": ["80", 0], "upscale_method": "lanczos", "width": w, "height": h, "crop": "center"}}
        wf["82"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["81", 0], "vae": ["3", 0]}}
        wf["6"]["inputs"]["latent_image"] = ["82", 0]
        wf["6"]["inputs"]["denoise"] = denoise
        wf["9"]["inputs"]["filename_prefix"] = f"aifilm/sonhai_{sid}_i2i"
        files = cc.run(wf, label=f"vẽ đè {sid}")
        img = [f for f in files if f.suffix.lower() == ".png"][-1]
        dst = d / f"{sid}_i2i_{seed}.png"
        shutil.move(str(img), str(dst))
        print(f"  → {dst}", flush=True)


def inpaint(sid: str, src: Path, mask: Path, prompt: str, count: int, denoise: float = 1.0):
    """Vẽ lại đúng vùng trắng của mặt nạ, phần còn lại giữ nguyên từng pixel của ảnh gốc (dán đè lại sau khi phóng)."""
    K = CONFIG["keyframe"]
    w, h = int(K.get("width", 1280)), int(K.get("height", 720))
    d = OUT / "keyframes"
    for i in range(count):
        seed = random.randint(1, 2**31)
        print(f"[{i + 1}/{count}] Tô lại vùng mặt nạ cảnh {sid} từ {src.name}, seed {seed}", flush=True)
        wf = hq(KF.build(STYLE + ". " + prompt, seed, w, h, faces=[]))
        wf["80"] = {"class_type": "LoadImage", "inputs": {"image": cc.upload_input(src)}}
        wf["81"] = {"class_type": "ImageScale", "inputs": {"image": ["80", 0], "upscale_method": "lanczos", "width": w, "height": h, "crop": "center"}}
        wf["82"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["81", 0], "vae": ["3", 0]}}
        wf["83"] = {"class_type": "LoadImage", "inputs": {"image": cc.upload_input(mask)}}
        wf["84"] = {"class_type": "ImageToMask", "inputs": {"image": ["83", 0], "channel": "red"}}
        wf["85"] = {"class_type": "SetLatentNoiseMask", "inputs": {"samples": ["82", 0], "mask": ["84", 0]}}
        wf["6"]["inputs"]["latent_image"] = ["85", 0]
        wf["6"]["inputs"]["denoise"] = denoise
        # Dán vùng mới lên ảnh gốc cỡ lớn để chỗ không sửa không bị giảm chất lượng.
        wf["86"] = {"class_type": "GetImageSize", "inputs": {"image": ["80", 0]}}
        wf["87"] = {"class_type": "ImageScale", "inputs": {"image": ["92", 0], "upscale_method": "lanczos", "width": ["86", 0], "height": ["86", 1], "crop": "disabled"}}
        wf["88"] = {"class_type": "ImageScale", "inputs": {"image": ["83", 0], "upscale_method": "bilinear", "width": ["86", 0], "height": ["86", 1], "crop": "disabled"}}
        wf["89"] = {"class_type": "ImageToMask", "inputs": {"image": ["88", 0], "channel": "red"}}
        wf["93"] = {"class_type": "ImageCompositeMasked", "inputs": {"destination": ["80", 0], "source": ["87", 0], "x": 0, "y": 0, "resize_source": False, "mask": ["89", 0]}}
        wf["9"]["inputs"]["images"] = ["93", 0]
        wf["9"]["inputs"]["filename_prefix"] = f"aifilm/sonhai_{sid}_inp"
        files = cc.run(wf, label=f"tô lại {sid}")
        img = [f for f in files if f.suffix.lower() == ".png"][-1]
        dst = d / f"{sid}_inp_{seed}.png"
        shutil.move(str(img), str(dst))
        print(f"  → {dst}", flush=True)


def keyframes(ids, high=False, lora=None):
    K = CONFIG["keyframe"]
    w, h = int(K.get("width", 1280)), int(K.get("height", 720))
    d = OUT / "keyframes"; d.mkdir(parents=True, exist_ok=True)
    extra = []
    if lora:   # "ten.safetensors:0.6"
        name, _, s = lora.partition(":")
        extra = [{"name": name, "strength": float(s or 0.6)}]
    for i, sid in enumerate(ids, 1):
        seed = random.randint(1, 2**31)
        print(f"[{i}/{len(ids)}] Vẽ khung cảnh {sid}{' (chất cao)' if high else ''}{' + ' + lora if lora else ''}, seed {seed}", flush=True)
        # Phong cách đặt ĐẦU prompt: Flux coi trọng phần đầu, để cuối thì vẫn ra ảnh chụp.
        wf = KF.build(STYLE + ". " + SHOTS[sid]["image"], seed, w, h, faces=[], extra=extra)
        if high:
            wf = hq(wf)
        wf["9"]["inputs"]["filename_prefix"] = f"aifilm/sonhai_{sid}"
        files = cc.run(wf, label=f"khung {sid}")
        img = [f for f in files if f.suffix.lower() == ".png"][-1]
        dst = d / f"{sid}_{'hq_' if high else ''}{seed}.png"
        shutil.move(str(img), str(dst))
        print(f"  → {dst}", flush=True)


def videos(ids):
    V = CONFIG["video"]
    w, h, fps = int(V["width"]), int(V["height"]), int(V["fps"])
    kdir = OUT / "keyframes"; cdir = OUT / "clips"; cdir.mkdir(parents=True, exist_ok=True)
    for i, sid in enumerate(ids, 1):
        chosen = kdir / f"{sid}.png"
        if not chosen.exists():
            print(f"[{i}/{len(ids)}] Cảnh {sid}: chưa có khung đã chọn ({chosen.name}), bỏ qua", flush=True)
            continue
        seed = random.randint(1, 2**31)
        neg = NEG + (", " + SHOTS[sid]["neg"] if SHOTS[sid]["neg"] else "")
        print(f"[{i}/{len(ids)}] Dựng clip cảnh {sid}: {w}x{h}, 121 khung, seed {seed}", flush=True)
        wf = VID.build(cc.upload_input(chosen), SHOTS[sid]["motion"], neg, seed, w, h, 121, fps, f"aifilm/sonhai_{sid}")
        files = cc.run(wf, label=f"clip {sid}")
        vid = [f for f in files if f.suffix.lower() in (".mp4", ".webm", ".mkv")][-1]
        dst = cdir / f"{sid}_{seed}.mp4"
        shutil.move(str(vid), str(dst))
        print(f"  → {dst}", flush=True)


H3_SOUND = {
    # Kịch bản: "Âm: Tiếng đèn lách tách, tiếng thở dồn. Không nhạc."
    "001": ("Sound: sharp dry electrical crackling and ticking clicks from the dying fluorescent tube every time it flickers on and off, "
            "and close heavy rapid panting breaths of an unseen man off screen, gasping in and out. No music, no speech, no roar."),
    "002b": "Sound: shoes scraping the air, glass crunching, a shoe dropping onto broken glass, choking gasps off screen, no music.",
    "003": "Sound: heavy slow breathing, the hum of a fluorescent tube, no music, no voices.",
}


def h3_build(img: str, prompt: str, seed: int, w: int, h: int, length: int, steps: int, prefix: str) -> dict:
    """MiniMax H3 ảnh → video (kèm tiếng) theo workflow mẫu của ComfyUI, bản INT4 cộng đồng + LoRA turbo 8 bước."""
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_fl2va_pruned_int4_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors", "strength_model": 1.0}},
        "3": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_int4_convrot.safetensors", "type": "minimax", "device": "default"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "5": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "6": {"class_type": "LoadImage", "inputs": {"image": img}},
        "7": {"class_type": "ImageScale", "inputs": {"image": ["6", 0], "upscale_method": "lanczos", "width": w, "height": h, "crop": "center"}},
        "8": {"class_type": "MiniMaxH3ImageToVideo", "inputs": {"clip": ["3", 0], "vae": ["4", 0], "prompt": prompt, "width": w, "height": h, "length": length, "first_frame": ["7", 0]}},
        "9": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "10": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "res_multistep"}},
        "11": {"class_type": "BasicScheduler", "inputs": {"model": ["2", 0], "scheduler": "simple", "steps": steps, "denoise": 1.0}},
        "12": {"class_type": "BasicGuider", "inputs": {"model": ["2", 0], "conditioning": ["8", 0]}},
        "13": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["9", 0], "guider": ["12", 0], "sampler": ["10", 0], "sigmas": ["11", 0], "latent_image": ["8", 1]}},
        "14": {"class_type": "VAEDecode", "inputs": {"samples": ["13", 0], "vae": ["4", 0]}},
        "15": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["13", 0], "vae": ["5", 0]}},
        "16": {"class_type": "CreateVideo", "inputs": {"images": ["14", 0], "audio": ["15", 0], "fps": 24}},
        "17": {"class_type": "SaveVideo", "inputs": {"video": ["16", 0], "filename_prefix": prefix, "format": "auto", "codec": "auto"}},
    }


def h3_frames(seconds: float) -> int:
    """Lưới khung của H3: 17k+5 ở 24 fps (giống ComfyMathExpression trong workflow mẫu)."""
    n = max(5, round(seconds * 24))
    return n + (5 - n % 17) % 17


def videos_h3(ids, seconds: float, w: int, h: int):
    kdir = OUT / "keyframes"; cdir = OUT / "clips_h3"; cdir.mkdir(parents=True, exist_ok=True)
    length = h3_frames(seconds)
    for i, sid in enumerate(ids, 1):
        chosen = kdir / f"{sid}.png"
        if not chosen.exists():
            print(f"[{i}/{len(ids)}] Cảnh {sid}: chưa có khung đã chọn ({chosen.name}), bỏ qua", flush=True)
            continue
        seed = random.randint(1, 2**31)
        prompt = SHOTS[sid]["motion"] + " " + H3_SOUND.get(sid, "")
        print(f"[{i}/{len(ids)}] MiniMax H3 cảnh {sid}: {w}x{h}, {length} khung ({length / 24:.1f}s), 8 bước, seed {seed}", flush=True)
        wf = h3_build(cc.upload_input(chosen), prompt, seed, w, h, length, 8, f"aifilm/sonhai_h3_{sid}")
        files = cc.run(wf, label=f"H3 {sid}")
        vid = [f for f in files if f.suffix.lower() in (".mp4", ".webm", ".mkv")][-1]
        dst = cdir / f"{sid}_{w}x{h}_{seed}{vid.suffix}"
        shutil.move(str(vid), str(dst))
        print(f"  → {dst}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["kf", "vid", "h3", "i2i", "inp"])
    ap.add_argument("--mask", help="inp: ảnh mặt nạ (trắng = vùng vẽ lại), tên trong keyframes/")
    ap.add_argument("--prompt", help="inp: mô tả vùng vẽ lại (EN); i2i: prompt riêng thay SHOTS (EN)")
    ap.add_argument("--lora", help="kf: thêm LoRA phong cách, vd Flux-Dev-Real-Anime-LoRA.safetensors:0.6")
    ap.add_argument("--src", help="i2i: ảnh nguồn (tên file trong keyframes/ hoặc đường dẫn đầy đủ)")
    ap.add_argument("--denoise", type=float, default=0.6, help="i2i: mức vẽ lại (0..1)")
    ap.add_argument("--count", type=int, default=2, help="i2i: số phương án")
    ap.add_argument("--sec", type=float, default=2.0, help="h3: độ dài clip (giây)")
    ap.add_argument("--size", default="864x480", help="h3: cỡ khung, vd 864x480 hoặc 1344x768")
    ap.add_argument("--only")
    ap.add_argument("--hq", action="store_true", help="chất ảnh cao (Flux fp8 đầy đủ, 30 bước, phóng 2×)")
    a = ap.parse_args()
    ids = a.only.split(",") if a.only else list(SHOTS)
    cc.require_alive()
    if a.stage == "kf":
        keyframes(ids, a.hq, a.lora)
    elif a.stage == "i2i":
        src = Path(a.src) if Path(a.src).is_absolute() else OUT / "keyframes" / a.src
        img2img(ids[0], src, a.denoise, a.count, a.prompt or "")
    elif a.stage == "inp":
        src = Path(a.src) if Path(a.src).is_absolute() else OUT / "keyframes" / a.src
        mask = Path(a.mask) if Path(a.mask).is_absolute() else OUT / "keyframes" / a.mask
        inpaint(ids[0], src, mask, a.prompt, a.count, a.denoise if a.denoise != 0.6 else 1.0)
    elif a.stage == "h3":
        w, h = (int(x) for x in a.size.lower().split("x"))
        videos_h3(ids, a.sec, w, h)
    else:
        videos(ids)


if __name__ == "__main__":
    main()
