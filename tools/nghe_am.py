"""Phân tích phần tiếng của một clip: phổ tần, độ lớn theo thời gian, và gắn nhãn âm thanh
bằng mô hình AST (AudioSet, 527 nhãn) theo từng đoạn 1 giây.

   python nghe_am.py CLIP.mp4 OUT_DIR [--top 6] [--no-ast]

Cần ffmpeg trên PATH; Python có numpy, scipy, soundfile, Pillow, torch, transformers.
Ghi OUT_DIR/pho.png (phổ tần + đường độ lớn) và in nhãn từng đoạn ra màn hình.
"""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw
from scipy import signal

args = sys.argv[1:]
top = 6
if "--top" in args:
    i = args.index("--top"); top = int(args[i + 1]); del args[i:i + 2]
use_ast = "--no-ast" not in args
args = [a for a in args if a != "--no-ast"]
clip, od = args
od = Path(od); od.mkdir(parents=True, exist_ok=True)
wav = od / "am.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
x, sr = sf.read(str(wav))
dur = len(x) / sr
print(f"Độ dài tiếng: {dur:.2f}s, đỉnh {np.abs(x).max():.3f}, RMS {np.sqrt((x ** 2).mean()):.4f}")

# Độ lớn theo khung 50 ms, và các xung ngắn (tiếng lách tách) = khung vọt lên so với trung vị lân cận.
hop = int(0.05 * sr)
rms = np.array([np.sqrt((x[i:i + hop] ** 2).mean() + 1e-12) for i in range(0, len(x) - hop, hop)])
db = 20 * np.log10(rms + 1e-9)
med = signal.medfilt(db, 9)
peaks = np.where(db - med > 6)[0]
print("Các xung ngắn (>6 dB so với nền), giây:", ", ".join(f"{p * 0.05:.2f}" for p in peaks) or "không có")
print("Độ lớn từng 0,5 s (dB):", " ".join(f"{db[i:i + 10].mean():.0f}" for i in range(0, len(db), 10)))

# Tính "tính nhạc": tỉ lệ năng lượng tập trung ở vài đỉnh tần số bền (nhạc/giọng hát) so với nhiễu.
f, t, S = signal.spectrogram(x, sr, nperseg=1024, noverlap=768)
Sdb = 10 * np.log10(S + 1e-12)
flat = np.exp(np.mean(np.log(S + 1e-12), axis=0)) / (np.mean(S, axis=0) + 1e-12)
print(f"Độ phẳng phổ trung bình (gần 1 = nhiễu/xì, gần 0 = có cao độ/nhạc): {flat.mean():.3f}")
band = lambda lo, hi: S[(f >= lo) & (f < hi)].sum()
tot = S.sum()
print("Phân bố năng lượng: <150Hz {:.0%}, 150-1k {:.0%}, 1k-4k {:.0%}, >4k {:.0%}".format(
    band(0, 150) / tot, band(150, 1000) / tot, band(1000, 4000) / tot, band(4000, 8001) / tot))

# Ảnh phổ: trục ngang thời gian, dọc tần số (0-8 kHz), kèm đường độ lớn bên dưới.
img = np.clip((Sdb - Sdb.max() + 80) / 80, 0, 1)[::-1]
im = Image.fromarray((img * 255).astype(np.uint8)).resize((1200, 400))
im = im.convert("RGB")
canvas = Image.new("RGB", (1200, 560), (15, 15, 15))
canvas.paste(im, (0, 0))
d = ImageDraw.Draw(canvas)
pts = [(i * 1200 / len(db), 550 - (v - db.min()) / (db.max() - db.min() + 1e-6) * 140) for i, v in enumerate(db)]
d.line(pts, fill=(255, 200, 0), width=2)
for s in range(int(dur) + 1):
    X = s * 1200 / dur
    d.line([(X, 0), (X, 560)], fill=(90, 90, 90))
    d.text((X + 3, 402), f"{s}s", fill=(200, 200, 200))
canvas.save(od / "pho.png")
print("Ảnh phổ:", od / "pho.png")

if use_ast:
    import torch
    from transformers import ASTFeatureExtractor, ASTForAudioClassification
    name = "MIT/ast-finetuned-audioset-10-10-0.4593"
    fe = ASTFeatureExtractor.from_pretrained(name)
    model = ASTForAudioClassification.from_pretrained(name).eval()
    labels = model.config.id2label

    def tag(seg):
        inp = fe(seg, sampling_rate=sr, return_tensors="pt")
        with torch.no_grad():
            p = torch.sigmoid(model(**inp).logits[0])
        idx = torch.argsort(p, descending=True)[:top]
        return ", ".join(f"{labels[int(k)]} {p[k]:.2f}" for k in idx)

    print("\nNhãn cả clip:", tag(x))
    step = sr
    for s in range(0, len(x), step):
        seg = x[s:s + step]
        if len(seg) < sr // 4:
            break
        print(f"  {s / sr:.0f}-{min(dur, s / sr + 1):.1f}s: {tag(seg)}")
