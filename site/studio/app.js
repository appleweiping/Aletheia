/* Aletheia Compiler Studio — Interactive Client Engine */
(function () {
  "use strict";

  const DATA = window.ALETHEIA_STUDIO_DATA || {
    telemetry: { pages: 1063, claims: 1940, v3_mb: 5.93, reduction_pct: 80.1, warm_ms: 482, speedup_x: 12.4, corpus_sha256: "" },
    presets: [],
    spans: [],
    dag: { nodes: [], edges: [], seeds: [] },
    tensions: [],
    retention_samples: [],
    mcp_examples: []
  };

  const SEG_PALETTE_VW = [
    { bg: "var(--blue-fill)", fg: "var(--blue-ink)" },
    { bg: "var(--teal-fill)", fg: "var(--teal-ink)" },
    { bg: "var(--amber-fill)", fg: "var(--amber-ink)" },
    { bg: "var(--slate-fill)", fg: "var(--ink-primary)" }
  ];

  function esc(val) {
    return String(val == null ? "" : val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function tokenize(str) {
    return (str || "")
      .toLowerCase()
      .split(/[^a-z0-9\u3400-\u9fff+\-]+/)
      .filter((t) => t.length >= 2);
  }

  function jaccard(setA, setB) {
    if (!setA.size || !setB.size) return 0;
    let inter = 0;
    for (const x of setA) {
      if (setB.has(x)) inter++;
    }
    return inter === 0 ? 0 : inter / (setA.size + setB.size - inter);
  }

  // Enrich spans once with token sets
  const SPANS = DATA.spans.map((s) => ({
    ...s,
    tokSet: new Set(tokenize(s.title + " " + s.section + " " + s.text + " " + (s.tags || []).join(" ")))
  }));

  const N_DOCS = Math.max(1, SPANS.length);

  function computeIdf(qTokens) {
    const idf = {};
    for (const qt of qTokens) {
      let df = 0;
      for (const s of SPANS) {
        if (s.tokSet.has(qt)) df++;
      }
      idf[qt] = Math.log(1 + (N_DOCS - df + 0.5) / (df + 0.5));
    }
    return idf;
  }

  function runSubmodularVsNaive(query, budgetChars, topK) {
    const qTokens = Array.from(new Set(tokenize(query)));
    const idf = computeIdf(qTokens);

    // Score candidate spans via field-weighted lexical + typed graph bonus
    const scored = SPANS.map((s) => {
      const titleLower = s.title.toLowerCase();
      const secLower = s.section.toLowerCase();
      const bodyLower = s.text.toLowerCase();
      let rel = 0;
      for (const qt of qTokens) {
        const w = idf[qt] || 1.0;
        if (titleLower.includes(qt)) rel += w * 3.4;
        if (secLower.includes(qt)) rel += w * 2.0;
        if (s.tokSet.has(qt)) rel += w * 1.3;
      }
      let naiveHits = 0;
      for (const qt of qTokens) {
        if (bodyLower.includes(qt) || titleLower.includes(qt)) naiveHits += 1;
      }
      return { span: s, rel, naiveHits };
    }).filter((x) => x.rel > 0 || x.naiveHits > 0);

    scored.sort((a, b) => b.rel - a.rel);
    const maxRel = scored.length ? Math.max(1.0, scored[0].rel) : 1.0;

    // 1. Aletheia Lazy-Greedy Submodular Selection
    const vwSelected = [];
    const chosenIds = new Set();
    const coveredQ = new Set();
    let remVw = budgetChars;
    const maxSrc = Math.min(1150, Math.floor(budgetChars * 0.42));

    while (vwSelected.length < topK && remVw >= 120) {
      const effLeft = Math.min(topK - vwSelected.length, Math.max(1, Math.floor(remVw / 140)));
      const allow = Math.min(maxSrc, remVw - 110 * Math.max(0, effLeft - 1));
      if (allow < 100) break;

      let best = null;
      let bestUtil = -1e9;
      let bestTxt = "";

      for (const item of scored.slice(0, 36)) {
        const s = item.span;
        if (chosenIds.has(s.id)) continue;
        const txt = s.text.length > allow ? s.text.slice(0, allow - 2).trim() + " …" : s.text;
        if (!txt) continue;

        let uncov = 0;
        for (const qt of qTokens) {
          if (!coveredQ.has(qt) && s.tokSet.has(qt)) uncov += idf[qt] || 1.0;
        }
        let maxSim = 0;
        for (const prev of vwSelected) {
          const sim = jaccard(s.tokSet, prev.tokSet);
          if (sim > maxSim) maxSim = sim;
        }
        const graphBonus = s.typed_edges > 0 ? 0.45 : 0;
        const marginal = (item.rel / maxRel) * 3.0 + 2.6 * uncov + graphBonus - 3.6 * maxSim;
        const util = marginal / Math.pow(Math.max(140, txt.length), 0.32);

        if (util > bestUtil) {
          bestUtil = util;
          best = s;
          bestTxt = txt;
        }
      }
      if (!best) break;
      chosenIds.add(best.id);
      for (const qt of qTokens) {
        if (best.tokSet.has(qt)) coveredQ.add(qt);
      }
      vwSelected.push({
        ...best,
        excerpt: bestTxt,
        via: vwSelected.length >= Math.ceil(topK * 0.65) && best.typed_edges > 0 ? "typed-ppr" : "bm25f+submod"
      });
      remVw -= bestTxt.length;
    }

    // 2. Baseline Naive Top-K (flat overlap, unpenalized prefix greedy)
    const naivePool = [...scored].sort((a, b) => b.naiveHits - a.naiveHits || b.span.word_count - a.span.word_count);
    const b1Selected = [];
    let remB1 = budgetChars;
    const naiveCap = Math.min(1500, Math.floor(budgetChars * 0.58));
    for (const item of naivePool) {
      if (b1Selected.length >= topK || remB1 < 120) break;
      const s = item.span;
      const allow = Math.min(naiveCap, remB1);
      const rawFull = s.intro_dup || s.text;
      const txt = rawFull.length > allow ? rawFull.slice(0, allow - 2).trim() + " …" : rawFull;
      b1Selected.push({
        ...s,
        excerpt: txt,
        tokSet: new Set(tokenize(txt)),
        via: "top-k-flat"
      });
      remB1 -= txt.length;
    }

    function summarize(list, aspects) {
      const unionToks = new Set();
      let chars = 0;
      for (const it of list) {
        chars += it.excerpt.length;
        for (const t of tokenize(it.title + " " + it.section + " " + it.excerpt)) unionToks.add(t);
      }
      const probeTerms = aspects && aspects.length ? aspects : qTokens;
      let hit = 0;
      for (const a of probeTerms) {
        const sub = tokenize(a);
        if (sub.some((t) => unionToks.has(t))) hit++;
      }
      const cov = probeTerms.length ? hit / probeTerms.length : 1.0;
      const pairs = [];
      for (let i = 0; i < list.length; i++) {
        for (let j = i + 1; j < list.length; j++) {
          pairs.push(jaccard(list[i].tokSet, list[j].tokSet));
        }
      }
      const red = pairs.length ? pairs.reduce((x, y) => x + y, 0) / pairs.length : 0;
      const density = chars > 0 ? (unionToks.size / chars) * 1000 : 0;
      return { cov, red, density, chars };
    }

    const matchedPreset = DATA.presets.find((p) => p.query.toLowerCase() === query.trim().toLowerCase());
    const aspects = matchedPreset ? matchedPreset.aspects : qTokens;

    return {
      vw: { items: vwSelected, stats: summarize(vwSelected, aspects) },
      b1: { items: b1Selected, stats: summarize(b1Selected, aspects) }
    };
  }

  function renderSubmodularLab() {
    const query = document.getElementById("query-input").value;
    const budget = parseInt(document.getElementById("budget-slider").value, 10);
    const topK = parseInt(document.getElementById("topk-slider").value, 10);

    document.getElementById("budget-val").textContent = budget.toLocaleString() + " chars";
    document.getElementById("topk-val").textContent = topK + " slots";

    const res = runSubmodularVsNaive(query, budget, topK);

    // Update KPIs
    document.getElementById("vw-coverage").textContent = (res.vw.stats.cov * 100).toFixed(1) + "%";
    document.getElementById("vw-redundancy").textContent = res.vw.stats.red.toFixed(3);
    document.getElementById("vw-density").textContent = res.vw.stats.density.toFixed(1);
    document.getElementById("vw-chars-used").textContent =
      res.vw.stats.chars.toLocaleString() + " / " + budget.toLocaleString() + " chars";

    document.getElementById("b1-coverage").textContent = (res.b1.stats.cov * 100).toFixed(1) + "%";
    document.getElementById("b1-redundancy").textContent = res.b1.stats.red.toFixed(3);
    document.getElementById("b1-density").textContent = res.b1.stats.density.toFixed(1);
    document.getElementById("b1-chars-used").textContent =
      res.b1.stats.chars.toLocaleString() + " / " + budget.toLocaleString() + " chars";

    // Render Knapsack bars
    function fillBar(elId, items, isVw) {
      const track = document.getElementById(elId);
      track.innerHTML = "";
      items.forEach((it, idx) => {
        const pct = Math.max(8, (it.excerpt.length / budget) * 100);
        const seg = document.createElement("div");
        seg.className = "knapsack-seg";
        const pal = isVw
          ? SEG_PALETTE_VW[idx % SEG_PALETTE_VW.length]
          : { bg: idx > 0 ? "var(--amber-fill)" : "var(--slate-fill)", fg: "var(--amber-ink)" };
        seg.style.width = pct + "%";
        seg.style.background = pal.bg;
        seg.style.color = pal.fg;
        seg.textContent = isVw ? `[W${idx + 1}]` : `Top-${idx + 1}`;
        seg.title = `${it.title} (${it.excerpt.length} chars)`;
        track.appendChild(seg);
      });
    }
    fillBar("vw-knapsack", res.vw.items, true);
    fillBar("b1-knapsack", res.b1.items, false);

    function renderCards(elId, items, isVw) {
      const wrap = document.getElementById(elId);
      wrap.innerHTML = "";
      items.forEach((it, idx) => {
        const div = document.createElement("div");
        div.className = "citation-item";
        const warnHtml =
          isVw && it.warning
            ? `<span class="citation-via dup">${esc(it.warning)}</span>`
            : "";
        div.innerHTML = `
          <div class="citation-top">
            <span class="citation-id">${isVw ? "W" + (idx + 1) : "#" + (idx + 1)}</span>
            <span class="citation-title">${esc(it.title)}</span>
            <span class="citation-via ${isVw ? "" : "dup"}">${esc(it.via)}</span>
            ${warnHtml}
          </div>
          <div class="citation-meta">${esc(it.path)} · § ${esc(it.section)} · sha256:${esc((it.sha256 || "").slice(0, 12))}… (${it.excerpt.length} chars)</div>
          <p class="citation-excerpt">${esc(it.excerpt)}</p>
        `;
        wrap.appendChild(div);
      });
    }
    renderCards("vw-citations", res.vw.items, true);
    renderCards("b1-citations", res.b1.items, false);
  }

  // TAB 2: MERKLE DAG DIRTY-PROPAGATION SIMULATOR
  let activeDagSeed = null;

  function simulateDagFrom(seedId) {
    activeDagSeed = seedId;
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const nodes = DATA.dag.nodes;
    const edges = DATA.dag.edges;
    const dependents = {};
    nodes.forEach((n) => (dependents[n.id] = []));
    edges.forEach((e) => {
      // e.source depends on e.target -> if e.target mutates, e.source gets dirty!
      if (dependents[e.target]) dependents[e.target].push(e.source);
    });

    const waveOf = {};
    const waves = [];
    if (seedId && dependents[seedId] !== undefined) {
      waveOf[seedId] = 0;
      waves.push([seedId]);
      let frontier = [seedId];
      let w = 1;
      while (frontier.length > 0 && w <= 5) {
        const next = [];
        for (const u of frontier) {
          for (const v of dependents[u] || []) {
            if (waveOf[v] === undefined) {
              waveOf[v] = w;
              next.push(v);
            }
          }
        }
        if (next.length) waves.push(next);
        frontier = next;
        w++;
      }
    }

    // Update chip active states
    document.querySelectorAll("#dag-seed-chips .chip-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.seed === seedId);
    });

    const affectedTotal = Object.keys(waveOf).length;
    const reused = Math.max(0, DATA.telemetry.pages - affectedTotal);
    document.getElementById("dag-blast-badge").textContent =
      `Blast Radius: ${affectedTotal} dirty · ${reused.toLocaleString()} cached`;
    document.getElementById("dag-summary-stat").textContent =
      `Re-parsed 1 modified file; propagated Merkle digest across ${Math.max(0, affectedTotal - 1)} downstream dependents`;

    // Render SVG layered graph
    const container = document.getElementById("dag-svg-container");
    const W = 760,
      H = 450;
    const layers = { source: [], concept: [], synthesis: [] };
    nodes.forEach((n) => {
      if (n.type === "source") layers.source.push(n);
      else if (n.type === "concept" || n.type === "entity") layers.concept.push(n);
      else layers.synthesis.push(n);
    });

    const pos = {};
    const colX = { source: 125, concept: 380, synthesis: 635 };
    Object.entries(layers).forEach(([col, list]) => {
      const gap = H / (list.length + 1);
      list.forEach((n, idx) => {
        pos[n.id] = { x: colX[col], y: Math.round(gap * (idx + 1)) };
      });
    });

    const headerCol = isDark ? "#94a3b8" : "#64748b";
    const idleEdgeCol = isDark ? "#334155" : "#cbd5e1";
    const hotEdgeCol = isDark ? "#fbbf24" : "#d97706";

    let svg = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <marker id="dag-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="${isDark ? "#64748b" : "#94a3b8"}"/>
        </marker>
        <marker id="dag-arr-hot" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">
          <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="${hotEdgeCol}"/>
        </marker>
      </defs>
      <text x="125" y="24" text-anchor="middle" font-size="11" font-weight="700" fill="${headerCol}">PRIMARY SOURCES</text>
      <text x="380" y="24" text-anchor="middle" font-size="11" font-weight="700" fill="${headerCol}">CONCEPTS &amp; ENTITIES (SCC)</text>
      <text x="635" y="24" text-anchor="middle" font-size="11" font-weight="700" fill="${headerCol}">ANALYSES &amp; COMPARISONS</text>
    `;

    // Draw propagation edges (from upstream target -> downstream source)
    edges.forEach((e) => {
      const pFrom = pos[e.target];
      const pTo = pos[e.source];
      if (!pFrom || !pTo) return;
      const hot = waveOf[e.target] !== undefined && waveOf[e.source] !== undefined && waveOf[e.source] > waveOf[e.target];
      const stroke = hot ? hotEdgeCol : idleEdgeCol;
      const width = hot ? 2.3 : 1.3;
      const dash = hot ? "" : 'stroke-dasharray="4 3"';
      const marker = hot ? "url(#dag-arr-hot)" : "url(#dag-arr)";
      if (pFrom.x === pTo.x) {
        // Same-column edge: arc cleanly along the right margin of the column without crossing node boxes
        const xStart = pFrom.x + 84;
        const xCtrl = pFrom.x + 114;
        const yMid = Math.round((pFrom.y + pTo.y) / 2);
        svg += `<path d="M ${xStart} ${pFrom.y} Q ${xCtrl} ${yMid} ${xStart + 2} ${pTo.y}" fill="none" stroke="${stroke}" stroke-width="${width}" ${dash} marker-end="${marker}" />`;
      } else if (pFrom.x < pTo.x) {
        svg += `<line x1="${pFrom.x + 84}" y1="${pFrom.y}" x2="${pTo.x - 86}" y2="${pTo.y}" stroke="${stroke}" stroke-width="${width}" ${dash} marker-end="${marker}" />`;
      } else {
        svg += `<line x1="${pFrom.x - 84}" y1="${pFrom.y}" x2="${pTo.x + 86}" y2="${pTo.y}" stroke="${stroke}" stroke-width="${width}" ${dash} marker-end="${marker}" />`;
      }
    });

    // Draw nodes
    nodes.forEach((n) => {
      const p = pos[n.id];
      if (!p) return;
      const wIdx = waveOf[n.id];
      let fill = isDark ? "#182234" : "#ffffff",
        stroke = isDark ? "#475569" : "#64748b",
        textCol = isDark ? "#f1f5f9" : "#0f172a",
        subCol = isDark ? "#94a3b8" : "#64748b";
      if (wIdx === 0) {
        fill = isDark ? "#3b181e" : "#fee2e2";
        stroke = isDark ? "#f87171" : "#dc2626";
        textCol = isDark ? "#fecaca" : "#7f1d1d";
        subCol = isDark ? "#fca5a5" : "#991b1b";
      } else if (wIdx === 1) {
        fill = isDark ? "#382811" : "#fef3c7";
        stroke = isDark ? "#fbbf24" : "#d97706";
        textCol = isDark ? "#fde68a" : "#78350f";
        subCol = isDark ? "#fcd34d" : "#92400e";
      } else if (wIdx >= 2) {
        fill = isDark ? "#15294a" : "#dbeafe";
        stroke = isDark ? "#60a5fa" : "#2563eb";
        textCol = isDark ? "#bfdbfe" : "#1e3a8a";
        subCol = isDark ? "#93c5fd" : "#1d4ed8";
      }
      const shortTitle = n.title.length > 22 ? n.title.slice(0, 21) + "…" : n.title;
      const badge = wIdx !== undefined ? (wIdx === 0 ? "MODIFIED" : `WAVE ${wIdx}`) : `cached`;
      svg += `
        <g class="dag-node" data-node="${esc(n.id)}">
          <rect x="${p.x - 84}" y="${p.y - 20}" width="168" height="40" rx="7" fill="${fill}" stroke="${stroke}" stroke-width="1.8"/>
          <text x="${p.x}" y="${p.y - 3}" text-anchor="middle" font-size="11" font-weight="700" fill="${textCol}">${esc(shortTitle)}</text>
          <text x="${p.x}" y="${p.y + 12}" text-anchor="middle" font-size="9.5" font-family="IBM Plex Mono, monospace" fill="${subCol}">${esc(badge)} · ${esc((n.merkle || "").slice(0, 8))}</text>
        </g>`;
    });
    svg += "</svg>";
    container.innerHTML = svg;

    container.querySelectorAll(".dag-node").forEach((el) => {
      el.addEventListener("click", () => simulateDagFrom(el.dataset.node));
    });

    // Render Wavefront Details
    const byId = {};
    nodes.forEach((n) => (byId[n.id] = n));
    const waveWrap = document.getElementById("dag-wavefront-details");
    waveWrap.innerHTML = "";
    waves.forEach((wList, idx) => {
      wList.forEach((nid) => {
        const n = byId[nid];
        if (!n) return;
        const row = document.createElement("div");
        row.className = "wave-row";
        const cls = idx === 0 ? "wave-0" : idx === 1 ? "wave-1" : "wave-2";
        const label = idx === 0 ? "Seed Edit" : `Wave ${idx}`;
        const mutatedHash = n.merkle.slice(0, 12) + " → " + n.merkle.split("").reverse().join("").slice(0, 12);
        row.innerHTML = `
          <div><span class="wave-badge ${cls}">${label}</span><strong>${esc(n.title)}</strong> <span style="color:var(--ink-muted);font-size:11.5px;">(${esc(n.type)})</span></div>
          <div class="hash-diff">H_merkle: ${esc(mutatedHash)}…</div>
        `;
        waveWrap.appendChild(row);
      });
    });
  }

  // TAB 3: RETENTION PLOT & TENSIONS
  function renderVerifierTab() {
    const tList = document.getElementById("tension-list");
    tList.innerHTML = "";
    DATA.tensions.forEach((t) => {
      const card = document.createElement("div");
      card.className = "tension-card";
      card.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
          <strong style="font-size:12.8px;">${esc((t.kind || "").replace(/_/g, " ").toUpperCase())}</strong>
          <span class="lane-tag warn">subject: ${esc(t.subject)}</span>
        </div>
        <div style="font-family:var(--font-mono);font-size:11.5px;color:var(--ink-secondary);">
          ${esc(t.claim_a)}  ↔  ${esc(t.claim_b)}
        </div>
        <div style="font-size:11.5px;color:var(--ink-muted);margin-top:4px;">
          Shared topical anchors: <code>${esc((t.shared_terms || []).join(", "))}</code>
        </div>
      `;
      tList.appendChild(card);
    });

    const sel = document.getElementById("retention-page-select");
    sel.innerHTML = "";
    DATA.retention_samples.forEach((r, idx) => {
      const opt = document.createElement("option");
      opt.value = String(idx);
      opt.textContent = `${r.title} (${r.type} · k=${r.k_sources}, d=${r.d_citations})`;
      sel.appendChild(opt);
    });
    sel.addEventListener("change", () => drawRetentionCurve(parseInt(sel.value, 10)));
    if (DATA.retention_samples.length) drawRetentionCurve(0);
  }

  function drawRetentionCurve(idx) {
    const sample = DATA.retention_samples[idx];
    if (!sample) return;
    const canvas = document.getElementById("retention-canvas");
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const cssW = canvas.clientWidth || 600;
    const cssH = canvas.clientHeight || 250;
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const W = cssW,
      H = cssH;
    ctx.clearRect(0, 0, W, H);

    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const axisCol = isDark ? "#64748b" : "#94a3b8";
    const textCol = isDark ? "#cbd5e1" : "#334155";
    const tealCol = isDark ? "#2dd4bf" : "#0d9488";
    const amberCol = isDark ? "#fbbf24" : "#d97706";
    const redCol = isDark ? "#f87171" : "#dc2626";

    const padL = 48,
      padR = 24,
      padT = 22,
      padB = 34;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const maxDays = 720;

    // Axes
    ctx.strokeStyle = axisCol;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(padL, padT);
    ctx.lineTo(padL, padT + plotH);
    ctx.lineTo(padL + plotW, padT + plotH);
    ctx.stroke();

    // Threshold line theta = 0.35
    const yTheta = padT + plotH * (1 - 0.35);
    ctx.save();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = redCol;
    ctx.beginPath();
    ctx.moveTo(padL, yTheta);
    ctx.lineTo(padL + plotW, yTheta);
    ctx.stroke();
    ctx.restore();
    ctx.fillStyle = redCol;
    ctx.font = "600 11px IBM Plex Mono, monospace";
    ctx.fillText("stale threshold θ = 0.35", padL + plotW - 175, yTheta - 6);

    // Uncorroborated single-source curve (tau_0, c0=0.55)
    function plotFn(c0, tau, color, dashed) {
      ctx.save();
      if (dashed) ctx.setLineDash([6, 4]);
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      for (let day = 0; day <= maxDays; day += 12) {
        const r = c0 * Math.pow(2, -day / tau);
        const x = padL + (day / maxDays) * plotW;
        const y = padT + plotH * (1 - r);
        if (day === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.restore();
    }

    plotFn(0.55, sample.base_tau, amberCol, true);
    plotFn(sample.c0, sample.tau_eff, tealCol, false);

    // Legend & ticks
    ctx.fillStyle = textCol;
    ctx.font = "600 11px Plus Jakarta Sans, sans-serif";
    ctx.fillText("1.0", 18, padT + 6);
    ctx.fillText("0.5", 18, padT + plotH * 0.5 + 4);
    ctx.fillText("0.0", 18, padT + plotH);
    ctx.fillText("0d", padL, H - 10);
    ctx.fillText("360d", padL + plotW * 0.5 - 14, H - 10);
    ctx.fillText("720d", padL + plotW - 28, H - 10);

    ctx.save();
    ctx.textAlign = "right";
    ctx.fillStyle = tealCol;
    ctx.fillText(`Corroborated (τ_eff = ${sample.tau_eff}d, c₀ = ${sample.c0})`, padL + plotW - 6, padT + 14);
    ctx.fillStyle = amberCol;
    ctx.fillText(`Uncorroborated baseline (τ₀ = ${sample.base_tau}d)`, padL + plotW - 6, padT + 30);
    ctx.restore();

    document.getElementById("retention-meta").textContent =
      `${sample.id} · confidence=${sample.conf_label} (${sample.c0}) · corroborating_sources k=${sample.k_sources} · inbound_citations d=${sample.d_citations} → τ_eff=${sample.tau_eff} days`;
  }

  // TAB 4: MCP INSPECTOR
  function renderMcpTab() {
    const listEl = document.getElementById("mcp-tool-list");
    const wireEl = document.getElementById("mcp-wire-output");
    listEl.innerHTML = "";
    DATA.mcp_examples.forEach((ex, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "mcp-tool-btn" + (idx === 0 ? " active" : "");
      btn.textContent = ex.name;
      btn.addEventListener("click", () => {
        listEl.querySelectorAll(".mcp-tool-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        wireEl.textContent =
          "// ── Client → aletheia mcp (stdio JSON-RPC 2.0) ──\n" +
          JSON.stringify(ex.request, null, 2) +
          "\n\n// ── aletheia mcp → Client (deterministic response) ──\n" +
          JSON.stringify(ex.response, null, 2);
      });
      listEl.appendChild(btn);
    });
    if (DATA.mcp_examples.length) {
      const ex0 = DATA.mcp_examples[0];
      wireEl.textContent =
        "// ── Client → aletheia mcp (stdio JSON-RPC 2.0) ──\n" +
        JSON.stringify(ex0.request, null, 2) +
        "\n\n// ── aletheia mcp → Client (deterministic response) ──\n" +
        JSON.stringify(ex0.response, null, 2);
    }
  }

  // INITIALIZATION
  function init() {
    const t = DATA.telemetry;
    document.getElementById("stat-pages").textContent = t.pages.toLocaleString() + " pages";
    document.getElementById("stat-claims").textContent = t.claims.toLocaleString();
    document.getElementById("stat-size").textContent = `${t.v3_mb} MB (−${t.reduction_pct}%)`;
    document.getElementById("stat-warm").textContent = `${t.warm_ms} ms (${t.speedup_x}×)`;
    if (t.corpus_sha256) {
      document.getElementById("corpus-seal").textContent = `seal: ${t.corpus_sha256.slice(0, 14)}…`;
    }

    // Presets
    const chipWrap = document.getElementById("preset-chips");
    DATA.presets.forEach((p, i) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip-btn" + (i === 0 ? " active" : "");
      btn.textContent = p.label;
      btn.addEventListener("click", () => {
        chipWrap.querySelectorAll(".chip-btn").forEach((c) => c.classList.remove("active"));
        btn.classList.add("active");
        document.getElementById("query-input").value = p.query;
        renderSubmodularLab();
      });
      chipWrap.appendChild(btn);
    });

    document.getElementById("query-input").addEventListener("input", renderSubmodularLab);
    document.getElementById("budget-slider").addEventListener("input", renderSubmodularLab);
    document.getElementById("topk-slider").addEventListener("input", renderSubmodularLab);

    // DAG Seed Chips
    const dagChips = document.getElementById("dag-seed-chips");
    (DATA.dag.seeds || []).forEach((s) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip-btn";
      btn.dataset.seed = s.id;
      btn.textContent = s.label;
      btn.addEventListener("click", () => simulateDagFrom(s.id));
      dagChips.appendChild(btn);
    });

    // Tabs
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach((b) => {
          b.classList.toggle("active", b === btn);
          b.setAttribute("aria-selected", b === btn ? "true" : "false");
        });
        document.querySelectorAll(".tab-panel").forEach((p) => {
          p.classList.toggle("active", p.id === `panel-${target}`);
        });
        if (target === "verifier") {
          const sel = document.getElementById("retention-page-select");
          drawRetentionCurve(parseInt(sel.value || "0", 10));
        }
      });
    });

    // Theme toggle
    const themeBtn = document.getElementById("btn-theme-toggle");
    themeBtn.addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme");
      const next = cur === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      themeBtn.textContent = next === "dark" ? "Light Mode" : "Dark Mode";
      if (activeDagSeed) simulateDagFrom(activeDagSeed);
      const sel = document.getElementById("retention-page-select");
      if (sel && sel.value) drawRetentionCurve(parseInt(sel.value, 10));
    });

    renderSubmodularLab();
    if (DATA.dag.seeds && DATA.dag.seeds.length) {
      simulateDagFrom(DATA.dag.seeds[0].id);
    }
    renderVerifierTab();
    renderMcpTab();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
