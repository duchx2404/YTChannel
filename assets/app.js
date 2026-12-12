// Trấn Yêu Lục — cỡ chữ, nền, thanh tiến độ, nhớ chỗ đang đọc (lưu trên máy người đọc)
(function () {
  "use strict";
  var root = document.documentElement;
  var luu = {
    lay: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    dat: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  };
  function viTri() {
    var h = root.scrollHeight - window.innerHeight;
    return h > 0 ? Math.min(1, window.scrollY / h) : 0;
  }
  function ve(tiLe) { window.scrollTo(0, tiLe * (root.scrollHeight - window.innerHeight)); }

  // Nền: giấy -> tối -> sáng
  var NEN = ["giay", "toi", "sang"];
  document.querySelectorAll(".nut-nen").forEach(function (b) {
    b.addEventListener("click", function () {
      var i = (NEN.indexOf(root.dataset.theme) + 1) % NEN.length;
      root.dataset.theme = NEN[i];
      luu.dat("tyl-theme", NEN[i]);
    });
  });

  // Cỡ chữ (giữ nguyên chỗ đang đọc khi đổi cỡ)
  function coChu() { return parseInt(getComputedStyle(root).getPropertyValue("--co-chu"), 10) || 19; }
  document.querySelectorAll("[data-chu]").forEach(function (b) {
    b.addEventListener("click", function () {
      var tiLe = viTri();
      var c = Math.min(26, Math.max(15, coChu() + parseInt(b.dataset.chu, 10)));
      root.style.setProperty("--co-chu", c + "px");
      luu.dat("tyl-font", String(c));
      ve(tiLe);
    });
  });

  // Trang đọc: thanh tiến độ, lưu chỗ đang đọc, quay về chỗ cũ
  var bai = document.querySelector(".bai");
  if (bai) {
    var slug = bai.dataset.slug;
    var thanh = document.querySelector(".tien-do-thanh");
    var hen = null;
    window.addEventListener("scroll", function () {
      var t = viTri();
      if (thanh) thanh.style.width = (t * 100).toFixed(1) + "%";
      clearTimeout(hen);
      hen = setTimeout(function () {
        luu.dat("tyl-pos-" + slug, t.toFixed(4));
        luu.dat("tyl-cuoi", slug);
      }, 250);
    }, { passive: true });

    var cu = parseFloat(luu.lay("tyl-pos-" + slug) || "0");
    var tb = document.querySelector(".thong-bao");
    var daKhoiPhuc = false;
    function khoiPhuc() {
      if (daKhoiPhuc) return;
      daKhoiPhuc = true;
      if (cu > 0.02 && cu < 0.98) {
        ve(cu);
        if (tb) {
          tb.hidden = false;
          setTimeout(function () { tb.hidden = true; }, 6000);
        }
      }
    }
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(khoiPhuc);
    window.addEventListener("load", khoiPhuc);
    var nutDau = document.querySelector(".doc-tu-dau");
    if (nutDau) nutDau.addEventListener("click", function () { window.scrollTo(0, 0); if (tb) tb.hidden = true; });
  }

  // Mục lục: tiến độ từng tập + nút đọc tiếp
  document.querySelectorAll(".the-tap").forEach(function (a) {
    var p = parseFloat(luu.lay("tyl-pos-" + a.dataset.slug) || "0");
    var o = a.querySelector(".the-tien-do");
    if (o && p > 0.02) { o.hidden = false; o.textContent = p >= 0.98 ? "Đã đọc xong" : "Đã đọc " + Math.round(p * 100) + "%"; }
  });
  var cuoi = luu.lay("tyl-cuoi");
  var nut = document.querySelector(".doc-tiep");
  if (nut && cuoi) {
    var the = document.querySelector('.the-tap[data-slug="' + cuoi + '"]');
    if (the) {
      nut.href = cuoi + "/";
      nut.hidden = false;
      var so = the.querySelector(".the-so");
      nut.textContent = "Đọc tiếp " + (so ? so.textContent : "");
    }
  }
})();
