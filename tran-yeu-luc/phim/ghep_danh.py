"""Ghép cảnh hành động theo bảng dựng (dung.md): cắt đoạn, quay chậm, khung chớp, rung máy, chỉnh màu, tiếng động.

    python -X utf8 tran-yeu-luc/phim/ghep_danh.py tran-yeu-luc/phim/thu-02
Cần clip ở D:/AI/film/tranyeuluc/phim/<thư mục>/dong/NNN.mp4 (dong.py clip). Ra: danh.mp4 cùng thư mục.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "vd"))
import dung  # noqa: E402

FPS = 25
MAU = ("eq=saturation=0.82:contrast=1.08:brightness=-0.02,"
       "colorbalance=bs=0.07:bm=0.03:rh=0.02,vignette=PI/4.5")


def doc_bang(p: Path):
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d{3})\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*(.*)$", line)
        if m:
            rows.append({"id": m.group(1), "tu": float(m.group(2)), "dai": float(m.group(3)),
                         "toc": float(m.group(4)), "hu": [x.strip() for x in m.group(5).split(",") if x.strip()]})
    return rows


def dung_shot(goc: Path, r, dst: Path):
    toc = r["toc"]
    out_dai = r["dai"] / toc
    f = [f"trim=start={r['tu']}:duration={r['dai']}", "setpts=PTS-STARTPTS"]
    if toc < 1:
        f += [f"setpts=PTS/{toc}", f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1"]
    else:
        f += [f"fps={FPS}"]
    f += ["scale=2040:1148:flags=lanczos"]
    if "shake" in r["hu"]:
        f += ["crop=1920:1080:x='60+sin(t*55)*26*exp(-t*2.5)':y='34+cos(t*47)*18*exp(-t*2.5)'"]
    else:
        f += ["crop=1920:1080"]
    f += [MAU, "setsar=1"]
    vf = ",".join(f)
    if "flash" in r["hu"]:
        # 2 khung âm bản trắng-đen (kiểu vệt mực) rồi chớp trắng mờ dần
        fc = (f"[0:v]{vf},split[a][b];[b]negate,hue=s=0,eq=contrast=2.2[n];"
              f"[a][n]overlay=enable='lt(t,0.08)',fade=t=in:st=0.08:d=0.18:color=white,format=yuv420p[v]")
    else:
        fc = f"[0:v]{vf},format=yuv420p[v]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(goc), "-filter_complex", fc, "-map", "[v]", "-an",
                    "-t", f"{out_dai:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-r", str(FPS), str(dst)],
                   check=True)
    return out_dai


def am_thanh(events, tong, dst: Path):
    """Tiếng mưa nền + tiếng động tổng hợp đặt theo mốc thời gian."""
    parts = [f"anoisesrc=color=pink:amplitude=0.55:sample_rate=48000:duration={tong:.2f},"
             f"highpass=f=500,lowpass=f=7000,volume=0.22[mua]"]
    labels = ["[mua]"]
    for k, (t, kieu) in enumerate(events):
        ms = int(t * 1000)
        if kieu == "thump":
            s = (f"sine=f=48:d=0.9:sample_rate=48000,volume=2.2,afade=t=out:st=0:d=0.9[s{k}a];"
                 f"anoisesrc=color=brown:d=0.35:sample_rate=48000,lowpass=f=900,volume=1.4,afade=t=out:st=0:d=0.35[s{k}b];"
                 f"[s{k}a][s{k}b]amix=2:normalize=0,adelay={ms}|{ms}[e{k}]")
        elif kieu == "whoosh":
            s = (f"anoisesrc=color=white:d=0.5:sample_rate=48000,bandpass=f=1400:w=900,volume=0.9,"
                 f"afade=t=in:st=0:d=0.25,afade=t=out:st=0.25:d=0.25,adelay={ms}|{ms}[e{k}]")
        elif kieu == "roar":
            s = (f"anoisesrc=color=brown:d=1.8:sample_rate=48000,lowpass=f=420,tremolo=f=14:d=0.8,volume=2.5,"
                 f"afade=t=in:st=0:d=0.15,afade=t=out:st=1.1:d=0.7,adelay={ms}|{ms}[e{k}]")
        else:
            continue
        parts.append(s)
        labels.append(f"[e{k}]")
    fc = ";".join(parts) + ";" + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0,alimiter=limit=0.9," \
         "aresample=48000,aformat=channel_layouts=stereo[a]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-filter_complex", fc, "-map", "[a]", "-t", f"{tong:.2f}",
                    "-c:a", "pcm_s16le", str(dst)], check=True)


def main(tap):
    src, out = dung.dirs(tap)
    rows = doc_bang(src / "dung.md")
    t, clips, events = 0.0, [], []
    for r in rows:
        goc = out / "dong" / f"{r['id']}.mp4"
        if not goc.exists():
            sys.exit(f"Thiếu clip {r['id']}")
        dst = out / "dong" / f"danh_{r['id']}.mp4"
        d = dung_shot(goc, r, dst)
        for h in r["hu"]:
            if h in ("thump", "whoosh", "roar"):
                events.append((t + (0.05 if h != "whoosh" else 0.0), h))
        clips.append(dst)
        t += d
        print(f"  shot {r['id']}: {d:.2f} giây", flush=True)
    lst = out / "dong" / "danh_list.txt"
    lst.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
    am = out / "danh_am.wav"
    am_thanh(events, t, am)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(am),
                    "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
                    str(out / "danh.mp4")], check=True)
    print(f"Xong: {out / 'danh.mp4'} ({t:.1f} giây)")


if __name__ == "__main__":
    main(sys.argv[1])
