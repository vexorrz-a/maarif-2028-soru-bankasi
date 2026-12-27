/**
 * Parametric vector SVG generators for MAARİF 2028.
 * Every diagram is computed directly from structured question parameters so
 * geometry and labels cannot drift from the mathematical/scientific solver.
 *
 * Supported svgSpec.type values:
 *  1. flowchart        - Algorithm flowcharts
 *  2. dagGraph         - Directed/undirected weighted graphs, food webs, networks
 *  3. logicCircuit     - Digital logic gate circuits
 *  4. groupedBarChart  - Grouped categorical bar charts
 *  5. lineChart        - Multi-series line/trend charts
 *  6. coordinatePlot   - Cartesian axes, functions, lines, vectors, kinematics graphs, shaded regions
 *  7. triangleGeom     - Euclidean triangles, segments, right angles, angle arcs, circles
 *  8. circuitDiagram   - Schematic DC electric circuits (resistors, batteries, meters, ground)
 *  9. fluidDiagram     - Fluids / pressure containers, U-tubes, submerged blocks, pistons
 * 10. orbitalDiagram   - Chemistry orbital electron spin boxes (1s, 2s, 2p, 3s, 3p, 4s, 3d)
 * 11. waveDiagram      - Transverse periodic wave profiles (amplitude, wavelength)
 * 12. ecoPyramid       - Trophic energy / biomass ecological pyramid
 */

let svgCounter = 0;

function esc(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function prettySvgText(s) {
  return String(s)
    .replace(/<=/g, '≤')
    .replace(/>=/g, '≥')
    .replace(/!=/g, '≠')
    .replace(/<-/g, '←')
    .replace(/\s\*\s/g, ' · ');
}

function wrapLines(text, maxChars = 22) {
  const words = prettySvgText(text).split(/\s+/);
  const lines = [];
  let cur = '';
  for (const w of words) {
    if (!cur) {
      cur = w;
    } else if ((cur + ' ' + w).length <= maxChars) {
      cur += ' ' + w;
    } else {
      lines.push(cur);
      cur = w;
    }
  }
  if (cur) lines.push(cur);
  return lines;
}

function renderLines(cx, cy, lines, fontSize = 10, fill = '#0F172A', weight = 600, mono = false) {
  const lineH = fontSize * 1.25;
  const startY = cy - ((lines.length - 1) * lineH) / 2;
  const family = mono
    ? "'JetBrains Mono', monospace"
    : "'Plus Jakarta Sans', sans-serif";
  return lines
    .map(
      (ln, idx) =>
        `<text x="${cx}" y="${(startY + idx * lineH).toFixed(1)}" text-anchor="middle" dominant-baseline="central" font-family="${family}" font-size="${fontSize}" font-weight="${weight}" fill="${fill}">${esc(ln)}</text>`,
    )
    .join('');
}

/**
 * 1. Flowchart generator
 */
function renderFlowchart(spec, meta) {
  const uid = `fc_${++svgCounter}`;
  const W = Number(spec.width || 340);
  const H = Number(spec.height || 310);
  const accent = meta?.accentColor || '#1D4ED8';
  const pastel = meta?.pastelBg || '#EFF6FF';
  const border = meta?.borderColor || '#93C5FD';

  const nodeMap = new Map();
  for (const n of spec.nodes) {
    if (!Number.isFinite(n.x) || !Number.isFinite(n.y)) {
      throw new Error(`Invalid node coords in flowchart: ${n.id}`);
    }
    const defaults =
      n.kind === 'decision'
        ? { w: 124, h: 52 }
        : n.kind === 'start' || n.kind === 'end'
          ? { w: 108, h: 30 }
          : { w: 132, h: 36 };
    nodeMap.set(n.id, { ...n, w: n.w || defaults.w, h: n.h || defaults.h });
  }

  function port(node, side) {
    const hw = node.w / 2;
    const hh = node.h / 2;
    if (side === 'top') return { x: node.x, y: node.y - hh };
    if (side === 'bottom') return { x: node.x, y: node.y + hh };
    if (side === 'left') return { x: node.x - hw, y: node.y };
    if (side === 'right') return { x: node.x + hw, y: node.y };
    return { x: node.x, y: node.y };
  }

  const edgeEls = spec.edges
    .map((e) => {
      const a = nodeMap.get(e.from);
      const b = nodeMap.get(e.to);
      if (!a || !b) throw new Error(`Broken flowchart edge: ${e.from} -> ${e.to}`);

      const fromSide = e.fromSide || (b.y > a.y && Math.abs(b.x - a.x) < 20 ? 'bottom' : b.x > a.x ? 'right' : 'left');
      const toSide = e.toSide || (b.y > a.y ? 'top' : b.x < a.x ? 'right' : 'left');
      const p1 = port(a, fromSide);
      const p2 = port(b, toSide);

      let d = '';
      let lx = (p1.x + p2.x) / 2;
      let ly = (p1.y + p2.y) / 2;

      if (e.route === 'right-loop' || e.route === 'left-loop') {
        const laneX =
          e.laneX ??
          (e.route === 'right-loop'
            ? Math.max(p1.x, p2.x) + (e.offset || 36)
            : Math.min(p1.x, p2.x) - (e.offset || 36));
        d = `M ${p1.x} ${p1.y} L ${laneX} ${p1.y} L ${laneX} ${p2.y} L ${p2.x} ${p2.y}`;
        lx = laneX + (e.route === 'right-loop' ? -16 : 16);
        ly = (p1.y + p2.y) / 2;
      } else if (e.route === 'step-mid') {
        const midY = e.midY ?? (p1.y + p2.y) / 2;
        d = `M ${p1.x} ${p1.y} L ${p1.x} ${midY} L ${p2.x} ${midY} L ${p2.x} ${p2.y}`;
        lx = (p1.x + p2.x) / 2;
        ly = midY;
      } else if (e.route === 'step-down' || ((fromSide === 'left' || fromSide === 'right') && toSide === 'top')) {
        d = `M ${p1.x} ${p1.y} L ${p2.x} ${p1.y} L ${p2.x} ${p2.y}`;
        lx = (p1.x + p2.x) / 2;
        ly = p1.y - 8;
      } else if (fromSide === 'bottom' && (toSide === 'left' || toSide === 'right')) {
        d = `M ${p1.x} ${p1.y} L ${p1.x} ${p2.y} L ${p2.x} ${p2.y}`;
        lx = p1.x + (p2.x > p1.x ? 18 : -18);
        ly = p2.y - 8;
      } else if (e.route === 'ortho' && Math.abs(p1.x - p2.x) > 4) {
        const midY = e.midY ?? (p1.y + p2.y) / 2;
        d = `M ${p1.x} ${p1.y} L ${p1.x} ${midY} L ${p2.x} ${midY} L ${p2.x} ${p2.y}`;
        lx = (p1.x + p2.x) / 2;
        ly = midY - 7;
      } else {
        d = `M ${p1.x} ${p1.y} L ${p2.x} ${p2.y}`;
        if (Math.abs(p1.x - p2.x) < 4) lx = p1.x + 18;
      }

      if (e.labelDx) lx += e.labelDx;
      if (e.labelDy) ly += e.labelDy;

      const badgeW = e.label ? Math.max(30, e.label.length * 5.6 + 10) : 30;
      const labelSvg = e.label
        ? `<rect class="edge-label-pill" x="${(lx - badgeW / 2).toFixed(1)}" y="${(ly - 8).toFixed(1)}" width="${badgeW.toFixed(1)}" height="15" rx="4" fill="#FFFFFF" stroke="${border}" stroke-width="0.8"/><text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.2" font-weight="700" fill="${e.label === 'Evet' ? '#15803D' : e.label === 'Hayır' ? '#BE123C' : accent}">${esc(prettySvgText(e.label))}</text>`
        : '';

      return `<path d="${d}" fill="none" stroke="#334155" stroke-width="1.35" stroke-linejoin="round" marker-end="url(#${uid}_arr)"/>${labelSvg}`;
    })
    .join('');

  const nodeEls = Array.from(nodeMap.values())
    .map((n) => {
      const x = n.x - n.w / 2;
      const y = n.y - n.h / 2;
      if (n.kind === 'start' || n.kind === 'end') {
        const fill = n.kind === 'start' ? accent : '#0F172A';
        return `<rect x="${x}" y="${y}" width="${n.w}" height="${n.h}" rx="${n.h / 2}" fill="${fill}"/>${renderLines(n.x, n.y, [prettySvgText(n.label)], 9.5, '#FFFFFF', 700)}`;
      }
      if (n.kind === 'decision') {
        const pts = `${n.x},${y} ${n.x + n.w / 2},${n.y} ${n.x},${y + n.h} ${n.x - n.w / 2},${n.y}`;
        const lines = wrapLines(n.label, 16);
        return `<polygon points="${pts}" fill="${pastel}" stroke="${accent}" stroke-width="1.5"/>${renderLines(n.x, n.y, lines, 9.2, '#0F172A', 700, true)}`;
      }
      if (n.kind === 'io') {
        const skew = 10;
        const pts = `${x + skew},${y} ${x + n.w},${y} ${x + n.w - skew},${y + n.h} ${x},${y + n.h}`;
        const lines = wrapLines(n.label, 20);
        return `<polygon points="${pts}" fill="#F8FAFC" stroke="#475569" stroke-width="1.35"/>${renderLines(n.x, n.y, lines, 9.2, '#0F172A', 600, true)}`;
      }
      const lines = wrapLines(n.label, 22);
      return `<rect x="${x}" y="${y}" width="${n.w}" height="${n.h}" rx="6" fill="#FFFFFF" stroke="#334155" stroke-width="1.35"/>${renderLines(n.x, n.y, lines, 9.2, '#0F172A', 600, true)}`;
    })
    .join('');

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="Algoritma Akış Şeması">
    <defs>
      <marker id="${uid}_arr" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#334155"/>
      </marker>
    </defs>
    ${edgeEls}
    ${nodeEls}
  </svg>`;
}

/**
 * 2. Weighted directed graph (DAG / Network / Food Web) generator
 * Supports optional e.weight (omit for unweighted food webs) and e.labelT (0..1).
 */
function renderDagGraph(spec, meta) {
  const uid = `dg_${++svgCounter}`;
  const W = Number(spec.width || 320);
  const H = Number(spec.height || 180);
  const accent = meta?.accentColor || '#1D4ED8';
  const pastel = meta?.pastelBg || '#EFF6FF';
  const r = Number(spec.nodeRadius || 16);

  const map = new Map(spec.nodes.map((n) => [n.id, n]));

  const edgesSvg = spec.edges
    .map((e) => {
      const a = map.get(e.from);
      const b = map.get(e.to);
      if (!a || !b) throw new Error(`Invalid DAG edge ${e.from}->${e.to}`);
      const ra = a.rx || r;
      const rb = b.rx || r;
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dist = Math.hypot(dx, dy) || 1;
      const ux = dx / dist;
      const uy = dy / dist;
      const x1 = a.x + ux * (ra + 1);
      const y1 = a.y + uy * (r + 1);
      const x2 = b.x - ux * (rb + 3);
      const y2 = b.y - uy * (r + 3);

      const curve = Number(e.curve || 0);
      const t = e.labelT ?? 0.5;
      const mx = (x1 + x2) / 2 - uy * curve;
      const my = (y1 + y2) / 2 + ux * curve;
      const d = curve
        ? `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`
        : `M ${x1.toFixed(1)} ${y1.toFixed(1)} L ${x2.toFixed(1)} ${y2.toFixed(1)}`;

      const lx = curve
        ? (1 - t) * (1 - t) * x1 + 2 * (1 - t) * t * mx + t * t * x2
        : x1 + (x2 - x1) * t;
      const ly = curve
        ? (1 - t) * (1 - t) * y1 + 2 * (1 - t) * t * my + t * t * y2
        : y1 + (y2 - y1) * t;

      const hasWeight = e.weight !== undefined && e.weight !== null && e.weight !== '';
      const weightSvg = hasWeight
        ? `<circle class="dag-weight-badge" cx="${lx.toFixed(1)}" cy="${ly.toFixed(1)}" r="9.5" fill="#FFFFFF" stroke="${accent}" stroke-width="1.1"/>
           <text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="9" font-weight="700" fill="${accent}">${esc(e.weight)}</text>`
        : '';

      return `<path d="${d}" fill="none" stroke="#475569" stroke-width="1.4" marker-end="url(#${uid}_arr)"/>${weightSvg}`;
    })
    .join('');

  const nodesSvg = spec.nodes
    .map((n) => {
      const lbl = String(n.label || n.id);
      if (lbl.length > 3 || n.pill) {
        const w = Math.max(46, lbl.length * 6.5 + 14);
        const h = 24;
        return `<rect x="${(n.x - w / 2).toFixed(1)}" y="${(n.y - h / 2).toFixed(1)}" width="${w.toFixed(1)}" height="${h}" rx="12" fill="${pastel}" stroke="${accent}" stroke-width="1.5"/>
          <text x="${n.x}" y="${n.y}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.8" font-weight="700" fill="#0F172A">${esc(lbl)}</text>`;
      }
      return `<circle cx="${n.x}" cy="${n.y}" r="${r}" fill="${pastel}" stroke="${accent}" stroke-width="1.6"/>
        <text x="${n.x}" y="${n.y}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="11" font-weight="800" fill="#0F172A">${esc(lbl)}</text>`;
    })
    .join('');

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Yönlü Ağ Diyagramı')}">
    <defs>
      <marker id="${uid}_arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#475569"/>
      </marker>
    </defs>
    ${edgesSvg}
    ${nodesSvg}
  </svg>`;
}

/**
 * 3. Logic circuit diagram
 */
function renderLogicCircuit(spec, meta) {
  const uid = `lc_${++svgCounter}`;
  const W = Number(spec.width || 320);
  const H = Number(spec.height || 145);
  const accent = meta?.accentColor || '#1D4ED8';
  const pastel = meta?.pastelBg || '#EFF6FF';

  const pts = new Map();
  for (const inp of spec.inputs) pts.set(inp.id, { x: inp.x + 14, y: inp.y });
  for (const g of spec.gates) pts.set(g.id, { x: g.x, y: g.y, w: 48, h: 28 });
  pts.set('OUT', { x: spec.output.x - 16, y: spec.output.y, isOut: true });

  const connSvg = spec.connections
    .map((c) => {
      const a = pts.get(c.from);
      const b = pts.get(c.to);
      if (!a || !b) throw new Error(`Invalid logic connection ${c.from}->${c.to}`);
      const x1 = a.w ? a.x + a.w / 2 : a.x;
      const y1 = a.y;
      const x2 = b.w ? b.x - b.w / 2 : b.x;
      const y2 = b.y + (c.portOffset || 0);
      const midX = (x1 + x2) / 2;
      const marker = b.isOut ? ` marker-end="url(#${uid}_arr)"` : '';
      return `<path d="M ${x1} ${y1} L ${midX} ${y1} L ${midX} ${y2} L ${x2} ${y2}" fill="none" stroke="#334155" stroke-width="1.4"${marker}/>`;
    })
    .join('');

  const inSvg = spec.inputs
    .map(
      (i) => `<rect x="${i.x - 12}" y="${i.y - 11}" width="26" height="22" rx="4" fill="#FFFFFF" stroke="#334155" stroke-width="1.3"/>
        <text x="${i.x + 1}" y="${i.y}" text-anchor="middle" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="10.5" font-weight="700" fill="#0F172A">${esc(i.label)}</text>`,
    )
    .join('');

  const gateSvg = spec.gates
    .map(
      (g) => `<rect x="${g.x - 24}" y="${g.y - 14}" width="48" height="28" rx="6" fill="${pastel}" stroke="${accent}" stroke-width="1.5"/>
        <text x="${g.x}" y="${g.y}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="9.2" font-weight="800" fill="${accent}">${esc(g.kind)}</text>`,
    )
    .join('');

  const outSvg = `<rect x="${spec.output.x - 16}" y="${spec.output.y - 12}" width="32" height="24" rx="12" fill="${accent}"/>
    <text x="${spec.output.x}" y="${spec.output.y}" text-anchor="middle" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="10" font-weight="700" fill="#FFFFFF">${esc(spec.output.label)}</text>`;

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="Mantık Kapısı Devresi">
    <defs>
      <marker id="${uid}_arr" viewBox="0 0 10 10" refX="7.5" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto">
        <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#334155"/>
      </marker>
    </defs>
    ${connSvg}${inSvg}${gateSvg}${outSvg}
  </svg>`;
}

/**
 * 4. Grouped bar chart
 */
function renderGroupedBarChart(spec, meta) {
  const W = Number(spec.width || 330);
  const H = Number(spec.height || 185);
  const padL = 40;
  const padR = 14;
  const padT = 34;
  const padB = 34;
  const chartW = W - padL - padR;
  const chartH = H - padT - padB;
  const maxY = Number(spec.maxY);
  const stepY = Number(spec.stepY || maxY / 4);

  let gridSvg = '';
  for (let yv = 0; yv <= maxY + 1e-9; yv += stepY) {
    const py = padT + chartH - (yv / maxY) * chartH;
    gridSvg += `<line x1="${padL}" y1="${py.toFixed(1)}" x2="${W - padR}" y2="${py.toFixed(1)}" stroke="#E2E8F0" stroke-width="1"/>
      <text x="${padL - 5}" y="${py.toFixed(1)}" text-anchor="end" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="8.2" fill="#475569">${Math.round(yv * 10) / 10}</text>`;
  }

  const nCat = spec.categories.length;
  const nSer = spec.series.length;
  const catW = chartW / nCat;
  const barW = Math.min(22, (catW * 0.72) / nSer);

  let barsSvg = '';
  spec.categories.forEach((cat, ci) => {
    const cx = padL + ci * catW + catW / 2;
    const totalGroupW = nSer * barW + (nSer - 1) * 3;
    const startX = cx - totalGroupW / 2;
    spec.series.forEach((ser, si) => {
      const val = Number(ser.values[ci]);
      const bh = (val / maxY) * chartH;
      const bx = startX + si * (barW + 3);
      const by = padT + chartH - bh;
      barsSvg += `<rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="2.5" fill="${ser.color || meta?.accentColor || '#1D4ED8'}"/>
        <text x="${(bx + barW / 2).toFixed(1)}" y="${(by - 5).toFixed(1)}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="7.6" font-weight="700" fill="#0F172A">${val}</text>`;
    });
    barsSvg += `<text x="${cx.toFixed(1)}" y="${padT + chartH + 14}" text-anchor="middle" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.4" font-weight="600" fill="#334155">${esc(cat)}</text>`;
  });

  let legendX = padL;
  const legendSvg = spec.series
    .map((ser) => {
      const col = ser.color || meta?.accentColor || '#1D4ED8';
      const el = `<rect x="${legendX}" y="9" width="9" height="9" rx="2" fill="${col}"/><text x="${legendX + 13}" y="13.5" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.2" font-weight="600" fill="#334155">${esc(ser.name)}</text>`;
      legendX += 18 + ser.name.length * 5.0;
      return el;
    })
    .join('');

  const unitSvg = spec.unit
    ? `<text x="${W - padR}" y="13.5" text-anchor="end" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="7.6" font-weight="600" fill="#64748B">${esc(spec.unit)}</text>`
    : '';

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Veri Grafiği')}">
    ${legendSvg}${unitSvg}
    ${gridSvg}
    <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + chartH}" stroke="#334155" stroke-width="1.2"/>
    <line x1="${padL}" y1="${padT + chartH}" x2="${W - padR}" y2="${padT + chartH}" stroke="#334155" stroke-width="1.2"/>
    ${barsSvg}
  </svg>`;
}

/**
 * 5. Multi-series line chart
 */
function renderLineChart(spec, meta) {
  const W = Number(spec.width || 330);
  const H = Number(spec.height || 185);
  const padL = 40;
  const padR = 16;
  const padT = 34;
  const padB = 32;
  const chartW = W - padL - padR;
  const chartH = H - padT - padB;
  const minY = Number(spec.minY || 0);
  const maxY = Number(spec.maxY);
  const stepY = Number(spec.stepY || (maxY - minY) / 4);

  let gridSvg = '';
  for (let yv = minY; yv <= maxY + 1e-9; yv += stepY) {
    const py = padT + chartH - ((yv - minY) / (maxY - minY)) * chartH;
    gridSvg += `<line x1="${padL}" y1="${py.toFixed(1)}" x2="${W - padR}" y2="${py.toFixed(1)}" stroke="#E2E8F0" stroke-width="1"/>
      <text x="${padL - 5}" y="${py.toFixed(1)}" text-anchor="end" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="8.2" fill="#475569">${Math.round(yv * 10) / 10}</text>`;
  }

  const nX = spec.categories.length;
  const xPad = 14;
  const xAt = (idx) => padL + xPad + (nX === 1 ? (chartW - 2 * xPad) / 2 : (idx / (nX - 1)) * (chartW - 2 * xPad));
  const yAt = (val) => padT + chartH - ((val - minY) / (maxY - minY)) * chartH;

  const xLabelsSvg = spec.categories
    .map(
      (c, i) =>
        `<text x="${xAt(i).toFixed(1)}" y="${padT + chartH + 14}" text-anchor="middle" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.4" font-weight="600" fill="#334155">${esc(c)}</text>`,
    )
    .join('');

  let seriesSvg = '';
  spec.series.forEach((ser, si) => {
    const col = ser.color || meta?.accentColor || '#BE123C';
    const pts = ser.values.map((v, i) => [xAt(i), yAt(Number(v)), Number(v)]);
    const d = pts.map((pt, i) => `${i === 0 ? 'M' : 'L'} ${pt[0].toFixed(1)} ${pt[1].toFixed(1)}`).join(' ');
    const dash = ser.dashed ? ' stroke-dasharray="5 3"' : '';
    seriesSvg += `<path d="${d}" fill="none" stroke="${col}" stroke-width="2"${dash}/>`;
    pts.forEach(([px, py, val]) => {
      const dy = si % 2 === 0 ? -9 : 11;
      seriesSvg += `<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="3.4" fill="#FFFFFF" stroke="${col}" stroke-width="1.8"/>
        <text x="${px.toFixed(1)}" y="${(py + dy).toFixed(1)}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="7.6" font-weight="700" fill="${col}">${val}</text>`;
    });
  });

  let legendX = padL;
  const legendSvg = spec.series
    .map((ser) => {
      const col = ser.color || meta?.accentColor || '#BE123C';
      const el = `<line x1="${legendX}" y1="13" x2="${legendX + 12}" y2="13" stroke="${col}" stroke-width="2.2"${ser.dashed ? ' stroke-dasharray="3 2"' : ''}/><text x="${legendX + 16}" y="13.5" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.2" font-weight="600" fill="#334155">${esc(ser.name)}</text>`;
      legendX += 22 + ser.name.length * 5.0;
      return el;
    })
    .join('');

  const unitSvg = spec.unit
    ? `<text x="${W - padR}" y="13.5" text-anchor="end" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="7.6" font-weight="600" fill="#64748B">${esc(spec.unit)}</text>`
    : '';

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Çizgi Grafiği')}">
    ${legendSvg}${unitSvg}
    ${gridSvg}
    <line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + chartH}" stroke="#334155" stroke-width="1.2"/>
    <line x1="${padL}" y1="${padT + chartH}" x2="${W - padR}" y2="${padT + chartH}" stroke="#334155" stroke-width="1.2"/>
    ${xLabelsSvg}
    ${seriesSvg}
  </svg>`;
}

/**
 * 6. Cartesian coordinate plot (functions, analytic geometry, vectors, v-t/x-t kinematics, P-V/rate curves)
 */
function renderCoordinatePlot(spec, meta) {
  const uid = `cp_${++svgCounter}`;
  const W = Number(spec.width || 320);
  const H = Number(spec.height || 200);
  const padL = Number(spec.padL ?? 36);
  const padR = Number(spec.padR ?? 22);
  const padT = Number(spec.padT ?? 22);
  const padB = Number(spec.padB ?? 28);
  const accent = meta?.accentColor || '#1D4ED8';
  const pastel = meta?.pastelBg || '#EFF6FF';

  const xMin = Number(spec.xMin ?? -4);
  const xMax = Number(spec.xMax ?? 6);
  const yMin = Number(spec.yMin ?? -3);
  const yMax = Number(spec.yMax ?? 6);
  const xStep = Number(spec.xStep ?? 1);
  const yStep = Number(spec.yStep ?? 1);

  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const sx = (x) => padL + ((Number(x) - xMin) / (xMax - xMin)) * plotW;
  const sy = (y) => padT + plotH - ((Number(y) - yMin) / (yMax - yMin)) * plotH;

  let gridSvg = '';
  for (let x = Math.ceil(xMin / xStep) * xStep; x <= xMax + 1e-9; x += xStep) {
    const px = sx(x);
    gridSvg += `<line x1="${px.toFixed(1)}" y1="${padT}" x2="${px.toFixed(1)}" y2="${padT + plotH}" stroke="#E2E8F0" stroke-width="0.9"/>`;
  }
  for (let y = Math.ceil(yMin / yStep) * yStep; y <= yMax + 1e-9; y += yStep) {
    const py = sy(y);
    gridSvg += `<line x1="${padL}" y1="${py.toFixed(1)}" x2="${padL + plotW}" y2="${py.toFixed(1)}" stroke="#E2E8F0" stroke-width="0.9"/>`;
  }

  const xAxisY = yMin <= 0 && yMax >= 0 ? sy(0) : padT + plotH;
  const yAxisX = xMin <= 0 && xMax >= 0 ? sx(0) : padL;

  let ticksSvg = '';
  const showXLabels = spec.showXLabels !== false;
  const showYLabels = spec.showYLabels !== false;
  if (showXLabels) {
    const xTicks = spec.xTicks || [];
    const listX = xTicks.length
      ? xTicks
      : (() => {
          const arr = [];
          for (let x = Math.ceil(xMin / xStep) * xStep; x <= xMax + 1e-9; x += xStep) {
            const rx = Math.round(x * 100) / 100;
            if (Math.abs(rx) > 1e-9 || xMin > 0 || yMin > 0) arr.push(rx);
          }
          return arr;
        })();
    for (const x of listX) {
      const px = sx(x);
      ticksSvg += `<line x1="${px.toFixed(1)}" y1="${(xAxisY - 3).toFixed(1)}" x2="${px.toFixed(1)}" y2="${(xAxisY + 3).toFixed(1)}" stroke="#334155" stroke-width="1"/>
        <text x="${px.toFixed(1)}" y="${(xAxisY + 13).toFixed(1)}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="7.8" fill="#475569">${x}</text>`;
    }
  }
  if (showYLabels) {
    const yTicks = spec.yTicks || [];
    const listY = yTicks.length
      ? yTicks
      : (() => {
          const arr = [];
          for (let y = Math.ceil(yMin / yStep) * yStep; y <= yMax + 1e-9; y += yStep) {
            const ry = Math.round(y * 100) / 100;
            if (Math.abs(ry) > 1e-9 || xMin > 0 || yMin > 0) arr.push(ry);
          }
          return arr;
        })();
    for (const y of listY) {
      const py = sy(y);
      ticksSvg += `<line x1="${(yAxisX - 3).toFixed(1)}" y1="${py.toFixed(1)}" x2="${(yAxisX + 3).toFixed(1)}" y2="${py.toFixed(1)}" stroke="#334155" stroke-width="1"/>
        <text x="${(yAxisX - 6).toFixed(1)}" y="${py.toFixed(1)}" text-anchor="end" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="7.8" fill="#475569">${y}</text>`;
    }
  }

  const shadedSvg = (spec.shadedPolygons || [])
    .map((poly) => {
      const pts = poly.points.map(([x, y]) => `${sx(x).toFixed(1)},${sy(y).toFixed(1)}`).join(' ');
      return `<polygon points="${pts}" fill="${poly.fill || pastel}" fill-opacity="${poly.opacity ?? 0.7}" stroke="${poly.stroke || 'none'}" stroke-width="1"/>`;
    })
    .join('');

  const polylinesSvg = (spec.polylines || [])
    .map((pl) => {
      const col = pl.color || accent;
      const d = pl.points
        .map(([x, y], idx) => `${idx === 0 ? 'M' : 'L'} ${sx(x).toFixed(1)} ${sy(y).toFixed(1)}`)
        .join(' ');
      const dash = pl.dashed ? ' stroke-dasharray="5 3"' : '';
      const arr = pl.arrow ? ` marker-end="url(#${uid}_arr_accent)"` : '';
      let lblSvg = '';
      if (pl.label) {
        const ref = pl.labelPos || pl.points[pl.points.length - 1];
        lblSvg = `<text x="${(sx(ref[0]) + (pl.labelDx || 6)).toFixed(1)}" y="${(sy(ref[1]) + (pl.labelDy || -7)).toFixed(1)}" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.6" font-weight="700" fill="${col}">${esc(prettySvgText(pl.label))}</text>`;
      }
      return `<path d="${d}" fill="none" stroke="${col}" stroke-width="${pl.width || 2}"${dash}${arr}/>${lblSvg}`;
    })
    .join('');

  const linesSvg = (spec.lines || [])
    .map((ln) => {
      const col = ln.color || accent;
      const x1 = sx(ln.x1);
      const y1 = sy(ln.y1);
      const x2 = sx(ln.x2);
      const y2 = sy(ln.y2);
      const dash = ln.dashed ? ' stroke-dasharray="4 3"' : '';
      const arr = ln.arrow ? ` marker-end="url(#${uid}_arr_accent)"` : '';
      let lblSvg = '';
      if (ln.label) {
        const t = ln.labelT ?? 0.55;
        const lx = x1 + (x2 - x1) * t + (ln.labelDx || 6);
        const ly = y1 + (y2 - y1) * t + (ln.labelDy || -8);
        lblSvg = `<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.5" font-weight="700" fill="${col}">${esc(prettySvgText(ln.label))}</text>`;
      }
      return `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${col}" stroke-width="${ln.width || 2}"${dash}${arr}/>${lblSvg}`;
    })
    .join('');

  const ptsSvg = (spec.points || [])
    .map((pt) => {
      const px = sx(pt.x);
      const py = sy(pt.y);
      const col = pt.color || accent;
      const fill = pt.hollow ? '#FFFFFF' : col;
      const lbl = pt.label
        ? `<text x="${(px + (pt.dx ?? 8)).toFixed(1)}" y="${(py + (pt.dy ?? -8)).toFixed(1)}" text-anchor="middle" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.4" font-weight="700" fill="#0F172A">${esc(prettySvgText(pt.label))}</text>`
        : '';
      return `<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="3.4" fill="${fill}" stroke="${col}" stroke-width="1.6"/>${lbl}`;
    })
    .join('');

  const annSvg = (spec.annotations || [])
    .map(
      (a) =>
        `<text x="${sx(a.x).toFixed(1)}" y="${sy(a.y).toFixed(1)}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.4" font-weight="700" fill="${a.color || '#334155'}">${esc(prettySvgText(a.text))}</text>`,
    )
    .join('');

  const xAxisLabel = spec.xLabel || 'x';
  const yAxisLabel = spec.yLabel || 'y';

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Koordinat Grafiği')}">
    <defs>
      <marker id="${uid}_arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto">
        <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#334155"/>
      </marker>
      <marker id="${uid}_arr_accent" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="${accent}"/>
      </marker>
    </defs>
    ${gridSvg}
    ${shadedSvg}
    <line x1="${padL}" y1="${xAxisY.toFixed(1)}" x2="${(padL + plotW + 6).toFixed(1)}" y2="${xAxisY.toFixed(1)}" stroke="#334155" stroke-width="1.35" marker-end="url(#${uid}_arr)"/>
    <line x1="${yAxisX.toFixed(1)}" y1="${(padT + plotH).toFixed(1)}" x2="${yAxisX.toFixed(1)}" y2="${(padT - 6).toFixed(1)}" stroke="#334155" stroke-width="1.35" marker-end="url(#${uid}_arr)"/>
    <text x="${(padL + plotW + 10).toFixed(1)}" y="${(xAxisY + 3).toFixed(1)}" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.8" font-weight="700" fill="#0F172A">${esc(xAxisLabel)}</text>
    <text x="${(yAxisX + 6).toFixed(1)}" y="${(padT - 8).toFixed(1)}" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.8" font-weight="700" fill="#0F172A">${esc(yAxisLabel)}</text>
    ${ticksSvg}
    ${polylinesSvg}
    ${linesSvg}
    ${ptsSvg}
    ${annSvg}
  </svg>`;
}

/**
 * 7. Euclidean triangle & geometry diagram
 */
function renderTriangleGeom(spec, meta) {
  const W = Number(spec.width || 300);
  const H = Number(spec.height || 185);
  const accent = meta?.accentColor || '#1D4ED8';
  const pastel = meta?.pastelBg || '#EFF6FF';
  const vMap = new Map(spec.vertices.map((v) => [v.id, v]));

  const polySvg = (spec.polygons || [])
    .map((p) => {
      const pts = p.vertices
        .map((id) => {
          const v = vMap.get(id);
          if (!v) throw new Error(`Unknown vertex ${id} in triangleGeom polygon`);
          return `${v.x},${v.y}`;
        })
        .join(' ');
      return `<polygon points="${pts}" fill="${p.fill || pastel}" fill-opacity="${p.opacity ?? 0.5}" stroke="none"/>`;
    })
    .join('');

  const circlesSvg = (spec.circles || [])
    .map(
      (c) =>
        `<circle cx="${c.cx}" cy="${c.cy}" r="${c.r}" fill="none" stroke="${c.color || '#64748B'}" stroke-width="1.3"${c.dashed ? ' stroke-dasharray="4 3"' : ''}/>`,
    )
    .join('');

  const rightAnglesSvg = (spec.rightAngles || [])
    .map((ra) => {
      const v = vMap.get(ra.vertex);
      const a = vMap.get(ra.p1);
      const b = vMap.get(ra.p2);
      if (!v || !a || !b) throw new Error(`Invalid rightAngle in triangleGeom`);
      const s = Number(ra.size || 11);
      const d1 = Math.hypot(a.x - v.x, a.y - v.y) || 1;
      const d2 = Math.hypot(b.x - v.x, b.y - v.y) || 1;
      const u1x = ((a.x - v.x) / d1) * s;
      const u1y = ((a.y - v.y) / d1) * s;
      const u2x = ((b.x - v.x) / d2) * s;
      const u2y = ((b.y - v.y) / d2) * s;
      const pA = `${(v.x + u1x).toFixed(1)},${(v.y + u1y).toFixed(1)}`;
      const pC = `${(v.x + u1x + u2x).toFixed(1)},${(v.y + u1y + u2y).toFixed(1)}`;
      const pB = `${(v.x + u2x).toFixed(1)},${(v.y + u2y).toFixed(1)}`;
      const dotX = (v.x + (u1x + u2x) * 0.5).toFixed(1);
      const dotY = (v.y + (u1y + u2y) * 0.5).toFixed(1);
      return `<polyline points="${pA} ${pC} ${pB}" fill="none" stroke="${accent}" stroke-width="1.3"/><circle cx="${dotX}" cy="${dotY}" r="1.3" fill="${accent}"/>`;
    })
    .join('');

  const arcsSvg = (spec.angleArcs || [])
    .map((ar) => {
      const v = vMap.get(ar.vertex);
      const a = vMap.get(ar.p1);
      const b = vMap.get(ar.p2);
      if (!v || !a || !b) throw new Error(`Invalid angleArc in triangleGeom`);
      const r = Number(ar.r || 20);
      const ang1 = Math.atan2(a.y - v.y, a.x - v.x);
      const ang2 = Math.atan2(b.y - v.y, b.x - v.x);
      let diff = ang2 - ang1;
      while (diff > Math.PI) diff -= 2 * Math.PI;
      while (diff < -Math.PI) diff += 2 * Math.PI;
      const mid = ang1 + diff / 2;
      const sx = v.x + r * Math.cos(ang1);
      const sy = v.y + r * Math.sin(ang1);
      const ex = v.x + r * Math.cos(ang2);
      const ey = v.y + r * Math.sin(ang2);
      const sweep = diff >= 0 ? 1 : 0;
      const lx = v.x + (r + 12) * Math.cos(mid);
      const ly = v.y + (r + 12) * Math.sin(mid);
      const lbl = ar.label
        ? `<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.6" font-weight="700" fill="${accent}">${esc(ar.label)}</text>`
        : '';
      return `<path d="M ${sx.toFixed(1)} ${sy.toFixed(1)} A ${r} ${r} 0 0 ${sweep} ${ex.toFixed(1)} ${ey.toFixed(1)}" fill="none" stroke="${accent}" stroke-width="1.3"/>${lbl}`;
    })
    .join('');

  const segsSvg = spec.segments
    .map((s) => {
      const a = vMap.get(s.from);
      const b = vMap.get(s.to);
      if (!a || !b) throw new Error(`Invalid segment ${s.from}-${s.to}`);
      const dash = s.dashed ? ' stroke-dasharray="4 3"' : '';
      const col = s.color || '#0F172A';
      let lblSvg = '';
      if (s.label) {
        const t = s.labelT ?? 0.5;
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const len = Math.hypot(dx, dy) || 1;
        const nx = -dy / len;
        const ny = dx / len;
        const off = s.labelOffset ?? -10;
        const lx = a.x + dx * t + nx * off;
        const ly = a.y + dy * t + ny * off;
        lblSvg = `<text x="${lx.toFixed(1)}" y="${ly.toFixed(1)}" text-anchor="middle" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="8.8" font-weight="700" fill="${s.labelColor || '#0F172A'}">${esc(prettySvgText(s.label))}</text>`;
      }
      return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${col}" stroke-width="${s.width || 1.7}"${dash}/>${lblSvg}`;
    })
    .join('');

  const vertsSvg = spec.vertices
    .map((v) => {
      const dx = v.dx ?? 0;
      const dy = v.dy ?? -11;
      const lbl = v.label !== undefined ? v.label : v.id;
      return `<circle cx="${v.x}" cy="${v.y}" r="2.6" fill="#0F172A"/>
        ${lbl ? `<text x="${v.x + dx}" y="${v.y + dy}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="10.2" font-weight="800" fill="#0F172A">${esc(lbl)}</text>` : ''}`;
    })
    .join('');

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Geometrik Şekil')}">
    ${polySvg}${circlesSvg}${rightAnglesSvg}${arcsSvg}${segsSvg}${vertsSvg}
  </svg>`;
}

/**
 * 8. Schematic DC electric circuit diagram
 */
function renderCircuitDiagram(spec, meta) {
  const W = Number(spec.width || 310);
  const H = Number(spec.height || 170);
  const accent = meta?.accentColor || '#0369A1';
  const pastel = meta?.pastelBg || '#F0F9FF';

  const wiresSvg = (spec.wires || [])
    .map(
      ([x1, y1, x2, y2]) =>
        `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#1E293B" stroke-width="1.6" stroke-linecap="round"/>`,
    )
    .join('');

  const resSvg = (spec.resistors || [])
    .map((r) => {
      const horiz = (r.orient || 'h') === 'h';
      const zig = horiz
        ? `M ${r.x - 20} ${r.y} L ${r.x - 15} ${r.y - 6} L ${r.x - 9} ${r.y + 6} L ${r.x - 3} ${r.y - 6} L ${r.x + 3} ${r.y + 6} L ${r.x + 9} ${r.y - 6} L ${r.x + 15} ${r.y + 6} L ${r.x + 20} ${r.y}`
        : `M ${r.x} ${r.y - 20} L ${r.x - 6} ${r.y - 15} L ${r.x + 6} ${r.y - 9} L ${r.x - 6} ${r.y - 3} L ${r.x + 6} ${r.y + 3} L ${r.x - 6} ${r.y + 9} L ${r.x + 6} ${r.y + 15} L ${r.x} ${r.y + 20}`;
      const lx = r.x + (r.labelDx ?? (horiz ? 0 : 18));
      const ly = r.y + (r.labelDy ?? (horiz ? -15 : 0));
      const mask = horiz
        ? `<rect x="${r.x - 20}" y="${r.y - 7}" width="40" height="14" fill="#FFFFFF"/>`
        : `<rect x="${r.x - 7}" y="${r.y - 20}" width="14" height="40" fill="#FFFFFF"/>`;
      return `${mask}<path d="${zig}" fill="none" stroke="${accent}" stroke-width="1.8" stroke-linejoin="round"/>
        <text x="${lx}" y="${ly}" text-anchor="middle" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="8.6" font-weight="700" fill="#0F172A">${esc(r.label || '')}</text>`;
    })
    .join('');

  const batSvg = (spec.batteries || [])
    .map((b) => {
      const horiz = (b.orient || 'h') === 'h';
      const lx = b.x + (b.labelDx ?? (horiz ? 0 : -22));
      const ly = b.y + (b.labelDy ?? (horiz ? 20 : 0));
      if (horiz) {
        return `<rect x="${b.x - 6}" y="${b.y - 13}" width="12" height="26" fill="#FFFFFF"/>
          <line x1="${b.x - 4}" y1="${b.y - 12}" x2="${b.x - 4}" y2="${b.y + 12}" stroke="#0F172A" stroke-width="1.6"/>
          <line x1="${b.x + 4}" y1="${b.y - 6}" x2="${b.x + 4}" y2="${b.y + 6}" stroke="#0F172A" stroke-width="2.8"/>
          <text x="${b.x - 11}" y="${b.y - 11}" font-size="8.5" font-weight="800" fill="${accent}">+</text>
          <text x="${b.x + 9}" y="${b.y - 11}" font-size="8.5" font-weight="800" fill="#475569">-</text>
          <text x="${lx}" y="${ly}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.6" font-weight="700" fill="#0F172A">${esc(b.label || '')}</text>`;
      }
      return `<rect x="${b.x - 13}" y="${b.y - 6}" width="26" height="12" fill="#FFFFFF"/>
        <line x1="${b.x - 12}" y1="${b.y - 4}" x2="${b.x + 12}" y2="${b.y - 4}" stroke="#0F172A" stroke-width="1.6"/>
        <line x1="${b.x - 6}" y1="${b.y + 4}" x2="${b.x + 6}" y2="${b.y + 4}" stroke="#0F172A" stroke-width="2.8"/>
        <text x="${lx}" y="${ly}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8.6" font-weight="700" fill="#0F172A">${esc(b.label || '')}</text>`;
    })
    .join('');

  const meterSvg = (spec.meters || [])
    .map(
      (m) => `<circle cx="${m.x}" cy="${m.y}" r="11" fill="${pastel}" stroke="${accent}" stroke-width="1.6"/>
        <text x="${m.x}" y="${m.y}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="10" font-weight="800" fill="${accent}">${esc(m.kind || 'A')}</text>
        ${m.label ? `<text x="${m.x + (m.labelDx || 0)}" y="${m.y + (m.labelDy || -18)}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="8" font-weight="700" fill="#0F172A">${esc(m.label)}</text>` : ''}`,
    )
    .join('');

  const nodesSvg = (spec.nodes || [])
    .map(
      (n) => `<circle cx="${n.x}" cy="${n.y}" r="3" fill="#0F172A"/>
        ${n.label ? `<text x="${n.x + (n.dx || 0)}" y="${n.y + (n.dy || -10)}" text-anchor="middle" font-family="'Plus Jakarta Sans', sans-serif" font-size="9" font-weight="700" fill="#0F172A">${esc(n.label)}</text>` : ''}`,
    )
    .join('');

  const groundSvg = (spec.grounds || [])
    .map(
      (g) => `<line x1="${g.x}" y1="${g.y}" x2="${g.x}" y2="${g.y + 10}" stroke="#0F172A" stroke-width="1.5"/>
        <line x1="${g.x - 10}" y1="${g.y + 10}" x2="${g.x + 10}" y2="${g.y + 10}" stroke="#0F172A" stroke-width="1.6"/>
        <line x1="${g.x - 6}" y1="${g.y + 14}" x2="${g.x + 6}" y2="${g.y + 14}" stroke="#0F172A" stroke-width="1.4"/>
        <line x1="${g.x - 3}" y1="${g.y + 18}" x2="${g.x + 3}" y2="${g.y + 18}" stroke="#0F172A" stroke-width="1.2"/>`,
    )
    .join('');

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Elektrik Devresi')}">
    ${wiresSvg}${resSvg}${batSvg}${meterSvg}${nodesSvg}${groundSvg}
  </svg>`;
}

/**
 * 9. Fluid / Pressure / Buoyancy schematic diagram
 */
function renderFluidDiagram(spec, meta) {
  const uid = `fl_${++svgCounter}`;
  const W = Number(spec.width || 310);
  const H = Number(spec.height || 175);
  const accent = meta?.accentColor || '#0369A1';

  const rectsSvg = (spec.rects || [])
    .map(
      (r) => `<rect x="${r.x}" y="${r.y}" width="${r.w}" height="${r.h}" rx="${r.rx || 0}" fill="${r.fill || '#E0F2FE'}" fill-opacity="${r.opacity ?? 1}" stroke="${r.stroke || 'none'}" stroke-width="${r.strokeWidth || 1.4}"/>
        ${r.label ? `<text x="${r.x + r.w / 2}" y="${r.y + r.h / 2}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="${r.fontSize || 9}" font-weight="700" fill="${r.textColor || '#0F172A'}">${esc(prettySvgText(r.label))}</text>` : ''}`,
    )
    .join('');

  const pathsSvg = (spec.paths || [])
    .map(
      (p) =>
        `<path d="${p.d}" fill="${p.fill || 'none'}" stroke="${p.stroke || '#0F172A'}" stroke-width="${p.width || 2}"${p.dashed ? ' stroke-dasharray="4 3"' : ''}/>`,
    )
    .join('');

  const arrowsSvg = (spec.arrows || [])
    .map(
      (a) => `<line x1="${a.x1}" y1="${a.y1}" x2="${a.x2}" y2="${a.y2}" stroke="${a.color || accent}" stroke-width="1.8" marker-end="url(#${uid}_arr)"/>
        ${a.label ? `<text x="${(a.x1 + a.x2) / 2 + (a.dx || 10)}" y="${(a.y1 + a.y2) / 2 + (a.dy || 0)}" text-anchor="middle" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="8.5" font-weight="700" fill="${a.color || accent}">${esc(prettySvgText(a.label))}</text>` : ''}`,
    )
    .join('');

  const labelsSvg = (spec.labels || [])
    .map(
      (l) =>
        `<text x="${l.x}" y="${l.y}" text-anchor="${l.anchor || 'middle'}" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="${l.size || 8.8}" font-weight="${l.weight || 700}" fill="${l.color || '#0F172A'}">${esc(prettySvgText(l.text))}</text>`,
    )
    .join('');

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Akışkanlar Diyagramı')}">
    <defs>
      <marker id="${uid}_arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
        <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="${accent}"/>
      </marker>
    </defs>
    ${rectsSvg}${pathsSvg}${arrowsSvg}${labelsSvg}
  </svg>`;
}

/**
 * 10. Chemistry orbital electron-spin box diagram
 * subshells: [{ label: "1s", boxes: 1, slots: [[1,-1]] }, { label: "2p", boxes: 3, slots: [[1,-1],[1],[1]] }]
 */
function renderOrbitalDiagram(spec, meta) {
  const accent = meta?.accentColor || '#0F766E';
  const pastel = meta?.pastelBg || '#F0FDFA';
  const boxS = 22;
  const gapSub = 14;
  let totalBoxes = 0;
  for (const sh of spec.subshells) totalBoxes += sh.boxes;
  const W = Number(spec.width || Math.max(260, totalBoxes * (boxS + 2) + (spec.subshells.length - 1) * gapSub + 32));
  const H = Number(spec.height || 82);

  let cx = 18;
  const topY = spec.title ? 28 : 18;
  let body = '';
  if (spec.title) {
    body += `<text x="${W / 2}" y="14" text-anchor="middle" font-family="'Plus Jakarta Sans', sans-serif" font-size="9.5" font-weight="700" fill="#0F172A">${esc(spec.title)}</text>`;
  }

  for (const sh of spec.subshells) {
    const startX = cx;
    for (let i = 0; i < sh.boxes; i++) {
      const bx = cx;
      body += `<rect x="${bx}" y="${topY}" width="${boxS}" height="${boxS}" rx="3" fill="${pastel}" stroke="${accent}" stroke-width="1.35"/>`;
      const spins = (sh.slots && sh.slots[i]) || [];
      if (spins.includes(1)) {
        const ax = spins.length === 2 ? bx + 7.5 : bx + 11;
        body += `<line x1="${ax}" y1="${topY + 17}" x2="${ax}" y2="${topY + 5}" stroke="#0F172A" stroke-width="1.5"/>
          <path d="M ${ax - 3} ${topY + 8.5} L ${ax} ${topY + 4.5} L ${ax + 3} ${topY + 8.5}" fill="none" stroke="#0F172A" stroke-width="1.3"/>`;
      }
      if (spins.includes(-1)) {
        const ax = spins.length === 2 ? bx + 14.5 : bx + 11;
        body += `<line x1="${ax}" y1="${topY + 5}" x2="${ax}" y2="${topY + 17}" stroke="${accent}" stroke-width="1.5"/>
          <path d="M ${ax - 3} ${topY + 13.5} L ${ax} ${topY + 17.5} L ${ax + 3} ${topY + 13.5}" fill="none" stroke="${accent}" stroke-width="1.3"/>`;
      }
      cx += boxS + 2;
    }
    const midX = (startX + cx - 2) / 2;
    body += `<text x="${midX.toFixed(1)}" y="${topY + boxS + 14}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="9" font-weight="700" fill="#334155">${esc(sh.label)}</text>`;
    cx += gapSub;
  }

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Orbital Diyagramı')}">
    ${body}
  </svg>`;
}

/**
 * 11. Periodic transverse wave diagram
 */
function renderWaveDiagram(spec, meta) {
  const W = Number(spec.width || 320);
  const H = Number(spec.height || 165);
  const accent = meta?.accentColor || '#0369A1';
  const padL = 34;
  const padR = 16;
  const midY = H / 2;
  const plotW = W - padL - padR;
  const maxAmp = Number(spec.maxAmp || 4);
  const scaleY = (H / 2 - 24) / maxAmp;
  const xMax = Number(spec.xMax || 12);

  const sx = (x) => padL + (x / xMax) * plotW;
  const sy = (y) => midY - y * scaleY;

  let grid = '';
  const xStep = Number(spec.xStep || 2);
  for (let x = 0; x <= xMax + 1e-9; x += xStep) {
    const px = sx(x);
    grid += `<line x1="${px.toFixed(1)}" y1="18" x2="${px.toFixed(1)}" y2="${H - 22}" stroke="#E2E8F0" stroke-width="0.9"/>
      <text x="${px.toFixed(1)}" y="${H - 9}" text-anchor="middle" font-family="'JetBrains Mono', monospace" font-size="7.8" fill="#475569">${x}</text>`;
  }

  const wavesSvg = (spec.waves || [])
    .map((w) => {
      const col = w.color || accent;
      const amp = Number(w.amp || 2);
      const wl = Number(w.wavelength || 4);
      const phase = Number(w.phase || 0);
      const steps = 120;
      let d = '';
      for (let i = 0; i <= steps; i++) {
        const xv = (i / steps) * xMax;
        const yv = amp * Math.sin((2 * Math.PI * xv) / wl + phase);
        d += `${i === 0 ? 'M' : 'L'} ${sx(xv).toFixed(1)} ${sy(yv).toFixed(1)} `;
      }
      const dash = w.dashed ? ' stroke-dasharray="5 3"' : '';
      return `<path d="${d.trim()}" fill="none" stroke="${col}" stroke-width="2"${dash}/>`;
    })
    .join('');

  let legendX = padL;
  const legendSvg = (spec.waves || [])
    .filter((w) => w.label)
    .map((w) => {
      const col = w.color || accent;
      const el = `<line x1="${legendX}" y1="10" x2="${legendX + 12}" y2="10" stroke="${col}" stroke-width="2"${w.dashed ? ' stroke-dasharray="3 2"' : ''}/><text x="${legendX + 16}" y="10.5" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.2" font-weight="700" fill="#334155">${esc(w.label)}</text>`;
      legendX += 24 + w.label.length * 5.2;
      return el;
    })
    .join('');

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Dalga Profili')}">
    ${legendSvg}
    ${grid}
    <line x1="${padL}" y1="${midY}" x2="${W - padR}" y2="${midY}" stroke="#334155" stroke-width="1.2"/>
    <line x1="${padL}" y1="18" x2="${padL}" y2="${H - 22}" stroke="#334155" stroke-width="1.2"/>
    <text x="${padL - 5}" y="${sy(maxAmp).toFixed(1)}" text-anchor="end" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="7.8" fill="#475569">+${maxAmp}</text>
    <text x="${padL - 5}" y="${sy(-maxAmp).toFixed(1)}" text-anchor="end" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="7.8" fill="#475569">-${maxAmp}</text>
    ${wavesSvg}
    <text x="${W - padR}" y="${H - 9}" text-anchor="end" font-family="'Plus Jakarta Sans', sans-serif" font-size="7.8" font-weight="700" fill="#334155">${esc(spec.xLabel || 'x (cm)')}</text>
  </svg>`;
}

/**
 * 12. Ecological trophic pyramid
 * levels: bottom-to-top [{ label: "Üreticiler", value: "10 000 J" }, ...]
 */
function renderEcoPyramid(spec, meta) {
  const W = Number(spec.width || 310);
  const H = Number(spec.height || 175);
  const n = spec.levels.length;
  const padT = 14;
  const padB = 14;
  const pyrH = H - padT - padB;
  const layerH = pyrH / n;
  const cx = W * 0.48;
  const maxHalfW = W * 0.42;
  const palette = ['#DCFCE7', '#BBF7D0', '#86EFAC', '#4ADE80', '#22C55E'];
  const strokeCol = meta?.accentColor || '#15803D';

  let layersSvg = '';
  spec.levels.forEach((lv, i) => {
    // i = 0 is bottom (widest), i = n-1 is top (narrowest)
    const yBot = padT + pyrH - i * layerH;
    const yTop = yBot - layerH;
    const wBot = maxHalfW * (1 - (i / n) * 0.78);
    const wTop = maxHalfW * (1 - ((i + 1) / n) * 0.78);
    const pts = `${(cx - wBot).toFixed(1)},${yBot.toFixed(1)} ${(cx + wBot).toFixed(1)},${yBot.toFixed(1)} ${(cx + wTop).toFixed(1)},${yTop.toFixed(1)} ${(cx - wTop).toFixed(1)},${yTop.toFixed(1)}`;
    const fill = lv.color || palette[i % palette.length];
    const midY = (yTop + yBot) / 2;
    const valStr = lv.value ? ` · ${lv.value}` : '';
    layersSvg += `<polygon points="${pts}" fill="${fill}" stroke="${strokeCol}" stroke-width="1.35"/>
      <text x="${cx.toFixed(1)}" y="${midY.toFixed(1)}" text-anchor="middle" dominant-baseline="central" font-family="'Plus Jakarta Sans', sans-serif" font-size="8.6" font-weight="700" fill="#0F172A">${esc(lv.label + valStr)}</text>`;
  });

  const sideSvg = spec.sideNote
    ? `<text x="${W - 8}" y="${H / 2}" text-anchor="end" dominant-baseline="central" font-family="'JetBrains Mono', monospace" font-size="7.6" font-weight="700" fill="${strokeCol}">${esc(spec.sideNote)}</text>`
    : '';

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="diagram-svg" role="img" aria-label="${esc(spec.title || 'Ekolojik Piramit')}">
    ${layersSvg}${sideSvg}
  </svg>`;
}

export function renderSvg(spec, meta) {
  if (!spec || !spec.type) throw new Error('svgSpec.type is required');
  switch (spec.type) {
    case 'flowchart':
      return renderFlowchart(spec, meta);
    case 'dagGraph':
      return renderDagGraph(spec, meta);
    case 'logicCircuit':
      return renderLogicCircuit(spec, meta);
    case 'groupedBarChart':
      return renderGroupedBarChart(spec, meta);
    case 'lineChart':
      return renderLineChart(spec, meta);
    case 'coordinatePlot':
      return renderCoordinatePlot(spec, meta);
    case 'triangleGeom':
      return renderTriangleGeom(spec, meta);
    case 'circuitDiagram':
      return renderCircuitDiagram(spec, meta);
    case 'fluidDiagram':
      return renderFluidDiagram(spec, meta);
    case 'orbitalDiagram':
      return renderOrbitalDiagram(spec, meta);
    case 'waveDiagram':
      return renderWaveDiagram(spec, meta);
    case 'ecoPyramid':
      return renderEcoPyramid(spec, meta);
    default:
      throw new Error(`Unsupported svgSpec.type: ${spec.type}`);
  }
}
