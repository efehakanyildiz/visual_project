# 🛡️ CyberGuard Analyzer

### Yapay zekâ yaygınlaştıkça siber saldırılar da arttı mı?

**ABD'deki hastanelere yapılan gerçek siber saldırıları (HHS), resmi FBI siber suç istatistiklerini, 10 haber sitesinin 2020–2025 siber suç haberlerini ve şirketlerin yapay zekâ kullanım oranlarını aynı zaman ekseninde karşılaştıran Python / Tkinter masaüstü uygulaması.**

> Görsel Programlama (Visual Programming) dersi dönem projesi · Aralık 2026

![AI & Cybercrime ekranı](docs/screen_ai.png)

---

## 📌 Projenin Amacı

Son yıllarda iki şey aynı anda oldu: **yapay zekâ hayatımıza girdi** ve **siber saldırılar rekor kırdı.** Bu projede iki soruyu gerçek verilerle cevaplıyoruz:

1. **10 haber sitesinde siber suç haberleri 2020–2025 arasında arttı mı?**
2. **Haberlerdeki bu trend, hastanelere yapılan gerçek saldırılar (HHS) ve resmi istatistiklerle (FBI) örtüşüyor mu?**
3. **Siber suç, yapay zekânın yaygınlaşmasıyla birlikte mi arttı? Bu bir nedensellik mi, yoksa yalnızca ortak bir zaman trendi mi?**

Neden hastaneler? Sağlık sektörü saldırganların en çok hedeflediği alanlardan biri: hasta verisi değerli ve hastaneler sistemlerini kapatamadığı için fidye ödemeye daha yatkın. Ayrıca ABD yasası (HIPAA) 500+ kişiyi etkileyen her ihlalin bildirilmesini zorunlu kıldığı için **eksiksiz ve gerçek bir kayıt** mevcut.

---

## 🗂️ Veri Kaynakları

| # | Kaynak | İçerik | Nasıl elde edildi? |
|---|--------|--------|--------------------|
| 1 | **HHS Breach Portal** (ana veri seti) | ABD'de sağlık verisi sızdıran **8.087 gerçek ihlal** (2009–2026): kurum, eyalet, etkilenen kişi, ihlal türü, verinin yeri | HHS portalının Kaggle kopyası (CC0) → `prepare_hhs.py` ile birleştirilip temizlendi |
| 2 | **FBI IC3 Internet Crime Reports** | ABD'deki tüm internet suçu şikayetleri ve maddi kayıplar (2000–2025) | Resmi yıllık raporlardan derlendi |
| 3 | **10 haber sitesi** | 2020–2025 arası tüm makale başlıkları (~143.000 başlık); her biri siber suç / yapay zekâ olarak sınıflandırıldı | `requests` + **BeautifulSoup** + Regex (`scraper.py`) |
| 4 | **McKinsey Global Survey on AI** | Yapay zekâ kullanan şirketlerin oranı (2017–2025) | McKinsey "State of AI" raporlarından derlendi |

### 10 haber sitesi
| Site | Tür | | Site | Tür |
|---|---|---|---|---|
| SecurityWeek | Siber güvenlik | | CyberScoop | Siber güvenlik |
| Security Affairs | Siber güvenlik | | IT Security Guru | Siber güvenlik |
| DataBreaches.net | Siber güvenlik | | CSO Online | Siber güvenlik |
| HackRead | Siber güvenlik | | **HIPAA Journal** | Sağlık siber güvenliği |
| TechCrunch | Genel teknoloji | | SiliconANGLE | Genel teknoloji |

Bir başlık; *ransomware, hack, breach, malware, phishing, scam, fraud, DDoS, extortion, data leak…* kelimelerinden birini içeriyorsa **siber suç haberi**, *AI, artificial intelligence, ChatGPT, LLM, deepfake, generative…* içeriyorsa **yapay zekâ haberi** sayılır (Regex).

### HHS verisinde neler var?
| Sütun | Açıklama |
|---|---|
| Name of Covered Entity | İhlali bildiren kurum (hastane, klinik, sigorta şirketi…) |
| State | Eyalet (53 eyalet/bölge) |
| Covered Entity Type | Sağlık hizmeti sağlayıcı · İş ortağı · Sağlık sigortası · Takas kurumu |
| Individuals Affected | Etkilenen kişi sayısı (toplam **1,11 milyar** kayıt) |
| Breach Submission Date | HHS'e bildirim tarihi |
| Type of Breach | Hacking/IT Incident · Unauthorized Access · Theft · Loss · Improper Disposal |
| Location of Breached Information | Network Server · Email · Paper/Films · Laptop · EMR… |
| Business Associate Present | Bir iş ortağı (yazılım/faturalama firması) dahil mi? |
| Web Description | HHS'in resmi olay açıklaması |

---

## 📊 Sonuçlar

### ⚡ Kısa özet (2020 → 2025)

| Gösterge | 2020 | 2025 | Değişim | Kaynak |
|---|---:|---:|---:|---|
| Yapay zekâ kullanan şirket oranı | %50 | %88 | +38 puan | McKinsey |
| Üretken yapay zekâ kullanan şirket oranı | – | %79 | (2023: %33) | McKinsey |
| Siber suç haberlerinin tüm haberlerdeki payı | %21,8 | %24,5 | +2,7 puan | 10 haber sitesi |
| Siber suç haberlerinde yapay zekâ geçme oranı | %0,2 | %4,6 | **×23** | 10 haber sitesi |
| Hastanelere yönelik hacking ihlali | 457 | 654 | +%43 | HHS |
| Hastane ihlallerinde hacking payı | %69 | %81 | +12 puan | HHS |
| FBI'a gelen internet suçu şikayeti | 791.790 | 1.008.597 | +%27 | FBI IC3 |
| Bildirilen maddi kayıp | 4,2 milyar $ | 20,9 milyar $ | **×5** | FBI IC3 |

**Tek cümleyle:** Yapay zekâ yaygınlaştıkça siber suçun tüm göstergeleri de yükseldi ve yapay zekâ siber suç haberlerinin konusu hâline geldi; ancak yıllık değişimler incelendiğinde bu ilişkinin bir nedensellik olduğu kanıtlanamıyor.

### 1) Hastane ihlalleri: Fiziksel kayıptan siber saldırıya

![HHS türlere göre](docs/chart_hhs_by_type.png)

| Yıl | İhlal sayısı | Hacking payı | Etkilenen kişi |
|---|---:|---:|---:|
| 2010 | 199 | %4 | 5,9 M |
| 2015 | 270 | %21 | 112,5 M |
| 2019 | 511 | %61 | 45,0 M |
| 2021 | 715 | %76 | 61,2 M |
| 2024 | 741 | %83 | **291,4 M** |
| 2025 | 809 | %81 | 141,7 M |

- Hacking kaynaklı ihlaller **8'den (2010) 654'e (2025)** çıktı, yıllık ortalama **%34** büyüme.
- Hacking payı **%9'dan (2010–14) %80'e (2021–25)** yükseldi. Eskiden ihlallerin çoğu çalınan laptop ve evraktı; bugün neredeyse tamamı siber saldırı.
- En büyük ihlal: Change Healthcare (2024), **192,7 milyon kişi**.

![Verinin yeri](docs/chart_hhs_location.png)

Sızan verinin yeri de değişti: **laptop ve kâğıt** azalırken **ağ sunucuları (Network Server)** ihlallerin ~%65'ine çıktı.

### 2) 10 haber sitesinde siber suç haberleri arttı mı?

![Site bazında](docs/chart_news_by_site.png)

| | 2020 | 2025 | Değişim |
|---|---:|---:|---:|
| Siber suç haberi (10 site toplam) | 5.517 | 5.145 | −%7 |
| Tüm haberler (10 site toplam) | 25.359 | 20.959 | **−%17** |
| **Siber suçun tüm haberlerdeki payı** | **%21,8** | **%24,5** | **+2,7 puan** |

- Siteler genel olarak **daha az haber** yayınlıyor (özellikle TechCrunch: 11.369 → 7.103), ama yayınladıklarının **daha büyük kısmı siber suç**.
- 10 sitenin 5'inde siber suç haberi sayısı arttı: **CSO Online +%248, TechCrunch +%109, HIPAA Journal +%85, HackRead +%61, SecurityWeek +%22**. IT Security Guru (−%92), CyberScoop (−%47) ve DataBreaches.net (−%41) ise genel olarak daha az yayın yapıyor.

![Değişim](docs/chart_news_growth.png)
![Siber suç payı](docs/chart_news_share.png)

Güvenlik siteleri zaten çoğunlukla siber suç yazıyor; genel teknoloji sitelerinde (TechCrunch, SiliconANGLE) siber suç payı küçük ama TechCrunch'ta %1,6'dan %5,4'e çıktı.

![Isı haritası](docs/chart_news_heatmap.png)

### 3) Haberler gerçek saldırılarla örtüşüyor mu?

![Haber vs HHS vs IC3](docs/chart_news_hhs_ic3.png)

| Karşılaştırma (2020–2025) | Pearson r |
|---|---:|
| Haberlerde siber suç payı ↔ FBI IC3 şikayetleri | **+0,83** |
| Haberlerde siber suç payı ↔ FBI IC3 maddi kayıplar | +0,49 |
| Haberlerde siber suç payı ↔ HHS hacking ihlalleri | +0,35 |
| HHS hacking ihlalleri ↔ FBI IC3 şikayetleri (2010–2025) | **+0,98** |

![Korelasyon matrisi](docs/chart_correlation.png)
![HHS vs IC3](docs/chart_hhs_vs_ic3.png)

Hastanelere yönelik hacking ihlalleri, ulusal siber suç trendini 15 yıl boyunca neredeyse birebir takip ediyor.

### 4) Siber suç ve yapay zekâ: iç içe analiz

![Gerçek yüzdeler](docs/chart_ai_percentages.png)

Yüzde olan tüm seriler **ölçeklenmeden**, gerçek 0–100% ekseninde: yapay zekâ kullanımı ChatGPT'den (Kasım 2022) sonra **%55 → %88** sıçrarken, hastane ihlallerinde hacking payı **%69 → %81**, haberlerde siber suç payı **%21,8 → %24,5**, siber suç haberlerinde yapay zekâ payı **%0,2 → %4,6** oldu. Sayı olan seriler (ihlal, şikayet, kayıp) ise "2020 = 100" büyüme grafiğinde gösteriliyor.

![Trend şekilleri](docs/chart_ai_shapes.png)

**Trend şekilleri grafiği:** Birimleri çok farklı serileri (yüzde, adet, milyar $) aynı grafikte karşılaştırmak için her seri kendi **en düşük yılı = 0, en yüksek yılı = 100** olacak şekilde ölçeklendi (min-max ölçekleme). Bu grafik büyüklüğü değil, **zamanlamayı** gösterir: serilerin ne zaman yükselip düştüğünü. Tüm seriler 100'de bitiyor, çünkü **hepsi en yüksek değerine 2025'te ulaşıyor**. Bu, kendi başına önemli bir bulgu: yapay zekâ kullanımı, maddi kayıplar, FBI şikayetleri, hastane hacklemeleri ve haberlerdeki siber suç ile yapay zekâ payı, altı göstergenin altısı da zirveyi aynı yılda yapıyor. Ne kadar büyüdükleri için yukarıdaki gerçek yüzdeler ve büyüme tablosuna bakılmalı:

| Büyüme endeksi (2020 = 100) | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|
| Haberlerde siber suç makalesi | 101 | 93 | 94 | 83 | 93 |
| HHS hacking ihlalleri | 119 | 124 | 133 | 134 | 143 |
| FBI IC3 şikayetleri | 107 | 101 | 111 | 109 | 127 |
| FBI IC3 maddi kayıplar | 164 | 245 | 298 | 395 | **497** |

![4 panel](docs/chart_ai_panels.png)

Her panelde arka plandaki mor alan yapay zekâ kullanımı (sağ eksen, %), çizgi ise bir siber suç serisi.

![Haberlerin içinde AI](docs/chart_ai_inside_news.png)

**En güçlü bağlantı haberlerin içinde:** siber suç haberlerinde yapay zekâdan bahsetme oranı **%0,2 (2020) → %4,6 (2025)**, yani **23 kat** arttı (deepfake dolandırıcılığı, yapay zekâ destekli oltalama, yapay zekâ araçlarına saldırılar).

![Yol](docs/chart_ai_path.png)

| Yapay zekâ kullanımı ile korelasyon (2020–2025) | Ham değerler | Yıldan yıla değişim |
|---|---:|---:|
| Haberlerde siber suç payı | +0,72 | +0,48 |
| Siber suç haberlerinde AI oranı | +0,90 | +0,07 |
| HHS hacking ihlalleri | +0,74 | −0,28 |
| FBI IC3 şikayetleri | +0,84 | +0,11 |
| FBI IC3 maddi kayıplar | **+0,90** | +0,46 |

### 🔮 2026–2028 tahmini (scikit-learn)

![Tahmin](docs/chart_ai_forecast.png)

`forecast.py`, scikit-learn'ün **LinearRegression** modeliyle her seri için 2020–2025 verisine bir trend çizgisi uydurur (`değer = a × yıl + b`) ve 2026–2028'i tahmin eder. Grafiklerde lineer tahminler **kesikli çizgi**, HHS için ayrıca eğitilen Random Forest tahmini (aşağıda) **noktalı-kesikli mavi çizgi** ile gösterilir: lineer model hastane hacklemelerinin 2028'de 2020'nin 1,68 katına çıkacağını öngörürken, Random Forest 1,31 katında sabit kalacağını öngörüyor.

| Tahmin | 2025 (gerçek) | 2026 | 2027 | 2028 | R² |
|---|---:|---:|---:|---:|---:|
| Yapay zekâ kullanımı (%) | 88,0 | 88,9 | 96,4 | 100,0* | 0,75 |
| Siber suç haberlerinde AI (%) | 4,6 | 4,9 | 5,8 | 6,7 | 0,90 |
| HHS ihlallerinde hacking payı (%) | 80,8 | 86,3 | 88,6 | 90,9 | 0,73 |
| HHS hacking ihlali (adet) | 654 | 696 | 731 | 766 | 0,91 |
| FBI IC3 şikayeti | 1.008.597 | 984.774 | 1.019.059 | 1.053.344 | 0,67 |
| FBI IC3 maddi kayıp (milyar $) | 20,9 | 23,4 | 26,6 | **29,9** | 0,99 |

\* Yüzdeler en fazla %100 olabileceği için sınırlandı. R², çizginin geçmiş veriye ne kadar uyduğunu gösterir (1 = mükemmel). **Uyarı:** Model yalnızca 6 yıllık veriyle eğitildi ve trendin aynen süreceğini varsayar; sonuçlar kaba bir tahmindir. Haberlerdeki siber suç payı için uyum zayıftır (R² = 0,19), bu yüzden o tahmin güvenilir değildir.

#### Random Forest ile aylık tahmin (HHS)

![Random Forest](docs/chart_hhs_rf_forecast.png)

HHS verisi tarih bazlı olduğu için aylara bölünebiliyor (2010–2025, ~190 ay). Bu, daha güçlü bir modele yetecek kadar veri demek. `RandomForestRegressor` her ayın hacking ihlali sayısını **önceki 12 aya ve ayın kendisine** bakarak tahmin etmeyi öğreniyor; ileriki aylar, her tahmin bir sonrakinin girdisi olacak şekilde zincirleme tahmin ediliyor.

| | 2026 | 2027 | 2028 |
|---|---:|---:|---:|
| Random Forest (aylık model) | 604 | 598 | 598 |
| Lineer regresyon (yıllık model) | 696 | 731 | 766 |

- **Test:** Model 2024'e kadar eğitilip 2025 tahmin ettirildiğinde aylık ortalama hata (MAE) **10,5 ihlal**.
- **Gerçek 2026:** Ocak–Eylül 2026'da **517** hacking ihlali bildirildi (HHS raporları gecikmeli eklediği için bu sayı daha da artacak); bu tempo yılı ~690 ile kapatır, yani şimdilik **lineer modele daha yakın**.
- **Ders:** Random Forest mevsimsel dalgalanmayı yakalıyor ama eğitimde gördüğü değerlerin üstüne çıkamadığı için **artan bir trendi uzatamıyor**; lineer regresyon ise trendi sürdürüyor. Az veride basit model, çok veride güçlü model; ama hangisinin daha iyi olduğunu veri gösteriyor.

### 🧾 Korelasyon ≠ Nedensellik

![Seviye vs değişim](docs/chart_ai_levels_changes.png)

Ham yıllık değerlerdeki yüksek korelasyon (ort. **+0,82**) büyük ölçüde iki serinin de **zamanla artmasından** kaynaklanıyor. Ortak trendi çıkarınca (yıldan yıla değişimler) ilişki **zayıflıyor** (ort. **+0,17**).

> **Sonuç:** Haber siteleri daha az içerik üretse de siber suça ayırdıkları pay arttı ve bu pay resmi FBI şikayetleriyle güçlü biçimde örtüşüyor. Hastanelere yönelik siber saldırılar 15 yılda fiziksel kayıptan uzaktan hacklemeye dönüştü ve ulusal trendi birebir takip ediyor. Yapay zekâ ile siber suç **birlikte artıyor** ve yapay zekâ siber suç haberlerinin gündemine 23 kat daha fazla girdi; ancak veriler yapay zekânın siber suça **neden olduğunu kanıtlamıyor**.

**Sınırlılıklar:** 6 yıllık ortak veri · Başlık sınıflandırması anahtar kelimeye dayalı (bazı haberleri kaçırabilir/fazla sayabilir) · HHS yalnızca ABD sağlık sektörünü ve 500+ kişilik ihlalleri kapsar · McKinsey yapay zekâ tanımını yıllar içinde değiştirdi.

---

## 🖥️ Uygulama

Üstteki filtre çubuğu (ihlal türü, kurum türü, eyalet, verinin yeri, yıl, minimum etkilenen kişi, kurum adında **Regex** araması) HHS verisini filtreler.

| Sekme | İçerik |
|---|---|
| **Dashboard** | 8 özet kart + yıllara göre ihlal türleri + ihlal türü dağılımı |
| **Breach Explorer** | Filtrelenmiş ihlal tablosu, sıralama, en büyük 20 ihlal, çift tıkla resmi açıklama, Excel/CSV |
| **Charts** | 8 HHS grafiği |
| **News Sites** | 10 sitenin analizi: site bazında yığılmış grafik, 2020→2025 değişim, ısı haritası, siber suç payı; **"Update news from web"** |
| **Source Comparison** | Haber vs HHS vs IC3, HHS vs IC3 (2010–2025), IC3 2000–2025, korelasyon matrisi |
| **AI & Cybercrime** | 8 grafik + otomatik bulgular: 2026–2028 tahmini (LinearRegression), HHS aylık tahmini (Random Forest vs lineer), gerçek yüzdeler (kesikli tahminli), trend şekilleri (0–100), 4 panel, 2020→2025 yolu, haberlerin içinde AI, seviye vs değişim |
| **Headlines** | Çekilen siber suç / AI başlıkları; site, yıl, tür filtresi ve Regex arama (`scraper.py` çalıştırıldıktan sonra) |

| Dashboard | Haber siteleri |
|---|---|
| ![Dashboard](docs/screen_dashboard.png) | ![Haber siteleri](docs/screen_news.png) |
| **Kaynak karşılaştırma** | **AI & Cybercrime** |
| ![Karşılaştırma](docs/screen_comparison.png) | ![AI](docs/screen_ai.png) |

---

## 🧰 Kullanılan Teknolojiler

| Konu | Nerede kullanıldı? |
|---|---|
| **Tkinter (ttk)** | `main.py` – menü, sekmeler, Treeview tabloları, Combobox, Checkbutton, PanedWindow, Toplevel, dosya diyalogları |
| **File I/O & Excel** | CSV okuma/yazma, iki HHS dosyasını birleştirme (`prepare_hhs.py`), `openpyxl` ile çok sayfalı Excel raporları |
| **Pandas** | Temizleme, tarih dönüşümleri, filtre maskeleri, `groupby`, `crosstab`, `pd.cut`, yıllık birleşik tablo |
| **NumPy** | Medyan/persentil, log10 dönüşümü, `corrcoef` korelasyon, `diff` ile trend çıkarma, `polyfit` regresyon, büyüme oranı |
| **Matplotlib** | 24 grafik, `FigureCanvasTkAgg` ile Tkinter'a gömülü (`charts.py`) |
| **Web Scraping / BeautifulSoup** | 10 haber sitesinin 2020–2025 makale listeleri `requests` ile indirilir, HTML başlıklar **BeautifulSoup** ile ayrıştırılır (`scraper.py`); arayüzde arka plan thread'i ile |
| **scikit-learn** | `forecast.py` – LinearRegression ile yıllık 2026–2028 tahmini (`r2_score`), RandomForestRegressor ile HHS aylık tahmini (`mean_absolute_error` ile test) |
| **Regex** | Siber suç / yapay zekâ başlıklarını sınıflandırma, ihlal türlerini gruplama, çok değerli hücreleri ayırma, kullanıcı Regex aramaları |

---

## 📁 Proje Yapısı

```
visual_project/
├── main.py               # Tkinter arayüzü (uygulamayı başlatır)
├── data_manager.py       # HHS verisi: yükleme, temizleme, filtreleme, istatistik, Excel
├── comparison.py         # 4 kaynağı birleştirme, korelasyon, regresyon, otomatik bulgular
├── charts.py             # Tüm Matplotlib grafikleri
├── scraper.py            # BeautifulSoup ile web scraping
├── prepare_hhs.py        # Ham HHS dosyalarını birleştirip data/hhs_breaches.csv üretir
├── forecast.py           # scikit-learn ile 2026–2028 tahmini (Colab'da tek başına da çalışır)
├── requirements.txt
├── data/
│   ├── hhs_breaches.csv          # Temizlenmiş HHS verisi (8.087 ihlal)
│   ├── official_ic3_stats.csv    # FBI IC3 2000–2025
│   ├── ai_adoption.csv           # McKinsey yapay zekâ kullanımı 2017–2025
│   ├── news_site_counts.csv      # 10 site × 6 yıl: toplam / siber suç / AI haber sayıları
│   ├── news_titles.csv           # siber suç ve AI başlıkları (scraper.py çalışınca oluşur)
│   └── raw/                      # HHS'ten indirilen ham CSV dosyaları
└── docs/                 # README görselleri
```

---

## ▶️ Kurulum ve Çalıştırma

**Gereksinim:** Python 3.10+ (Tkinter dahil; python.org kurulumunda hazır gelir. Homebrew: `brew install python-tk`)

```bash
git clone https://github.com/efehakanyildiz/visual_project.git
cd visual_project
pip install -r requirements.txt
python main.py
```

- Tüm veriler `data/` klasöründedir; uygulama **internet olmadan da çalışır**.
- Haberleri yeniden çekmek için: **News Sites → "Update news from web"** veya terminalde `python scraper.py` (~1.300 sayfa, 10–15 dk).
- HHS verisini ham dosyalardan yeniden üretmek için: `python prepare_hhs.py`.

---

## 📚 Kaynaklar

- U.S. HHS Office for Civil Rights – Breach Portal: https://ocrportal.hhs.gov/ocr/breach/breach_report.jsf
- Kaggle – *HHS Health Data Breaches 2009 to 2026* (CC0): https://www.kaggle.com/datasets/suesue88/hhs-health-data-breaches-2009-to-2026
- FBI Internet Crime Complaint Center (IC3) – Annual Internet Crime Reports: https://www.ic3.gov
- McKinsey & Company – *The State of AI* (2021–2025)
- 10 haber sitesi: SecurityWeek, Security Affairs, DataBreaches.net, HackRead, CyberScoop, IT Security Guru, CSO Online, HIPAA Journal, TechCrunch, SiliconANGLE

---

## 🤖 Yapay Zekâ Kullanımı

Bu projenin geliştirilmesinde yapay zekâ araçlarından (Claude) yararlanılmıştır. Ayrıntılar ders kapsamında teslim edilen **AI Usage Report** belgesindedir.
