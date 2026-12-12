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

  // Nhận xét: chạm đoạn văn để chọn, gửi bằng cách mở trang tạo Issue trên GitHub (điền sẵn)
  var nx = document.querySelector(".nhan-xet");
  if (nx) {
    var KHO = "duchx2404/YTChannel";
    var slugNx = bai ? bai.dataset.slug : "";
    var o = nx.querySelector(".nx-noi-dung");
    var khungDoan = nx.querySelector(".nx-doan");
    var nutDoan = document.querySelector(".nut-nhan-xet-doan");
    var doanChon = null, henNut = null;
    var KHOA_NHAP = "tyl-nhap-" + slugNx;

    o.value = luu.lay(KHOA_NHAP) || "";
    o.addEventListener("input", function () { luu.dat(KHOA_NHAP, o.value); });

    function boChon() {
      if (doanChon) doanChon.classList.remove("dang-chon");
      doanChon = null;
      khungDoan.hidden = true;
    }
    function hienDoan(p) {
      khungDoan.hidden = false;
      khungDoan.querySelector(".nx-doan-so").textContent = p.dataset.doan;
      var t = p.textContent;
      khungDoan.querySelector(".nx-doan-trich").textContent = t.length > 220 ? t.slice(0, 220) + "…" : t;
    }
    document.querySelectorAll(".bai-than p[data-doan]").forEach(function (p) {
      p.addEventListener("click", function () {
        if (window.getSelection && String(window.getSelection()).length) return;
        if (doanChon === p) { boChon(); nutDoan.hidden = true; return; }
        if (doanChon) doanChon.classList.remove("dang-chon");
        doanChon = p;
        p.classList.add("dang-chon");
        hienDoan(p);
        nutDoan.hidden = false;
        clearTimeout(henNut);
        henNut = setTimeout(function () { nutDoan.hidden = true; }, 5000);
      });
    });
    nutDoan.addEventListener("click", function () {
      nutDoan.hidden = true;
      nx.scrollIntoView({ behavior: "smooth", block: "start" });
      setTimeout(function () { o.focus(); }, 400);
    });
    nx.querySelector(".nx-bo-doan").addEventListener("click", boChon);
    nx.querySelector(".nx-xoa").addEventListener("click", function () {
      o.value = ""; luu.dat(KHOA_NHAP, ""); boChon();
    });

    nx.querySelector(".nx-gui").addEventListener("click", function () {
      var noiDung = o.value.trim();
      if (!noiDung) { o.focus(); o.placeholder = "Anh chưa viết nhận xét."; return; }
      var so = nx.dataset.so;
      var dong = ["<!-- nhan-xet -->", "Tập: " + slugNx];
      if (doanChon) {
        dong.push("Đoạn: " + doanChon.dataset.doan);
        dong.push("Trích: " + doanChon.textContent.slice(0, 300));
      } else {
        dong.push("Đoạn: cả tập");
      }
      dong.push("", "Nhận xét:", noiDung);
      var tieuDe = "[Tập " + so + "] " + noiDung.replace(/\s+/g, " ").slice(0, 60);
      var url = "https://github.com/" + KHO + "/issues/new?title=" + encodeURIComponent(tieuDe) +
        "&body=" + encodeURIComponent(dong.join("\n"));
      window.open(url, "_blank", "noopener");
      // Giữ bản nháp phòng khi anh chưa bấm Submit bên GitHub
      var nutGui = nx.querySelector(".nx-gui");
      nutGui.textContent = "Đã mở GitHub, bấm Submit ở đó là máy sửa ngay";
      setTimeout(function () { nutGui.textContent = "Gửi và sửa ngay"; }, 6000);
    });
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
