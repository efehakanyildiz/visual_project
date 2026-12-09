# 🛡️ CyberGuard Analyzer

**Sentetik bir siber saldırı veri seti, resmi FBI istatistikleri ve web'den çekilen siber suç haberlerini aynı zaman ekseninde karşılaştıran Python / Tkinter masaüstü uygulaması.**

> Görsel Programlama (Visual Programming) dersi dönem projesi · Aralık 2026

![Karşılaştırma ekranı](docs/screen_comparison.png)

---

## 📌 Projenin Amacı

Siber saldırılar üzerine yapılan birçok öğrenci projesi tek bir veri setini analiz edip grafik çizmekle yetinir. Bu projede ise şu soruyu soruyoruz:

> **"Elimizdeki saldırı veri seti, gerçek dünyadaki siber suç eğilimlerini ne kadar yansıtıyor?"**

Bu soruya cevap vermek için **üç farklı kaynağı** 2020–2025 yılları için üst üste koyuyoruz:

| # | Kaynak | Ne anlatıyor? | Nasıl elde edildi? |
|---|--------|---------------|--------------------|
| 1 | **Kaggle – Cyber Security Attacks** veri seti | Saldırı kayıtları (tip, şiddet, protokol, IP, anomali skoru…) | CSV + Pandas; 2025'e kadar sentetik olarak uzatıldı |
| 2 | **FBI IC3 Internet Crime Reports** | Yıllık resmi şikayet sayısı ve maddi kayıp (2000–2025) | Resmi yıllık raporlardan derlendi |
| 3 | **Web haberleri** | Haberlerde hangi saldırı türünün ne kadar yer aldığı, yıllara göre duyurulan veri ihlalleri | **BeautifulSoup** ile The Hacker News ve Wikipedia'dan çekildi |

---

## 📊 Elde Edilen Sonuçlar

### 1) Hacim trendi: Gerçek dünya büyüyor, veri seti yerinde sayıyor

![Endeks grafiği](docs/chart_index_trend.png)

| Yıl | Veri seti saldırı sayısı | IC3 şikayet | IC3 kayıp (milyar $) | Haberlere yansıyan ihlal (Wikipedia) |
|-----|------:|------:|------:|------:|
| 2020 | 2.659 | 791.790 | 4,2 | 35 |
| 2021 | 2.663 | 847.376 | 6,9 | 21 |
| 2022 | 2.671 | 800.944 | 10,3 | 18 |
| 2023 | 2.572 | 880.418 | 12,5 | 39 |
| 2024 | 2.696 | 859.532 | 16,6 | 30 |
| 2025 | 2.627 | 1.008.597 | 20,9 | 8* |

- Resmi şikayet sayısı 2020'den 2025'e **%27 arttı** (yıllık ortalama büyüme ≈ %5,0).
- Resmi maddi kayıp **5 katına çıktı**: 4,2 milyar $ → 20,9 milyar $ (yıllık ortalama büyüme ≈ %37,8).
- Veri setindeki yıllık saldırı sayısı neredeyse **sabit** (değişim katsayısı yalnızca %1,5). Yani veri seti gerçek dünyadaki büyümeyi **göstermiyor**.

\* Wikipedia listesi yalnızca kamuoyunda bilinen büyük ihlalleri içerir; son yıllar henüz eksik olabilir.

### 2) Korelasyon: Veri seti resmi verilerle örtüşmüyor

![Korelasyon](docs/chart_correlation.png)

| Karşılaştırma | Pearson r |
|---|---:|
| Veri seti ↔ IC3 şikayet | −0,41 |
| Veri seti ↔ IC3 kayıp | −0,15 |
| IC3 şikayet ↔ IC3 kayıp | **+0,84** |

Resmi seriler kendi içinde güçlü biçimde ilişkiliyken, veri seti resmi verilerle anlamlı bir pozitif ilişki göstermiyor.

### 3) Saldırı türü dağılımı: Veri seti vs. haberler

![Saldırı türü karşılaştırması](docs/chart_attack_mix.png)

| Saldırı türü | Veri seti | Haberler (The Hacker News) | Fark |
|---|---:|---:|---:|
| Malware | %32,9 | %37,8 | +4,9 puan |
| DDoS | %33,5 | **%2,9** | −30,6 puan |
| Intrusion | %33,6 | **%59,3** | +25,7 puan |

- Veri seti üç saldırı türünü **yapay biçimde eşit** (~%33) dağıtıyor.
- Haberlerde ise **sızma/istismar (Intrusion)** ve **zararlı yazılım (Malware)** baskın; **DDoS haberlerin yalnızca %3'ünde** geçiyor. DDoS veri setinde haberlere göre ~12 kat daha sık.

### 4) Veri ihlalleri nasıl gerçekleşiyor? (Wikipedia, 2004–2025)

![Wikipedia ihlalleri](docs/chart_wiki_breaches.png)

| Dönem | Hackleme / sızma | Kayıp cihaz / içeriden sızıntı |
|---|---:|---:|
| 2004–2010 | %30 | **%58** |
| 2011–2025 | **%63** | %7 |

Veri ihlalleri, kaybolan dizüstü bilgisayar ve yedek bantlardan **uzaktan yapılan hacklemeye** kaymıştır.

### 5) Uzun vadeli resmi tablo (2000–2025)

![IC3 2000-2025](docs/chart_ic3_2000_2025.png)

IC3'e gelen şikayetler 2000'de ~17 bin iken 2025'te ilk kez **1 milyonu aştı**. Asıl sıçrama 2020'de (pandemi dönemi) yaşandı.

### 🧾 Genel sonuç

> Resmi istatistikler siber suçun 2020 sonrasında, özellikle **maddi kayıp** açısından hızla büyüdüğünü gösteriyor. Sentetik Kaggle veri seti ise sabit hacim ve eşit saldırı türü dağılımına sahip. Web'den çekilen haberler gerçek tabloyu doğruluyor: haberlerde sızma ve zararlı yazılım hikâyeleri baskın, DDoS nadir.
> **Bu veri seti analiz pratiği ve araç geliştirmek için uygundur, ancak gerçek saldırı eğilimlerini tahmin etmek için kullanılmamalıdır.**

---

## 🖥️ Uygulama Özellikleri

Uygulama 7 sekmeden oluşur; üstteki filtre çubuğu (saldırı türü, şiddet, protokol, aksiyon, yıl, IP, minimum risk skoru) tüm sekmeleri etkiler.

| Sekme | İçerik |
|---|---|
| **Dashboard** | 8 özet kart (toplam saldırı, yüksek şiddet %, engellenen %, ortalama anomali/risk skoru…) + 3 grafik |
| **Data Explorer** | Filtrelenmiş kayıt tablosu, sütuna tıklayarak sıralama, çift tıkla tüm detaylar, Excel/CSV dışa aktarma |
| **Charts** | 8 grafik: türlere göre saldırılar, şiddet dağılımı, aylık trend, anomali histogramı, protokol-aksiyon, saat ısı haritası, tarayıcılar (Regex), konumlar |
| **IP Lookup** | Regex ile doğrulanan IPv4 adresi arama |
| **Top Risks** | NumPy ile hesaplanan risk skoruna göre en riskli 20 saldırı |
| **3-Source Comparison** | 6 karşılaştırma grafiği + verilerden otomatik üretilen bulgular paneli, Excel'e aktarma, **web'den haberleri güncelleme** |
| **News Headlines** | Çekilen haber başlıkları; kategori/yıl filtresi ve **Regex ile arama** |

| Dashboard | Haber başlıkları |
|---|---|
| ![Dashboard](docs/screen_dashboard.png) | ![Haberler](docs/screen_news.png) |

---

## 🧰 Kullanılan Teknolojiler

| Konu | Nerede kullanıldı? |
|---|---|
| **Python** | Tüm proje |
| **Tkinter (ttk)** | `main.py` – pencere, menü, sekmeler (Notebook), Treeview tabloları, Combobox, Scale, Toplevel detay penceresi, dosya diyalogları |
| **File I/O & Excel** | CSV okuma/yazma, `openpyxl` ile çok sayfalı Excel raporları (`data_manager.py`, `main.py`) |
| **Pandas** | Veri temizleme, tarih dönüşümleri, filtreleme maskeleri, `groupby`, `crosstab`, yıllık tablo (`data_manager.py`, `comparison.py`) |
| **NumPy** | Risk skoru, ortalama/medyan/std/persentil, bootstrap ile veri uzatma, `corrcoef` korelasyon, büyüme oranı (`data_manager.py`, `extend_dataset.py`, `comparison.py`) |
| **Matplotlib** | 14 grafik, `FigureCanvasTkAgg` ile Tkinter içine gömülü (`charts.py`) |
| **Web Scraping / BeautifulSoup** | `requests` + `BeautifulSoup` ile The Hacker News ve Wikipedia (`scraper.py`) |
| **Regex** | IP doğrulama, user-agent'tan tarayıcı/OS çıkarma, şehir/eyalet ayrıştırma, haber başlıklarını ve ihlal yöntemlerini sınıflandırma, tarih bulma, kullanıcı Regex araması |
| **threading** | Web'den veri çekerken pencerenin donmaması için arka plan iş parçacığı |

---

## 📁 Proje Yapısı

```
visual_project/
├── main.py                 # Tkinter arayüzü (uygulamayı bu dosya başlatır)
├── data_manager.py         # Veri yükleme, temizleme, filtreleme, istatistik, Excel dışa aktarma
├── charts.py               # Tüm Matplotlib grafikleri
├── comparison.py           # 3 kaynağı birleştiren analiz, korelasyon, otomatik bulgular
├── scraper.py              # BeautifulSoup ile web scraping
├── prepare_data.py         # 1. adım: 40.000 satırdan 10.000 satırlık örnek alma
├── extend_dataset.py       # 2. adım: veri setini 2025 sonuna kadar sentetik uzatma
├── requirements.txt
├── data/
│   ├── cyber_attacks_10k.csv          # Kaggle örneklemi (2020 – Ekim 2023)
│   ├── cyber_attacks_2020_2025.csv    # Uygulamanın kullandığı uzatılmış veri seti
│   ├── official_ic3_stats.csv         # FBI IC3 2000–2025
│   ├── news_headlines.csv             # The Hacker News başlıkları (önbellek)
│   └── news_wiki_breaches.csv         # Wikipedia veri ihlalleri (önbellek)
└── docs/                    # README görselleri
```

---

## ▶️ Kurulum ve Çalıştırma

**Gereksinim:** Python 3.10+ (Tkinter dahil olmalı; python.org kurulumunda hazır gelir. Homebrew kullanıyorsanız: `brew install python-tk`)

```bash
git clone https://github.com/efehakanyildiz/visual_project.git
cd visual_project
pip install -r requirements.txt
python main.py
```

- Uygulama tüm verileri `data/` klasöründen okur, **internet olmadan da çalışır**.
- Haberleri güncellemek için **3-Source Comparison → "Update news from web"** butonuna basın (≈25 sayfa, ~30 sn). Hata olursa önbellekteki veri korunur.
- Haberleri terminalden güncellemek için: `python scraper.py`

**Veri hazırlama adımları (isteğe bağlı, sonuç dosyaları zaten `data/` içinde):**
```bash
python prepare_data.py     # cybersecurity_attacks.csv (Kaggle, 18 MB) gerekir
python extend_dataset.py
```

---

## 🔍 Yöntem Notları

- **Sentetik uzatma:** Kaggle verisi 11 Ekim 2023'te bitiyor. `extend_dataset.py`, orijinal verideki günlük kayıt oranını (7,25 kayıt/gün) koruyarak mevcut satırlardan **bootstrap örnekleme** yapar; tarih, IP, port ve anomali skorlarını yeniden üretir. Böylece kategori oranları korunur. Her satırdaki `Data Source` sütunu kaydın orijinal mi üretilmiş mi olduğunu gösterir.
- **Endeks (2020 = 100):** Birimleri farklı serileri (adet, milyar $) aynı grafikte karşılaştırmak için her seri 2020 değerine bölünüp 100 ile çarpıldı.
- **Haber sınıflandırma:** Başlıklar `comparison.py` içindeki Regex kurallarıyla sırasıyla DDoS → Malware → Intrusion → Other olarak etiketlenir.
- **Örnekleme:** The Hacker News'ten her çeyreğin son ~25 haberi alınır (6 yıl × 4 çeyrek = 24 sayfa, 401 başlık).
- **Risk skoru:** `0,4 × (şiddet/3) + 0,4 × (anomali/100) + 0,2 × (Ignored ise 1)` → 0–100 arası.

---

## 📚 Kaynaklar

- Kaggle – *Cyber Security Attacks* veri seti (sentetik, 40.000 kayıt)
- FBI Internet Crime Complaint Center (IC3) – Yıllık Internet Crime Report'lar (2001–2025): https://www.ic3.gov
- The Hacker News – https://thehackernews.com
- Wikipedia – *List of data breaches*: https://en.wikipedia.org/wiki/List_of_data_breaches

---

## 🤖 Yapay Zekâ Kullanımı

Bu projenin geliştirilmesinde yapay zekâ araçlarından (Claude) yararlanılmıştır. Kullanım ayrıntıları ders kapsamında teslim edilen **AI Usage Report** belgesinde raporlanmıştır.
