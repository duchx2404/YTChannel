"""Dựng phim chuyển động cho Trấn Yêu Lục (thay bước lia ảnh tĩnh của tools/vd/dung.py).

    python -X utf8 tran-yeu-luc/phim/dong.py clip <thư mục thử>     # ảnh -> clip Wan 2.2 TI2V 5B (+FastWan)
    python -X utf8 tran-yeu-luc/phim/dong.py ghep <thư mục thử>     # clip + lời + phụ đề -> final.mp4

Đầu vào trong thư mục (vd tran-yeu-luc/phim/thu-01): truyen.md, phan-canh.md (dùng chung với dung.py),
chuyen-dong.md ("NNN | mô tả chuyển động", dòng "style:" dùng chung).
Đọc lời và vẽ ảnh vẫn dùng dung.py doc / ve. Đầu ra: D:/AI/film/tranyeuluc/phim/<thư mục>/dong/NNN.mp4, final.mp4.
"""
import json
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "vd"))
import dung  # noqa: E402

COMFY = dung.COMFY
import os
W, H, FPS_WAN = 1280, 704, 24
# Chỉnh được qua biến môi trường: DONG_LEN (số khung, 4n+1), DONG_STEPS, DONG_LORA (độ mạnh FastWan)
LEN = int(os.environ.get("DONG_LEN", "121"))
STEPS, SHIFT = int(os.environ.get("DONG_STEPS", "6")), 8.0
LORA = float(os.environ.get("DONG_LORA", "1.0"))
NEG = ("static, still image, frozen, slideshow, blurry, low quality, distorted face, deformed hands, "
       "extra limbs, flicker, text, subtitles, watermark, logo")


def doc_chuyen_dong(path: Path):
    style, m = "", {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("style:"):
            style = line[6:].strip()
            continue
        r = re.match(r"^(\d{3})\s*\|\s*(.+)$", line)
        if r:
            m[r.group(1)] = r.group(2).strip()
    return {k: v + (", " + style if style else "") for k, v in m.items()}


def tai_anh_len(png: Path) -> str:
    """Cắt/thu ảnh về đúng tỉ lệ khung Wan rồi tải vào thư mục input của ComfyUI."""
    tmp = png.with_name(png.stem + f"_{W}x{H}.png")
    if not tmp.exists():
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(png), "-vf",
                        f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", str(tmp)], check=True)
    ranh = uuid.uuid4().hex
    body = (f"--{ranh}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{tmp.name}\"\r\n"
            f"Content-Type: image/png\r\n\r\n").encode() + tmp.read_bytes() + \
           (f"\r\n--{ranh}\r\nContent-Disposition: form-data; name=\"subfolder\"\r\n\r\ntranyeuluc"
            f"\r\n--{ranh}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{ranh}--\r\n").encode()
    req = urllib.request.Request(COMFY + "/upload/image", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={ranh}"})
    kq = json.loads(urllib.request.urlopen(req).read())
    return f"{kq['subfolder']}/{kq['name']}" if kq.get("subfolder") else kq["name"]


def graph(anh, prompt, seed, prefix):
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "wan2.2_ti2v_5B_fp16.safetensors", "weight_dtype": "fp8_e4m3fn"}},
        "2": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "strength_model": LORA,
              "lora_name": "Wan2_2_5B_FastWanFullAttn_lora_rank_128_bf16.safetensors"}},
        "3": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["2", 0], "shift": SHIFT}},
        "4": {"class_type": "CLIPLoader", "inputs": {"clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "type": "wan", "device": "default"}},
        "5": {"class_type": "VAELoader", "inputs": {"vae_name": "wan2.2_vae.safetensors"}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 0]}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["4", 0]}},
        "8": {"class_type": "LoadImage", "inputs": {"image": anh}},
        "9": {"class_type": "Wan22ImageToVideoLatent", "inputs": {"vae": ["5", 0], "width": W, "height": H,
              "length": LEN, "batch_size": 1, "start_image": ["8", 0]}},
        "10": {"class_type": "KSampler", "inputs": {"model": ["3", 0], "seed": seed, "steps": STEPS, "cfg": 1.0,
               "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0,
               "positive": ["6", 0], "negative": ["7", 0], "latent_image": ["9", 0]}},
        # Giải mã từng mảnh: VAEDecode thường làm ComfyUI sập vì hết bộ nhớ (121 khung 1280x704, máy 12 GB VRAM/16 GB RAM)
        "11": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["10", 0], "vae": ["5", 0], "tile_size": 512,
               "overlap": 64, "temporal_size": 32, "temporal_overlap": 4}},
        "12": {"class_type": "CreateVideo", "inputs": {"images": ["11", 0], "fps": float(FPS_WAN)}},
        "13": {"class_type": "SaveVideo", "inputs": {"video": ["12", 0], "filename_prefix": prefix, "format": "auto"}},
    }


def chay_mot(anh, prompt, seed, dst: Path):
    body = json.dumps({"prompt": graph(anh, prompt, seed, "tranyeuluc/dong")}).encode()
    req = urllib.request.Request(COMFY + "/prompt", data=body, headers={"Content-Type": "application/json"})
    pid = json.loads(urllib.request.urlopen(req).read())["prompt_id"]
    while True:
        time.sleep(3)
        hist = json.loads(urllib.request.urlopen(f"{COMFY}/history/{pid}").read())
        if pid not in hist:
            continue
        st = hist[pid].get("status", {})
        if st.get("status_str") == "error":
            raise RuntimeError(json.dumps(st)[:800])
        out = hist[pid]["outputs"].get("13", {})
        files = out.get("images") or out.get("videos") or out.get("gifs") or []
        if files:
            f = files[0]
            q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f["subfolder"], "type": f["type"]})
            dst.write_bytes(urllib.request.urlopen(f"{COMFY}/view?{q}").read())
            return
        if st.get("completed"):
            raise RuntimeError("Xong mà không thấy file video: " + json.dumps(out)[:400])


def cmd_clip(tap, chi=None):
    src, out = dung.dirs(tap)
    (out / "dong").mkdir(exist_ok=True)
    shots, _ = dung.doc_phan_canh(src / "phan-canh.md")
    cd = doc_chuyen_dong(src / "chuyen-dong.md")
    todo = [s for s in shots if (chi is None or s["id"] in chi) and not (out / "dong" / f"{s['id']}.mp4").exists()]
    print(f"Dựng {len(todo)}/{len(shots)} clip Wan 2.2 TI2V 5B, {W}x{H}, {LEN} khung, {STEPS} bước", flush=True)
    if not todo:
        return
    proc = dung.cho_may_ranh()
    proc = dung.comfy_up()
    t0 = time.time()
    try:
        for k, s in enumerate(todo, 1):
            if dung.dang_choi_game():
                proc = dung.cho_may_ranh(proc)
                proc = dung.comfy_up() or proc
            png = out / "anh" / f"{s['id']}.png"
            if not png.exists():
                sys.exit(f"Thiếu ảnh cảnh {s['id']}: chạy dung.py ve trước")
            anh = tai_anh_len(png)
            chay_mot(anh, cd.get(s["id"], "subtle natural motion"), dung.seed_of(f"{tap}|dong|{s['id']}"),
                     out / "dong" / f"{s['id']}.mp4")
            el = time.time() - t0
            print(f"  clip {s['id']} xong ({k}/{len(todo)}), {el/60:.1f} phút, còn ~{el/k*(len(todo)-k)/60:.1f} phút", flush=True)
    finally:
        if proc:
            proc.terminate()
            print("Đã tắt ComfyUI.")


def do_dai(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def cmd_ghep(tap):
    src, out = dung.dirs(tap)
    blocks, seq, cues, para_start, total = dung.dong_thoi_gian(src, out)
    shots, meta = dung.doc_phan_canh(src / "phan-canh.md")
    tl = dung.khop_canh(blocks, shots, para_start)
    tl[0] = (tl[0][0], 0.0)
    breaks_at = sorted(para_start[bi] for bi in range(len(blocks))
                       if bi in para_start and bi > 0 and blocks[bi - 1]["kind"] == "break")
    fps = dung.FPS
    clips = []
    print(f"Tổng {total:.1f} giây, {len(tl)} cảnh.", flush=True)
    for k, (s, st) in enumerate(tl):
        en = tl[k + 1][1] if k + 1 < len(tl) else total
        dur = en - st
        goc = out / "dong" / f"{s['id']}.mp4"
        if not goc.exists():
            sys.exit(f"Thiếu clip cảnh {s['id']}: chạy dong.py clip trước")
        gd = do_dai(goc)
        cham = min(max(dur / gd, 1.0), 1.6)          # kéo chậm tối đa 1,6 lần
        fade = []
        if k == 0 or any(abs(st - b) < 0.05 for b in breaks_at):
            fade.append("fade=t=in:st=0:d=0.6")
        if k + 1 == len(tl) or any(abs(en - b) < 0.05 for b in breaks_at):
            fade.append(f"fade=t=out:st={max(0, dur - 0.8):.2f}:d=0.7")
        # clip + clip chạy ngược (đi rồi về) nếu vẫn thiếu thời lượng sau khi kéo chậm
        fc = (f"[0:v]setpts={cham:.4f}*PTS,fps={fps},split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1[c];"
              f"[c]loop=loop=-1:size=32767,trim=duration={dur:.3f},setpts=PTS-STARTPTS,"
              f"scale=1920:1080:flags=lanczos,setsar=1" + ("," + ",".join(fade) if fade else "") + ",format=yuv420p[v]")
        clip = out / "dong" / f"ghep_{s['id']}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(goc), "-filter_complex", fc, "-map", "[v]", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-r", str(fps), str(clip)],
                       check=True, creationflags=dung.THAP)
        clips.append(clip)
    lst = out / "dong" / "list.txt"
    lst.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
    narr = out / "loi.wav"
    dung.noi_wav(seq, narr)
    dung.ghi_srt(cues, out / "final.srt", max_len=84)
    af = (f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=1.0[v];"
          f"anoisesrc=color=pink:amplitude=0.4:sample_rate=48000:duration={total:.2f},lowpass=f=2400,highpass=f=300,volume=0.05,"
          f"aformat=channel_layouts=stereo[n];"
          f"[v][n]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]")
    style = ("FontName=Segoe UI Semibold,FontSize=16,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
             "BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=24")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(narr),
                    "-filter_complex", af + f";[0:v]subtitles=final.srt:force_style='{style}'[vv]",
                    "-map", "[vv]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", "final.mp4"],
                   check=True, cwd=str(out), creationflags=dung.THAP)
    print(f"Xong: {out / 'final.mp4'} ({total:.1f} giây)")


if __name__ == "__main__":
    cmd, tap = sys.argv[1], sys.argv[2]
    if cmd == "clip":
        cmd_clip(tap, set(sys.argv[3:]) or None)
    elif cmd == "ghep":
        cmd_ghep(tap)
    else:
        sys.exit(__doc__)
