"""Hàm dùng chung: cấu hình, YouTube Data API v3 (chỉ cần API key), gọi Claude CLI."""
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
DATA = ROOT / "data"

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass


def secrets() -> dict:
    p = ROOT / "secrets.json"
    if not p.exists():
        raise SystemExit("Thiếu secrets.json: chép secrets.example.json thành secrets.json rồi điền youtube_api_key (xem README).")
    s = json.loads(p.read_text(encoding="utf-8"))
    k = s.get("youtube_api_key", "")
    if not k or k.startswith("DAN_"):
        raise SystemExit("secrets.json chưa có youtube_api_key.")
    return s


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def iso_seconds(s: str) -> int:
    """PT1H2M3S -> 3723."""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


class QuotaExceeded(Exception):
    pass


class YT:
    BASE = "https://www.googleapis.com/youtube/v3/"
    COST = {"search": 100}  # mọi lệnh đọc khác tốn 1 đơn vị; hạn mức mặc định 10.000/ngày

    def __init__(self):
        self.key = secrets()["youtube_api_key"]
        self.used = 0

    def get(self, ep: str, **params) -> dict:
        params = {k: v for k, v in params.items() if v is not None}
        params["key"] = self.key
        url = self.BASE + ep + "?" + urllib.parse.urlencode(params)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=30) as r:
                    self.used += self.COST.get(ep, 1)
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "replace")
                if "quotaExceeded" in body or "dailyLimitExceeded" in body:
                    raise QuotaExceeded("Hết hạn mức API hôm nay (reset lúc 14:00–15:00 giờ VN).")
                if e.code in (500, 502, 503) and attempt < 3:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise RuntimeError(f"YouTube API {ep} lỗi {e.code}: {body[:400]}")
            except urllib.error.URLError:
                if attempt < 3:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise
        raise RuntimeError("không gọi được YouTube API")

    def videos(self, ids: list) -> list:
        out = []
        for i in range(0, len(ids), 50):
            r = self.get("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50]), maxResults=50)
            out += r.get("items", [])
        return out

    def channel_subs(self, ids: list) -> dict:
        subs = {}
        ids = sorted(set(ids))
        for i in range(0, len(ids), 50):
            r = self.get("channels", part="statistics", id=",".join(ids[i:i + 50]), maxResults=50)
            for c in r.get("items", []):
                st = c.get("statistics", {})
                subs[c["id"]] = None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount", 0))
        return subs


def claude_exe() -> str:
    c = CFG["llm"].get("claude_exe") or ""
    if c and Path(c).exists():
        return c
    cands = sorted(Path.home().glob(".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude.exe"),
                   key=lambda p: p.stat().st_mtime)
    return str(cands[-1]) if cands else "claude"


def ask_claude(text: str) -> str:
    """Gửi prompt qua stdin (tránh giới hạn độ dài dòng lệnh Windows)."""
    r = subprocess.run([claude_exe(), "-p", "--model", CFG["llm"]["model"], "--output-format", "text"],
                       input=text, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT))
    if r.returncode != 0:
        raise SystemExit("Claude CLI lỗi: " + (r.stderr or r.stdout)[-800:])
    return r.stdout.strip()


def latest_trend_dir() -> Path:
    d = DATA / "trends"
    runs = sorted(p for p in d.glob("*") if (p / "summary.json").exists()) if d.exists() else []
    if not runs:
        raise SystemExit("Chưa có dữ liệu xu hướng: chạy python tools/01_trends.py trước.")
    return runs[-1]
