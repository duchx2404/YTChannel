"""Dựng trang đọc truyện Trấn Yêu Lục (trang tĩnh, đăng GitHub Pages).

    python -I -X utf8 tran-yeu-luc/web/build.py <thư_mục_ra>

Đọc tran-yeu-luc/web/tap.json và tran-yeu-luc/tap-XX/truyen.md, sinh:
  index.html            mục lục, mỗi tập một thẻ
  tap-XX/index.html     trang đọc từng tập (trang riêng, thêm tập mới không đụng tập cũ)
  assets/style.css, assets/app.js, .nojekyll
"""
import html
import json
import math
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # tran-yeu-luc/
WEB = ROOT / "web"
FONT_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600'
    '&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&display=swap" rel="stylesheet">'
)
THEME_BOOT = (
    "<script>(function(){try{var t=localStorage.getItem('tyl-theme')||'giay';"
    "document.documentElement.dataset.theme=t;var f=localStorage.getItem('tyl-font');"
    "if(f)document.documentElement.style.setProperty('--co-chu',f+'px');}catch(e){}})();</script>"
)


def slug(so: int) -> str:
    return f"tap-{so:02d}"


def md_to_html(text: str) -> tuple[str, str, int]:
    """Đổi truyen.md (đoạn văn cách nhau dòng trống, *** là ngắt cảnh) sang HTML."""
    lines = text.replace("\r\n", "\n").split("\n")
    title = ""
    if lines and lines[0].startswith("# "):
        title = lines[0][2:].strip()
        lines = lines[1:]
    blocks = re.split(r"\n\s*\n", "\n".join(lines).strip())
    out, words, so_doan = [], 0, 0
    for b in blocks:
        b = b.strip()
        if not b:
            continue
        if re.fullmatch(r"\*{3,}|-{3,}", b):
            out.append('<div class="ngat-canh" aria-hidden="true"><span></span><span></span><span></span></div>')
            continue
        words += len(b.split())
        p = html.escape(b).replace("\n", "<br>")
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        so_doan += 1
        cls = ' class="thoai"' if b.startswith(('"', "“")) else ""
        out.append(f'<p id="d{so_doan}" data-doan="{so_doan}"{cls}>{p}</p>')
    return title, "\n".join(out), words


def page(title: str, body: str, extra_head: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="vi" data-theme="giay">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="theme-color" content="#1c1814">
{FONT_LINK}
<link rel="stylesheet" href="{{root}}assets/style.css">
{THEME_BOOT}
{extra_head}
</head>
<body>
{body}
<script src="{{root}}assets/app.js"></script>
</body>
</html>
"""


def build(out: Path) -> None:
    meta = json.loads((WEB / "tap.json").read_text(encoding="utf-8"))
    series = meta["series"]
    eps = []
    for t in sorted(meta["tap"], key=lambda x: x["so"]):
        src = ROOT / slug(t["so"]) / "truyen.md"
        if not src.exists():
            continue
        title, body, words = md_to_html(src.read_text(encoding="utf-8"))
        eps.append({**t, "slug": slug(t["so"]), "body": body, "words": words,
                    "chu": f"{words:,}".replace(",", "."),
                    "phut": max(1, math.ceil(words / 230))})

    if out.exists():
        for p in out.iterdir():
            if p.name == ".git":
                continue
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    out.mkdir(parents=True, exist_ok=True)
    (out / "assets").mkdir(exist_ok=True)
    shutil.copy(WEB / "style.css", out / "assets" / "style.css")
    shutil.copy(WEB / "app.js", out / "assets" / "app.js")
    (out / ".nojekyll").write_text("", encoding="utf-8")

    # Mục lục
    cards = []
    for e in eps:
        cards.append(f"""<a class="the-tap" href="{e['slug']}/" data-slug="{e['slug']}">
  <div class="the-so">Tập {e['so']}</div>
  <h2 class="the-ten">{html.escape(e['ten'])}</h2>
  <p class="the-tom">{html.escape(e['tom_tat'])}</p>
  <div class="the-chan"><span>{e['chu']} chữ</span><span>khoảng {e['phut']} phút đọc</span><span class="the-tien-do" hidden></span></div>
</a>""")
    index_body = f"""<header class="dau-trang">
  <div class="an">TRẤN<br>YÊU</div>
  <h1>{html.escape(series)}</h1>
  <p class="gioi-thieu">{html.escape(meta['gioi_thieu'])}</p>
  <a class="doc-tiep" href="#" hidden>Đọc tiếp</a>
</header>
<main class="muc-luc">
{chr(10).join(cards)}
</main>
<footer class="chan-trang">Daydream Studio</footer>"""
    (out / "index.html").write_text(
        page(series, index_body).replace("{root}", ""), encoding="utf-8")

    # Trang từng tập
    for i, e in enumerate(eps):
        prev_l = (f'<a class="nut-dieu-huong" href="../{eps[i-1]["slug"]}/">Tập {eps[i-1]["so"]}: '
                  f'{html.escape(eps[i-1]["ten"])}</a>') if i > 0 else "<span></span>"
        next_l = (f'<a class="nut-dieu-huong sau" href="../{eps[i+1]["slug"]}/">Tập {eps[i+1]["so"]}: '
                  f'{html.escape(eps[i+1]["ten"])}</a>') if i + 1 < len(eps) else "<span></span>"
        body = f"""<div class="thanh-tren">
  <a class="ve-muc-luc" href="../" aria-label="Về mục lục">Mục lục</a>
  <div class="ten-ngan">Tập {e['so']}</div>
  <div class="dieu-khien">
    <button type="button" data-chu="-1" aria-label="Chữ nhỏ hơn">A−</button>
    <button type="button" data-chu="1" aria-label="Chữ to hơn">A+</button>
    <button type="button" class="nut-nen" aria-label="Đổi nền">Nền</button>
  </div>
  <div class="tien-do"><div class="tien-do-thanh"></div></div>
</div>
<article class="bai" data-slug="{e['slug']}">
  <div class="bai-dau">
    <div class="bai-series">{html.escape(series)}</div>
    <div class="bai-so">Tập {e['so']}</div>
    <h1>{html.escape(e['ten'])}</h1>
    <div class="bai-thong-tin">{e['chu']} chữ · khoảng {e['phut']} phút đọc</div>
  </div>
  <div class="bai-than">
{e['body']}
  </div>
  <div class="het-tap">Hết tập {e['so']}</div>
</article>
<section class="nhan-xet" id="nhan-xet" data-so="{e['so']}" data-ten="{html.escape(e['ten'])}">
  <h2>Nhận xét tập {e['so']}</h2>
  <p class="nx-huong-dan">Chạm vào một đoạn văn bất kỳ để nhận xét riêng đoạn đó, hoặc viết nhận xét chung cho cả tập. Bấm nút bên dưới, trang sẽ mở GitHub với nội dung điền sẵn, anh bấm <b>Submit new issue</b> (cần đăng nhập GitHub). Máy nhận được trong khoảng một, hai phút và sửa tập ngay; tải lại trang sau vài phút để đọc bản đã sửa.</p>
  <div class="nx-doan" hidden>
    <div class="nx-doan-nhan">Đoạn <span class="nx-doan-so"></span></div>
    <blockquote class="nx-doan-trich"></blockquote>
    <button type="button" class="nx-bo-doan">Bỏ chọn đoạn</button>
  </div>
  <textarea class="nx-noi-dung" rows="6" placeholder="Viết nhận xét ở đây…"></textarea>
  <button type="button" class="nx-gui">Gửi và sửa ngay</button>
  <button type="button" class="nx-xoa">Xóa nội dung đang viết</button>
</section>
<button type="button" class="nut-nhan-xet-doan" hidden>Nhận xét đoạn này</button>
<nav class="dieu-huong">{prev_l}{next_l}</nav>
<div class="thong-bao" hidden>
  <span>Đã đưa anh về chỗ đang đọc.</span>
  <button type="button" class="doc-tu-dau">Đọc từ đầu</button>
</div>"""
        d = out / e["slug"]
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(
            page(f"Tập {e['so']}: {e['ten']} | {series}", body).replace("{root}", "../"),
            encoding="utf-8")
    print(f"Đã dựng {len(eps)} tập vào {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Thiếu thư mục ra")
    build(Path(sys.argv[1]))
