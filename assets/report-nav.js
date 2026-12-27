/*!
 * ailab report-nav: bottom navigation for ai-lab report pages.
 * Renders 上一集 / 下一集 (by card date), 同主題報告 (same category + shared tags),
 * and 回到所有報告. Data: /podcasts.json. Fails silently on any error.
 * Injected by scripts/inject_report_nav.py via <!-- ailab-report-nav --> block.
 */
(function () {
  "use strict";
  if (window.__ailabReportNav) return;
  window.__ailabReportNav = true;

  var ROOT_ID = "ailab-report-nav";
  var RELATED_MAX = 4;

  function normPath(p) {
    try { p = decodeURIComponent(p); } catch (e) {}
    p = String(p || "").split("?")[0].split("#")[0];
    if (p.indexOf("/ai-lab/") === 0) p = p.slice(7); // GitHub Pages project prefix
    p = p.replace(/\/index\.html?$/i, "/").replace(/\.html?$/i, "");
    if (p.length > 1) p = p.replace(/\/+$/, "");
    if (p.charAt(0) !== "/") p = "/" + p;
    return p;
  }

  function linkPath(link) {
    var l = String(link || "").replace(/^\.\//, "/").replace(/^\.\.\//, "/");
    return normPath(l);
  }

  function hrefFor(link) {
    var l = String(link || "");
    if (/^https?:/i.test(l)) return l;
    return "/" + l.replace(/^\.?\//, "");
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function normTag(t) {
    return String(t || "").toLowerCase()
      .replace(/[（(][^）)]*[）)]/g, "")
      .replace(/[\s\-_·、,，.]/g, "");
  }

  function tagSet(entry) {
    var s = {};
    (entry.tags || []).forEach(function (t) {
      var k = normTag(t);
      if (k) s[k] = true;
    });
    return s;
  }

  var CSS = [
    "#" + ROOT_ID + "{all:initial;display:block;box-sizing:border-box;max-width:960px;margin:40px auto 32px;padding:0 16px;",
    "font-family:system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans TC','PingFang TC','Microsoft JhengHei',sans-serif;",
    "font-size:15px;line-height:1.6;color:#292524;text-align:left;direction:ltr;}",
    "#" + ROOT_ID + " *{box-sizing:border-box;}",
    "#" + ROOT_ID + " .arn-box{background:#ffffff;border:1px solid #d6d3d1;border-radius:14px;padding:20px 22px;",
    "box-shadow:0 1px 3px rgba(0,0,0,.06);}",
    "#" + ROOT_ID + " .arn-pn{display:grid;grid-template-columns:1fr 1fr;gap:12px;}",
    "#" + ROOT_ID + " a.arn-card{display:block;padding:12px 14px;border:1px solid #e7e5e4;border-radius:10px;background:#fafaf9;",
    "color:#1c1917;text-decoration:none;transition:border-color .15s,background .15s;}",
    "#" + ROOT_ID + " a.arn-card:hover,#" + ROOT_ID + " a.arn-card:focus{border-color:#78716c;background:#f5f5f4;text-decoration:none;}",
    "#" + ROOT_ID + " .arn-next{text-align:right;}",
    "#" + ROOT_ID + " .arn-empty{visibility:hidden;}",
    "#" + ROOT_ID + " .arn-label{display:block;font-size:13px;font-weight:600;color:#57534e;margin-bottom:4px;letter-spacing:.02em;}",
    "#" + ROOT_ID + " .arn-title{display:block;font-size:15px;font-weight:600;color:#1c1917;}",
    "#" + ROOT_ID + " .arn-date{display:block;font-size:12px;color:#78716c;margin-top:2px;}",
    "#" + ROOT_ID + " .arn-rel{margin-top:18px;padding-top:16px;border-top:1px solid #e7e5e4;}",
    "#" + ROOT_ID + " .arn-h{display:block;font-size:16px;font-weight:700;color:#1c1917;margin:0 0 8px;}",
    "#" + ROOT_ID + " ul.arn-list{list-style:none;margin:0;padding:0;}",
    "#" + ROOT_ID + " ul.arn-list li{margin:0;padding:7px 0;border-bottom:1px dashed #e7e5e4;display:flex;gap:10px;align-items:baseline;}",
    "#" + ROOT_ID + " ul.arn-list li:last-child{border-bottom:0;}",
    "#" + ROOT_ID + " ul.arn-list a{color:#1d4ed8;text-decoration:none;font-weight:500;flex:1 1 auto;}",
    "#" + ROOT_ID + " ul.arn-list a:hover{text-decoration:underline;}",
    "#" + ROOT_ID + " .arn-meta{flex:0 0 auto;font-size:12px;color:#78716c;white-space:nowrap;}",
    "#" + ROOT_ID + " .arn-cat{display:inline-block;font-size:11px;color:#44403c;background:#f5f5f4;border:1px solid #e7e5e4;",
    "border-radius:999px;padding:0 7px;margin-right:6px;}",
    "#" + ROOT_ID + " .arn-home{margin-top:14px;text-align:center;}",
    "#" + ROOT_ID + " .arn-home a{display:inline-block;padding:7px 18px;border-radius:999px;border:1px solid #a8a29e;",
    "color:#292524;text-decoration:none;font-size:14px;font-weight:600;background:#fff;}",
    "#" + ROOT_ID + " .arn-home a:hover{background:#f5f5f4;}",
    "@media (max-width:640px){#"+ROOT_ID+" .arn-pn{grid-template-columns:1fr;}#"+ROOT_ID+" .arn-next{text-align:left;}",
    "#"+ROOT_ID+" .arn-empty{display:none;}#"+ROOT_ID+" ul.arn-list li{flex-direction:column;gap:2px;}#"+ROOT_ID+" .arn-box{padding:16px;}}"
  ].join("");

  function card(entry, label, arrowBefore, cls) {
    if (!entry) {
      var d = el("div", "arn-card arn-empty " + cls);
      d.setAttribute("aria-hidden", "true");
      return d;
    }
    var a = el("a", "arn-card " + cls);
    a.href = hrefFor(entry.link);
    a.appendChild(el("span", "arn-label", arrowBefore ? "← " + label : label + " →"));
    a.appendChild(el("span", "arn-title", entry.title || ""));
    if (entry.date) a.appendChild(el("span", "arn-date", entry.date));
    return a;
  }

  var GENERIC_FOLDERS = { daily_report: 1, weekly_report: 1, industry: 1, events: 1, knowledge: 1, etf: 1, images: 1 };
  var GENERIC_TAGS = { "ai": 1, "美股": 1, "財報": 1, "財報分析": 1, "價值投資": 1, "產業分析": 1,
    "美股週報": 1, "投資策略": 1, "自由現金流": 1, "現金流": 1, "科技股": 1 };

  function folderOf(link) {
    var p = linkPath(link).split("/");
    return p.length >= 4 ? p[2] : "";
  }

  // Company identity: the company folder name (e.g. "costco") plus tags that name a company folder.
  function entitiesOf(e, companyFolders) {
    var out = {};
    var fo = folderOf(e.link).replace(/_/g, "");
    if (fo && companyFolders[fo]) out[fo] = true;
    var ts = tagSet(e);
    for (var k in ts) if (companyFolders[k]) out[k] = true;
    return out;
  }

  function related(list, cur) {
    var freq = {};
    list.forEach(function (e) {
      var ts = tagSet(e);
      for (var k in ts) freq[k] = (freq[k] || 0) + 1;
    });
    var curTags = tagSet(cur);
    var curFolder = folderOf(cur.link);
    var companyFolder = curFolder && !GENERIC_FOLDERS[curFolder];
    var companyFolders = {};
    list.forEach(function (e) {
      var fo = folderOf(e.link);
      if (fo && !GENERIC_FOLDERS[fo]) companyFolders[fo.replace(/_/g, "")] = true;
    });
    var curEnts = entitiesOf(cur, companyFolders);
    var scored = [];
    list.forEach(function (e, i) {
      if (e === cur) return;
      var tagScore = 0, ts = tagSet(e);
      for (var k in ts) {
        if (!curTags[k]) continue;
        var w = 1 / Math.log(2 + (freq[k] || 0)); // rarer shared tags count more
        if (GENERIC_TAGS[k]) w *= 0.3;
        tagScore += w;
      }
      var sameFolder = companyFolder && folderOf(e.link) === curFolder;
      var same = e.category && cur.category && e.category === cur.category;
      var ents = entitiesOf(e, companyFolders), sharedEnt = 0;
      for (var c in ents) if (curEnts[c]) sharedEnt++;
      var score = tagScore * 6 + (sameFolder ? 2.5 : 0) + (sharedEnt ? 3 : 0) + (same ? 1 : 0);
      if (score <= 0) return;
      scored.push({ e: e, i: i, s: score });
    });
    scored.sort(function (a, b) {
      if (Math.abs(b.s - a.s) > 1e-9) return b.s - a.s;
      var da = a.e.date || "", db = b.e.date || "";
      if (da !== db) return da < db ? 1 : -1;
      return b.i - a.i;
    });
    return scored.slice(0, RELATED_MAX).map(function (x) { return x.e; });
  }

  function render(data) {
    if (!Array.isArray(data) || document.getElementById(ROOT_ID)) return;
    var here = normPath(location.pathname);
    var list = data.filter(function (e) { return e && e.link; });
    var idx = -1;
    for (var i = 0; i < list.length; i++) {
      if (linkPath(list[i].link) === here) { idx = i; break; }
    }
    if (idx < 0) return; // not a known report page

    // chronological order: by date, ties keep podcasts.json order
    var order = list.map(function (e, i) { return { e: e, i: i }; });
    order.sort(function (a, b) {
      var da = a.e.date || "", db = b.e.date || "";
      if (da !== db) return da < db ? -1 : 1;
      return a.i - b.i;
    });
    var cur = list[idx], pos = -1;
    for (var j = 0; j < order.length; j++) if (order[j].e === cur) { pos = j; break; }
    var prev = pos > 0 ? order[pos - 1].e : null;
    var next = pos < order.length - 1 ? order[pos + 1].e : null;

    var root = el("nav", null);
    root.id = ROOT_ID;
    root.setAttribute("aria-label", "報告導覽");
    var style = document.createElement("style");
    style.textContent = CSS;
    root.appendChild(style);
    var box = el("div", "arn-box");
    root.appendChild(box);

    var pn = el("div", "arn-pn");
    pn.appendChild(card(prev, "上一集", true, "arn-prev"));
    pn.appendChild(card(next, "下一集", false, "arn-next"));
    box.appendChild(pn);

    var rel = related(list, cur);
    if (rel.length) {
      var sec = el("div", "arn-rel");
      sec.appendChild(el("div", "arn-h", "同主題報告"));
      var ul = el("ul", "arn-list");
      rel.forEach(function (e) {
        var li = el("li");
        var a = el("a", null, e.title || e.link);
        a.href = hrefFor(e.link);
        li.appendChild(a);
        var meta = el("span", "arn-meta");
        if (e.category) meta.appendChild(el("span", "arn-cat", e.category));
        meta.appendChild(document.createTextNode(e.date || ""));
        li.appendChild(meta);
        ul.appendChild(li);
      });
      sec.appendChild(ul);
      box.appendChild(sec);
    }

    var home = el("div", "arn-home");
    var ha = el("a", null, "回到所有報告");
    ha.href = "/";
    home.appendChild(ha);
    box.appendChild(home);

    document.body.appendChild(root);
  }

  function start() {
    try {
      fetch("/podcasts.json", { credentials: "same-origin" })
        .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
        .then(function (d) { try { render(d); } catch (e) {} })
        .catch(function () {});
    } catch (e) {}
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
