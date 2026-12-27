import { readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import katex from 'katex';
import { renderSvg } from '../src/svg/generators.mjs';

const ROOT = resolve(import.meta.dirname, '..');
const CONTENT_DIR = join(ROOT, 'content');

const VALID_TYMM_CODES = new Set([
  'KB1',
  ...Array.from({ length: 20 }, (_, i) => `KB2.${i + 1}`),
  'KB3.1', 'KB3.2', 'KB3.3',
  ...Array.from({ length: 6 }, (_, i) => `E1.${i + 1}`),
  ...Array.from({ length: 5 }, (_, i) => `E2.${i + 1}`),
  ...Array.from({ length: 11 }, (_, i) => `E3.${i + 1}`),
  'SDB1.1', 'SDB1.2', 'SDB1.3',
  'SDB2.1', 'SDB2.2', 'SDB2.3',
  'SDB3.1', 'SDB3.2', 'SDB3.3',
  'MAB1', 'MAB2', 'MAB3', 'MAB4', 'MAB5',
  ...Array.from({ length: 13 }, (_, i) => `FBAB${i + 1}`),
  'SBAB', 'TAB1', 'TAB2', 'TAB3', 'TAB4', 'T.D', 'T.O', 'T.K', 'T.Y',
  ...Array.from({ length: 9 }, (_, i) => `OB${i + 1}`),
  'Bilgi Okuryazarlığı', 'Dijital Okuryazarlık', 'Finansal Okuryazarlık',
  'Görsel Okuryazarlık', 'Kültür Okuryazarlığı', 'Vatandaşlık Okuryazarlığı',
  'Veri Okuryazarlığı', 'Sürdürülebilirlik Okuryazarlığı', 'Sanat Okuryazarlığı',
  'Adalet', 'Saygı', 'Sorumluluk', 'Aile Bütünlüğü', 'Çalışkanlık', 'Dostluk',
  'Duyarlılık', 'Dürüstlük', 'Estetik', 'Mahremiyet', 'Merhamet', 'Mütevazılık',
  'Özgürlük', 'Sabır', 'Sağlıklı Yaşam', 'Sevgi', 'Tasarruf', 'Temizlik',
  'Vatanseverlik', 'Yardımseverlik',
]);

function findJsonFiles(dir) {
  const out = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, entry.name);
    if (entry.isDirectory()) out.push(...findJsonFiles(p));
    else if (entry.name.endsWith('.json')) out.push(p);
  }
  return out.sort();
}

function assertKatex(loc, text) {
  if (typeof text !== 'string') return;
  const cleaned = text.replace(/\\\$/g, '');
  // Display math $$...$$
  const displayRe = /\$\$([\s\S]+?)\$\$/g;
  let m;
  while ((m = displayRe.exec(cleaned)) !== null) {
    try {
      katex.renderToString(m[1], { displayMode: true, throwOnError: true });
    } catch (err) {
      throw new Error(`${loc}: KaTeX display error in "${m[1]}": ${err.message}`);
    }
  }
  // Inline math $...$
  const noDisplay = cleaned.replace(/\$\$[\s\S]+?\$\$/g, '');
  const inlineRe = /\$([^$]+?)\$/g;
  while ((m = inlineRe.exec(noDisplay)) !== null) {
    try {
      katex.renderToString(m[1], { displayMode: false, throwOnError: true });
    } catch (err) {
      throw new Error(`${loc}: KaTeX inline error in "${m[1]}": ${err.message}`);
    }
  }
}

function assertNoSvgBadgeCollision(loc, svg) {
  // Check DAG weight circles
  const circles = [...svg.matchAll(/class="dag-weight-badge"\s+cx="([^"]+)"\s+cy="([^"]+)"/g)].map((m) => [
    Number(m[1]),
    Number(m[2]),
  ]);
  for (let i = 0; i < circles.length; i++) {
    for (let j = i + 1; j < circles.length; j++) {
      const dist = Math.hypot(circles[i][0] - circles[j][0], circles[i][1] - circles[j][1]);
      if (dist < 21) {
        throw new Error(`${loc}: SVG DAG weight badges collide (dist=${dist.toFixed(1)}px)`);
      }
    }
  }
  // Check flowchart edge label rects
  const pills = [...svg.matchAll(/class="edge-label-pill"\s+x="([^"]+)"\s+y="([^"]+)"\s+width="([^"]+)"\s+height="([^"]+)"/g)].map(
    (m) => ({ x: Number(m[1]), y: Number(m[2]), w: Number(m[3]), h: Number(m[4]) }),
  );
  for (let i = 0; i < pills.length; i++) {
    for (let j = i + 1; j < pills.length; j++) {
      const a = pills[i];
      const b = pills[j];
      const overlapX = a.x < b.x + b.w && a.x + a.w > b.x;
      const overlapY = a.y < b.y + b.h && a.y + a.h > b.y;
      if (overlapX && overlapY) {
        throw new Error(`${loc}: SVG flowchart edge labels overlap`);
      }
    }
  }
}

function validateTheme(filePath) {
  const raw = readFileSync(filePath, 'utf8');
  if (raw.includes('\u2014')) {
    throw new Error(`${filePath}: Em dash ('—') found in content (violates antislop R-02)`);
  }
  const data = JSON.parse(raw);

  for (const key of ['meta', 'pusula', 'tests', 'openEnded']) {
    if (!data[key]) throw new Error(`${filePath}: missing top-level key "${key}"`);
  }
  if (!Array.isArray(data.tests) || data.tests.length !== 3) {
    throw new Error(`${filePath}: tests must have exactly 3 tier sections`);
  }

  let totalQ = 0;
  const tierCounts = { 1: 0, 2: 0, 3: 0 };
  const answerCounts = { A: 0, B: 0, C: 0, D: 0, E: 0 };

  for (const grp of data.tests) {
    for (const q of grp.questions) {
      totalQ += 1;
      tierCounts[q.tier] = (tierCounts[q.tier] || 0) + 1;
      answerCounts[q.answer] = (answerCounts[q.answer] || 0) + 1;

      for (const code of q.tymmCodes) {
        if (!VALID_TYMM_CODES.has(code)) {
          throw new Error(`${q.id}: invalid TYMM code "${code}"`);
        }
      }
      const optVals = new Set(Object.values(q.options).map((s) => s.trim()));
      if (optVals.size !== 5) {
        throw new Error(`${q.id}: options A..E are not 5 unique strings`);
      }
      assertKatex(`${q.id}.stem`, q.stem);
      for (const [k, v] of Object.entries(q.options)) assertKatex(`${q.id}.options.${k}`, v);
      assertKatex(`${q.id}.solution`, q.solution);
      assertKatex(`${q.id}.trapNote`, q.trapNote);

      if (q.svgSpec) {
        const svg = renderSvg(q.svgSpec, data.meta);
        if (!svg.startsWith('<svg') || svg.includes('NaN') || svg.includes('undefined')) {
          throw new Error(`${q.id}: invalid SVG output (NaN/undefined or malformed)`);
        }
        assertNoSvgBadgeCollision(q.id, svg);
      }
    }
  }

  for (let i = 0; i < (data.pusula.keyFormulas || []).length; i++) {
    assertKatex(`pusula.keyFormulas[${i}]`, data.pusula.keyFormulas[i]);
  }
  for (let i = 0; i < (data.pusula.trapNotes || []).length; i++) {
    assertKatex(`pusula.trapNotes[${i}]`, data.pusula.trapNotes[i]);
  }
  for (let i = 0; i < (data.pusula.learningOutcomes || []).length; i++) {
    const lo = data.pusula.learningOutcomes[i];
    assertKatex(`pusula.learningOutcomes[${i}].text`, lo.text);
    for (let j = 0; j < (lo.processComponents || []).length; j++) {
      assertKatex(`pusula.learningOutcomes[${i}].pc[${j}]`, lo.processComponents[j]);
    }
  }

  for (const oe of data.openEnded) {
    for (const code of oe.tymmCodes) {
      if (!VALID_TYMM_CODES.has(code)) {
        throw new Error(`${oe.id}: invalid TYMM code "${code}"`);
      }
    }
    assertKatex(`${oe.id}.context`, oe.context);
    for (const p of oe.parts) assertKatex(`${oe.id}.part.${p.label}`, p.prompt);
    for (let ri = 0; ri < (oe.rubric || []).length; ri++) {
      for (const lv of oe.rubric[ri].levels || []) {
        assertKatex(`${oe.id}.rubric[${ri}].${lv.label}`, lv.descriptor);
      }
    }
    assertKatex(`${oe.id}.sampleSolution`, oe.sampleSolution);
    if (oe.svgSpec) {
      const svg = renderSvg(oe.svgSpec, data.meta);
      if (!svg.startsWith('<svg') || svg.includes('NaN') || svg.includes('undefined')) {
        throw new Error(`${oe.id}: invalid OE SVG output`);
      }
      assertNoSvgBadgeCollision(oe.id, svg);
    }
  }

  if (tierCounts[1] / totalQ > 0.22) {
    throw new Error(`${filePath}: Tier 1 ratio too high (${tierCounts[1]}/${totalQ})`);
  }
  if (tierCounts[3] / totalQ < 0.40) {
    throw new Error(`${filePath}: Tier 3 ratio below 40% (${tierCounts[3]}/${totalQ})`);
  }

  return { filePath, totalQ, oeCount: data.openEnded.length, tierCounts, answerCounts };
}

const args = process.argv.slice(2);
let onlyFilter = null;
const onlyIdx = args.indexOf('--only');
if (onlyIdx !== -1 && args[onlyIdx + 1]) {
  onlyFilter = args[onlyIdx + 1].toLowerCase();
}

let files = findJsonFiles(CONTENT_DIR);
if (onlyFilter) {
  files = files.filter((f) => {
    const raw = readFileSync(f, 'utf8');
    const data = JSON.parse(raw);
    return (
      f.toLowerCase().includes(onlyFilter) ||
      (data.meta?.themeId || '').toLowerCase() === onlyFilter ||
      (data.meta?.subjectKey || '').toLowerCase() === onlyFilter
    );
  });
}
if (files.length === 0) {
  console.error(`No matching theme JSON files found in content/ (filter=${onlyFilter}).`);
  process.exit(1);
}

let grandMc = 0;
let grandOe = 0;
for (const f of files) {
  const res = validateTheme(f);
  grandMc += res.totalQ;
  grandOe += res.oeCount;
  console.log(
    `[JS VALIDATE OK] ${res.filePath.replace(ROOT + '/', '')}: ` +
      `${res.totalQ} MC + ${res.oeCount} OE | Tiers=${JSON.stringify(res.tierCounts)} | ` +
      `Answers=${JSON.stringify(res.answerCounts)} | 0 KaTeX/SVG/TYMM errors`,
  );
}
console.log(`[JS SUMMARY] ${files.length} theme(s) | ${grandMc} MC + ${grandOe} OE = ${grandMc + grandOe} items | 100% PASS`);
