"""Bước 1: quét xu hướng YouTube Việt Nam.
   A. Video thịnh hành VN theo từng danh mục (videos.list chart=mostPopular, 1 đơn vị/lệnh).
   B. Mỗi ngách trong config.json: video nhiều lượt xem nhất N ngày qua (search.list 100 đơn vị/trang)
      + số liệu video + số người đăng ký của kênh -> chỉ số nhu cầu / độ mở cho kênh nhỏ / độ tập trung.
   Một lần quét đủ 25 ngách ~2.600 đơn vị (hạn mức miễn phí 10.000/ngày).

   python tools/01_trends.py                      # quét tất cả
   python tools/01_trends.py --only tu_tien,bi_an # chỉ vài ngách
   python tools/01_trends.py --q "truyện kiếm hiệp" --q "review phim"   # thêm từ khoá tạm
   python tools/01_trends.py --no-popular          # bỏ phần thịnh hành"""
import argparse
import json
import math
import re
import statistics
from pathlib import Path
from datetime import datetime, timedelta, timezone

from common import CFG, DATA, YT, QuotaExceeded, iso_seconds, save_json

NOW = datetime.now(timezone.utc)


def video_row(v: dict, subs: dict) -> dict:
    sn, st = v["snippet"], v.get("statistics", {})
    pub = datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
    age = max((NOW - pub).total_seconds() / 86400, 0.5)
    views = int(st.get("viewCount", 0))
    s = subs.get(sn["channelId"])
    dur = iso_seconds(v.get("contentDetails", {}).get("duration"))
    return {
        "id": v["id"], "title": sn["title"], "channel": sn["channelTitle"], "channel_id": sn["channelId"],
        "published": sn["publishedAt"][:10], "age_days": round(age, 1),
        "views": views, "views_per_day": round(views / age),
        "likes": int(st.get("likeCount", 0)), "comments": int(st.get("commentCount", 0)),
        "duration_s": dur, "short": 0 < dur <= CFG["short_max_seconds"],
        "subs": s, "outlier": round(views / max(s, 1000), 2) if s is not None else None,
        "category": sn.get("categoryId"),
        "lang": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage"),
    }


VI_CHARS = re.compile(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)


def is_vi(r: dict) -> bool:
    """Chỉ giữ video tiếng Việt: khai báo ngôn ngữ vi, hoặc không khai báo nhưng tiêu đề có dấu tiếng Việt."""
    if r.get("lang"):
        return r["lang"].lower().startswith("vi")
    return bool(VI_CHARS.search(r["title"]))


def med(xs):
    return round(statistics.median(xs)) if xs else 0


def p75(xs):
    return round(statistics.quantiles(xs, n=4)[2]) if len(xs) >= 2 else med(xs)


def summarize(rows: list) -> dict:
    n_raw = len(rows)
    rows = [r for r in rows if is_vi(r)]
    if not rows:
        return {"n": 0, "n_raw": n_raw}
    small = [r for r in rows if r["subs"] is not None and r["subs"] < CFG["small_channel_subs"]]
    hits = [r for r in small if r["views"] >= CFG["hit_views"]]
    by_ch = {}
    for r in rows:
        by_ch[r["channel_id"]] = by_ch.get(r["channel_id"], 0) + r["views"]
    top3 = sum(sorted(by_ch.values(), reverse=True)[:3]) / (sum(by_ch.values()) or 1)
    shorts = [r for r in rows if r["short"]]
    longs = [r for r in rows if not r["short"] and r["duration_s"] > 0]
    outl = [r["outlier"] for r in rows if r["outlier"] is not None]
    s = {
        "n": len(rows),
        "n_raw": n_raw,
        "median_views": med([r["views"] for r in rows]),
        "p75_views": p75([r["views"] for r in rows]),
        "median_views_per_day": med([r["views_per_day"] for r in rows]),
        "channels": len(by_ch),
        "top3_channel_share": round(top3, 2),
        "small_channel_videos": len(small),
        "small_channel_hits": len(hits),
        "small_hit_rate": round(len(hits) / len(rows), 2),
        "median_outlier": round(statistics.median(outl), 2) if outl else None,
        "shorts_share": round(len(shorts) / len(rows), 2),
        "median_vpd_short": med([r["views_per_day"] for r in shorts]),
        "median_vpd_long": med([r["views_per_day"] for r in longs]),
        "median_long_minutes": round(med([r["duration_s"] for r in longs]) / 60, 1),
        "top": [{k: r[k] for k in ("title", "channel", "views", "views_per_day", "subs", "short", "duration_s", "published")}
                for r in sorted(rows, key=lambda r: -r["views_per_day"])[:8]],
    }
    # Điểm thô để xếp thứ tự (Claude sẽ đánh giá kỹ ở bước 2):
    # nhu cầu (log lượt xem/ngày) × cửa cho kênh nhỏ × mức phân tán (ít bị vài kênh lớn chiếm)
    s["score"] = round(math.log10(s["median_views_per_day"] + 1) * (0.5 + s["small_hit_rate"]) * (1.2 - top3), 2)
    return s


def scan_popular(yt: YT) -> dict:
    cats = yt.get("videoCategories", part="snippet", regionCode=CFG["region"], hl=CFG["language"]).get("items", [])
    cats = [(c["id"], c["snippet"]["title"]) for c in cats if c["snippet"].get("assignable")]
    out, all_rows = {}, {}
    for cid, title in [("", "Tất cả")] + cats:
        try:
            r = yt.get("videos", part="snippet,statistics,contentDetails", chart="mostPopular",
                       regionCode=CFG["region"], videoCategoryId=cid or None, maxResults=50, hl=CFG["language"])
        except RuntimeError:
            continue  # danh mục không có bảng thịnh hành ở VN
        items = r.get("items", [])
        if not items:
            continue
        out[cid or "all"] = {"name": title, "items": items}
        for v in items:
            all_rows[v["id"]] = v
        print(f"  thịnh hành [{title}]: {len(items)} video")
    subs = yt.channel_subs([v["snippet"]["channelId"] for v in all_rows.values()])
    res = {}
    for k, c in out.items():
        rows = [video_row(v, subs) for v in c["items"]]
        s = summarize(rows)
        s.pop("score", None)
        res[k] = {"name": c["name"], **s}
    return res


def scan_niche(yt: YT, q: str) -> list:
    after = (NOW - timedelta(days=CFG["days"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids, token = [], None
    for _ in range(CFG["search_pages"]):
        r = yt.get("search", part="snippet", q=q, type="video", order="viewCount", publishedAfter=after,
                   regionCode=CFG["region"], relevanceLanguage=CFG["language"], maxResults=50, pageToken=token)
        ids += [it["id"]["videoId"] for it in r.get("items", []) if it.get("id", {}).get("videoId")]
        token = r.get("nextPageToken")
        if not token:
            break
    vids = yt.videos(ids)
    subs = yt.channel_subs([v["snippet"]["channelId"] for v in vids])
    return [video_row(v, subs) for v in vids]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="key ngách, cách nhau dấu phẩy")
    ap.add_argument("--q", action="append", default=[], help="thêm từ khoá tạm (lặp lại được)")
    ap.add_argument("--no-popular", action="store_true")
    ap.add_argument("--rebuild", metavar="DIR", help="tính lại summary.json từ dữ liệu thô đã lưu, không gọi API")
    a = ap.parse_args()

    if a.rebuild:
        run = Path(a.rebuild)
        summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        names = {n["key"]: n for n in CFG["niches"]}
        for f in sorted((run / "niches").glob("*.json")):
            old = summary["niches"].get(f.stem, names.get(f.stem, {"name": f.stem, "q": f.stem}))
            rows = json.loads(f.read_text(encoding="utf-8"))
            summary["niches"][f.stem] = {"name": old["name"], "q": old["q"], **summarize(rows)}
        save_json(run / "summary.json", summary)
        print_table(summary)
        print(f"\nĐã tính lại {run}")
        return

    niches = CFG["niches"]
    if a.only:
        keep = set(a.only.split(","))
        niches = [n for n in niches if n["key"] in keep]
    niches = niches + [{"key": f"q{i + 1}", "name": q, "q": q} for i, q in enumerate(a.q)]

    yt = YT()
    run = DATA / "trends" / NOW.astimezone().strftime("%Y-%m-%d_%H%M")
    summary = {"time": NOW.astimezone().isoformat(timespec="minutes"), "region": CFG["region"], "days": CFG["days"],
               "thresholds": {"small_channel_subs": CFG["small_channel_subs"], "hit_views": CFG["hit_views"],
                              "short_max_seconds": CFG["short_max_seconds"]},
               "popular": {}, "niches": {}}
    total = len(niches) + (0 if a.no_popular else 1)
    step = 0
    try:
        if not a.no_popular:
            step += 1
            print(f"[{step}/{total}] Video thịnh hành {CFG['region']} theo danh mục")
            summary["popular"] = scan_popular(yt)
        for n in niches:
            step += 1
            rows = scan_niche(yt, n["q"])
            save_json(run / "niches" / f"{n['key']}.json", rows)
            summary["niches"][n["key"]] = {"name": n["name"], "q": n["q"], **summarize(rows)}
            s = summary["niches"][n["key"]]
            print(f"[{step}/{total}] {n['name']}: {s['n']} video, trung vị {s.get('median_views_per_day', 0):,} lượt xem/ngày"
                  f" (đã dùng {yt.used} đơn vị API)")
    except QuotaExceeded as e:
        print("DỪNG:", e, "- lưu phần đã quét.")
    summary["quota_used"] = yt.used
    save_json(run / "summary.json", summary)
    print_table(summary)
    print(f"\nĐã lưu {run} (dùng {yt.used} đơn vị API). Tiếp theo: python tools/02_niche_report.py")


def print_table(summary: dict) -> None:
    rows = sorted(((k, v) for k, v in summary["niches"].items() if v.get("n")), key=lambda kv: -kv[1]["score"])
    print(f"\n{'Ngách':34} {'VN/tổng':>7} {'xem/ngày':>9} {'kênh nhỏ trúng':>14} {'top3 chiếm':>10} {'Shorts':>6} {'điểm':>5}")
    for k, v in rows:
        print(f"{v['name'][:34]:34} {v['n']:>3}/{v.get('n_raw', v['n']):<3} {v['median_views_per_day']:>9,} {v['small_hit_rate']:>14.0%} "
              f"{v['top3_channel_share']:>10.0%} {v['shorts_share']:>6.0%} {v['score']:>5}")


if __name__ == "__main__":
    main()
