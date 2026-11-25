"""Làm tiếng đèn tuýp chớp tắt khớp hình: đo độ sáng từng khung, tạo tiếng rè 100 Hz theo độ sáng
và tiếng lách tách ở mỗi lần bật/tắt/chập chờn, (tuỳ chọn) trộn thêm tiếng thở, rồi ghép vào video.

   python am_den.py CLIP.mp4 OUT.mp4 [--breath THO.wav] [--breath-gain 0.8] [--seed 3] [--wav OUT.wav]

Cần ffmpeg trên PATH; Python có numpy, scipy, soundfile. Hình giữ nguyên (copy), tiếng cũ của clip bị thay.
"""
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy import signal

args = sys.argv[1:]
opt = {"--breath": "", "--breath-gain": "0.8", "--seed": "3", "--wav": ""}
for k in list(opt):
    if k in args:
        i = args.index(k); opt[k] = args[i + 1]; del args[i:i + 2]
clip, out = args
rng = np.random.default_rng(int(opt["--seed"]))
SR = 48000

# 1) Độ sáng từng khung (ảnh thu nhỏ, xám).
W, H = 64, 36
probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                        "-of", "csv=p=0", clip], capture_output=True, text=True, check=True).stdout.strip()
num, den = (float(v) for v in probe.split("/"))
fps = num / den
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", clip, "-vf", f"scale={W}:{H},format=gray", "-f", "rawvideo", "-"],
                     capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32) / 255.0
b = fr.mean(axis=(1, 2))
n = len(b)
dur = n / fps
lvl = (b - b.min()) / (b.max() - b.min() + 1e-6)          # 0 = tắt, 1 = sáng nhất
print(f"{n} khung, {fps:.2f} fps, {dur:.2f}s; độ sáng min {b.min():.3f} max {b.max():.3f}")

t = np.arange(int(dur * SR)) / SR
env = np.interp(t, (np.arange(n) + 0.5) / fps, lvl)        # độ sáng theo mẫu âm thanh

# 2) Tiếng rè: 100 Hz + hài, hơi méo, cộng tiếng xì cao điều biến 100 Hz; to nhỏ theo độ sáng.
hum = (np.sin(2 * np.pi * 100 * t) + 0.5 * np.sin(2 * np.pi * 200 * t + 0.3) + 0.3 * np.sin(2 * np.pi * 300 * t + 1.1)
       + 0.15 * np.sin(2 * np.pi * 500 * t))
hum = np.tanh(1.6 * hum)
hiss = signal.sosfilt(signal.butter(4, [2500, 7000], "bandpass", fs=SR, output="sos"), rng.normal(0, 1, len(t)))
hiss *= 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 100 * t))
# Rè ráp của chấn lưu: nhiễu 80-600 Hz đập theo nhịp 100 Hz (bớt âm thuần để không nghe như nốt nhạc).
rasp = signal.sosfilt(signal.butter(2, [90, 400], "bandpass", fs=SR, output="sos"), rng.normal(0, 1, len(t)))
rasp *= np.abs(np.sin(2 * np.pi * 50 * t)) ** 6
rasp /= np.abs(rasp).max() + 1e-9
on = np.clip(env, 0, 1) ** 1.3
# Khi đèn chập chờn (mờ, chưa tắt hẳn): tiếng rè đứt quãng thất thường thay vì nhỏ dần đều.
gate_rate = int(SR / 45)
g = (rng.random(len(t) // gate_rate + 1) < 0.55).astype(float)
gate = np.repeat(g, gate_rate)[:len(t)]
gate = signal.sosfilt(signal.butter(1, 400, "lowpass", fs=SR, output="sos"), gate)
dim = (env > 0.04) & (env < 0.55)
on = np.where(dim, on * (0.25 + 0.75 * gate), on)
buzz = 0.09 * hum * on + 0.035 * rasp * on + 0.008 * hiss * on

# 3) Tiếng lách tách: xung ngắn băng rộng + tiếng "tách" cộng hưởng 2-4 kHz.
crk = np.zeros(len(t))
hp = signal.butter(2, 900, "highpass", fs=SR, output="sos")

def click(pos, amp, ring=False):
    L = int(SR * (0.012 if ring else 0.004))
    if pos < 0 or pos + L >= len(crk):
        return
    e = np.exp(-np.arange(L) / (SR * (0.0025 if ring else 0.0008)))
    s = rng.normal(0, 1, L) * e
    if ring:   # "tách" khô: nhiễu lọc dải 1,5-6 kHz, không có cao độ (tránh nghe như nhạc cụ)
        lo = rng.uniform(1500, 2500)
        s = signal.sosfilt(signal.butter(2, [lo, lo * 2.4], "bandpass", fs=SR, output="sos"), s) * 2.0
    crk[pos:pos + L] += amp * signal.sosfilt(hp, s)

d = np.abs(np.diff(lvl, prepend=lvl[0]))
events = 0
for k in range(n):
    c = int((k / fps) * SR)
    if d[k] > 0.12:                                          # bật/tắt rõ: một chùm 3-8 tiếng lách tách
        events += 1
        for _ in range(int(3 + 5 * min(1, d[k] * 2))):
            click(c + int(rng.normal(0, 0.03) * SR), rng.uniform(0.35, 0.9) * min(1, 0.4 + d[k]), ring=rng.random() < 0.35)
    elif 0.03 < d[k] <= 0.12 or 0.05 < lvl[k] < 0.6:        # chập chờn: tích tích lẻ tẻ
        if rng.random() < 0.35:
            click(c + int(rng.uniform(0, 1 / fps) * SR), rng.uniform(0.12, 0.35), ring=rng.random() < 0.2)
print(f"Số lần bật/tắt rõ: {events}")

mix = buzz + 0.6 * crk

# 4) Tiếng thở (tuỳ chọn): lặp cho đủ độ dài.
if opt["--breath"]:
    br, bsr = sf.read(opt["--breath"])
    if br.ndim > 1:
        br = br.mean(axis=1)
    if bsr != SR:
        br = signal.resample_poly(br, SR, bsr)
    br = np.tile(br, int(np.ceil(len(t) / len(br))))[:len(t)]
    br = br / (np.abs(br).max() + 1e-9)
    mix = mix + float(opt["--breath-gain"]) * 0.5 * br

# 5) Vang phòng nhỏ, chuẩn hoá -3 dB.
ir_len = int(0.18 * SR)
ir = rng.normal(0, 1, ir_len) * np.exp(-np.arange(ir_len) / (0.04 * SR))
ir[0] = 6.0
mix = signal.fftconvolve(mix, ir / np.abs(ir).sum() * 6)[:len(t)]
mix = mix / (np.abs(mix).max() + 1e-9) * 0.7
wav = opt["--wav"] or out.rsplit(".", 1)[0] + ".wav"
sf.write(wav, np.stack([mix, mix], axis=1), SR)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", clip, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
print("ok", out)
