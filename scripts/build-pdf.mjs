import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';
import { PDFDocument, StandardFonts, rgb } from 'pdf-lib';
import {
  buildFasikulCoverHtml,
  buildFasikulOpticalHtml,
  buildFasikulSolutionsCombinedHtml,
  buildFrontMatterHtml,
  buildThemeHtml,
  buildThemeQuestionsHtml,
} from '../src/render/build-html.mjs';

if (process.platform === 'android' && !process.env.PLAYWRIGHT_BROWSERS_PATH) {
  process.env.PLAYWRIGHT_BROWSERS_PATH = resolve(homedir(), '.cache', 'ms-playwright');
}

const ROOT = resolve(import.meta.dirname, '..');
const DIST = join(ROOT, 'dist');
const CHUNKS_DIR = join(DIST, '.chunks');
const TABLET_DIR = '/storage/emulated/0/ MyDocuments/Maarif-2028';

const PILOTS = [
  {
    jsonRel: 'content/matematik/05-algoritma-ve-bilisim.json',
    outBase: '00-PILOT-Matematik-Algoritma-Bilisim',
  },
  {
    jsonRel: 'content/turkce/06-infografik-ve-bilimsel-paragraf.json',
    outBase: '00-PILOT-Turkce-Infografik-Bilimsel-Paragraf',
  },
];

const FASIKULS = [
  {
    number: 1,
    shortCode: 'MAT',
    subjectKey: 'matematik',
    title: 'Matematik',
    subtitle: 'TYMM 9 ve 10. Sınıf · Sayılar, Fonksiyonlar, Algoritma, İstatistik, Olasılık, Üçgenler ve Analitik',
    outBase: '01-Matematik-Fasikulu',
    accentColor: '#1D4ED8',
    accentDark: '#1E3A8A',
    pastelBg: '#EFF6FF',
    borderColor: '#BFDBFE',
    scopeNote: 'Çokgen/Dörtgen (11), Katı Cisim (12), Polinom (12), Karmaşık Sayı ve İntegral hariçtir.',
  },
  {
    number: 2,
    shortCode: 'FIZ',
    subjectKey: 'fizik',
    title: 'Fizik',
    subtitle: 'TYMM 9 ve 10. Sınıf · Kariyer Keşfi, Vektörler, Akışkanlar, Enerji, 1B İvmeli Hareket, Elektrik ve Dalgalar',
    outBase: '02-Fizik-Fasikulu',
    accentColor: '#0369A1',
    accentDark: '#0C4A6E',
    pastelBg: '#F0F9FF',
    borderColor: '#BAE6FD',
    scopeNote: 'Optik (11), Elektrostatik (11) ve Manyetizma (11) hariçtir.',
  },
  {
    number: 3,
    shortCode: 'KIM',
    subjectKey: 'kimya',
    title: 'Kimya',
    subtitle: 'TYMM 9 ve 10. Sınıf · Modern Atom ve Orbitaller, Etkileşimler, Mol, Gazlar (PV=nRT), Çözeltiler ve Yeşil Kimya',
    outBase: '03-Kimya-Fasikulu',
    accentColor: '#0F766E',
    accentDark: '#115E59',
    pastelBg: '#F0FDFA',
    borderColor: '#99F6E4',
    scopeNote: 'Ka/Kb, pH tampon ve titrasyon hesapları (11. sınıf) hariçtir.',
  },
  {
    number: 4,
    shortCode: 'BIY',
    subjectKey: 'biyoloji',
    title: 'Biyoloji',
    subtitle: 'TYMM 9 ve 10. Sınıf · Yaşam, Hücre, Sınıflandırma, Fotosentez, Solunum, Sindirim ve Popülasyon Ekolojisi',
    outBase: '04-Biyoloji-Fasikulu',
    accentColor: '#15803D',
    accentDark: '#14532D',
    pastelBg: '#F0FDF4',
    borderColor: '#BBF7D0',
    scopeNote: 'Mitoz, Mayoz ve Mendel/Soyağacı Kalıtımı (12. sınıf) hariçtir.',
  },
  {
    number: 5,
    shortCode: 'TRK',
    subjectKey: 'turkce',
    title: 'TYT Türkçe (Sayısal Odaklı)',
    subtitle: 'Bilimsel Paragraf, İnfografik ve Veri Okuryazarlığı, Mantıksal Çıkarım, İşlevsel Dil Bilgisi ve Yazım-Noktalama',
    outBase: '05-TYT-Turkce-Sayisal-Fasikulu',
    accentColor: '#BE123C',
    accentDark: '#881337',
    pastelBg: '#FFF1F2',
    borderColor: '#FECDD3',
    scopeNote: 'Yalnızca 2028 TYT kapsamıdır; AYT Edebiyat tarihi ve ezber bilgi içermez.',
  },
];

async function launchChromium() {
  const pw = await import('/data/data/com.termux/files/home/node_modules/playwright/index.mjs');
  return pw.chromium.launch({
    headless: true,
    executablePath: '/data/data/com.termux/files/usr/bin/chromium-browser',
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });
}

async function renderHtmlToPdf(browser, html, htmlOut, pdfOut) {
  if (html.includes('<span class="katex-mathml">')) {
    throw new Error(`${htmlOut}: katex-mathml duplicate text layer detected`);
  }
  writeFileSync(htmlOut, html, 'utf8');
  const page = await browser.newPage();
  try {
    await page.goto(`file://${htmlOut}`, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    await page.pdf({
      path: pdfOut,
      format: 'A4',
      printBackground: true,
      preferCSSPageSize: true,
    });
  } finally {
    await page.close();
  }
  const bytes = readFileSync(pdfOut);
  const doc = await PDFDocument.load(bytes);
  return doc.getPageCount();
}

async function mergeAndStampPdf(chunkList, outPath, { skipStampIndices = new Set() } = {}) {
  const merged = await PDFDocument.create();
  for (const chPath of chunkList) {
    const src = await PDFDocument.load(readFileSync(chPath));
    const copied = await merged.copyPages(src, src.getPageIndices());
    for (const p of copied) merged.addPage(p);
  }

  const font = await merged.embedFont(StandardFonts.HelveticaBold);
  const pages = merged.getPages();
  pages.forEach((p, idx) => {
    if (skipStampIndices.has(idx)) return;
    const label = String(idx + 1);
    const fontSize = 8.5;
    const textW = font.widthOfTextAtSize(label, fontSize);
    const { width } = p.getSize();
    p.drawText(label, {
      x: (width - textW) / 2,
      y: 18,
      size: fontSize,
      font,
      color: rgb(0.28, 0.33, 0.41),
    });
  });

  const outBytes = await merged.save();
  writeFileSync(outPath, outBytes);
  return { pageCount: pages.length, sizeKb: (outBytes.length / 1024).toFixed(1) };
}

function loadSubjectThemes(subjectKey) {
  const dir = join(ROOT, 'content', subjectKey);
  if (!existsSync(dir)) return [];
  const files = readdirSync(dir)
    .filter((f) => f.endsWith('.json'))
    .sort();
  return files.map((f) => JSON.parse(readFileSync(join(dir, f), 'utf8')));
}

async function buildOneFasikul(browser, fMeta) {
  const themes = loadSubjectThemes(fMeta.subjectKey);
  if (themes.length === 0) {
    throw new Error(`No theme JSON files found in content/${fMeta.subjectKey}/`);
  }

  const subDir = join(CHUNKS_DIR, fMeta.subjectKey);
  if (existsSync(subDir)) rmSync(subDir, { recursive: true, force: true });
  mkdirSync(subDir, { recursive: true });

  const chunks = [];
  const manifest = {
    ...fMeta,
    themeCount: themes.length,
    mcCount: themes.reduce((acc, t) => acc + t.tests.reduce((a, g) => a + g.questions.length, 0), 0),
    oeCount: themes.reduce((acc, t) => acc + t.openEnded.length, 0),
    items: [],
    chunks: [],
  };

  // 1. Cover page
  const coverHtml = buildFasikulCoverHtml(fMeta, themes);
  const coverPages = await renderHtmlToPdf(
    browser,
    coverHtml,
    join(subDir, '00-cover.html'),
    join(subDir, '00-cover.pdf'),
  );
  chunks.push(join(subDir, '00-cover.pdf'));
  let relPage = coverPages;

  // 2. Per-theme Questions & Open-Ended
  for (let i = 0; i < themes.length; i++) {
    const t = themes[i];
    const tag = `${String(i + 1).padStart(2, '0')}-${t.meta.themeId}`;
    const qHtml = buildThemeQuestionsHtml(t);
    const qPdf = join(subDir, `${tag}-q.pdf`);
    const qPages = await renderHtmlToPdf(browser, qHtml, join(subDir, `${tag}-q.html`), qPdf);
    manifest.items.push({
      kind: 'theme',
      code: t.meta.themeId,
      label: `Tema ${String(t.meta.themeNumber).padStart(2, '0')}: ${t.meta.title}`,
      relStartPage: relPage + 1,
      pages: qPages,
    });
    chunks.push(qPdf);
    relPage += qPages;
  }

  // 3. Unified Optical Answer Key
  const optHtml = buildFasikulOpticalHtml(fMeta, themes);
  const optPdf = join(subDir, '90-optical.pdf');
  const optPages = await renderHtmlToPdf(browser, optHtml, join(subDir, '90-optical.html'), optPdf);
  manifest.items.push({
    kind: 'solutions',
    code: `${fMeta.shortCode}-ÇZ`,
    label: `${fMeta.title} · Optik Cevap Anahtarı, Çözümler ve Rubrikler`,
    relStartPage: relPage + 1,
    pages: optPages,
  });
  chunks.push(optPdf);
  relPage += optPages;

  // 4. Continuous combined Solutions & Rubrics (eliminates blank half-pages between themes)
  if (manifest.mcCount > 110 && themes.length >= 6) {
    const mid = Math.ceil(themes.length / 2);
    const halves = [
      { label: 'Bölüm 1', list: themes.slice(0, mid), file: '95-solutions-1', showBanner: true },
      { label: 'Bölüm 2', list: themes.slice(mid), file: '95-solutions-2', showBanner: false },
    ];
    for (const h of halves) {
      const sHtml = buildFasikulSolutionsCombinedHtml(fMeta, h.list, {
        showBanner: h.showBanner,
        chunkLabel: h.label,
      });
      const sPdf = join(subDir, `${h.file}.pdf`);
      const sPages = await renderHtmlToPdf(browser, sHtml, join(subDir, `${h.file}.html`), sPdf);
      chunks.push(sPdf);
      relPage += sPages;
    }
  } else {
    const sHtml = buildFasikulSolutionsCombinedHtml(fMeta, themes, { showBanner: true });
    const sPdf = join(subDir, '95-solutions.pdf');
    const sPages = await renderHtmlToPdf(browser, sHtml, join(subDir, '95-solutions.html'), sPdf);
    chunks.push(sPdf);
    relPage += sPages;
  }

  manifest.pageCount = relPage;
  manifest.chunks = chunks;
  writeFileSync(join(subDir, 'manifest.json'), JSON.stringify(manifest, null, 2), 'utf8');

  const pdfOut = join(DIST, `${fMeta.outBase}.pdf`);
  const { pageCount, sizeKb } = await mergeAndStampPdf(chunks, pdfOut, { skipStampIndices: new Set([0]) });

  mkdirSync(TABLET_DIR, { recursive: true });
  const tabletOut = join(TABLET_DIR, `${fMeta.outBase}.pdf`);
  copyFileSync(pdfOut, tabletOut);

  console.log(
    `[BUILD FASİKÜL OK] ${fMeta.outBase}.pdf (${pageCount} pages, ${sizeKb} KB | ${manifest.themeCount} themes, ${manifest.mcCount} MC + ${manifest.oeCount} OE)`,
  );
  console.log(`[TABLET COPY OK] ${tabletOut}`);
  return manifest;
}

async function buildMaster() {
  mkdirSync(DIST, { recursive: true });
  mkdirSync(CHUNKS_DIR, { recursive: true });
  mkdirSync(TABLET_DIR, { recursive: true });

  const browser = await launchChromium();
  try {
    const manifests = [];
    for (const fMeta of FASIKULS) {
      const m = await buildOneFasikul(browser, fMeta);
      manifests.push(m);
    }

    const totalThemes = manifests.reduce((a, m) => a + m.themeCount, 0);
    const totalMc = manifests.reduce((a, m) => a + m.mcCount, 0);
    const totalOe = manifests.reduce((a, m) => a + m.oeCount, 0);
    const bodyPages = manifests.reduce((a, m) => a + m.pageCount, 0);

    const fmDir = join(CHUNKS_DIR, 'front-matter');
    mkdirSync(fmDir, { recursive: true });
    const fmHtmlPath = join(fmDir, 'front-matter.html');
    const fmPdfPath = join(fmDir, 'front-matter.pdf');

    // 2-pass front matter to lock exact TOC page numbers
    let frontPages = 6;
    for (let pass = 0; pass < 2; pass++) {
      let cursor = frontPages;
      const tocEntries = manifests.map((m) => {
        const startPage = cursor + 1;
        const items = m.items.map((it) => ({
          code: it.code,
          label: it.label,
          page: cursor + it.relStartPage,
        }));
        cursor += m.pageCount;
        return {
          number: m.number,
          title: m.title,
          accentColor: m.accentColor,
          startPage,
          items,
        };
      });
      const bookStats = {
        totalPages: frontPages + bodyPages,
        totalThemes,
        totalMc,
        totalOe,
        fasikuls: manifests,
      };
      const fmHtml = buildFrontMatterHtml(bookStats, tocEntries);
      const measured = await renderHtmlToPdf(browser, fmHtml, fmHtmlPath, fmPdfPath);
      if (measured === frontPages) break;
      frontPages = measured;
    }

    // Collect all chunks & skip stamping on Master Cover (idx 0) and each Fasikül Cover
    const allChunks = [fmPdfPath];
    const skipStampIndices = new Set([0]);
    let pageCursor = frontPages;
    for (const m of manifests) {
      skipStampIndices.add(pageCursor); // Fasikül cover page
      allChunks.push(...m.chunks);
      pageCursor += m.pageCount;
    }

    const masterName = 'MAARIF-2028-TYT-Sayisal-Turkce-Soru-Bankasi.pdf';
    const masterOut = join(DIST, masterName);
    const { pageCount, sizeKb } = await mergeAndStampPdf(allChunks, masterOut, { skipStampIndices });
    const tabletOut = join(TABLET_DIR, masterName);
    copyFileSync(masterOut, tabletOut);

    console.log('\n==============================================================');
    console.log(`[BUILD MASTER OK] ${masterOut}`);
    console.log(`  Pages: ${pageCount} (Front Matter: ${frontPages} + 5 Fasiküls: ${bodyPages})`);
    console.log(`  Size:  ${sizeKb} KB`);
    console.log(`  Bank:  ${totalThemes} Themes | ${totalMc} MC + ${totalOe} OE = ${totalMc + totalOe} Verified Items`);
    console.log(`  Tablet Copy: ${tabletOut}`);
    console.log('==============================================================');

    if (pageCount < 300 || pageCount > 400) {
      console.warn(`[WARN] Master PDF page count (${pageCount}) is outside target 300-400 range!`);
    }
  } finally {
    await browser.close();
  }
}

async function buildPilots() {
  mkdirSync(DIST, { recursive: true });
  mkdirSync(TABLET_DIR, { recursive: true });
  const browser = await launchChromium();
  try {
    for (const p of PILOTS) {
      const themeData = JSON.parse(readFileSync(join(ROOT, p.jsonRel), 'utf8'));
      const html = buildThemeHtml(themeData, { isPilot: true });
      const htmlOut = join(DIST, `${p.outBase}.html`);
      const pdfOut = join(DIST, `${p.outBase}.pdf`);
      const pages = await renderHtmlToPdf(browser, html, htmlOut, pdfOut);
      const tabletOut = join(TABLET_DIR, `${p.outBase}.pdf`);
      copyFileSync(pdfOut, tabletOut);
      const sizeKb = (readFileSync(pdfOut).length / 1024).toFixed(1);
      console.log(`[BUILD PILOT OK] ${pdfOut} (${pages} pages, ${sizeKb} KB)`);
      console.log(`[TABLET COPY OK] ${tabletOut}`);
    }
  } finally {
    await browser.close();
  }
}

const arg = process.argv[2] || '--pilot';
if (arg === '--pilot') {
  await buildPilots();
} else if (arg === '--fasikul') {
  const subj = (process.argv[3] || 'all').toLowerCase();
  mkdirSync(DIST, { recursive: true });
  mkdirSync(CHUNKS_DIR, { recursive: true });
  const browser = await launchChromium();
  try {
    const targets = subj === 'all' ? FASIKULS : FASIKULS.filter((f) => f.subjectKey === subj);
    if (targets.length === 0) {
      throw new Error(`Unknown subject "${subj}". Choose matematik|fizik|kimya|biyoloji|turkce|all.`);
    }
    for (const f of targets) {
      await buildOneFasikul(browser, f);
    }
  } finally {
    await browser.close();
  }
} else if (arg === '--master') {
  await buildMaster();
} else {
  console.error(`Unknown mode: ${arg}. Use --pilot, --fasikul <subject|all>, or --master.`);
  process.exit(1);
}
