import { readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import katex from 'katex';
import { renderSvg } from '../svg/generators.mjs';

const ROOT = resolve(import.meta.dirname, '..', '..');

let cachedSharedCss = null;

function escHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatProseSegment(rawText) {
  let s = escHtml(rawText);
  s = s.replace(/\*\*([^*]+?)\*\*/g, '<strong>$1</strong>');
  s = s.replace(/`([^`]+?)`/g, '<code class="inline-code">$1</code>');
  return s.replace(/\n/g, '<br/>');
}

export function renderTextWithMath(input) {
  if (!input) return '';
  const mathTokens = [];
  const stash = (latex, displayMode) => {
    const html = katex.renderToString(latex, { displayMode, throwOnError: true, output: 'html' });
    const token = `@@MATH_${mathTokens.length}@@`;
    mathTokens.push(html);
    return token;
  };

  let str = String(input);
  str = str.replace(/\$\$([\s\S]+?)\$\$/g, (_, tex) => stash(tex, true));
  str = str.replace(/(?<!\\)\$([^$]+?)(?<!\\)\$/g, (_, tex) => stash(tex, false));
  let rendered = formatProseSegment(str).replace(/\\\$/g, '$');
  rendered = rendered.replace(/@@MATH_(\d+)@@/g, (_, idx) => mathTokens[Number(idx)]);
  return rendered;
}

function loadFontCss(pkgName, weights) {
  const pkgDir = join(ROOT, 'node_modules', pkgName);
  const fileBaseUrl = `file://${pkgDir}/files/`;
  return weights
    .map((w) => {
      const css = readFileSync(join(pkgDir, `${w}.css`), 'utf8');
      return css.replace(/url\(\.\/files\//g, `url(${fileBaseUrl}`);
    })
    .join('\n');
}

function loadKatexCss() {
  const katexDist = join(ROOT, 'node_modules', 'katex', 'dist');
  const css = readFileSync(join(katexDist, 'katex.min.css'), 'utf8');
  return css.replace(/url\(fonts\//g, `url(file://${katexDist}/fonts/`);
}

function getSharedCss() {
  if (!cachedSharedCss) {
    const baseCss = readFileSync(join(ROOT, 'src', 'render', 'styles.css'), 'utf8');
    const jakartaCss = loadFontCss('@fontsource/plus-jakarta-sans', ['400', '500', '600', '700', '800']);
    const monoCss = loadFontCss('@fontsource/jetbrains-mono', ['400', '600', '700']);
    const katexCss = loadKatexCss();
    cachedSharedCss = `${jakartaCss}\n${monoCss}\n${katexCss}\n${baseCss}`;
  }
  return cachedSharedCss;
}

function wrapDoc({ title, bodyHtml, bodyClass = '', rootVars = '' }) {
  return `<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <title>${escHtml(title)}</title>
  <style>
    ${getSharedCss()}
    :root {
      ${rootVars}
    }
  </style>
</head>
<body class="${escHtml(bodyClass)}">
${bodyHtml}
</body>
</html>`;
}

function canUseCompactOptions(options) {
  return Object.values(options).every((v) => {
    if (v.includes('\n')) return false;
    const stripped = v
      .replace(/\$|\\frac|\\sqrt|\\text|\\cdot|\\times|\{|\}|\\left|\\right/g, '')
      .trim();
    return stripped.length <= 10;
  });
}

function renderQuestionCard(q, num, meta) {
  const svgHtml = q.svgSpec ? `<div class="q-svg-wrap">${renderSvg(q.svgSpec, meta)}</div>` : '';
  const codeHtml = q.codeBlock ? `<pre class="q-code-block">${escHtml(q.codeBlock)}</pre>` : '';
  const tableHtml = q.table
    ? `<table class="q-table"><thead><tr>${q.table.headers
        .map((h) => `<th>${renderTextWithMath(h)}</th>`)
        .join('')}</tr></thead><tbody>${q.table.rows
        .map((r) => `<tr>${r.map((c) => `<td>${renderTextWithMath(c)}</td>`).join('')}</tr>`)
        .join('')}</tbody></table>`
    : '';

  const compactCls = canUseCompactOptions(q.options) ? ' compact-row' : '';
  const optsHtml = ['A', 'B', 'C', 'D', 'E']
    .map(
      (k) => `<div class="q-opt"><span class="opt-letter">${k})</span><span>${renderTextWithMath(q.options[k])}</span></div>`,
    )
    .join('');

  const codesHtml = q.tymmCodes.map((c) => `<span class="q-code-pill">${escHtml(c)}</span>`).join('');

  return `<article class="q-card tier-${q.tier}">
    <div>
      <div class="q-top">
        <div class="q-num-group">
          <span class="q-num">${num}</span>
          <span class="q-id-tag">${escHtml(q.id)} · ${escHtml(q.contextTag)}</span>
        </div>
        <div class="q-codes">${codesHtml}</div>
      </div>
      <div class="q-stem">${renderTextWithMath(q.stem)}</div>
      ${codeHtml}
      ${tableHtml}
      ${svgHtml}
      <div class="q-options${compactCls}">${optsHtml}</div>
    </div>
    <div class="stylus-pad"><span class="stylus-hint">ÇÖZÜM ALANI</span></div>
  </article>`;
}

function renderThemeFragments(themeData, { isPilot = false } = {}) {
  const meta = themeData.meta;
  const pusula = themeData.pusula;
  const allQuestions = [];
  let qCounter = 0;

  const testsHtml = themeData.tests
    .map((grp) => {
      const cards = grp.questions
        .map((q) => {
          qCounter += 1;
          allQuestions.push({ num: qCounter, ...q });
          return renderQuestionCard(q, qCounter, meta);
        })
        .join('');

      const tierTag =
        grp.tier === 1
          ? 'BASAMAK 1 · HIZLI SÜREÇ GİRİŞİ'
          : grp.tier === 2
            ? 'BASAMAK 2 · BAĞLAM & VERİ UYGULAMASI'
            : 'BASAMAK 3 · 2028 ÖSYM TAVAN & ZENGİNLEŞTİRME';

      return `
        <section class="tier-section">
          <div class="tier-banner">
            <h3>${escHtml(grp.title)}</h3>
            <span>${tierTag} (${grp.questions.length} Soru)</span>
          </div>
          <div class="q-grid">${cards}</div>
        </section>`;
    })
    .join('');

  const outcomesHtml = pusula.learningOutcomes
    .map(
      (o) => `<div class="outcome-item">
        <div><span class="outcome-code">${escHtml(o.code)}:</span> ${renderTextWithMath(o.text)}</div>
        <ol class="process-list" type="a">${o.processComponents.map((p) => `<li>${renderTextWithMath(p)}</li>`).join('')}</ol>
      </div>`,
    )
    .join('');

  const badgesHtml = [
    ...pusula.tymmBadges.kb.map((c) => `<span class="tymm-badge">${escHtml(c)}</span>`),
    ...pusula.tymmBadges.alan.map((c) => `<span class="tymm-badge">${escHtml(c)}</span>`),
    ...pusula.tymmBadges.egilim.map((c) => `<span class="tymm-badge">${escHtml(c)}</span>`),
    ...pusula.tymmBadges.sdb.map((c) => `<span class="tymm-badge">${escHtml(c)}</span>`),
    ...pusula.tymmBadges.ede.map((c) => `<span class="tymm-badge ede">${escHtml(c)}</span>`),
    ...pusula.tymmBadges.okuryazarlik.map((c) => `<span class="tymm-badge okur">${escHtml(c)}</span>`),
  ].join('');

  const openEndedHtml = themeData.openEnded
    .map((oe, idx) => {
      const svgHtml = oe.svgSpec ? `<div class="q-svg-wrap">${renderSvg(oe.svgSpec, meta)}</div>` : '';
      const codeHtml = oe.codeBlock ? `<pre class="q-code-block">${escHtml(oe.codeBlock)}</pre>` : '';
      const tableHtml = oe.table
        ? `<table class="q-table"><thead><tr>${oe.table.headers
            .map((h) => `<th>${renderTextWithMath(h)}</th>`)
            .join('')}</tr></thead><tbody>${oe.table.rows
            .map((r) => `<tr>${r.map((c) => `<td>${renderTextWithMath(c)}</td>`).join('')}</tr>`)
            .join('')}</tbody></table>`
        : '';
      const partsHtml = oe.parts
        .map(
          (p) => `<div class="oe-part">
            <div class="oe-part-head">${escHtml(p.label)}) ${renderTextWithMath(p.prompt)} <span style="color:var(--accent);font-family:'JetBrains Mono',monospace;">(${p.points} Puan)</span></div>
            <div class="oe-write-area"></div>
          </div>`,
        )
        .join('');

      return `${idx > 0 ? '<div class="page-break"></div>' : ''}<article class="oe-card">
        <div class="oe-header">
          <h3>ODSGM AÇIK UÇLU SENARYO ${idx + 1}: ${escHtml(oe.title)}</h3>
          <span class="oe-pts-badge">${oe.totalPoints} PUAN</span>
        </div>
        <div class="badge-row">${oe.tymmCodes.map((c) => `<span class="q-code-pill">${escHtml(c)}</span>`).join('')}</div>
        <div class="oe-body-grid ${oe.svgSpec ? 'with-svg' : ''}">
          <div><div class="q-stem">${renderTextWithMath(oe.context)}</div>${codeHtml}${tableHtml}</div>
          ${svgHtml}
        </div>
        ${partsHtml}
      </article>`;
    })
    .join('');

  const opticalHtml = allQuestions
    .map((q) => `<div class="optical-cell"><span class="o-q">${q.num}.</span><span class="o-a">${q.answer}</span></div>`)
    .join('');

  const solutionsHtml = allQuestions
    .map(
      (q) => `<div class="sol-item">
        <div class="sol-head">
          <span>Soru ${q.num} (${escHtml(q.id)}) · B${q.tier}</span>
          <span>Doğru Cevap: ${q.answer}</span>
        </div>
        <div class="sol-body">${renderTextWithMath(q.solution)}</div>
        <div class="sol-trap"><strong>Tuzak Notu:</strong> ${renderTextWithMath(q.trapNote)}</div>
      </div>`,
    )
    .join('');

  const rubricsHtml = themeData.openEnded
    .map(
      (oe, idx) => `<div class="rubric-box">
        <div class="sol-head">
          <span>Açık Uçlu Senaryo ${idx + 1} (${escHtml(oe.id)}) Analitik Puanlama Rubriği</span>
          <span>Toplam: ${oe.totalPoints} Puan</span>
        </div>
        <table class="rubric-table">
          <thead><tr><th style="width:24%;">Ölçüt</th><th style="width:8%;">Puan</th><th>Puanlama Düzeyleri</th></tr></thead>
          <tbody>
            ${oe.rubric
              .map(
                (r) => `<tr>
                  <td><strong>${escHtml(r.criterion)}</strong></td>
                  <td style="text-align:center;font-family:'JetBrains Mono',monospace;font-weight:700;">${r.maxPoints}</td>
                  <td>${r.levels.map((lv) => `<strong>${escHtml(lv.label)} (${lv.points}p):</strong> ${renderTextWithMath(lv.descriptor)}`).join(' · ')}</td>
                </tr>`,
              )
              .join('')}
          </tbody>
        </table>
        <div class="sample-sol-box"><strong>Tam Puanlı Örnek Çözüm:</strong><br/>${renderTextWithMath(oe.sampleSolution)}</div>
      </div>`,
    )
    .join('');

  const headerAndPusulaHtml = `
  <header class="theme-banner">
    <div>
      <div class="theme-eyebrow">${isPilot ? 'FAZ 0 PİLOT FASİKÜL · ' : ''}${escHtml(meta.subject)} · ${meta.gradeLevels.join(' ve ')}. SINIF TYMM</div>
      <h1 class="theme-title">TEMA ${String(meta.themeNumber).padStart(2, '0')}: ${escHtml(meta.title)}</h1>
    </div>
    <div class="theme-meta-pill">
      <div>${allQuestions.length} ÇOKTAN SEÇMELİ</div>
      <div>${themeData.openEnded.length} ODSGM AÇIK UÇLU</div>
    </div>
  </header>

  <section class="pusula-box">
    <div class="pusula-header">
      <h2>TYMM TEMA PUSULASI</h2>
      <span class="pusula-sub">2028 TYT SAYISAL ODAKLI · ZOR AĞIRLIKLI MERDİVEN</span>
    </div>
    <div class="pusula-grid">
      <div>
        <div class="pusula-section-title">Öğrenme Çıktıları ve Süreç Bileşenleri</div>
        ${outcomesHtml}
      </div>
      <div>
        <div class="pusula-section-title">Beceri, Eğilim, Değer ve Okuryazarlık Kodları</div>
        <div class="badge-row">${badgesHtml}</div>
        <div class="pusula-section-title">Kritik Formüller ve Mantık İlkeleri</div>
        <ul class="formula-list">${pusula.keyFormulas.map((f) => `<li>${renderTextWithMath(f)}</li>`).join('')}</ul>
        <div class="pusula-section-title" style="margin-top:6px;">ÖSYM & TYMM Tuzak Notları</div>
        <ul class="trap-list">${pusula.trapNotes.map((t) => `<li>${renderTextWithMath(t)}</li>`).join('')}</ul>
      </div>
    </div>
  </section>`;

  const oeSectionHtml = `
  <section style="margin-top:8px;">
    <div class="tier-banner">
      <h3>ODSGM SÜREÇ ODAKLI AÇIK UÇLU DEĞERLENDİRME</h3>
      <span>RUBRİKLİ ÇOKLU ADIM SENARYOLARI</span>
    </div>
    ${openEndedHtml}
  </section>`;

  return {
    allQuestions,
    headerAndPusulaHtml,
    testsHtml,
    oeSectionHtml,
    opticalHtml,
    solutionsHtml,
    rubricsHtml,
  };
}

/**
 * Pilot standalone single-theme HTML (includes tests + OE + solutions in one file)
 */
export function buildThemeHtml(themeData, options = {}) {
  const { isPilot = true } = options;
  const meta = themeData.meta;
  const frag = renderThemeFragments(themeData, { isPilot });
  const runningLeft = `${meta.bookTitle}`;
  const runningRight = `${meta.subject.toUpperCase()} · TEMA ${String(meta.themeNumber).padStart(2, '0')} (${meta.gradeLevels.join('-')} SINIF TYMM)`;

  const bodyHtml = `
    ${frag.headerAndPusulaHtml}
    ${frag.testsHtml}
    ${frag.oeSectionHtml}
    <div class="page-break"></div>
    <section>
      <div class="sol-banner">
        <h2>CEVAP ANAHTARI, ADIM ADIM ÇÖZÜMLER VE RUBRİKLER</h2>
        <span class="mono" style="font-size:8pt;">${escHtml(meta.themeId)}</span>
      </div>
      <div class="optical-grid">${frag.opticalHtml}</div>
      <div class="sol-cols">${frag.solutionsHtml}</div>
      <div style="margin-top:10px;">${frag.rubricsHtml}</div>
    </section>`;

  return wrapDoc({
    title: `${meta.title} - ${meta.bookTitle}`,
    bodyHtml,
    bodyClass: `subject-${meta.subjectKey}`,
    rootVars: `
      --accent: ${meta.accentColor};
      --accent-dark: ${meta.accentDark || meta.accentColor};
      --pastel-bg: ${meta.pastelBg};
      --pastel-border: ${meta.borderColor};
      --running-left: "${escHtml(runningLeft)}";
      --running-right: "${escHtml(runningRight)}";`,
  });
}

/**
 * Fasikul Cover Page (single full A4 page, no header/footer)
 */
export function buildFasikulCoverHtml(fasikulMeta, themes) {
  const totalMc = themes.reduce((acc, t) => acc + t.tests.reduce((a, g) => a + g.questions.length, 0), 0);
  const totalOe = themes.reduce((acc, t) => acc + t.openEnded.length, 0);

  const rowsHtml = themes
    .map((t) => {
      const mc = t.tests.reduce((a, g) => a + g.questions.length, 0);
      const oe = t.openEnded.length;
      const grades = t.meta.gradeLevels.join(', ') + '. Sınıf';
      return `<tr>
        <td class="mono" style="font-weight:700;color:var(--accent-dark);">${escHtml(t.meta.themeId)}</td>
        <td><strong>${escHtml(t.meta.title)}</strong></td>
        <td class="mono" style="font-size:7.8pt;color:#475569;">${escHtml(grades)}</td>
        <td class="mono" style="text-align:right;font-weight:700;">${mc} ÇS + ${oe} AÜ</td>
      </tr>`;
    })
    .join('');

  const bodyHtml = `
  <div class="cover-sheet fasikul-cover">
    <div>
      <div class="fasikul-top-band">
        <div class="fasikul-eyebrow">MAARİF 2028 · HİBRİT TYT SORU BANKASI · FASİKÜL ${String(fasikulMeta.number).padStart(2, '0')}</div>
        <h1 class="fasikul-title">${escHtml(fasikulMeta.title)}</h1>
        <p class="fasikul-sub">${escHtml(fasikulMeta.subtitle)}</p>
      </div>

      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:8mm;">
        <div class="fm-card" style="background:var(--pastel-bg);border-color:var(--pastel-border);">
          <div class="mono" style="font-size:16pt;font-weight:800;color:var(--accent-dark);">${themes.length}</div>
          <div style="font-size:8pt;color:#334155;font-weight:600;">TYMM 9-10 Tema / Modül</div>
        </div>
        <div class="fm-card" style="background:var(--pastel-bg);border-color:var(--pastel-border);">
          <div class="mono" style="font-size:16pt;font-weight:800;color:var(--accent-dark);">${totalMc}</div>
          <div style="font-size:8pt;color:#334155;font-weight:600;">Zor Ağırlıklı Çoktan Seçmeli</div>
        </div>
        <div class="fm-card" style="background:var(--pastel-bg);border-color:var(--pastel-border);">
          <div class="mono" style="font-size:16pt;font-weight:800;color:var(--accent-dark);">${totalOe}</div>
          <div style="font-size:8pt;color:#334155;font-weight:600;">ODSGM Açık Uçlu & Rubrik</div>
        </div>
      </div>

      <table class="fasikul-theme-table">
        <thead>
          <tr><th style="width:14%;">Kod</th><th>Tema / Modül Başlığı</th><th style="width:18%;">Kademe</th><th style="width:20%;text-align:right;">Kapsam</th></tr>
        </thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    </div>

    <div style="display:flex;justify-content:space-between;align-items:center;border-top:1.5px solid var(--pastel-border);padding-top:5mm;font-size:7.6pt;color:#475569;gap:10px;">
      <div>
        <div><strong>Kapsam Güvencesi:</strong> ${escHtml(fasikulMeta.scopeNote)}</div>
        <div style="margin-top:2px;color:#64748B;"><strong>© 2026 vexorrz-a · CC BY-NC-SA 4.0</strong> (İçerik/PDF) · Ticari satış ve ücretli dağıtım yasaktır · github.com/vexorrz-a/maarif-2028-soru-bankasi</div>
      </div>
      <span class="mono" style="font-weight:700;color:var(--accent-dark);white-space:nowrap;">TYMM 2028+</span>
    </div>
  </div>`;

  return wrapDoc({
    title: `Fasikül ${fasikulMeta.number} - ${fasikulMeta.title}`,
    bodyHtml,
    bodyClass: `subject-${fasikulMeta.subjectKey}`,
    rootVars: `
      --accent: ${fasikulMeta.accentColor};
      --accent-dark: ${fasikulMeta.accentDark};
      --pastel-bg: ${fasikulMeta.pastelBg};
      --pastel-border: ${fasikulMeta.borderColor};`,
  });
}

/**
 * Chunked Theme Questions + Open-Ended HTML (used inside Fasikul PDF assembly)
 */
export function buildThemeQuestionsHtml(themeData) {
  const meta = themeData.meta;
  const frag = renderThemeFragments(themeData, { isPilot: false });
  const runningLeft = 'MAARİF 2028 · HİBRİT TYT SAYISAL + TÜRKÇE';
  const runningRight = `${meta.subject.toUpperCase()} · TEMA ${String(meta.themeNumber).padStart(2, '0')}: ${meta.title.toUpperCase().slice(0, 34)}`;

  const bodyHtml = `
    ${frag.headerAndPusulaHtml}
    ${frag.testsHtml}
    ${frag.oeSectionHtml}`;

  return wrapDoc({
    title: `${meta.themeId} Sorular`,
    bodyHtml,
    bodyClass: `subject-${meta.subjectKey} suppress-css-pagenum`,
    rootVars: `
      --accent: ${meta.accentColor};
      --accent-dark: ${meta.accentDark || meta.accentColor};
      --pastel-bg: ${meta.pastelBg};
      --pastel-border: ${meta.borderColor};
      --running-left: "${escHtml(runningLeft)}";
      --running-right: "${escHtml(runningRight)}";`,
  });
}

/**
 * Unified End-of-Fasikul Optical Answer Key HTML
 */
export function buildFasikulOpticalHtml(fasikulMeta, themes) {
  const blocks = themes
    .map((t) => {
      const qs = [];
      let idx = 0;
      for (const g of t.tests) {
        for (const q of g.questions) {
          idx += 1;
          qs.push({ num: idx, answer: q.answer });
        }
      }
      const cells = qs
        .map((q) => `<div class="optical-cell"><span class="o-q">${q.num}.</span><span class="o-a">${q.answer}</span></div>`)
        .join('');
      return `<div style="margin-bottom:9px;break-inside:avoid;">
        <div class="sol-theme-subbar" style="margin-top:4px;">
          <h3>${escHtml(t.meta.themeId)} · ${escHtml(t.meta.title)}</h3>
          <span class="mono" style="font-size:7.6pt;color:var(--accent-dark);">${qs.length} Soru</span>
        </div>
        <div class="optical-grid" style="margin-bottom:4px;">${cells}</div>
      </div>`;
    })
    .join('');

  const bodyHtml = `
    <div class="sol-banner">
      <h2>${escHtml(fasikulMeta.title.toUpperCase())} · OPTİK CEVAP ANAHTARI</h2>
      <span class="mono" style="font-size:8pt;">FASİKÜL ${String(fasikulMeta.number).padStart(2, '0')}</span>
    </div>
    ${blocks}`;

  return wrapDoc({
    title: `${fasikulMeta.title} Optik Cevap Anahtarı`,
    bodyHtml,
    bodyClass: `subject-${fasikulMeta.subjectKey} suppress-css-pagenum`,
    rootVars: `
      --accent: ${fasikulMeta.accentColor};
      --accent-dark: ${fasikulMeta.accentDark};
      --pastel-bg: ${fasikulMeta.pastelBg};
      --pastel-border: ${fasikulMeta.borderColor};
      --running-left: "MAARİF 2028 · CEVAP ANAHTARI VE ÇÖZÜMLER";
      --running-right: "${escHtml(fasikulMeta.title.toUpperCase())} · OPTİK ANAHTAR";`,
  });
}

/**
 * Per-Theme Solutions & Rubrics HTML chunk (assembled at the end of each Fasikul)
 */
export function buildThemeSolutionsHtml(themeData) {
  const meta = themeData.meta;
  const frag = renderThemeFragments(themeData, { isPilot: false });

  const bodyHtml = `
    <div class="sol-banner">
      <h2>ÇÖZÜMLER VE RUBRİKLER · TEMA ${String(meta.themeNumber).padStart(2, '0')}: ${escHtml(meta.title)}</h2>
      <span class="mono" style="font-size:8pt;">${escHtml(meta.themeId)}</span>
    </div>
    <div class="sol-cols">${frag.solutionsHtml}</div>
    <div style="margin-top:10px;">${frag.rubricsHtml}</div>`;

  return wrapDoc({
    title: `${meta.themeId} Çözümler`,
    bodyHtml,
    bodyClass: `subject-${meta.subjectKey} suppress-css-pagenum`,
    rootVars: `
      --accent: ${meta.accentColor};
      --accent-dark: ${meta.accentDark || meta.accentColor};
      --pastel-bg: ${meta.pastelBg};
      --pastel-border: ${meta.borderColor};
      --running-left: "MAARİF 2028 · ADIM ADIM ÇÖZÜMLER";
      --running-right: "${escHtml(meta.subject.toUpperCase())} · ${escHtml(meta.themeId)} ÇÖZÜMLER";`,
  });
}

/**
 * Combined continuous solutions & rubrics HTML for a Fasikul (eliminates blank trailing pages)
 */
export function buildFasikulSolutionsCombinedHtml(fasikulMeta, themes, { showBanner = true, chunkLabel = '' } = {}) {
  const sectionsHtml = themes
    .map((t) => {
      const frag = renderThemeFragments(t, { isPilot: false });
      return `<section style="margin-bottom:8px;">
        <div class="sol-theme-subbar">
          <h3>${escHtml(t.meta.themeId)} · Tema ${String(t.meta.themeNumber).padStart(2, '0')}: ${escHtml(t.meta.title)}</h3>
          <span class="mono" style="font-size:7.2pt;color:var(--accent-dark);">${frag.allQuestions.length} ÇS + ${t.openEnded.length} AÜ</span>
        </div>
        <div class="sol-cols">${frag.solutionsHtml}</div>
        <div style="margin-top:6px;">${frag.rubricsHtml}</div>
      </section>`;
    })
    .join('');

  const banner = showBanner
    ? `<div class="sol-banner">
        <h2>${escHtml(fasikulMeta.title.toUpperCase())} · ADIM ADIM ÇÖZÜMLER VE RUBRİKLER${chunkLabel ? ` (${escHtml(chunkLabel)})` : ''}</h2>
        <span class="mono" style="font-size:8pt;">FASİKÜL ${String(fasikulMeta.number).padStart(2, '0')}</span>
      </div>`
    : '';

  return wrapDoc({
    title: `${fasikulMeta.title} Çözümler${chunkLabel ? ` ${chunkLabel}` : ''}`,
    bodyHtml: `${banner}${sectionsHtml}`,
    bodyClass: `subject-${fasikulMeta.subjectKey} suppress-css-pagenum`,
    rootVars: `
      --accent: ${fasikulMeta.accentColor};
      --accent-dark: ${fasikulMeta.accentDark};
      --pastel-bg: ${fasikulMeta.pastelBg};
      --pastel-border: ${fasikulMeta.borderColor};
      --running-left: "MAARİF 2028 · ADIM ADIM ÇÖZÜMLER";
      --running-right: "${escHtml(fasikulMeta.title.toUpperCase())} · ÇÖZÜMLER VE RUBRİKLER";`,
  });
}

/**
 * Master Front Matter (~8 pages):
 *  Page 1: Master Cover
 *  Page 2: Imprint & How to Use This Book
 *  Page 3-4: 2028 TYMM Strategy Map (All 5 Subjects)
 *  Page 5+: Dynamic Master Table of Contents (exact real page numbers)
 */
export function buildFrontMatterHtml(bookStats, tocEntries) {
  const subjRows = bookStats.fasikuls
    .map(
      (f) => `<div class="master-subj-row" style="border-left-color:${f.accentColor};">
        <div>
          <strong style="color:#FFFFFF;font-size:10pt;">Fasikül ${String(f.number).padStart(2, '0')}: ${escHtml(f.title)}</strong>
          <div style="font-size:7.8pt;color:#94A3B8;">${f.themeCount} Tema · ${f.mcCount} Çoktan Seçmeli + ${f.oeCount} ODSGM Açık Uçlu</div>
        </div>
        <span class="mono" style="font-size:8.6pt;font-weight:700;color:#E2E8F0;">${f.pageCount} sf</span>
      </div>`,
    )
    .join('');

  const tocGroupsHtml = tocEntries
    .map((f) => {
      const itemsHtml = f.items
        .map(
          (it) => `<div class="toc-row">
            <div class="toc-row-left">
              <span class="toc-code">${escHtml(it.code)}</span>
              <span>${escHtml(it.label)}</span>
            </div>
            <span class="toc-page">${it.page}</span>
          </div>`,
        )
        .join('');
      return `<div class="toc-group">
        <div class="toc-fasikul-bar" style="background:${f.accentColor};">
          <span>FASİKÜL ${String(f.number).padStart(2, '0')} · ${escHtml(f.title.toUpperCase())}</span>
          <span class="mono" style="font-size:8.2pt;">sf. ${f.startPage}</span>
        </div>
        ${itemsHtml}
      </div>`;
    })
    .join('');

  const bodyHtml = `
  <!-- PAGE 1: MASTER COVER -->
  <div class="cover-sheet master-cover">
    <div>
      <div class="master-prism">
        <div style="background:#1D4ED8;border-radius:3px;"></div>
        <div style="background:#0369A1;border-radius:3px;"></div>
        <div style="background:#0F766E;border-radius:3px;"></div>
        <div style="background:#15803D;border-radius:3px;"></div>
        <div style="background:#BE123C;border-radius:3px;"></div>
      </div>
      <div class="master-eyebrow">TÜRKİYE YÜZYILI MAARİF MODELİ · 9 VE 10. SINIF TAM KAPSAM</div>
      <h1 class="master-title">MAARİF 2028</h1>
      <p class="master-subtitle">Hibrit TYT Sayısal + Türkçe Soru Bankası<br/>Sayısal Öğrencisi Odaklı · Zor Ağırlıklı Süreç ve Veri Analizi Serisi</p>

      <div class="master-stats-grid">
        <div class="master-stat-box">
          <div class="master-stat-num">${bookStats.totalPages}</div>
          <div class="master-stat-lbl">A4 Tablet Sayfa</div>
        </div>
        <div class="master-stat-box">
          <div class="master-stat-num">${bookStats.totalThemes}</div>
          <div class="master-stat-lbl">TYMM Tema / Modül</div>
        </div>
        <div class="master-stat-box">
          <div class="master-stat-num">${bookStats.totalMc}</div>
          <div class="master-stat-lbl">Doğrulanmış ÇS Soru</div>
        </div>
        <div class="master-stat-box">
          <div class="master-stat-num">${bookStats.totalOe}</div>
          <div class="master-stat-lbl">ODSGM Açık Uçlu</div>
        </div>
      </div>

      <div class="master-subjects-list">
        ${subjRows}
      </div>
    </div>

    <div class="master-footer-bar">
      <div>© 2026 vexorrz-a · CC BY-NC-SA 4.0 (TİCARİ SATIŞ YASAKTIR)</div>
      <div>2028+ YKS · TYT SAYISAL</div>
    </div>
  </div>

  <!-- PAGE 2: IMPRINT & GUIDE -->
  <div class="page-break"></div>
  <section>
    <div class="fm-header">
      <h1>Künye ve Kitabı Nasıl Çözmelisin?</h1>
      <span class="fm-eyebrow">MAARİF 2028 KULLANIM REHBERİ</span>
    </div>
    <p style="font-size:8.8pt;color:#334155;margin-top:0;">
      <strong>MAARİF 2028: Hibrit TYT Sayısal + Türkçe Soru Bankası</strong>, 2024 yılında 9. sınıftan başlayarak kademeli olarak uygulanan ve 2028 YKS ile ilk tam mezunlarını verecek <strong>Türkiye Yüzyılı Maarif Modeli (TYMM)</strong> 9 ve 10. sınıf öğretim programlarına %100 uyumlu olarak hazırlanmıştır. Eski 2018 müfredatından 11 ve 12. sınıfa taşınan konular ayıklanmış; 9 ve 10. sınıfa yeni indirilen tüm kritik temalar derinleştirilmiştir.
    </p>

    <div class="fm-card-grid">
      <div class="fm-card">
        <h3>1. Yarım Sayfa TYMM Tema Pusulası</h3>
        <p>Her tema, resmî öğrenme çıktıları, süreç bileşenleri, beceri-eğilim-değer kodları, kritik formüller ve ÖSYM tuzak notlarıyla başlar. Testlere geçmeden önce 90 saniyelik bu pusulayı taramak kavram yanılgılarını en baştan kapatır.</p>
      </div>
      <div class="fm-card">
        <h3>2. Zor Ağırlıklı 3 Basamaklı Merdiven</h3>
        <ul>
          <li><strong>Basamak 1 (≤ %22):</strong> Hızlı süreç girişi ve temel beceri yoklaması.</li>
          <li><strong>Basamak 2 (~%38):</strong> Deney verisi, tablo, grafik ve bağlam uygulaması.</li>
          <li><strong>Basamak 3 (≥ %40):</strong> 2028 ÖSYM tavan soruları ve AYT derinliğinde 9-10 sentezi.</li>
        </ul>
      </div>
      <div class="fm-card">
        <h3>3. ODSGM Açık Uçlu Senaryo ve Rubrik</h3>
        <p>Her temanın sonunda yazılı sınavlara ve süreç odaklı derinleşmeye yönelik çok adımlı bir açık uçlu senaryo yer alır. Fasikül sonundaki analitik puanlama rubriği ile kendi çözümünü madde madde puanlayabilirsin.</p>
      </div>
      <div class="fm-card">
        <h3>4. Tablet ve Dijital Kalem Ergonomisi</h3>
        <p>Tüm soru kartları temiz beyaz zemin ve koyu arduvaz mürekkeple dizilmiştir. Her sorunun altında noktalı çözüm alanı bulunur. Çözümler ve optik cevap anahtarı her fasikülün sonunda düzenli biçimde yer alır.</p>
      </div>
    </div>

    <div class="fm-card" style="margin-top:8px;">
      <h3>TYMM Beceri ve Çerçeve Kodları Hızlı Sözlüğü</h3>
      <p><strong>KB1 / KB2.1-20 / KB3.1-3:</strong> Temel, bütünleşik ve üst düzey kavramsal beceriler (Çözümleme, Çıkarım, Muhakeme, Karar Verme, Problem Çözme, Eleştirel Düşünme).<br/>
      <strong>MAB1-5 / FBAB1-13 / T.O, T.Y:</strong> Matematik, Fen Bilimleri ve Türkçe alan becerileri.<br/>
      <strong>E1-E3 (Eğilimler) & SDB1-3:</strong> Merak, analitiklik, sistematiklik, eleştirel bakma ve öz düzenleme.<br/>
      <strong>EDE & Okuryazarlık (OB1-9):</strong> Erdem-Değer-Eylem (Sorumluluk, Dürüstlük, Tasarruf vb.) ile Veri, Dijital, Görsel ve Sürdürülebilirlik Okuryazarlığı.</p>
    </div>

    <div style="margin-top:10px;border-top:1px solid #CBD5E1;padding-top:8px;font-size:7.9pt;color:#475569;display:flex;justify-content:space-between;">
      <div><strong>Doğrulama Güvencesi:</strong> Kitaptaki ${bookStats.totalMc} çoktan seçmeli soru ve ${bookStats.totalOe} açık uçlu senaryonun tamamı bağımsız Python çözücüleri, KaTeX sözdizimi ve SVG çakışma testlerinden %100 geçirilmiştir.</div>
      <div class="mono" style="white-space:nowrap;margin-left:12px;">SÜRÜM 1.0.0</div>
    </div>

    <div style="margin-top:8px;background:#FFF1F2;border:1px solid #FECDD3;border-radius:7px;padding:8px 11px;font-size:7.7pt;line-height:1.4;color:#4C0519;break-inside:avoid;">
      <strong>Lisans ve Telif Hakkı (© 2026 vexorrz-a):</strong> İçerik ve PDF'ler <strong>CC BY-NC-SA 4.0</strong> (Atıf-Gayriticari-AynıLisanslaPaylaş) · Yazılım Motoru <strong>PolyForm Noncommercial 1.0.0</strong> ile lisanslanmıştır. Ücretsiz eğitim, kişisel kullanım ve kaynak göstererek paylaşım serbesttir; kopyalanıp ticari amaçla satılması, basılması veya ücretli hizmetlere dâhil edilmesi kesinlikle yasaktır. Açık Kaynak: <span class="mono">github.com/vexorrz-a/maarif-2028-soru-bankasi</span>
    </div>
  </section>

  <!-- PAGE 3-4: 2028 TYMM STRATEGY MAP -->
  <div class="page-break"></div>
  <section>
    <div class="fm-header">
      <h1>2028 TYMM Strateji Haritası (9-10. Sınıf)</h1>
      <span class="fm-eyebrow">2018 MÜFREDATI vs. 2028+ TYT</span>
    </div>
    <p style="font-size:8.5pt;color:#334155;margin-top:0;">
      2028 YKS itibarıyla TYT havuzu TYMM 9 ve 10. sınıf öğretim programlarına dayanır. Aşağıdaki tablo, sayısal öğrencilerinin eski kaynaklarda vakit kaybetmemesi için yeni eklenen (★) ve 11-12. sınıfa taşınan konuları özetler.
    </p>
    <table class="strategy-table">
      <thead>
        <tr>
          <th style="width:16%;">Ders</th>
          <th style="width:45%;">★ 9-10. Sınıfa Yeni Eklenen / İnen Kritik Başlıklar</th>
          <th style="width:39%;">11-12'ye Taşınan veya Çıkarılanlar (TYT Dışı)</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong style="color:#1D4ED8;">Matematik</strong><br/><span class="mono" style="font-size:7.3pt;">11 Tema</span></td>
          <td><strong>★ Algoritma ve Bilişim</strong> (akış şeması, sözde kod, mantık devreleri, ağ/graf), <strong>★ Analitik İnceleme</strong> (nokta ve doğrunun analitiği), <strong>★ İki Yönlü İstatistik</strong> (koşullu göreli sıklık), <strong>★ Koşullu Olasılık</strong>, <strong>★ Sinüs ve Kosinüs Teoremleri</strong>, referans fonksiyonlar.</td>
          <td>Çokgenler ve Dörtgenler (11. sınıfa), Katı Cisimler (12. sınıfa), Polinomlar (12. sınıfa), Karmaşık Sayılar (ortak programdan çıkarıldı), İntegral (tümden kaldırıldı).</td>
        </tr>
        <tr>
          <td><strong style="color:#0369A1;">Fizik</strong><br/><span class="mono" style="font-size:7.3pt;">8 Ünite</span></td>
          <td><strong>★ Vektörler</strong> (11'den 9'a), <strong>★ Akışkanlar</strong> (basınç, Pascal, kaldırma 9'da), <strong>★ 1 Boyutta Sabit İvmeli Hareket</strong> (11'den 10'a), <strong>★ Enerji Verimliliği & Isıl Denge</strong>, <strong>★ Elektrik Güvenliği ve Topraklama</strong>, Fizik Bilimi ve Kariyer Keşfi.</td>
          <td><strong>Optik tamamı</strong> (aynalar, mercekler, kırılma, renk 11. sınıfa), <strong>Elektrostatik ve Manyetizma</strong> (11. sınıfa), müstakil Madde ve Özellikleri ünitesi kaldırıldı.</td>
        </tr>
        <tr>
          <td><strong style="color:#0F766E;">Kimya</strong><br/><span class="mono" style="font-size:7.3pt;">7 Tema</span></td>
          <td><strong>★ Modern Atom Teorisi & Orbitaller</strong> (s, p, d, f dizilimi 9'da), <strong>★ Gaz Yasaları & İdeal Gaz (PV=nRT)</strong> (11'den 10'a), <strong>★ Molarite & Koligatif Özellikler</strong> (11'den 10'a), <strong>★ Yeşil Kimya, Atom Ekonomisi, Karbon-Su Ayak İzi</strong>.</td>
          <td>Ka, Kb, pH hesaplamaları, tampon çözeltiler ve titrasyon 11. sınıfta derinleşir; eski yoğun günlük hayat kimyasalları ve tuz ezberi sadeleştirildi.</td>
        </tr>
        <tr>
          <td><strong style="color:#15803D;">Biyoloji</strong><br/><span class="mono" style="font-size:7.3pt;">8 Modül</span></td>
          <td><strong>★ Fotosentez ve Kemosentez</strong> (12'den 10'a), <strong>★ Hücresel Solunum ve Fermantasyon</strong> (12'den 10'a), <strong>★ İnsanda Sindirim Sistemi</strong> (11'den 10'a), <strong>★ Süksesyon ve Popülasyon Dinamikleri</strong> (11'den 10'a).</td>
          <td><strong>Mitoz ve Eşeysiz Üreme</strong>, <strong>Mayoz ve Eşeyli Üreme</strong>, <strong>Mendel Kalıtımı, Eş Baskınlık, Eşeye Bağlı Kalıtım ve Soyağaçları</strong> (12. sınıfa taşındı).</td>
        </tr>
        <tr>
          <td><strong style="color:#BE123C;">TYT Türkçe</strong><br/><span class="mono" style="font-size:7.3pt;">8 Modül · Sayısal</span></td>
          <td><strong>★ İnfografik, Grafik ve Tablo Veri Okuryazarlığı</strong>, bilimsel/teknolojik çoklu metin sentezi, deneysel çelişki ve korelasyon-nedensellik analizi, <strong>★ Metin İçi İşlevsel Dil Bilgisi</strong> ve yüksek tuzaklı yazım-noktalama.</td>
          <td>AYT Edebiyat tarihi, dönem/eser/yazar ezberi ve soyut kural tanımları bu sayısal odaklı TYT fasikülünde yer almaz.</td>
        </tr>
      </tbody>
    </table>

    <div class="fm-card" style="background:#EFF6FF;border-color:#BFDBFE;">
      <h3 style="color:#1E3A8A;">Sayısal Öğrencisi İçin 8 Haftalık Bitirme Planı</h3>
      <p>Her hafta Matematikten 1-2 tema, Fen derslerinden (Fizik, Kimya, Biyoloji) 1'er tema ve TYT Türkçeden 1 modül seçerek <strong>sarmal</strong> biçimde ilerle. Özellikle <strong>★</strong> işaretli yeni 9-10 temalarında önce Basamak 1 ve 2'yi süre tutarak, ardından Basamak 3 ve ODSGM Açık Uçlu senaryolarını derin analizle çöz.</p>
    </div>
  </section>

  <!-- PAGE 5+: MASTER DYNAMIC TOC -->
  <div class="page-break"></div>
  <section>
    <div class="fm-header">
      <h1>Genel İçindekiler</h1>
      <span class="fm-eyebrow">5 FASİKÜL · ${bookStats.totalThemes} TEMA · ${bookStats.totalPages} SAYFA</span>
    </div>
    <div style="column-count:1;">
      ${tocGroupsHtml}
    </div>
  </section>`;

  return wrapDoc({
    title: 'MAARİF 2028 - Ön Bölüm ve İçindekiler',
    bodyHtml,
    bodyClass: 'suppress-css-pagenum',
    rootVars: `
      --accent: #1D4ED8;
      --accent-dark: #0F172A;
      --pastel-bg: #F8FAFC;
      --pastel-border: #CBD5E1;
      --running-left: "MAARİF 2028 · HİBRİT TYT SAYISAL + TÜRKÇE";
      --running-right: "ÖN BÖLÜM VE GENEL İÇİNDEKİLER";`,
  });
}
