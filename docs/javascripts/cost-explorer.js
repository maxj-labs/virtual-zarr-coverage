// Interactive cost figure for docs/cost.md.
// Reads docs/assets/cost-data.json (one entry per array collection,
// ranked by CMR recorded use) and applies the model described on that page.
(function () {
  "use strict";
  var SCRIPT_URL = document.currentScript && document.currentScript.src;

  // Rates and measurements. Keep in step with "Rates used" in cost.md.
  var PARSE_S = [0.41, 0.41, 0.03, 0.41, 0.41]; // netCDF, HDF5, HDF4, GeoTIFF, COG
  var IN_MBPS = 97, OUT_MBPS = 4.5, OUT_MBPS_FAST = 13;
  var DIRECT_S_FAST = 0.5, DIRECT_S_SLOW = 20; // per granule, read through the store
  var VM_PER_H = 0.1008, DISK_PER_GB_MONTH = 0.08, HOURS_PER_MONTH = 730;
  var GET_EACH = 0.0004 / 1000, PART_MB = 8;
  var TIER_ARCHIVE_INSTANT = 0.036; // $ per GB read from Archive Instant Access
  var EGRESS_TIERS = [[10000, 0.09], [40000, 0.085], [100000, 0.07], [Infinity, 0.05]];
  var EGRESS_MARGINAL = 0.05;
  var N_STEPS = [2, 3, 5, 10, 15, 25, 50, 100];

  function egress(gb) {
    var cost = 0;
    for (var i = 0; i < EGRESS_TIERS.length && gb > 0; i++) {
      var take = Math.min(gb, EGRESS_TIERS[i][0]);
      cost += take * EGRESS_TIERS[i][1];
      gb -= take;
    }
    return cost;
  }

  // Cumulative totals over collections 1..k, for three granule-size cases:
  // 0 = low, 1 = as in the tables, 2 = high. They differ only for the
  // collections with no size in CMR (format quartiles instead of the median).
  function accumulate(data, n) {
    var len = data.granules.length;
    var c = { gran: new Float64Array(len), parse: new Float64Array(len), use: new Float64Array(len), gb: [], gets: [] };
    for (var s = 0; s < 3; s++) { c.gb.push(new Float64Array(len)); c.gets.push(new Float64Array(len)); }
    var gran = 0, parse = 0, use = 0, gb = [0, 0, 0], gets = [0, 0, 0];
    for (var i = 0; i < len; i++) {
      var g = Math.min(n, data.granules[i]), f = data.fam[i];
      gran += g; parse += g * PARSE_S[f]; use += data.use[i];
      for (s = 0; s < 3; s++) {
        var e = data.gb[i] > 0 ? data.gb[i] : data.size_quartiles_gb[f][s];
        gb[s] += g * e; gets[s] += g * Math.ceil(e * 1000 / PART_MB);
        c.gb[s][i] = gb[s]; c.gets[s][i] = gets[s];
      }
      c.gran[i] = gran; c.parse[i] = parse; c.use[i] = use;
    }
    return c;
  }

  // Each returns {lo, mid, hi} for the first k collections. "mid" is the
  // figure in the tables on the page.
  function hoursAt(c, i, s, mbps) { return (c.gb[s][i] * 1000 / mbps + c.parse[i]) / 3600; }
  function estimate(c, i, where) {
    var out = {};
    if (where === "in") {
      var h = [0, 1, 2].map(function (s) { return hoursAt(c, i, s, IN_MBPS); });
      var hFast = c.gran[i] * DIRECT_S_FAST / 3600, hSlow = c.gran[i] * DIRECT_S_SLOW / 3600;
      out.hours = { lo: Math.min(h[0], hFast), mid: h[1], hi: Math.max(h[2], hSlow) };
      out.run = { lo: out.hours.lo * VM_PER_H, mid: h[1] * VM_PER_H, hi: out.hours.hi * VM_PER_H };
      out.size = c.gb[1][i];
      out.runParts = [["machine time", h[1] * VM_PER_H]];
      out.provideParts = [["storage tier, upper limit", c.gb[1][i] * TIER_ARCHIVE_INSTANT], ["S3 requests", c.gets[1][i] * GET_EACH]];
      out.provide = {
        lo: c.gets[0][i] * GET_EACH,
        mid: c.gets[1][i] * GET_EACH + c.gb[1][i] * TIER_ARCHIVE_INSTANT,
        hi: c.gets[2][i] * GET_EACH + c.gb[2][i] * TIER_ARCHIVE_INSTANT
      };
    } else {
      var run = function (s, mbps) {
        var hh = hoursAt(c, i, s, mbps);
        return [hh, hh * VM_PER_H + c.gb[s][i] * DISK_PER_GB_MONTH * hh / HOURS_PER_MONTH];
      };
      var lo = run(0, OUT_MBPS_FAST), mid = run(1, OUT_MBPS), hi = run(2, OUT_MBPS);
      out.hours = { lo: lo[0], mid: mid[0], hi: hi[0] };
      out.run = { lo: lo[1], mid: mid[1], hi: hi[1] };
      var req = c.gran[i] * GET_EACH;
      out.size = c.gb[1][i];
      out.runParts = [["disk for downloads", mid[1] - mid[0] * VM_PER_H], ["machine time", mid[0] * VM_PER_H]];
      out.provideParts = [["data transfer", egress(c.gb[1][i])], ["storage tier, upper limit", c.gb[1][i] * TIER_ARCHIVE_INSTANT], ["S3 requests", req]];
      out.provide = {
        lo: c.gb[0][i] * EGRESS_MARGINAL + req,
        mid: egress(c.gb[1][i]) + req + c.gb[1][i] * TIER_ARCHIVE_INSTANT,
        hi: egress(c.gb[2][i]) + req + c.gb[2][i] * TIER_ARCHIVE_INSTANT
      };
    }
    return out;
  }

  function money(x) {
    if (x < 0.01) return "<$0.01";
    if (x < 10) return "$" + x.toFixed(2);
    return "$" + Math.round(x).toLocaleString("en-US");
  }
  function size(gb) {
    if (gb < 1000) return (gb < 10 ? gb.toFixed(1) : Math.round(gb)) + " GB";
    return (gb < 10000 ? (gb / 1000).toFixed(1) : Math.round(gb / 1000).toLocaleString("en-US")) + " TB";
  }
  function parts(list) {
    return list.map(function (p) { return money(p[1]) + " " + p[0]; }).join(" + ");
  }
  function count(x) { return Math.round(x).toLocaleString("en-US"); }

  var SVG = "http://www.w3.org/2000/svg";
  function el(name, attrs, text) {
    var node = document.createElementNS(SVG, name);
    for (var k in attrs) node.setAttribute(k, attrs[k]);
    if (text != null) node.textContent = text;
    return node;
  }

  var X_MIN = 10, PAD = { l: 62, r: 16, t: 10, b: 40 }, WIDTH = 420, HEIGHT = 280;

  function drawChart(svg, key, state, c, total) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var x0 = Math.log10(X_MIN), x1 = Math.log10(total);
    var px = function (k) { return PAD.l + (Math.log10(k) - x0) / (x1 - x0) * (WIDTH - PAD.l - PAD.r); };
    // Sample ranks evenly in log space.
    var ranks = [], last = 0;
    for (var j = 0; j <= 160; j++) {
      var k = Math.round(Math.pow(10, x0 + (x1 - x0) * j / 160));
      if (k !== last) { ranks.push(k); last = k; }
    }
    var pts = ranks.map(function (k) { return estimate(c, k - 1, state.where)[key]; });
    var lo = Infinity, hi = 0;
    pts.forEach(function (p) { lo = Math.min(lo, p.lo); hi = Math.max(hi, p.hi); });
    var y0 = Math.floor(Math.log10(Math.max(lo, 0.001))), y1 = Math.ceil(Math.log10(hi));
    var py = function (v) {
      var t = (Math.log10(Math.max(v, Math.pow(10, y0))) - y0) / (y1 - y0);
      return HEIGHT - PAD.b - t * (HEIGHT - PAD.t - PAD.b);
    };
    for (var d = y0; d <= y1; d++) {
      var v = Math.pow(10, d), y = py(v);
      svg.appendChild(el("line", { x1: PAD.l, x2: WIDTH - PAD.r, y1: y, y2: y, "class": "vzc-grid" }));
      var label = v >= 1 ? "$" + v.toLocaleString("en-US") : "$" + v.toFixed(-d);
      svg.appendChild(el("text", { x: PAD.l - 6, y: y + 4, "text-anchor": "end", "class": "vzc-tick" }, label));
    }
    [10, 100, 1000, total].forEach(function (k) {
      var anchor = k === total ? "end" : "middle";
      svg.appendChild(el("text", { x: px(k), y: HEIGHT - PAD.b + 17, "text-anchor": anchor, "class": "vzc-tick" }, count(k)));
    });
    svg.appendChild(el("text", { x: (PAD.l + WIDTH - PAD.r) / 2, y: HEIGHT - 3, "text-anchor": "middle", "class": "vzc-tick" },
      "Collections included, most used first"));
    var up = "", down = "", line = "";
    ranks.forEach(function (k, i) {
      up += (i ? "L" : "M") + px(k).toFixed(1) + " " + py(pts[i].hi).toFixed(1);
      down = "L" + px(k).toFixed(1) + " " + py(pts[i].lo).toFixed(1) + down;
      line += (i ? "L" : "M") + px(k).toFixed(1) + " " + py(pts[i].mid).toFixed(1);
    });
    svg.appendChild(el("path", { d: up + down + "Z", "class": "vzc-band" }));
    svg.appendChild(el("path", { d: line, "class": "vzc-line" }));
    // Marker at the chosen number of collections: a range bar and a point.
    var m = estimate(c, state.k - 1, state.where)[key], mx = px(state.k);
    svg.appendChild(el("line", { x1: mx, x2: mx, y1: PAD.t, y2: HEIGHT - PAD.b, "class": "vzc-rule" }));
    svg.appendChild(el("line", { x1: mx, x2: mx, y1: py(m.hi), y2: py(m.lo), "class": "vzc-range" }));
    [m.hi, m.lo].forEach(function (v) {
      svg.appendChild(el("line", { x1: mx - 5, x2: mx + 5, y1: py(v), y2: py(v), "class": "vzc-range" }));
    });
    svg.appendChild(el("circle", { cx: mx, cy: py(m.mid), r: 5, "class": "vzc-point" }));
    return { px: px, x0: x0, x1: x1 };
  }

  function build(root, data) {
    var total = data.granules.length;
    var state = { k: Math.min(1000, total), n: 5, where: "in" };
    var cache = {};
    root.innerHTML =
      '<div class="vzc-controls">' +
      '<label>Collections, most used first <output data-out="k"></output>' +
      '<input type="range" data-in="k" min="0" max="1000" step="1"></label>' +
      '<label>Granules per collection <output data-out="n"></output>' +
      '<input type="range" data-in="n" min="0" max="' + (N_STEPS.length - 1) + '" step="1"></label>' +
      '<fieldset><legend>Where the survey runs</legend>' +
      '<label><input type="radio" name="vzc-where" value="in" checked> In us-west-2</label>' +
      '<label><input type="radio" name="vzc-where" value="out"> Outside AWS</label></fieldset>' +
      '</div>' +
      '<p class="vzc-summary" aria-live="polite"></p>' +
      '<div class="vzc-charts">' +
      '<figure class="vzc-run"><figcaption><strong>Cost to run</strong> <span data-out="run"></span><small data-out="runParts"></small></figcaption>' +
      '<svg viewBox="0 0 ' + WIDTH + ' ' + HEIGHT + '" role="img" aria-label="Cost to the executor against the number of collections included"></svg></figure>' +
      '<figure class="vzc-provide"><figcaption><strong>Cost to the data provider</strong> <span data-out="provide"></span><small data-out="provideParts"></small></figcaption>' +
      '<svg viewBox="0 0 ' + WIDTH + ' ' + HEIGHT + '" role="img" aria-label="Cost to the data provider against the number of collections included"></svg></figure>' +
      '</div><div class="vzc-tip" hidden></div>';
    var q = function (sel) { return root.querySelector(sel); };
    var kIn = q('[data-in="k"]'), nIn = q('[data-in="n"]'), tip = q(".vzc-tip");
    // The collections slider is logarithmic: position 0..1000 maps to 10..total.
    var toK = function (pos) { return Math.round(X_MIN * Math.pow(total / X_MIN, pos / 1000)); };
    var toPos = function (k) { return Math.round(1000 * Math.log(k / X_MIN) / Math.log(total / X_MIN)); };
    kIn.value = toPos(state.k); nIn.value = N_STEPS.indexOf(state.n);
    var charts = [["run", q(".vzc-run svg")], ["provide", q(".vzc-provide svg")]];

    function render() {
      var c = cache[state.n] || (cache[state.n] = accumulate(data, state.n));
      var i = state.k - 1, est = estimate(c, i, state.where);
      q('[data-out="k"]').textContent = state.k === total ? "all " + count(total) : "top " + count(state.k);
      q('[data-out="n"]').textContent = state.n;
      kIn.setAttribute("aria-valuetext", state.k + " collections");
      nIn.setAttribute("aria-valuetext", state.n + " granules");
      q(".vzc-summary").textContent =
        count(state.k) + " collections with " + Math.round(100 * c.use[i] / c.use[total - 1]) + "% of recorded use. " +
        count(c.gran[i]) + " granules opened, " + size(est.size) + " in total.";
      charts.forEach(function (ch) {
        var e = est[ch[0]];
        q('[data-out="' + ch[0] + '"]').textContent = money(e.mid) + " (" + money(e.lo) + " to " + money(e.hi) + ")";
        q('[data-out="' + ch[0] + 'Parts"]').textContent = parts(est[ch[0] + "Parts"]);
        ch[2] = drawChart(ch[1], ch[0], state, c, total);
      });
    }

    kIn.addEventListener("input", function () { state.k = toK(+kIn.value); render(); });
    nIn.addEventListener("input", function () { state.n = N_STEPS[+nIn.value]; render(); });
    root.querySelectorAll('[name="vzc-where"]').forEach(function (r) {
      r.addEventListener("change", function () { state.where = r.value; render(); });
    });
    charts.forEach(function (ch) {
      var svg = ch[1];
      var rankAt = function (ev) {
        var box = svg.getBoundingClientRect(), s = ch[2];
        var x = (ev.clientX - box.left) / box.width * WIDTH;
        var t = (x - PAD.l) / (WIDTH - PAD.l - PAD.r);
        return Math.max(X_MIN, Math.min(total, Math.round(Math.pow(10, s.x0 + t * (s.x1 - s.x0)))));
      };
      svg.addEventListener("pointermove", function (ev) {
        var k = rankAt(ev), e = estimate(cache[state.n], k - 1, state.where)[ch[0]];
        tip.textContent = "Top " + count(k) + ": " + money(e.mid) + " (" + money(e.lo) + " to " + money(e.hi) + ")";
        tip.hidden = false;
        var host = root.getBoundingClientRect();
        tip.style.left = Math.min(ev.clientX - host.left + 12, host.width - tip.offsetWidth - 4) + "px";
        tip.style.top = (ev.clientY - host.top - 34) + "px";
      });
      svg.addEventListener("pointerleave", function () { tip.hidden = true; });
      svg.addEventListener("click", function (ev) { state.k = rankAt(ev); kIn.value = toPos(state.k); render(); });
    });
    render();
  }

  var dataPromise;
  function init() {
    var root = document.getElementById("cost-explorer");
    if (!root || root.dataset.ready) return;
    root.dataset.ready = "1";
    var url = new URL("../assets/cost-data.json", SCRIPT_URL);
    dataPromise = dataPromise || fetch(url).then(function (r) {
      if (!r.ok) throw new Error(r.status);
      return r.json();
    });
    dataPromise.then(function (data) { build(root, data); }).catch(function () {
      root.textContent = "The figure could not load its data. The tables on this page hold the same estimates.";
    });
  }
  // Material for MkDocs swaps pages without a reload; document$ fires on each.
  if (window.document$ && window.document$.subscribe) window.document$.subscribe(init);
  else if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
