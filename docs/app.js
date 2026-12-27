(() => {
  'use strict';

  const RELEASE_BASE = 'https://github.com/vexorrz-a/maarif-2028-soru-bankasi/releases/download/v1.0.0/';

  const PREVIEWS = {
    kapak: {
      code: 'MASTER · 398 SAYFA',
      title: 'Ana Kapak ve Fasikül Dizini',
      desc: 'Beş ders fasikülünü, 5 sayfalık Ön Bölüm (Künye, 2028 TYMM Strateji Haritası ve dinamik sayfa numaralı Genel İçindekiler) ile tek dosyada birleştirir.',
      scope: '42 Tema · 644 ÇS + 44 AÜ',
      size: '22.84 MB',
      layout: 'A4 Dikey · 2 Sütun',
      src: 'preview/01-master-kapak.png',
      alt: 'MAARİF 2028 ana kapak önizlemesi',
      href: RELEASE_BASE + 'MAARIF-2028-TYT-Sayisal-Turkce-Soru-Bankasi.pdf',
      cta: 'Master PDF İndir',
    },
    matematik: {
      code: 'MAT-01 · 98 SAYFA',
      title: 'TYMM Tema Pusulası ve KaTeX Soru Kartları',
      desc: 'Her tema öğrenme çıktıları, süreç bileşenleri, KB/MAB/EDE rozetleri ve tuzak notlarını içeren yarım sayfa pusulayla başlar.',
      scope: '11 Tema · 204 ÇS + 12 AÜ',
      size: '6.78 MB',
      layout: '61 Parametrik SVG',
      src: 'preview/02-matematik-pusula.png',
      alt: 'Matematik Tema 01 pusula ve soru kartları önizlemesi',
      href: RELEASE_BASE + '01-Matematik-Fasikulu.pdf',
      cta: 'Matematik PDF İndir',
    },
    fizik: {
      code: 'FIZ-05 · 60 SAYFA',
      title: '1B Sabit İvmeli Hareket ve Grafik Soruları',
      desc: 'Gölgeli hız-zaman alanları, kuvvet-ivme doğruları, deney tabloları ve Python ile SI birim doğrulamalı çözümler içerir.',
      scope: '8 Ünite · 96 ÇS + 8 AÜ',
      size: '3.59 MB',
      layout: '40 Parametrik SVG',
      src: 'preview/03-fizik-grafik.png',
      alt: 'Fizik 1B ivmeli hareket grafik soruları önizlemesi',
      href: RELEASE_BASE + '02-Fizik-Fasikulu.pdf',
      cta: 'Fizik PDF İndir',
    },
    kimya: {
      code: 'KIM-04 · 64 SAYFA',
      title: 'Stokiyometri, Gazlar ve Modern Atom',
      desc: 'Kütle-zaman grafikleri, katlı oran tabloları, orbital diyagramları ve sütun grafiği destekli verim soruları bir arada sunulur.',
      scope: '7 Tema · 98 ÇS + 7 AÜ',
      size: '3.64 MB',
      layout: '33 Parametrik SVG',
      src: 'preview/04-kimya-stokiyometri.png',
      alt: 'Kimya stokiyometri ve tepkime soruları önizlemesi',
      href: RELEASE_BASE + '03-Kimya-Fasikulu.pdf',
      cta: 'Kimya PDF İndir',
    },
    biyoloji: {
      code: 'BIY-05 · 82 SAYFA',
      title: 'Fotosentez, Engelmann Spektrumu ve Akış Şeması',
      desc: 'Kontrollü izotop deney tabloları, çok serili fotosentez eğrileri ve Calvin döngüsü madde akış diyagramlarıyla 10. sınıf TYMM uyumludur.',
      scope: '8 Modül · 96 ÇS + 8 AÜ',
      size: '3.77 MB',
      layout: '39 Parametrik SVG',
      src: 'preview/05-biyoloji-fotosentez.png',
      alt: 'Biyoloji fotosentez ve Engelmann deneyi önizlemesi',
      href: RELEASE_BASE + '04-Biyoloji-Fasikulu.pdf',
      cta: 'Biyoloji PDF İndir',
    },
    turkce: {
      code: 'TRK-05 · 89 SAYFA',
      title: 'Bilimsel Paragraf ve Veri Okuryazarlığı',
      desc: 'AYT edebiyat ezberi içermez; astrofizik kalibrasyon akış şemaları, çift metin sentezi ve yüksek tuzaklı yazım-noktalama üzerine kuruludur.',
      scope: '8 Modül · 150 ÇS + 9 AÜ',
      size: '4.89 MB',
      layout: '40 Parametrik SVG',
      src: 'preview/06-turkce-veri.png',
      alt: 'TYT Türkçe bilimsel paragraf ve akış şeması önizlemesi',
      href: RELEASE_BASE + '05-TYT-Turkce-Sayisal-Fasikulu.pdf',
      cta: 'TYT Türkçe PDF İndir',
    },
  };

  const CURRICULUM = [
    { subject: 'Matematik', topic: 'Algoritma ve Bilişim', status: 'in', note: 'Yeni TYMM 9-10 teması: akış şeması, sözde kod, mantık devreleri ve ağ/graf.' },
    { subject: 'Matematik', topic: 'Analitik İnceleme (Nokta ve Doğru)', status: 'in', note: '10. sınıfa indi: eğim, doğru denklemleri, uzaklık ve kesişim alanı.' },
    { subject: 'Matematik', topic: 'İki Yönlü İstatistik ve Koşullu Göreli Sıklık', status: 'in', note: '10. sınıf veri analizi: iki kategorik değişken ve Simpson paradoksu.' },
    { subject: 'Matematik', topic: 'Koşullu Olasılık', status: 'in', note: '10. sınıfa indi: ağaç diyagramı ve tablo temelli koşullu çıkarım.' },
    { subject: 'Matematik', topic: 'Sinüs ve Kosinüs Teoremleri', status: 'in', note: '10. sınıf Geometrik Şekiller II kapsamında yer alır.' },
    { subject: 'Matematik', topic: 'Çokgenler ve Dörtgenler', status: 'out', note: '11. sınıfa taşındı; 2028 TYT ortak havuzundan çıkarıldı.' },
    { subject: 'Matematik', topic: 'Katı Cisimler', status: 'out', note: '12. sınıfa taşındı; 2028 TYT kapsamında yer almaz.' },
    { subject: 'Matematik', topic: 'Polinomlar', status: 'out', note: '12. sınıfa taşındı; fonksiyonlarla ilişkilendirilerek işlenir.' },
    { subject: 'Matematik', topic: 'Karmaşık Sayılar ve İntegral', status: 'out', note: 'İntegral tümden kaldırıldı; karmaşık sayı detayı ortak programda yok.' },
    { subject: 'Fizik', topic: 'Vektörler ve Bileşenler', status: 'in', note: '11. sınıftan 9. sınıfa indi: birim kare ızgarada bileşke ve işlemler.' },
    { subject: 'Fizik', topic: 'Akışkanlar (Basınç, Pascal, Kaldırma)', status: 'in', note: '9. sınıf müstakil ünitesi: U-borusu, hidrolik, Arşimet ve Bernoulli.' },
    { subject: 'Fizik', topic: '1 Boyutta Sabit İvmeli Hareket', status: 'in', note: '11. sınıftan 10. sınıfa indi: x-t, v-t ve a-t grafik dönüşümleri.' },
    { subject: 'Fizik', topic: 'Elektrik Güvenliği ve Topraklama', status: 'in', note: '10. sınıf Elektrik ünitesinde sigorta ve kaçak akım rölesiyle birlikte işlenir.' },
    { subject: 'Fizik', topic: 'Optik (Tamamı: Aynalar, Mercekler, Kırılma)', status: 'out', note: '11. sınıfa taşındı; 2028 TYT kapsamında yer almaz.' },
    { subject: 'Fizik', topic: 'Elektrostatik ve Manyetizma', status: 'out', note: '11. sınıfta Elektrik ve Manyetizma ünitesinde birleştirildi.' },
    { subject: 'Kimya', topic: 'Modern Atom Teorisi ve Orbitaller (s, p, d, f)', status: 'in', note: '9. sınıfa indi: Aufbau, Pauli, Hund, küresel simetri ve Cr/Cu istisnaları.' },
    { subject: 'Kimya', topic: 'Gaz Yasaları ve İdeal Gaz Denklemi (PV=nRT)', status: 'in', note: '11. sınıftan 10. sınıfa indi: kısmi basınç ve Graham difüzyon.' },
    { subject: 'Kimya', topic: 'Molarite ve Koligatif Özellikler', status: 'in', note: '11. sınıftan 10. sınıfa indi: kaynama yükselmesi ve donma alçalması.' },
    { subject: 'Kimya', topic: 'Yeşil Kimya, Atom Ekonomisi ve Ayak İzi', status: 'in', note: '10. sınıf Sürdürülebilirlik temasının çekirdek hesap ve veri alanı.' },
    { subject: 'Kimya', topic: 'Ka, Kb, Tampon Çözeltiler ve Titrasyon', status: 'out', note: '11. sınıfta derinleşir; 2028 TYT kapsamında temel asit-baz yer alır.' },
    { subject: 'Biyoloji', topic: 'Fotosentez ve Kemosentez', status: 'in', note: '12. sınıftan 10. sınıfa indi: Engelmann deneyi, Calvin döngüsü ve hız faktörleri.' },
    { subject: 'Biyoloji', topic: 'Hücresel Solunum ve Fermantasyon', status: 'in', note: '12. sınıftan 10. sınıfa indi: glikoliz, Krebs, ETS ve deney analizleri.' },
    { subject: 'Biyoloji', topic: 'İnsanda Sindirim Sistemi', status: 'in', note: '11. sınıftan 10. sınıfa indi: enzim pH optimumları, hormonlar ve emilim.' },
    { subject: 'Biyoloji', topic: 'Süksesyon ve Popülasyon Dinamikleri', status: 'in', note: '11. sınıftan 10. sınıfa indi: S/J eğrileri, taşıma kapasitesi ve klimaks.' },
    { subject: 'Biyoloji', topic: 'Mitoz, Mayoz ve Eşeyli/Eşeysiz Üreme', status: 'out', note: '12. sınıfa (Üreme) taşındı; 2028 TYT kapsamında yer almaz.' },
    { subject: 'Biyoloji', topic: 'Mendel Kalıtımı ve Soyağaçları', status: 'out', note: '12. sınıfa (Gen) taşındı; eş baskınlık ve eşeye bağlı kalıtım dâhil.' },
    { subject: 'TYT Türkçe', topic: 'İnfografik, Grafik ve Veri Okuryazarlığı', status: 'in', note: 'Çoklu bilimsel metin sentezi ve korelasyon-nedensellik analizi öne çıkar.' },
    { subject: 'TYT Türkçe', topic: 'AYT Edebiyat Tarihi (Dönem / Yazar / Eser)', status: 'out', note: 'TYT Türkçe sayısal öğrenci fasikülünde edebiyat ezberi yer almaz.' },
  ];

  // 1. Scroll progress hairline (T4)
  const scrollBar = document.getElementById('scrollProgress');
  let ticking = false;
  function updateScroll() {
    const doc = document.documentElement;
    const max = doc.scrollHeight - doc.clientHeight;
    const ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
    if (scrollBar) scrollBar.style.transform = `scaleX(${ratio})`;
    ticking = false;
  }
  window.addEventListener('scroll', () => {
    if (!ticking) {
      window.requestAnimationFrame(updateScroll);
      ticking = true;
    }
  }, { passive: true });
  updateScroll();

  // 2. Theme Toggle (Light Editorial <-> Dark Precision)
  const themeBtn = document.getElementById('themeToggle');
  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    if (themeBtn) {
      const isDark = theme === 'dark';
      themeBtn.setAttribute('aria-pressed', String(isDark));
      themeBtn.setAttribute('aria-label', isDark ? 'Açık temayı aç' : 'Koyu temayı aç');
    }
    try { localStorage.setItem('maarif-theme', theme); } catch (_) {}
  }
  applyTheme(document.documentElement.getAttribute('data-theme') || 'light');
  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      applyTheme(next);
    });
  }

  // 3. Mobile Drawer
  const menuBtn = document.getElementById('menuToggle');
  const drawer = document.getElementById('mobileDrawer');
  function setDrawer(open) {
    if (!menuBtn || !drawer) return;
    drawer.hidden = !open;
    menuBtn.setAttribute('aria-expanded', String(open));
    menuBtn.setAttribute('aria-label', open ? 'Menüyü kapat' : 'Menüyü aç');
  }
  if (menuBtn && drawer) {
    menuBtn.addEventListener('click', () => setDrawer(drawer.hidden));
    drawer.querySelectorAll('a').forEach((a) => a.addEventListener('click', () => setDrawer(false)));
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !drawer.hidden) setDrawer(false);
    });
  }

  // 4. Sliding Pill Preview Tabs + Keyboard Navigation
  const tabBtns = Array.from(document.querySelectorAll('.tab-btn'));
  const indicator = document.getElementById('tabIndicator');
  const previewPanel = document.getElementById('previewPanel');
  const previewCode = document.getElementById('previewCode');
  const previewTitle = document.getElementById('previewTitle');
  const previewDesc = document.getElementById('previewDesc');
  const previewScope = document.getElementById('previewScope');
  const previewSize = document.getElementById('previewSize');
  const previewLayout = document.getElementById('previewLayout');
  const previewImg = document.getElementById('previewImg');
  const previewDownload = document.getElementById('previewDownload');
  const lightbox = document.getElementById('lightbox');
  const lightboxImg = document.getElementById('lightboxImg');
  const lightboxTitle = document.getElementById('lightboxTitle');

  function moveIndicator(btn) {
    if (!indicator || !btn) return;
    indicator.style.width = `${btn.offsetWidth}px`;
    indicator.style.transform = `translateX(${btn.offsetLeft}px)`;
  }

  function selectTab(btn) {
    const data = PREVIEWS[btn.dataset.key];
    if (!data) return;
    tabBtns.forEach((b) => {
      const active = b === btn;
      b.setAttribute('aria-selected', String(active));
      b.tabIndex = active ? 0 : -1;
    });
    if (previewPanel) previewPanel.setAttribute('aria-labelledby', btn.id);
    previewCode.textContent = data.code;
    previewTitle.textContent = data.title;
    previewDesc.textContent = data.desc;
    previewScope.textContent = data.scope;
    previewSize.textContent = data.size;
    previewLayout.textContent = data.layout;
    previewImg.src = data.src;
    previewImg.alt = data.alt;
    previewDownload.href = data.href;
    previewDownload.textContent = data.cta;
    if (lightboxImg) {
      lightboxImg.src = data.src;
      lightboxImg.alt = data.alt;
    }
    if (lightboxTitle) lightboxTitle.textContent = data.title;
    moveIndicator(btn);
  }

  tabBtns.forEach((btn, idx) => {
    btn.addEventListener('click', () => selectTab(btn));
    btn.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        const dir = e.key === 'ArrowRight' ? 1 : -1;
        const next = tabBtns[(idx + dir + tabBtns.length) % tabBtns.length];
        selectTab(next);
        next.focus();
      }
    });
  });

  const initialTab = tabBtns.find((b) => b.getAttribute('aria-selected') === 'true') || tabBtns[0];
  if (initialTab) {
    requestAnimationFrame(() => moveIndicator(initialTab));
    window.addEventListener('resize', () => {
      const active = tabBtns.find((b) => b.getAttribute('aria-selected') === 'true');
      if (active) moveIndicator(active);
    });
  }

  // 5. Lightbox modal (native dialog, closable with Escape or backdrop click)
  const openLb = document.getElementById('openLightbox');
  const openLbImg = document.getElementById('previewImageBtn');
  const closeLb = document.getElementById('closeLightbox');
  function showLightbox() {
    if (lightbox && typeof lightbox.showModal === 'function') lightbox.showModal();
  }
  if (openLb) openLb.addEventListener('click', showLightbox);
  if (openLbImg) openLbImg.addEventListener('click', showLightbox);
  if (closeLb && lightbox) closeLb.addEventListener('click', () => lightbox.close());
  if (lightbox) {
    lightbox.addEventListener('click', (e) => {
      if (e.target === lightbox) lightbox.close();
    });
  }

  // 6. Copy Link + T3 Checkmark Toast (hover-pausable timer)
  const toast = document.getElementById('toast');
  const toastText = document.getElementById('toastText');
  let toastTimer = null;
  let toastHovered = false;

  function showToast(msg) {
    if (!toast || !toastText) return;
    toastText.textContent = msg;
    toast.hidden = false;
    toast.classList.remove('show');
    void toast.offsetWidth;
    toast.classList.add('show');
    clearTimeout(toastTimer);
    if (!toastHovered) {
      toastTimer = setTimeout(() => { toast.hidden = true; }, 2600);
    }
  }
  if (toast) {
    toast.addEventListener('mouseenter', () => {
      toastHovered = true;
      clearTimeout(toastTimer);
    });
    toast.addEventListener('mouseleave', () => {
      toastHovered = false;
      toastTimer = setTimeout(() => { toast.hidden = true; }, 1400);
    });
  }

  document.querySelectorAll('.copy-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const url = btn.dataset.url;
      if (!url) return;
      const orig = btn.textContent;
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(url);
        } else {
          const tmp = document.createElement('textarea');
          tmp.value = url;
          document.body.appendChild(tmp);
          tmp.select();
          document.execCommand('copy');
          tmp.remove();
        }
        btn.textContent = 'Kopyalandı';
        showToast('İndirme bağlantısı kopyalandı');
      } catch (_) {
        showToast('Bağlantı kopyalanamadı, İndir düğmesini kullanın');
      }
      setTimeout(() => { btn.textContent = orig; }, 1400);
    });
  });

  // 7. Interactive 2028 TYMM Curriculum Checker
  const filterBtns = Array.from(document.querySelectorAll('#subjectFilters .chip'));
  const searchInput = document.getElementById('topicSearch');
  const currList = document.getElementById('curriculumList');
  const currCount = document.getElementById('curriculumCount');
  const currEmpty = document.getElementById('curriculumEmpty');
  const resetBtn = document.getElementById('resetFilter');
  let activeSubject = 'Tümü';

  function renderCurriculum() {
    const q = (searchInput ? searchInput.value : '').trim().toLocaleLowerCase('tr-TR');
    const filtered = CURRICULUM.filter((item) => {
      const matchSubj = activeSubject === 'Tümü' || item.subject === activeSubject;
      const hay = `${item.subject} ${item.topic} ${item.note}`.toLocaleLowerCase('tr-TR');
      return matchSubj && (!q || hay.includes(q));
    });

    currCount.textContent = `${filtered.length} başlık listeleniyor`;
    currList.innerHTML = '';

    if (filtered.length === 0) {
      currEmpty.hidden = false;
      return;
    }
    currEmpty.hidden = true;

    const frag = document.createDocumentFragment();
    for (const item of filtered) {
      const li = document.createElement('li');
      li.className = 'curr-item';

      const top = document.createElement('div');
      top.className = 'curr-top';

      const subj = document.createElement('span');
      subj.className = 'curr-subj';
      subj.textContent = item.subject;

      const badge = document.createElement('span');
      badge.className = `status-tag ${item.status === 'in' ? 'status-in' : 'status-out'}`;
      badge.textContent = item.status === 'in' ? "2028 TYT'de VAR" : 'TYT Dışı (11-12)';

      top.append(subj, badge);

      const h3 = document.createElement('h3');
      h3.textContent = item.topic;

      const p = document.createElement('p');
      p.textContent = item.note;

      li.append(top, h3, p);
      frag.appendChild(li);
    }
    currList.appendChild(frag);
  }

  filterBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeSubject = btn.dataset.subject || 'Tümü';
      filterBtns.forEach((b) => {
        const isAct = b === btn;
        b.classList.toggle('active', isAct);
        b.setAttribute('aria-pressed', String(isAct));
      });
      renderCurriculum();
    });
  });

  if (searchInput) searchInput.addEventListener('input', renderCurriculum);
  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      activeSubject = 'Tümü';
      if (searchInput) searchInput.value = '';
      filterBtns.forEach((b, i) => {
        b.classList.toggle('active', i === 0);
        b.setAttribute('aria-pressed', String(i === 0));
      });
      renderCurriculum();
    });
  }
  renderCurriculum();

  // 8. Live GitHub Star Count (graceful loading / ready / offline empty state)
  const starCountEl = document.getElementById('starCount');
  if (starCountEl) {
    fetch('https://api.github.com/repos/vexorrz-a/maarif-2028-soru-bankasi', {
      headers: { Accept: 'application/vnd.github+json' },
    })
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error('HTTP ' + res.status))))
      .then((json) => {
        if (typeof json.stargazers_count === 'number') {
          starCountEl.dataset.state = 'ready';
          starCountEl.textContent = json.stargazers_count.toLocaleString('tr-TR');
        } else {
          starCountEl.dataset.state = 'empty';
          starCountEl.textContent = '';
        }
      })
      .catch(() => {
        starCountEl.dataset.state = 'empty';
        starCountEl.textContent = '';
      });
  }
})();
