"""Bước 2: Claude đọc số liệu xu hướng mới nhất -> báo cáo đề xuất ngách (Markdown tiếng Việt).
   python tools/02_niche_report.py [--run data/trends/<thư mục>]"""
import argparse
import json
from pathlib import Path

from common import DATA, ask_claude, latest_trend_dir

PROMPT = """Bạn là chuyên gia chiến lược kênh YouTube cho thị trường Việt Nam. Hãy đề xuất ngách cho một kênh MỚI dựa trên số liệu thật bên dưới.

## Bối cảnh sản xuất
- Một người làm, máy RTX 3060 12 GB, RAM 16 GB, toàn bộ AI chạy local: Flux dev (ảnh tĩnh bán thực/cổ trang/điện ảnh), Wan 2.2 5B (clip 5 giây 832×480, ~5 phút/clip), giọng đọc tiếng Việt TTS (VieNeu, edge-tts), ghép bằng ffmpeg. Kịch bản do Claude viết, người duyệt từng bước.
- Ngân sách GPU thực tế: Short 60 giây ~1 giờ nếu toàn clip Wan; video dài 8–15 phút phải chủ yếu là ảnh tĩnh có chuyển động máy quay + vài clip Wan.
- Định dạng: video dài + Shorts cắt từ video dài.
- Mục tiêu: đủ điều kiện YouTube Partner Program (1.000 người đăng ký + 4.000 giờ xem công khai/12 tháng, hoặc 10 triệu lượt xem Shorts/90 ngày).

{focus}## Ràng buộc chính sách
- Chính sách "nội dung không chân thực" (inauthentic/mass-produced, 2025): nội dung đổ khuôn, lặp lại, giọng AI đọc trên ảnh không có giá trị riêng sẽ không được kiếm tiền. Mỗi ngách phải có cách tạo góc nhìn/giá trị riêng.
- Không dùng phim, nhạc, hình của người khác (nội dung dùng lại). Cảnh AI giống thật phải gắn nhãn nội dung tổng hợp.
- Nội dung dành cho trẻ em (made for kids) bị tắt quảng cáo cá nhân hoá, bình luận -> thu nhập thấp.

## Cách đọc số liệu
- Mỗi ngách: top {n} video nhiều lượt xem nhất trong {days} ngày qua ở VN theo từ khoá `q`.
- median_views_per_day: nhu cầu. small_hit_rate: tỉ lệ video của kênh dưới {small:,} người đăng ký mà đạt ≥ {hit:,} lượt xem (cửa cho kênh mới). top3_channel_share: phần lượt xem bị 3 kênh lớn nhất chiếm (cao = khó chen). median_outlier: lượt xem/người đăng ký. shorts_share: tỉ lệ Shorts (≤ {smax} giây). score: điểm thô, chỉ tham khảo.
- Đã lọc chỉ giữ video tiếng Việt (n/n_raw). Kết quả tìm theo từ khoá vẫn có thể lệch chủ đề (vd. "bí ẩn" kéo cả video Minecraft, gameshow): hãy đọc danh sách "top" để đánh giá số liệu có đúng ngách không và nói rõ khi số liệu bị nhiễu. Nếu "top" cho thấy ngách thực chất là một thể loại khác (vd. "phim ngắn AI" thực ra là phim truyện dài kiểu tổng tài/giả nghèo), hãy gọi đúng tên thể loại đó.
- "popular": video thịnh hành VN theo danh mục, dùng để tìm chủ đề đang nổi mà danh sách ngách chưa có.

## Yêu cầu
1. Bảng xếp hạng 5 ngách tốt nhất, cột: Ngách | Nhu cầu | Cửa cho kênh nhỏ | Hợp với máy | Rủi ro kiếm tiền | RPM ước (thấp/vừa/cao) | Nhận xét. Giải thích ngắn vì sao xếp như vậy, dẫn số liệu.
2. Với 3 ngách đầu, mỗi ngách:
   - Định vị kênh: 3 gợi ý tên kênh, góc riêng để không bị coi là nội dung đổ khuôn, phong cách hình ảnh.
   - Khuôn video dài (độ dài, cấu trúc mở đầu 30 giây, các đoạn, kết) và cách cắt 2–3 Shorts từ mỗi video dài.
   - 10 ý tưởng video cụ thể lấy cảm hứng từ các tiêu đề đang lên trong số liệu (không chép tiêu đề người khác).
   - Ước lượng lịch đăng khả thi với máy này.
3. Ngách nên tránh và lý do.
4. Chủ đề nổi lên từ phần thịnh hành mà danh sách ngách chưa có, nên quét thêm từ khoá nào.
5. Kết luận: 1 ngách nên chọn trước và bước tiếp theo.

Chỉ dựa vào số liệu được cung cấp; khi suy đoán (vd. RPM) thì ghi rõ là ước lượng. Trả lời Markdown tiếng Việt, không dùng chữ Hán, không mở đầu bằng lời chào.

## Số liệu
```json
{data}
```"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="append", help="thư mục data/trends/<...> (lặp lại để gộp nhiều lần quét); mặc định lần mới nhất")
    ap.add_argument("--focus", help="định hướng của chủ kênh, Claude phân tích trong khuôn khổ này")
    ap.add_argument("--name", default="de_xuat_ngach", help="hậu tố tên file báo cáo")
    a = ap.parse_args()
    focus = (f"## ĐỊNH HƯỚNG CỦA CHỦ KÊNH (ưu tiên số 1)\n{a.focus}\n"
             "Mọi đề xuất phải nằm trong định hướng này; các từ khoá đã quét là để đo nhu cầu cho định hướng đó. "
             "Thay cho mục 'ngách nên tránh', hãy chỉ ra các biến thể của định hướng nên tránh.\n\n") if a.focus else ""
    runs = [Path(r) for r in a.run] if a.run else [latest_trend_dir()]
    s = None
    for run in runs:
        cur = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        if s is None:
            s = {**cur, "niches": {}}
        s["popular"] = s.get("popular") or cur.get("popular", {})
        s["time"] = cur["time"]
        for k, v in cur["niches"].items():
            # key tạm q1, q2… trùng giữa các lần quét -> đặt key theo từ khoá
            s["niches"][v["q"] if k.startswith("q") and k[1:].isdigit() else k] = v
    run = runs[-1]
    if not s.get("niches"):
        raise SystemExit(f"{run} chưa có ngách nào.")
    # popular: chỉ giữ tiêu đề top để prompt gọn
    pop = {k: {"name": v["name"], "median_views_per_day": v.get("median_views_per_day"), "shorts_share": v.get("shorts_share"),
               "top": [t["title"] for t in v.get("top", [])]} for k, v in s.get("popular", {}).items()}
    data = {"time": s["time"], "niches": s["niches"], "popular": pop}
    th = s["thresholds"]
    prompt = PROMPT.format(focus=focus, n=max(v.get("n", 0) for v in s["niches"].values()), days=s["days"], small=th["small_channel_subs"],
                           hit=th["hit_views"], smax=th["short_max_seconds"], data=json.dumps(data, ensure_ascii=False))
    print(f"Đang gửi {len(s['niches'])} ngách cho Claude phân tích (khoảng 1–3 phút)...")
    md = ask_claude(prompt)
    out = DATA / "reports" / f"{run.name}_{a.name}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"# Đề xuất ngách kênh YouTube ({s['time']})\n\n{md}\n", encoding="utf-8")
    print(f"Xong: {out}")


if __name__ == "__main__":
    main()
