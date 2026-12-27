# DESIGN.md — Renkli Tablet Özel Tema Tasarım Sistemi

## 1. Yön ve Kısıtlar
- **Kullanım Ortamı:** Tablet ekranında dijital kalemle doğrudan soru çözümü + yüksek çözünürlüklü A4 PDF baskı.
- **Zemin Kuralı:** Soru ve çözüm alanları mutlaka yüksek kontrastlı temiz beyaz (`#FFFFFF`) ve koyu arduvaz mürekkep (`#0F172A`) olarak kalır; pastel renkler yalnızca üst başlık bantlarında, TYMM Tema Pusulası kutularında, senaryo çerçevelerinde ve rubrik başlıklarında kullanılır.
- **Kopya Hijyeni (Antislop R-02):** Kitap içi metinlerde, başlıklarda ve çözümlerde uzun çizgi (em dash) karakteri kesinlikle kullanılmaz; bunun yerine virgül (`,`), iki nokta (`:`), kısa tire (`-`) veya parantez `()` tercih edilir.

## 2. Ders Renk Paletleri
| Ders | Ana Vurgu | Koyu Ton | Pastel Zemin | Kenarlık |
| :--- | :--- | :--- | :--- | :--- |
| Matematik | `#1D4ED8` | `#1E3A8A` | `#EFF6FF` | `#BFDBFE` |
| Fizik | `#0369A1` | `#0C4A6E` | `#F0F9FF` | `#BAE6FD` |
| Kimya | `#0F766E` | `#115E59` | `#F0FDFA` | `#99F6E4` |
| Biyoloji | `#15803D` | `#14532D` | `#F0FDF4` | `#BBF7D0` |
| TYT Türkçe | `#BE123C` | `#881337` | `#FFF1F2` | `#FECDD3` |

## 3. Tipografi ve Sayfa Izgarası
- **Ana Font:** `Plus Jakarta Sans` (400, 500, 600, 700, 800; tüm sayılarda `font-variant-numeric: tabular-nums`).
- **Kod ve Rozet Fontu:** `JetBrains Mono` (soru numaraları, TYMM kod rozetleri, algoritma sözde kodu).
- **Matematik Dizgisi:** `KaTeX` (çevrimdışı yerel CSS + fontlar).
- **Sayfa Düzeni:** A4 dikey (`210mm x 297mm`), 2 sütunlu soru ızgarası, soru başına `break-inside: avoid`, sayfa başına 4 sayısal soru (her sorunun altında kalemle işlem boşluğu).
