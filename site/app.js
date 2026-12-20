/* הספסל: client-side dashboard. Reads window.SUBS_DATA (built by build_site_data.py). */
(function () {
  "use strict";

  const RAW = window.SUBS_DATA;
  if (!RAW) {
    document.querySelector("main").innerHTML =
      '<p class="empty">לא נמצא data.js. הריצו קודם: python build_site_data.py</p>';
    return;
  }

  // ---------- data ----------
  const ROWS = RAW.rows.map((r) => {
    const o = {};
    RAW.keys.forEach((k, i) => (o[k] = r[i]));
    o.out_ = o.d > 0 ? "up" : o.d < 0 ? "down" : "held";
    o.direct = (o.goals || 0) + (o.ast || 0) > 0;
    return o;
  });

  const POS_HE = { Goalkeeper: "שוער", Defender: "הגנה", Midfielder: "קישור", Attacker: "התקפה" };
  const STATE_HE = { trailing: "בפיגור", level: "תיקו", leading: "ביתרון" };
  const OUT_HE = { up: "שיפור", held: "שמירה", down: "הרעה" };

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const pct = (x) => (isFinite(x) ? Math.round(x * 100) : 0);
  // numbers with signs / scores must not be reordered by the RTL text direction
  const ltr = (s) => `<bdi dir="ltr">${s}</bdi>`;
  const fmtSigned = (x) => ltr(x > 0 ? "+" + x : x < 0 ? "−" + Math.abs(x) : "0");
  const svgEl = (w, h) =>
    `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" style="direction:ltr" role="img">`;

  function tally(rows) {
    const t = { n: rows.length, up: 0, held: 0, down: 0, direct: 0 };
    rows.forEach((r) => { t[r.out_]++; if (r.direct) t.direct++; });
    return t;
  }

  // bar with rounded far end, anchored flat on the baseline (y0). dir: -1 up, +1 down
  function barPath(x, y0, w, h, dir) {
    if (h <= 0) return "";
    const r = Math.min(4, w / 2, h);
    const y1 = y0 + dir * h;
    const s = dir < 0 ? 1 : 0;
    return `M${x},${y0}V${y1 - dir * r}A${r},${r} 0 0 ${s} ${x + r},${y1}` +
      `H${x + w - r}A${r},${r} 0 0 ${s} ${x + w},${y1 - dir * r}V${y0}Z`;
  }

  // ---------- tooltip ----------
  const tip = $("tip");
  function showTip(evt, html) {
    tip.innerHTML = html;
    tip.classList.add("show");
    const pad = 14, r = tip.getBoundingClientRect();
    let x = evt.clientX - r.width - pad, y = evt.clientY - r.height - pad;
    if (x < 8) x = evt.clientX + pad;
    if (y < 8) y = evt.clientY + pad;
    tip.style.left = x + "px";
    tip.style.top = y + "px";
  }
  const hideTip = () => tip.classList.remove("show");
  const ttRows = (pairs) => pairs.map(([k, v]) => `<div class="tt-row"><span>${k}</span><b>${v}</b></div>`).join("");
  function bindTips(container, getHtml) {
    container.querySelectorAll("[data-tip]").forEach((el) => {
      const html = () => getHtml(el.dataset.tip);
      el.addEventListener("mousemove", (e) => showTip(e, html()));
      el.addEventListener("mouseleave", hideTip);
      el.addEventListener("focus", (e) => {
        const b = el.getBoundingClientRect();
        showTip({ clientX: b.left + b.width / 2, clientY: b.top }, html());
      });
      el.addEventListener("blur", hideTip);
    });
  }

  // ---------- table views ----------
  const TABLES = {};
  function refreshTable(id) {
    const btn = document.querySelector(`.table-toggle[data-for="${id}"]`);
    btn.parentElement.querySelector(".data-table")?.remove();
    if (btn.dataset.open !== "1" || !TABLES[id]) return;
    const { head, rows } = TABLES[id];
    btn.insertAdjacentHTML("afterend",
      `<table class="data-table"><thead><tr>${head.map((h) => `<th>${esc(h)}</th>`).join("")}</tr></thead>` +
      `<tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table>`);
  }
  document.querySelectorAll(".table-toggle").forEach((b) => {
    b.addEventListener("click", () => {
      b.dataset.open = b.dataset.open === "1" ? "0" : "1";
      b.textContent = b.dataset.open === "1" ? "הסתר טבלה" : "הצג כטבלה";
      refreshTable(b.dataset.for);
    });
  });

  // ---------- filters ----------
  const F = { season: "", team: "", state: "", pos: "" };
  function fillSelect(sel, options, allLabel) {
    sel.innerHTML = `<option value="">${allLabel}</option>` +
      options.map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join("");
  }
  fillSelect($("fSeason"), Object.entries(RAW.seasons).reverse(), "כל העונות");
  fillSelect($("fTeam"), [...new Set(ROWS.map((r) => r.t))].sort().map((t) => [t, t]), "כל הקבוצות");
  fillSelect($("fPos"), Object.entries(POS_HE), "כל העמדות");
  [["fSeason", "season"], ["fTeam", "team"], ["fState", "state"], ["fPos", "pos"]].forEach(([id, key]) =>
    $(id).addEventListener("change", (e) => { F[key] = e.target.value; boardLimit = 20; renderAll(); }));

  const filtered = (ignore = []) => ROWS.filter((r) =>
    (!F.season || String(r.s) === F.season) &&
    (!F.team || r.t === F.team) &&
    (ignore.includes("state") || !F.state || r.st === F.state) &&
    (ignore.includes("pos") || !F.pos || r.pos === F.pos));

  // ---------- 01 hero ----------
  function renderHero(rows) {
    const t = tally(rows);
    $("heroPct").textContent = t.n ? pct(t.up / t.n) : "–";
    $("tHeld").textContent = t.n ? pct(t.held / t.n) + "%" : "–";
    $("tWorse").textContent = t.n ? pct(t.down / t.n) + "%" : "–";
    $("tDirect").textContent = t.n ? pct(t.direct / t.n) + "%" : "–";
    $("tN").textContent = t.n.toLocaleString("he-IL");
    const games = new Set(rows.map((r) => r.g)).size;
    $("tGames").textContent = games.toLocaleString("he-IL");
    // the headline is the finding itself, and follows the filters
    $("heroLine").textContent = t.n
      ? `${t.up / t.n < 0.4 ? "רק " : ""}${pct(t.up / t.n)}% מהחילופים משפרים את התוצאה. ${pct(t.down / t.n)}% מקלקלים.`
      : "אין חילופים בסינון הזה";
    $("fCount").textContent = `${t.n.toLocaleString("he-IL")} חילופים · ${games} משחקים`;
  }

  // ---------- pulse ----------
  function renderPulse(rows) {
    const host = $("pulse");
    const W = Math.max(320, host.clientWidth), H = 250;
    const m = { l: 8, r: 8, t: 14, b: 34 };
    const mid = m.t + (H - m.t - m.b) / 2, half = (H - m.t - m.b) / 2;
    const bins = Array.from({ length: 90 }, (_, i) => ({ min: i + 1, up: 0, held: 0, down: 0 }));
    rows.forEach((r) => { const i = Math.min(90, Math.max(1, r.m)) - 1; bins[i][r.out_]++; });
    // Halftime (46') dwarfs every other minute. If one minute is far above the rest,
    // scale to the rest and draw that bar clipped, with a break mark and its true value.
    const peaks = bins.flatMap((b) => [b.up, b.down]).sort((a, b) => b - a);
    const rest = bins.filter((b) => Math.max(b.up, b.down) < peaks[0]).flatMap((b) => [b.up, b.down]);
    const restMax = Math.max(1, ...rest);
    const max = peaks[0] > restMax * 1.6 ? Math.ceil(restMax * 1.25) : Math.max(1, peaks[0]);
    const colW = (W - m.l - m.r) / 90, bw = Math.max(1, colW - 2);
    const xOf = (min) => W - m.r - min * colW; // RTL: minute 1 on the right
    let s = svgEl(W, H);
    [0.5, 1].forEach((f) => {
      s += `<line class="gridline" x1="${m.l}" x2="${W - m.r}" y1="${mid - half * f}" y2="${mid - half * f}"/>`;
      s += `<line class="gridline" x1="${m.l}" x2="${W - m.r}" y1="${mid + half * f}" y2="${mid + half * f}"/>`;
    });
    const xHalf = xOf(45);
    s += `<line class="baseline" x1="${xHalf}" x2="${xHalf}" y1="${m.t}" y2="${H - m.b}"/>`;
    s += `<text x="${xHalf + 6}" y="${m.t + 10}" text-anchor="start">מחצית</text>`;
    bins.forEach((b, i) => {
      const x = xOf(b.min) + 1;
      [["up", -1], ["down", 1]].forEach(([k, dir]) => {
        const v = b[k], clipped = v > max, h = (Math.min(v, max) / max) * (half - 2);
        s += `<path class="mark ${k}" d="${barPath(x, mid + dir, bw, h, dir)}"/>`;
        if (clipped) {
          const yb = mid + dir * (h - 12);
          s += `<line class="break" x1="${x - 2}" x2="${x + bw + 2}" y1="${yb - 2}" y2="${yb + 2}"/>`;
          s += `<text class="val" x="${x - 5}" y="${mid + dir * (h - 4)}" text-anchor="end" dominant-baseline="middle">${v}</text>`;
        }
      });
      s += `<rect class="hit" tabindex="-1" data-tip="${i}" x="${x - 1}" y="${m.t}" width="${colW}" height="${H - m.t - m.b}"/>`;
    });
    s += `<line class="baseline" x1="${m.l}" x2="${W - m.r}" y1="${mid}" y2="${mid}"/>`;
    [1, 15, 30, 45, 60, 75, 90].forEach((t) =>
      s += `<text x="${xOf(t) + colW / 2}" y="${H - 12}" text-anchor="middle">${t === 90 ? "90+" : t + "′"}</text>`);
    s += `<text x="${W - m.r}" y="${mid - half + 2}" text-anchor="end" dy="-4">${max}</text>`;
    host.innerHTML = s + "</svg>";
    bindTips(host, (i) => {
      const b = bins[+i], n = b.up + b.held + b.down;
      return `<div class="tt-title">דקה ${b.min === 90 ? "90+" : b.min}</div>` +
        ttRows([["חילופים", n], ["שיפור", b.up], ["שמירה", b.held], ["הרעה", b.down]]);
    });
  }

  // ---------- 02 player board ----------
  let boardLimit = 20;
  const openPlayers = new Set();
  function playerStats(rows) {
    const by = new Map();
    rows.forEach((r) => {
      if (!by.has(r.pid)) by.set(r.pid, { pid: r.pid, name: r.p, teams: new Map(), apps: [] });
      const p = by.get(r.pid);
      p.apps.push(r);
      p.teams.set(r.t, (p.teams.get(r.t) || 0) + 1);
    });
    return [...by.values()].map((p) => {
      const t = tally(p.apps);
      const rated = p.apps.filter((a) => a.rt != null);
      return {
        ...p, ...t,
        team: [...p.teams.entries()].sort((a, b) => b[1] - a[1]).map((e) => e[0]).join(" / "),
        rate: t.up / t.n,
        netRate: pct(t.up / t.n) - pct(t.down / t.n),
        net: p.apps.reduce((s, a) => s + a.gf - a.ga, 0),
        ga: p.apps.reduce((s, a) => s + (a.goals || 0) + (a.ast || 0), 0),
        rating: rated.length ? rated.reduce((s, a) => s + a.rt, 0) / rated.length : null,
      };
    });
  }
  function renderBoard(rows) {
    const minApps = +$("minApps").value, sortBy = $("sortBy").value;
    const q = $("playerSearch").value.trim().toLowerCase();
    let list = playerStats(rows).filter((p) => p.n >= minApps && (!q || (p.name || "").toLowerCase().includes(q)));
    const key = { rate: (p) => p.rate, netRate: (p) => p.netRate, net: (p) => p.net, ga: (p) => p.ga, rating: (p) => p.rating ?? -1, n: (p) => p.n }[sortBy];
    list.sort((a, b) => key(b) - key(a) || b.n - a.n);
    const body = $("boardBody");
    if (!list.length) {
      body.innerHTML = `<tr><td colspan="9" class="empty">אין שחקנים שעומדים בסינון. נסו להוריד את מינימום הכניסות.</td></tr>`;
      $("boardMore").hidden = true;
      return;
    }
    body.innerHTML = list.slice(0, boardLimit).map((p, i) => {
      const w = (v) => (v / p.n) * 100;
      const segs = [["up", p.up], ["held", p.held], ["down", p.down]].filter(([, v]) => v > 0)
        .map(([k, v]) => `<i class="${k}" style="width:${w(v)}%" title="${OUT_HE[k]}: ${v}"></i>`).join("");
      let html = `<tr class="player" data-pid="${p.pid}" tabindex="0" aria-expanded="${openPlayers.has(p.pid)}">
        <td class="num rank">${i + 1}</td>
        <td><div class="pname">${esc(p.name)}</div><div class="pteam">${esc(p.team)}</div></td>
        <td class="num">${p.n}</td>
        <td><div class="seg" role="img" aria-label="שיפור ${p.up}, שמירה ${p.held}, הרעה ${p.down}">${segs}</div></td>
        <td class="num rate">${pct(p.rate)}%</td>
        <td class="num">${fmtSigned(p.netRate)}</td>
        <td class="num">${fmtSigned(p.net)}</td>
        <td class="num">${p.ga}</td>
        <td class="num">${p.rating != null ? p.rating.toFixed(1) : "–"}</td></tr>`;
      if (openPlayers.has(p.pid)) {
        const apps = [...p.apps].sort((a, b) => b.s - a.s || b.r - a.r);
        html += `<tr class="apps"><td colspan="9"><div class="apps-list">${apps.map((a) => `
          <div><span>${esc(RAW.seasons[a.s] || a.s)} · מ׳ ${a.r}</span>
          <span>נגד <b>${esc(a.o)}</b>${a.out ? ` · במקום ${esc(a.out)}` : ""}</span>
          <span>דק׳ ${a.m} · <b>${ltr(`${a.gfa}:${a.gaa}`)}</b> ← <b>${ltr(`${a.gfa + a.gf}:${a.gaa + a.ga}`)}</b></span>
          <span class="tag ${a.out_}">${OUT_HE[a.out_]}${a.goals ? " · ⚽".repeat(a.goals) : ""}${a.ast ? " · בישול" : ""}</span></div>`).join("")}
        </div></td></tr>`;
      }
      return html;
    }).join("");
    $("boardMore").hidden = list.length <= boardLimit;
    body.querySelectorAll("tr.player").forEach((tr) => {
      const toggle = () => {
        const pid = +tr.dataset.pid;
        openPlayers.has(pid) ? openPlayers.delete(pid) : openPlayers.add(pid);
        renderBoard(filtered());
      };
      tr.addEventListener("click", toggle);
      tr.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(); } });
    });
  }
  $("minApps").addEventListener("input", (e) => { $("minAppsOut").textContent = e.target.value; renderBoard(filtered()); });
  $("sortBy").addEventListener("change", () => renderBoard(filtered()));
  $("playerSearch").addEventListener("input", () => renderBoard(filtered()));
  $("boardMore").addEventListener("click", () => { boardLimit += 20; renderBoard(filtered()); });

  // ---------- 03 by minute ----------
  const BUCKETS = [["עד 45", 1, 45], ["46–55", 46, 55], ["56–65", 56, 65], ["66–75", 66, 75], ["76–85", 76, 85], ["86+", 86, 200]];
  function renderByMinute(rows) {
    const host = $("byMinute");
    // Mirrored bars, like the pulse: improved % rises above the line, worsened % drops below.
    // The label on top is the net (improved minus worsened, in points): an early sub has
    // more time left for BOTH outcomes, so the improved rate alone flatters early subs.
    const W = Math.max(260, host.clientWidth), H = 280, m = { l: 6, r: 6, t: 26, b: 44 };
    const data = BUCKETS.map(([label, a, b]) => {
      const t = tally(rows.filter((r) => r.m >= a && r.m <= b));
      const rate = t.n ? t.up / t.n : 0, worse = t.n ? t.down / t.n : 0;
      return { label, ...t, rate, worse, net: pct(rate) - pct(worse) };
    });
    const top = Math.max(0.1, Math.ceil(Math.max(...data.map((d) => Math.max(d.rate, d.worse))) * 10) / 10);
    const plotH = H - m.t - m.b, half = plotH / 2, mid = m.t + half;
    const slot = (W - m.l - m.r) / data.length, bw = Math.min(40, slot * 0.5);
    const h = (v) => (v / top) * (half - 2);
    let s = svgEl(W, H);
    [mid - half, mid + half].forEach((yy) => s += `<line class="gridline" x1="${m.l}" x2="${W - m.r}" y1="${yy}" y2="${yy}"/>`);
    s += `<text x="${W - m.r}" y="${mid - half - 6}" text-anchor="end" class="muted">${pct(top)}%</text>`;
    data.forEach((d, i) => {
      const cx = W - m.r - slot * (i + 0.5), x = cx - bw / 2; // RTL
      s += `<path class="mark up" d="${barPath(x, mid - 1, bw, h(d.rate), -1)}"/>`;
      s += `<path class="mark down" d="${barPath(x, mid + 1, bw, h(d.worse), 1)}"/>`;
      s += `<text x="${cx}" y="${mid - h(d.rate) - 7}" text-anchor="middle" class="val">${d.n ? (d.net > 0 ? "+" : d.net < 0 ? "−" : "") + Math.abs(d.net) : ""}</text>`;
      s += `<text x="${cx}" y="${H - m.b + 18}" text-anchor="middle">${d.label}</text>`;
      s += `<text x="${cx}" y="${H - m.b + 34}" text-anchor="middle" class="muted">n=${d.n}</text>`;
      s += `<rect class="hit" data-tip="${i}" x="${cx - slot / 2}" y="${m.t}" width="${slot}" height="${plotH}"/>`;
    });
    s += `<line class="baseline" x1="${m.l}" x2="${W - m.r}" y1="${mid}" y2="${mid}"/>`;
    host.innerHTML = s + "</svg>";
    bindTips(host, (i) => {
      const d = data[+i];
      return `<div class="tt-title">דקות ${d.label}</div>` +
        ttRows([["חילופים", d.n], ["שיפור", `${pct(d.rate)}%`], ["הרעה", `${pct(d.worse)}%`],
          ["נטו", ltr((d.net > 0 ? "+" : "") + d.net)], ["שמירה", `${pct(d.held / (d.n || 1))}%`]]);
    });
    TABLES.byMinute = { head: ["דקות", "חילופים", "שיפור %", "הרעה %", "נטו", "שמירה %"],
      rows: data.map((d) => [d.label, d.n, pct(d.rate) + "%", pct(d.worse) + "%", d.net, pct(d.held / (d.n || 1)) + "%"]) };
    refreshTable("byMinute");
  }

  // ---------- 04/05 segmented rows ----------
  function renderSegRows(id, groups) {
    const host = $(id);
    host.innerHTML = `<div class="segrows">${groups.map((g, gi) => {
      const parts = [["up", g.up], ["held", g.held], ["down", g.down]];
      return `<div class="segrow">
        <div class="segrow-head"><span>${esc(g.label)}</span><span class="muted">n=${g.n}</span></div>
        <div class="seg seg-lg">${parts.filter(([, v]) => v > 0).map(([k, v]) => {
          const w = (v / g.n) * 100;
          return `<i class="${k}" style="width:${w}%" data-tip="${gi}:${k}" tabindex="0">${w >= 14 ? `<span>${pct(v / g.n)}%</span>` : ""}</i>`;
        }).join("")}</div></div>`;
    }).join("")}
      <div class="legend legend-small"><span><i class="sw sw-up"></i>שיפור</span><span><i class="sw sw-held"></i>שמירה</span><span><i class="sw sw-down"></i>הרעה</span></div>
    </div>`;
    bindTips(host, (key) => {
      const [gi, k] = key.split(":"), g = groups[+gi];
      return `<div class="tt-title">${esc(g.label)} · ${OUT_HE[k]}</div>` +
        ttRows([["חילופים", `${g[k]} מתוך ${g.n}`], ["שיעור", pct(g[k] / g.n) + "%"]]);
    });
    TABLES[id] = { head: ["קבוצה", "חילופים", "שיפור %", "שמירה %", "הרעה %"],
      rows: groups.map((g) => [g.label, g.n, pct(g.up / g.n) + "%", pct(g.held / g.n) + "%", pct(g.down / g.n) + "%"]) };
    refreshTable(id);
  }
  function renderByState() {
    const rows = filtered(["state"]);
    renderSegRows("byState", ["trailing", "level", "leading"].map((k) => ({ label: STATE_HE[k], ...tally(rows.filter((r) => r.st === k)) })).filter((g) => g.n));
  }
  function renderByPos() {
    const rows = filtered(["pos"]);
    renderSegRows("byPos", Object.keys(POS_HE).map((k) => ({ label: POS_HE[k], ...tally(rows.filter((r) => r.pos === k)) })).filter((g) => g.n));
  }

  // ---------- 06 coaches ----------
  function quantile(sorted, q) {
    const i = (sorted.length - 1) * q, lo = Math.floor(i), hi = Math.ceil(i);
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (i - lo);
  }
  function renderCoaches() {
    const rows = filtered(["state", "pos"]);
    const by = new Map();
    rows.forEach((r) => {
      if (!r.c) return;
      if (!by.has(r.c)) by.set(r.c, { name: r.c, teams: new Set(), firsts: [], all: [] });
      const c = by.get(r.c);
      c.teams.add(r.t); c.all.push(r);
      if (r.n === 1) c.firsts.push(r.m);
    });
    const list = [...by.values()].filter((c) => c.firsts.length >= 5).map((c) => {
      const f = [...c.firsts].sort((a, b) => a - b), t = tally(c.all);
      return { ...c, games: f.length, avg: f.reduce((s, v) => s + v, 0) / f.length,
        q1: quantile(f, 0.25), q3: quantile(f, 0.75), rate: t.up / t.n };
    }).sort((a, b) => a.avg - b.avg);

    const host = $("coaches");
    if (!list.length) { host.innerHTML = `<p class="empty">אין מספיק משחקים בסינון הנוכחי.</p>`; return; }
    const lo = 30, hi = 85, pos = (v) => ((Math.min(hi, Math.max(lo, v)) - lo) / (hi - lo)) * 100;
    const ticks = [30, 45, 55, 65, 75, 85];
    host.innerHTML = `<div class="coach-grid">
      <div></div><div class="coach-axis">${ticks.map((t) => `<span style="right:${pos(t)}%">${t}′</span>`).join("")}</div><div class="coach-h">הצלחה</div>
      ${list.map((c, i) => `
        <div class="coach-name"><b>${esc(c.name)}</b><span>${esc([...c.teams].join(" / "))} · ${c.games} משחקים</span></div>
        <div class="coach-track" data-tip="${i}" tabindex="0">
          ${ticks.map((t) => `<i class="tick" style="right:${pos(t)}%"></i>`).join("")}
          <i class="iqr" style="right:${pos(c.q1)}%;width:${pos(c.q3) - pos(c.q1)}%"></i>
          <i class="dot" style="right:${pos(c.avg)}%"></i>
        </div>
        <div class="coach-rate">${pct(c.rate)}%</div>`).join("")}
    </div>`;
    bindTips(host, (i) => {
      const c = list[+i];
      return `<div class="tt-title">${esc(c.name)}</div>` + ttRows([
        ["חילוף ראשון, ממוצע", `דק׳ ${c.avg.toFixed(1)}`],
        ["טווח אמצעי", `${Math.round(c.q1)}–${Math.round(c.q3)}`],
        ["משחקים", c.games], ["הצלחת חילופים", `${pct(c.rate)}% (${c.all.length})`]]);
    });
    TABLES.coaches = { head: ["מאמן", "קבוצה", "משחקים", "חילוף ראשון (ממוצע)", "הצלחה %"],
      rows: list.map((c) => [c.name, [...c.teams].join(" / "), c.games, c.avg.toFixed(1), pct(c.rate) + "%"]) };
    refreshTable("coaches");
  }

  // ---------- render ----------
  function renderAll() {
    const rows = filtered();
    renderHero(rows);
    renderPulse(rows);
    renderBoard(rows);
    renderByMinute(rows);
    renderByState();
    renderByPos();
    renderCoaches();
  }

  const seasons = Object.values(RAW.seasons);
  $("methodData").textContent =
    `${RAW.games} משחקי ליגת העל בעונות ${seasons[0]}–${seasons[seasons.length - 1]}, ` +
    `נתוני אירועים מ־365Scores (שימוש לימודי). משחקים שהוכרעו מחוץ למגרש לא נכללו. עודכן: ${RAW.built}.`;

  // ---------- latest games brought in by the auto-updater ----------
  const recent = RAW.recent || [];
  const dateHe = (iso) => new Date(iso).toLocaleDateString("he-IL", { weekday: "short", day: "numeric", month: "numeric" });
  $("recent").innerHTML = recent.map((g) => `
    <div class="score">
      <span>${esc(g.h)}</span><span class="res">${g.hs}–${g.as}</span><span>${esc(g.a)}</span>
      <small>מחזור ${g.r} · ${esc(dateHe(g.start))} · ${g.subs} חילופים</small>
    </div>`).join("");
  if (recent.length) {
    const g = recent[0];
    $("updated").innerHTML = `עודכן ${esc(RAW.built.split(" ")[0].split("-").reverse().join("."))} · אחרי ` +
      ltr(`${esc(g.h)} ${g.hs}–${g.as} ${esc(g.a)}`);
  }

  let rt;
  window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { const r = filtered(); renderPulse(r); renderByMinute(r); }, 120); });
  renderAll();
})();
