# PLAN.md — Faz 0..6 Üretim Takip Planı (TAMAMLANDI)

- [x] **Faz 0 — Altyapı + Katı Doğrulama + Çift Pilot Tema**
  - [x] Proje dizini ve `project-kit` kurulumu (`tymm-2028-soru-bankasi`)
  - [x] Yerel NPM bağımlılıkları (`katex`, `pdf-lib`, `@fontsource/plus-jakarta-sans`, `@fontsource/jetbrains-mono`)
  - [x] Şema + JS/KaTeX/SVG Çakışma Doğrulayıcı (`schema/theme.schema.json`, `scripts/validate-bank.mjs` — `pusula` ve `rubric` KaTeX denetimi dâhil)
  - [x] Modüler Python doğrulama motoru (`validators/tymm_registry.py`, `engine.py`, `validators/<ders>/verify_*.py`, `test_verifier_strictness.py`, `run_all.py`)
  - [x] 12 parametrik SVG üreteci (`flowchart`, `dagGraph`, `logicCircuit`, `groupedBarChart`, `lineChart`, `coordinatePlot`, `triangleGeom`, `circuitDiagram`, `fluidDiagram`, `orbitalDiagram`, `waveDiagram`, `ecoPyramid`)
  - [x] Pilot Matematik Tema 05 (24 ÇS + 2 AÜ) ve Pilot Sayısal Odaklı TYT Türkçe Tema 06 (24 ÇS + 2 AÜ)
- [x] **Faz 1 — Matematik Fasikülü (`01-Matematik-Fasikulu.pdf` · 98 sf · 11 Tema · 204 ÇS + 12 AÜ · 61 SVG)**
- [x] **Faz 2 — Fizik Fasikülü (`02-Fizik-Fasikulu.pdf` · 60 sf · 8 Ünite · 96 ÇS + 8 AÜ · 40 SVG)**
- [x] **Faz 3 — Kimya Fasikülü (`03-Kimya-Fasikulu.pdf` · 64 sf · 7 Tema · 98 ÇS + 7 AÜ · 33 SVG)**
- [x] **Faz 4 — Biyoloji Fasikülü (`04-Biyoloji-Fasikulu.pdf` · 82 sf · 8 Modül · 96 ÇS + 8 AÜ · 39 SVG)**
- [x] **Faz 5 — Sayısal Odaklı TYT Türkçe Fasikülü (`05-TYT-Turkce-Sayisal-Fasikulu.pdf` · 89 sf · 8 Modül · 150 ÇS + 9 AÜ · 40 SVG)**
- [x] **Faz 6 — Kalibrasyon & Master Birleştirme (`MAARIF-2028-TYT-Sayisal-Turkce-Soru-Bankasi.pdf` · 398 sf · 5 Ön Bölüm + 393 Fasikül sf · 42 Tema · 644 ÇS + 44 AÜ = 688 Öğe · 213 SVG · 22/22 Mutasyon Testi · 0 Görsel Taşma)**
