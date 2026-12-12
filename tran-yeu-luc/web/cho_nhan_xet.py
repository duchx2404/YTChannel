"""Bộ canh nền: hỏi GitHub ~75 giây/lần, có nhận xét mới chưa xử lý thì in ra rồi thoát.

    python -I -X utf8 tran-yeu-luc/web/cho_nhan_xet.py

Truy cập không đăng nhập được 60 lượt/giờ (đo thực tế: cả trả lời 304 cũng bị trừ),
nên nhịp 75 giây (~48 lượt/giờ). Chạy nền trong phiên Claude Code; khi thoát (có
nhận xét mới) Claude được đánh thức để sửa ngay, sửa xong chạy lại.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
KHO = "duchx2404/YTChannel"
TRANG_THAI = Path(__file__).resolve().parent / "nhan-xet-da-xu-ly.json"
URL = f"https://api.github.com/repos/{KHO}/issues?state=open&sort=created&direction=desc&per_page=30"
NHIP = 75  # truy cập không đăng nhập: 60 lượt/giờ, 304 vẫn bị trừ lượt (đo 2026-12-13)


def da_xu_ly() -> set:
    if TRANG_THAI.exists():
        return set(json.loads(TRANG_THAI.read_text(encoding="utf-8")).get("da_xu_ly", {}))
    return set()


def main() -> None:
    etag = None
    while True:
        req = urllib.request.Request(URL, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": "tran-yeu-luc-cho-nhan-xet"})
        if etag:
            req.add_header("If-None-Match", etag)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                etag = r.headers.get("ETag") or etag
                issues = json.load(r)
            xong = da_xu_ly()
            moi = [it for it in issues
                   if "pull_request" not in it
                   and "<!-- nhan-xet -->" in (it.get("body") or "")
                   and str(it["number"]) not in xong]
            if moi:
                for it in moi:
                    print(f"CO_NHAN_XET_MOI #{it['number']}: {it['title']}")
                sys.stdout.flush()
                return
        except urllib.error.HTTPError as e:
            if e.code == 304:
                pass
            elif e.code in (403, 429):
                reset = int(e.headers.get("X-RateLimit-Reset", "0") or 0)
                time.sleep(max(60, reset - int(time.time()) + 5) if reset else 120)
                continue
            else:
                time.sleep(60)
                continue
        except Exception:
            time.sleep(60)
            continue
        time.sleep(NHIP)


if __name__ == "__main__":
    main()
