#!/usr/bin/env bash
# Đăng trang đọc truyện Trấn Yêu Lục lên GitHub Pages (nhánh gh-pages của kho YTChannel).
#   bash tran-yeu-luc/web/dang.sh "<lời commit>"
# Trang: https://duchx2404.github.io/YTChannel/
# Mỗi tập là một trang riêng; thêm tập mới chỉ sinh thêm trang, trang cũ giữ nguyên.
set -euo pipefail
cd "$(dirname "$0")/../.."            # gốc kho YTChannel
REPO="$(pwd)"
LOI="${1:-Cập nhật trang đọc Trấn Yêu Lục}"
TMP="$(mktemp -d)"
WT="$TMP/gh-pages"

git fetch -q origin gh-pages 2>/dev/null || true
if git rev-parse -q --verify origin/gh-pages >/dev/null; then
  git worktree add -q -B gh-pages "$WT" origin/gh-pages
else
  git worktree add -q --detach "$WT"
  (cd "$WT" && git checkout -q --orphan gh-pages && git rm -rqf . >/dev/null 2>&1 || true)
fi

python -I -X utf8 "$REPO/tran-yeu-luc/web/build.py" "$WT"

cd "$WT"
git add -A
if git diff --cached --quiet; then
  echo "Không có gì thay đổi."
else
  printf '%s\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n' "$LOI" > "$TMP/msg.txt"
  git commit -q -F "$TMP/msg.txt"
  git push -q origin gh-pages
  echo "Đã đăng: $(git rev-parse --short HEAD)"
fi
cd "$REPO"
git worktree remove --force "$WT"
rm -rf "$TMP"
