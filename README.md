# YTChannel: kênh YouTube bán tự động bằng AI

Quy trình: **AI phân tích xu hướng → người chọn chủ đề → Claude viết kịch bản → người sửa → AIFilm dựng (Flux/Wan/TTS/ffmpeg) → tải lên ở chế độ riêng tư → người xem lại và công khai.**

Có người duyệt ở mỗi bước là để mỗi video có giá trị riêng: YouTube không trả tiền cho nội dung AI làm hàng loạt, đổ khuôn.

## Cài đặt (một lần)

### 1. Tạo kênh và chuẩn bị kiếm tiền (anh tự làm)
1. Tạo kênh trên tài khoản Google: youtube.com → ảnh đại diện → *Tạo kênh*. Nên dùng **Tài khoản thương hiệu** để sau này chuyển giao hoặc thêm người quản lý.
2. Xác minh số điện thoại: youtube.com/verify (mở khoá video dài hơn 15 phút và ảnh bìa tuỳ chỉnh).
3. Khi đủ 1.000 người đăng ký + 4.000 giờ xem (hoặc 10 triệu lượt xem Shorts trong 90 ngày): YouTube Studio → *Kiếm tiền* → nộp đơn, liên kết AdSense, khai thuế.

### 2. Lấy YouTube Data API key (miễn phí, dùng để quét xu hướng)
1. Vào https://console.cloud.google.com/ → tạo project mới (vd. `ytchannel`).
2. *APIs & Services → Library* → tìm **YouTube Data API v3** → *Enable*.
3. *APIs & Services → Credentials → Create credentials → API key*. Nên bấm *Restrict key* và chỉ cho phép YouTube Data API v3.
4. Chép `secrets.example.json` thành `secrets.json` rồi dán key vào. File này đã nằm trong `.gitignore`.

Hạn mức miễn phí: 10.000 đơn vị/ngày, reset khoảng 14:00–15:00 giờ VN. Một lần quét đủ 25 ngách tốn khoảng 2.600 đơn vị.

## Bước 1–2: tìm ngách

```
python tools/01_trends.py              # quét thịnh hành VN + 25 ngách trong config.json
python tools/02_niche_report.py        # Claude đọc số liệu -> data/reports/<lần quét>_de_xuat_ngach.md
```

- Sửa danh sách ngách / từ khoá trong `config.json` → `niches`.
- Thêm từ khoá tạm: `python tools/01_trends.py --no-popular --q "truyện kiếm hiệp" --q "review phim"`.
- Dữ liệu thô: `data/trends/<ngày_giờ>/niches/<key>.json`, tổng hợp ở `summary.json`.

Các chỉ số:

| Chỉ số | Ý nghĩa |
|---|---|
| xem/ngày | trung vị lượt xem mỗi ngày của top video 30 ngày qua (nhu cầu) |
| kênh nhỏ trúng | tỉ lệ video của kênh < 100k người đăng ký đạt ≥ 100k lượt xem (cửa cho kênh mới) |
| top3 chiếm | phần lượt xem bị 3 kênh lớn nhất chiếm (cao = khó chen) |
| Shorts | tỉ lệ Shorts (≤ 3 phút) |
| điểm | điểm thô để xếp thứ tự, chỉ tham khảo |

## Skill YouTube cài sẵn (`.claude/skills/`)
Lấy từ github.com/Jakeschincariol/youtube-agent-skill (MIT, 2026-11-24). Chỉ viết chữ, không gọi mạng, không tự đăng.

| Lệnh | Dùng lúc |
|---|---|
| `/yt-package` | chấm tiêu đề + chữ trên ảnh bìa (`title.py`: cắt 60/40 ký tự) |
| `/yt-seo` | viết mô tả, thẻ |
| `/yt-chapters` | chia chương từ phụ đề `.srt` |
| `/yt-shorts` | tìm đoạn cắt Shorts trong video dài |
| `/yt-retention` | đọc CSV giữ chân người xem xuất từ Studio |
| `yt-script`, `yt-edit` | chỉ cài để lấy `hookscore.py` / `deadair.py` cho 2 skill trên; kịch bản truyện vẫn viết theo quy trình riêng |

Ghi chú: máy này gọi `python` (không có `python3`); các script đã vá để đọc/in UTF-8. `hookscore.py` chấm câu mở theo từ khoá tiếng Anh nên điểm với câu tiếng Việt chỉ tham khảo. Skill đọc hồ sơ giọng ở `~/.claude/youtube/voice.md` (chưa tạo).

## Lộ trình (chưa làm)
3. **Kịch bản**: chủ đề đã chọn → Claude viết kịch bản video dài + đánh dấu đoạn cắt Shorts → xuất `script.json` theo schema AIFilm.
4. **Dựng**: dùng AIFilm (Flux keyframe, Wan cho vài cảnh chính, ảnh tĩnh có chuyển động máy quay cho phần còn lại, TTS, phụ đề), thêm khung dọc 9:16 cho Shorts.
5. **Ảnh bìa + tiêu đề/mô tả/thẻ**: Flux vẽ ảnh bìa 1280×720, Claude đề xuất 3 tiêu đề.
6. **Tải lên**: YouTube Data API OAuth (`videos.insert`). Ứng dụng chưa qua kiểm duyệt của Google thì video luôn ở chế độ riêng tư, anh tự bấm công khai trong Studio. Video có cảnh AI giống thật phải bật nhãn "nội dung đã chỉnh sửa/tổng hợp".
7. **Theo dõi**: đọc số liệu kênh (YouTube Analytics API) → đưa ngược vào bước 1.
