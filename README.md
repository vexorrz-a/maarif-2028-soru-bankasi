# MAARİF 2028: Hibrit TYT Sayısal + Türkçe Soru Bankası

[![TYMM 2028+](https://img.shields.io/badge/M%C3%BCfredat-TYMM%209--10%20(2028%2B%20TYT)-1D4ED8)](https://vexorrz-a.github.io/maarif-2028-soru-bankasi/)
[![Canlı Site](https://img.shields.io/badge/Canl%C4%B1%20%C4%B0ndirme%20Sitesi-GitHub%20Pages-0F172A)](https://vexorrz-a.github.io/maarif-2028-soru-bankasi/)
[![Sayfa](https://img.shields.io/badge/Master%20PDF-398%20A4%20Sayfa-0F172A)](https://github.com/vexorrz-a/maarif-2028-soru-bankasi/releases/tag/v1.0.0)
[![Doğrulama](https://img.shields.io/badge/Python%20Do%C4%9Frulama-688%2F688%20PASS-15803D)](#doğrulama-ve-kalite-güvencesi)
[![İçerik Lisansı](https://img.shields.io/badge/%C4%B0%C3%A7erik%20%26%20PDF-CC%20BY--NC--SA%204.0-BE123C)](LICENSE-CONTENT)
[![Kod Lisansı](https://img.shields.io/badge/Motor%20Kodu-PolyForm%20Noncommercial%201.0.0-0369A1)](LICENSE-CODE)

**Canlı İndirme Sitesi ve 2028 Müfredat Kontrol Aracı:** [https://vexorrz-a.github.io/maarif-2028-soru-bankasi/](https://vexorrz-a.github.io/maarif-2028-soru-bankasi/)

![MAARİF 2028 Sosyal Önizleme](docs/social-preview.png)

**Türkiye Yüzyılı Maarif Modeli (TYMM)** 9 ve 10. sınıf öğretim programlarına (**2028+ TYT Sayısal Odaklı**) %100 uyumlu, sıfır AYT Edebiyat ezberi içeren, **398 sayfalık** açık kaynak ve ticari olmayan (gayriticari) soru bankası ile parametrik PDF/doğrulama motoru.

> **Özet (English):** Open-source, non-commercial 398-page Turkish TYT hybrid question bank aligned with Turkey's 2028+ TYMM Grade 9-10 curriculum (Math, Physics, Chemistry, Biology, and science-focused Turkish). All 688 items are independently verified in Python, rendered via KaTeX + 12 parametric SVG generators, and licensed under **CC BY-NC-SA 4.0** (content/PDFs) and **PolyForm Noncommercial 1.0.0** (code). **Commercial resale is strictly prohibited.**

---

## Örnek Sayfalar

| Matematik (Tema Pusulası) | Fizik (1B Hareket Grafikleri) | Kimya (Stokiyometri) | TYT Türkçe (Bilimsel Veri) |
| :---: | :---: | :---: | :---: |
| ![Matematik Tema 01](docs/preview/02-matematik-pusula.png) | ![Fizik FIZ-05](docs/preview/03-fizik-grafik.png) | ![Kimya KIM-04](docs/preview/04-kimya-stokiyometri.png) | ![TYT Türkçe TRK-05](docs/preview/06-turkce-veri.png) |

---

## PDF İndirme (Release `v1.0.0`)

Tüm hazır tablet/baskı uyumlu A4 PDF dosyaları [GitHub Releases (`v1.0.0`)](https://github.com/vexorrz-a/maarif-2028-soru-bankasi/releases/tag/v1.0.0) sayfasından ücretsiz indirilebilir:

| Fasikül / Kitap | Sayfa | Tema | ÇS | AÜ (ODSGM) | SVG | İndirme |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| **Master Kitap (Tüm Dersler)** | **398** | **42** | **644** | **44** | **213** | [Master PDF](https://github.com/vexorrz-a/maarif-2028-soru-bankasi/releases/download/v1.0.0/MAARIF-2028-TYT-Sayisal-Turkce-Soru-Bankasi.pdf) |
| Fasikül 01: Matematik | 98 | 11 | 204 | 12 | 61 | [01-Matematik-Fasikulu.pdf](https://github.com/vexorrz-a/maarif-2028-soru-bankasi/releases/download/v1.0.0/01-Matematik-Fasikulu.pdf) |
| Fasikül 02: Fizik | 60 | 8 | 96 | 8 | 40 | [02-Fizik-Fasikulu.pdf](https://github.com/vexorrz-a/maarif-2028-soru-bankasi/releases/download/v1.0.0/02-Fizik-Fasikulu.pdf) |
| Fasikül 03: Kimya | 64 | 7 | 98 | 7 | 33 | [03-Kimya-Fasikulu.pdf](https://github.com/vexorrz-a/maarif-2028-soru-bankasi/releases/download/v1.0.0/03-Kimya-Fasikulu.pdf) |
| Fasikül 04: Biyoloji | 82 | 8 | 96 | 8 | 39 | [04-Biyoloji-Fasikulu.pdf](https://github.com/vexorrz-a/maarif-2028-soru-bankasi/releases/download/v1.0.0/04-Biyoloji-Fasikulu.pdf) |
| Fasikül 05: TYT Türkçe (Sayısal Odaklı) | 89 | 8 | 150 | 9 | 40 | [05-TYT-Turkce-Sayisal-Fasikulu.pdf](https://github.com/vexorrz-a/maarif-2028-soru-bankasi/releases/download/v1.0.0/05-TYT-Turkce-Sayisal-Fasikulu.pdf) |

*(Master kitapta 5 sayfalık Ön Bölüm: Kapak, Künye & Kullanım Rehberi, 2028 TYMM Strateji Haritası ve gerçek sayfa numaralı Dinamik İçindekiler bulunur.)*

---

## 2028 TYMM Kapsam Uyumu

- **Matematik:** Algoritma ve Bilişim, Analitik İnceleme (nokta/doğru), İki Yönlü İstatistik, Koşullu Olasılık, Sinüs/Kosinüs Teoremleri dâhil. *(Çokgen/Dörtgen, Katı Cisim, Polinom, Karmaşık Sayı ve İntegral hariç.)*
- **Fizik:** Vektörler, Akışkanlar, 1B Sabit İvmeli Hareket, Enerji Verimliliği, Elektrik Güvenliği ve Topraklama dâhil. *(Optik, Elektrostatik ve Manyetizma hariç.)*
- **Kimya:** Modern Atom Teorisi & Orbitaller (`s, p, d, f`), Gaz Yasaları & `PV=nRT`, Molarite & Koligatif Özellikler, Yeşil Kimya (Atom Ekonomisi, Karbon-Su Ayak İzi) dâhil. *(Ka/Kb, pH tampon ve titrasyon hariç.)*
- **Biyoloji:** Fotosentez & Kemosentez, Hücresel Solunum & Fermantasyon, İnsanda Sindirim Sistemi, Süksesyon & Popülasyon Dinamikleri dâhil. *(Mitoz, Mayoz ve Mendel/Soyağacı Kalıtımı hariç.)*
- **TYT Türkçe (Sayısal Odaklı):** Popüler bilim, mühendislik, tıp, yapay zekâ ve ekoloji bağlamlı paragraflar; infografik/tablo/grafik veri okuryazarlığı; işlevsel dil bilgisi ve yüksek tuzaklı yazım-noktalama. *(AYT Edebiyat tarihi ve ezber bilgi içermez.)*

---

## Doğrulama ve Kalite Güvencesi

Her tema 3 zorluk basamağında (`Basamak 1 <= %22`, `Basamak 3 >= %40`), dengeli `A-E` cevap anahtarı dağılımında ve ODSGM analitik rubrikli açık uçlu senaryo içerecek şekilde hazırlanır:

- `npm run validate:js`: JSON şema, KaTeX sözdizimi (`pusula`, `rubric`, sorular ve çözümler), SVG çakışma/geçerlilik ve TYMM kod sözlüğü denetimi.
- `npm run validate:py`: `validators/<ders>/verify_<tema>.py` altında **42 modüler bağımsız Python çözücüsü**, `688/688` öğe doğrulaması ve 5 dersin tamamında **22/22 negatif mutasyon testi**.
- `node scripts/visual-audit.mjs --master`: **59 HTML parçası, 644 soru kartı ve 213 parametrik SVG** üzerinde otomatik taşma denetimi (`0 overflow`).

---

## Yerel Kurulum ve Derleme

```bash
git clone https://github.com/vexorrz-a/maarif-2028-soru-bankasi.git
cd maarif-2028-soru-bankasi
npm install

# 1. Tüm soruları, KaTeX'i, SVG'leri ve TYMM kodlarını doğrula
npm run validate

# 2. Tek fasikül veya tüm Master PDF'i derle (Playwright/Chromium gerektirir)
node scripts/build-pdf.mjs --fasikul matematik
npm run build:master

# 3. Görsel taşma denetimi
node scripts/visual-audit.mjs --master
```

---

## Lisans ve Ticari Satış Yasağı

Bu proje **çift gayriticari (non-commercial) lisans** ile korunmaktadır (`© 2026 vexorrz-a`):

| Kapsam | Lisans | Tam Metin |
| :--- | :--- | :--- |
| Sorular, çözümler, rubrikler, SVG diyagramları, belgeler ve üretilen PDF'ler (`content/**`, `*.pdf`, `*.md`) | **CC BY-NC-SA 4.0** (Atıf-Gayriticari-AynıLisanslaPaylaş) | [`LICENSE-CONTENT`](LICENSE-CONTENT) |
| Render/PDF motoru, SVG üreteçleri, şemalar ve Python doğrulayıcılar (`src/**`, `scripts/**`, `validators/**`, `schema/**`) | **PolyForm Noncommercial 1.0.0** | [`LICENSE-CODE`](LICENSE-CODE) |

- **Serbest:** Kişisel çalışma, öğretmenlerin sınıf içi ücretsiz kullanımı, kaynak göstererek ücretsiz paylaşma ve aynı lisans altında ticari olmayan katkı/geliştirme.
- **Yasak:** `vexorrz-a` tarafından verilmiş ayrı ve yazılı izin olmadan kopyalayıp satmak, basıp ticari dağıtımını yapmak, ücretli kurs/uygulama/abonelik hizmetlerine dâhil etmek.

Ayrıntılı özet için [`LICENSE`](LICENSE), katkı kuralları için [`CONTRIBUTING.md`](CONTRIBUTING.md) dosyasına bakın.
