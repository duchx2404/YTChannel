"""Kéo nhận xét (GitHub Issues có dấu <!-- nhan-xet -->) chưa xử lý về.

    python -I -X utf8 tran-yeu-luc/web/lay_nhan_xet.py              # in nhận xét mới (JSON), không có thì in "KHONG_CO_MOI"
    python -I -X utf8 tran-yeu-luc/web/lay_nhan_xet.py --da-xu-ly 3 "Đã sửa đoạn 37"   # đánh dấu issue #3 đã xử lý

Kho công khai nên đọc Issues không cần đăng nhập. Danh sách đã xử lý lưu ở
tran-yeu-luc/web/nhan-xet-da-xu-ly.json (commit cùng bản sửa).
"""
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
KHO = "duchx2404/YTChannel"
TRANG_THAI = Path(__file__).resolve().parent / "nhan-xet-da-xu-ly.json"


def doc_trang_thai() -> dict:
    if TRANG_THAI.exists():
        return json.loads(TRANG_THAI.read_text(encoding="utf-8"))
    return {"da_xu_ly": {}}


def ghi_trang_thai(d: dict) -> None:
    TRANG_THAI.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def tach(body: str) -> dict:
    out = {"tap": "", "doan": "", "trich": "", "nhan_xet": ""}
    lines = (body or "").replace("\r\n", "\n").split("\n")
    for i, ln in enumerate(lines):
        if ln.startswith("Tập:"):
            out["tap"] = ln[4:].strip()
        elif ln.startswith("Đoạn:"):
            out["doan"] = ln[5:].strip()
        elif ln.startswith("Trích:"):
            out["trich"] = ln[6:].strip()
        elif ln.strip() == "Nhận xét:":
            out["nhan_xet"] = "\n".join(lines[i + 1:]).strip()
            break
    return out


def lay_moi() -> list:
    url = f"https://api.github.com/repos/{KHO}/issues?state=all&per_page=100&sort=created&direction=asc"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               "User-Agent": "tran-yeu-luc-nhan-xet"})
    with urllib.request.urlopen(req, timeout=30) as r:
        issues = json.load(r)
    da = doc_trang_thai()["da_xu_ly"]
    moi = []
    for it in issues:
        if "pull_request" in it:
            continue
        body = it.get("body") or ""
        if "<!-- nhan-xet -->" not in body:
            continue
        if str(it["number"]) in da:
            continue
        moi.append({"so_issue": it["number"], "tieu_de": it["title"], "luc": it["created_at"],
                    "link": it["html_url"], **tach(body)})
    return moi


def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "--da-xu-ly":
        d = doc_trang_thai()
        d["da_xu_ly"][sys.argv[2]] = {
            "luc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "ghi_chu": sys.argv[3] if len(sys.argv) > 3 else "",
        }
        ghi_trang_thai(d)
        print(f"Đã đánh dấu issue #{sys.argv[2]} là đã xử lý.")
        return
    moi = lay_moi()
    if not moi:
        print("KHONG_CO_MOI")
        return
    print(json.dumps(moi, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
