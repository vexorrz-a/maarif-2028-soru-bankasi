# ARCHITECTURE.md — MAARİF 2028 Hibrit TYT Soru Bankası

## 1. Proje Özeti
**MAARİF 2028 — Hibrit TYT Sayısal + Türkçe Soru Bankası**, Türkiye Yüzyılı Maarif Modeli (TYMM) 9. ve 10. sınıf öğretim programlarına (2028+ TYT) tam uyumlu, sayısal öğrencisi odaklı, **398 sayfalık** (5 ön bölüm + 393 fasikül sayfası) tablet ve baskı uyumlu A4 PDF soru bankası üretim sistemidir.

## 2. Dizin Yapısı
- `schema/theme.schema.json`: Her tema JSON dosyası için zorunlu veri şeması (Pusula, 3 Basamaklı Testler, ODSGM Açık Uçlu Senaryolar, Çözümler, SVG parametreleri).
- `content/<ders>/<tema>.json`: 5 ders için toplam **42 modüler tema** veri dosyası (644 ÇS + 44 AÜ = 688 öğe).
- `validators/`:
  - `tymm_registry.py`: Resmî `marifskill` / `tymm.meb.gov.tr` kod sözlüğü (`KB`, `E`, `SDB`, `EDE`, `MAB`, `FBAB`, `SBAB`, `T.*`, 9 okuryazarlık).
  - `engine.py`: Kesirli (`fractions.Fraction`), sembolik ve mantıksal doğrulama motoru; şık eşdeğerlik dedektörü, SVG senkronizasyon denetçisi, çözüm metni doğrulayıcı ve literal `\n` / `otin` / em-dash hijyen kapısı.
  - `<ders>/verify_<tema>.py`: **42 temanın tamamı** için bağımsız, otomatik keşfedilen katı Python doğrulayıcı modülleri (paralel üretimde sıfır çakışma).
  - `test_verifier_strictness.py`: 5 ders genelinde 22 negatif mutasyon testi.
  - `run_all.py`: Tüm doğrulayıcıları (`--only`, `--subject` destekli) çalıştıran tek giriş noktası.
- `src/svg/generators.mjs`: **12 parametrik vektörel SVG üreteci** (`flowchart`, `dagGraph`, `logicCircuit`, `groupedBarChart`, `lineChart`, `coordinatePlot`, `triangleGeom`, `circuitDiagram`, `fluidDiagram`, `orbitalDiagram`, `waveDiagram`, `ecoPyramid`).
- `src/render/`:
  - `styles.css`: Renkli tablet özel A4 2 sütunlu CSS, `Plus Jakarta Sans` + `JetBrains Mono` + `KaTeX` gömülü stil, **300–400 sf bütçesine kalibre edilmiş** kart/çözüm/optik ızgara düzeni (`repeat(9, 1fr)` optik anahtar).
  - `build-html.mjs`: Tema, fasikül kapağı, birleşik sürekli çözümler (`buildFasikulSolutionsCombinedHtml`), optik anahtar ve 2 geçişli dinamik Ön Bölüm / Genel İçindekiler HTML derleyicisi.
- `scripts/`:
  - `validate-bank.mjs`: JSON şema, `pusula`/`rubric`/soru/çözüm KaTeX sözdizimi, SVG çakışma/geçerlilik, şık dengesi, zorluk kotası ve TYMM kod kontrolü.
  - `build-pdf.mjs`: Playwright + Termux `chromium-browser` ile parça tabanlı A4 PDF üretimi, `pdf-lib` ile birleştirme, sürekli sayfa numaralandırması ve `/storage/emulated/0/ MyDocuments/Maarif-2028/` senkronizasyonu.
  - `visual-audit.mjs`: Tüm HTML parçalarında (59 parça, 644 kart, 213 SVG) otomatik taşma denetimi ve `.visual-check/` PNG üretimi.
- `dist/`: Derlenmiş 5 bağımsız fasikül PDF'i, 2 Faz 0 pilot PDF'i ve 398 sayfalık Master PDF.
