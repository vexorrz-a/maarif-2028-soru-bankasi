# Katkı Rehberi (CONTRIBUTING.md)

MAARİF 2028'e katkı sağladığınız için teşekkürler! Hata bildirimi, çözüm iyileştirme ve yeni soru/tema eklemeleri **gayriticari açık eğitim** kapsamında memnuniyetle kabul edilir.

## 1. Lisans Anlaşması (Önemli)

Bu depoya gönderdiğiniz her Pull Request ve katkı ile şunları kabul etmiş olursunuz:
- Eğitim içeriği katkıları (`content/**`, diyagramlar, belgeler) **CC BY-NC-SA 4.0** (`LICENSE-CONTENT`) kapsamında lisanslanır.
- Kod ve doğrulayıcı katkıları (`src/**`, `scripts/**`, `validators/**`, `schema/**`) **PolyForm Noncommercial 1.0.0** (`LICENSE-CODE`) kapsamında lisanslanır.

## 2. Hata Bildirimi (Errata)

Herhangi bir soruda yazım, matematik, bilim, SVG veya TYMM uyum sorunu fark ederseniz GitHub Issue açarken lütfen şunları ekleyin:
- **Soru Kimliği:** ör. `MAT-05-14` veya `BIY-05-04`
- **Fasikül ve Sayfa No:** ör. Matematik, sf. 34
- **Sorunun Açıklaması ve Önerilen Düzeltme**

## 3. Soru veya Kod Değişikliği Kuralları

1. **TYMM 9-10 Sınırı:** 11 veya 12. sınıfa taşınan konuları (Çokgen/Dörtgen, Katı Cisim, Polinom, İntegral, Optik, Elektrostatik, Manyetizma, Mitoz/Mayoz, Mendel Kalıtımı, AYT Edebiyat vb.) **kesinlikle eklemeyin**.
2. **Katı Doğrulayıcı:** `content/<ders>/` altındaki her değişiklik, `validators/<ders>/verify_<tema>.py` içinde bağımsız Python hesap/denetim doğrulayıcısı ile eşleşmelidir (`assert` yerine `require()` kullanın).
3. **Dizgi Hijyeni:**
   - Uzun çizgi (em dash) kullanmayın; bunun yerine `,`, `:`, `-` veya parantez kullanın.
   - JSON dosyalarını her zaman Python `json.dumps(..., ensure_ascii=False, indent=2)` ile üretin ki LaTeX ters eğik çizgileri bozulmasın.
   - Matematik modu içindeki Türkçe harflerde `\text{...}` kullanın.
4. **Zorunlu Doğrulama Kapısı:** Pull Request açmadan önce şu komutların tamamı **%100 PASS** vermelidir:

```bash
npm run validate
node scripts/build-pdf.mjs --fasikul <ders>
node scripts/visual-audit.mjs --fasikul <ders>
```
