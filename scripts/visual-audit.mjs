import { existsSync, mkdirSync, readdirSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';

if (process.platform === 'android' && !process.env.PLAYWRIGHT_BROWSERS_PATH) {
  process.env.PLAYWRIGHT_BROWSERS_PATH = resolve(homedir(), '.cache', 'ms-playwright');
}

const ROOT = resolve(import.meta.dirname, '..');
const OUT_DIR = join(ROOT, '.visual-check');
const CHUNKS_DIR = join(ROOT, 'dist', '.chunks');

async function auditHtmlFile(browser, label, htmlPath, outPrefix, { takeFullCover = false } = {}) {
  const context = await browser.newContext({
    viewport: { width: 794, height: 1123 },
    deviceScaleFactor: 2,
  });
  const page = await context.newPage();
  try {
    await page.goto(`file://${htmlPath}`, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    await page.emulateMedia({ media: 'print' });

    const metrics = await page.evaluate(() => {
      const svgs = Array.from(document.querySelectorAll('svg.diagram-svg'));
      const overflowSvgs = svgs.filter((s) => s.getBoundingClientRect().width > 760).length;
      const cards = Array.from(document.querySelectorAll('.q-card'));
      const overflowCards = cards.filter((c) => c.scrollWidth > c.clientWidth + 2).length;
      return {
        svgCount: svgs.length,
        overflowSvgs,
        cardCount: cards.length,
        overflowCards,
        totalScrollHeight: document.documentElement.scrollHeight,
      };
    });
    console.log(`[VISUAL METRICS:${label}]`, JSON.stringify(metrics));

    if (metrics.overflowSvgs > 0 || metrics.overflowCards > 0) {
      throw new Error(`${label} layout overflow: svgs=${metrics.overflowSvgs}, cards=${metrics.overflowCards}`);
    }

    if (outPrefix) {
      if (takeFullCover) {
        await page.screenshot({ path: join(OUT_DIR, `${outPrefix}-page1.png`), fullPage: false });
        if (metrics.totalScrollHeight > 1200) {
          await page.evaluate(() => window.scrollTo(0, 1123));
          await page.screenshot({ path: join(OUT_DIR, `${outPrefix}-page2.png`), fullPage: false });
        }
        if (metrics.totalScrollHeight > 2300) {
          await page.evaluate(() => window.scrollTo(0, 2246));
          await page.screenshot({ path: join(OUT_DIR, `${outPrefix}-page3.png`), fullPage: false });
        }
        if (metrics.totalScrollHeight > 3400) {
          await page.evaluate((y) => window.scrollTo(0, y), Math.max(0, metrics.totalScrollHeight - 1123));
          await page.screenshot({ path: join(OUT_DIR, `${outPrefix}-last.png`), fullPage: false });
        }
      } else {
        await page.evaluate(() => window.scrollTo(0, 0));
        await page.screenshot({ path: join(OUT_DIR, `${outPrefix}-top.png`), fullPage: false });
        const midY = Math.min(1123, Math.floor(metrics.totalScrollHeight * 0.4));
        await page.evaluate((y) => window.scrollTo(0, y), midY);
        await page.screenshot({ path: join(OUT_DIR, `${outPrefix}-mid.png`), fullPage: false });
      }
    }
    return metrics;
  } finally {
    await context.close();
  }
}

async function main() {
  mkdirSync(OUT_DIR, { recursive: true });
  const mode = process.argv[2] || '--pilot';
  const subjArg = (process.argv[3] || 'all').toLowerCase();

  const pw = await import('/data/data/com.termux/files/home/node_modules/playwright/index.mjs');
  const browser = await pw.chromium.launch({
    headless: true,
    executablePath: '/data/data/com.termux/files/usr/bin/chromium-browser',
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  });

  try {
    if (mode === '--pilot') {
      const targets = [
        ['mat', join(ROOT, 'dist', '00-PILOT-Matematik-Algoritma-Bilisim.html')],
        ['trk', join(ROOT, 'dist', '00-PILOT-Turkce-Infografik-Bilimsel-Paragraf.html')],
      ];
      for (const [pfx, hp] of targets) {
        if (existsSync(hp)) await auditHtmlFile(browser, pfx, hp, pfx);
      }
    } else if (mode === '--fasikul' || mode === '--master') {
      if (mode === '--master') {
        const fmHtml = join(CHUNKS_DIR, 'front-matter', 'front-matter.html');
        if (existsSync(fmHtml)) {
          await auditHtmlFile(browser, 'front-matter', fmHtml, 'master-fm', { takeFullCover: true });
        }
      }
      const subjects =
        mode === '--master' || subjArg === 'all'
          ? ['matematik', 'fizik', 'kimya', 'biyoloji', 'turkce']
          : [subjArg];

      let checked = 0;
      let totalSvgs = 0;
      let totalCards = 0;
      for (const s of subjects) {
        const dir = join(CHUNKS_DIR, s);
        if (!existsSync(dir)) continue;
        const files = readdirSync(dir)
          .filter((f) => f.endsWith('.html'))
          .sort();
        // Audit EVERY question & cover HTML chunk for 0 overflow! Capture screenshots for cover + first & middle theme!
        const qFiles = files.filter((f) => f.endsWith('-q.html'));
        const sampleSet = new Set([
          '00-cover.html',
          qFiles[0],
          qFiles[Math.floor(qFiles.length / 2)],
          '90-optical.html',
        ]);
        for (const f of files) {
          const isCover = f === '00-cover.html';
          const outPrefix = sampleSet.has(f) ? `audit-${s}-${f.replace('.html', '')}` : null;
          const m = await auditHtmlFile(browser, `${s}/${f}`, join(dir, f), outPrefix, { takeFullCover: isCover });
          checked += 1;
          totalSvgs += m.svgCount;
          totalCards += m.cardCount;
        }
      }
      console.log(`[VISUAL AUDIT SUMMARY] ${checked} HTML chunks audited | ${totalCards} cards | ${totalSvgs} SVGs | 0 overflows`);
    }
  } finally {
    await browser.close();
  }
}

await main();
