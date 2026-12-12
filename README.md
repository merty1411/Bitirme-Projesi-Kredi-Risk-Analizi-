#canlı proje linki: https://kredipusula.streamlit.app/

# KrediPusula — Açıklanabilir Yapay Zekâ Destekli Kredi Risk Analiz Platformu

KrediPusula; **Home Credit Default Risk** çoklu tabloları üzerinde eğitilen **XGBoost** kredi risk tahmin modeli, **SHAP** (küresel ve bireysel açıklanabilirlik), **DiCE** (kısıtlı karşı olgusal senaryolar) ve **Türkiye bankaları ihtiyaç kredisi karşılaştırma modülü**nü tek bir web uygulamasında birleştiren uçtan uca bir finansal teknoloji platformudur.

## Klasör Yapısı

```text
├── app/
│   ├── main.py                  # Uygulama giriş noktası ve yönlendirici
│   ├── auth.py                  # Bcrypt parola hashleme, kalıcı oturum ve şifre sıfırlama
│   ├── components/              # Navbar, gauge kadranı, yığılmış çubuk, banka logoları, PDF
│   └── pages/                   # Ekranlar (Karşılama, Giriş/Kayıt, Sihirbaz, Rapor, SHAP, DiCE, Bankalar vb.)
├── data/
│   ├── raw/                     # Home Credit 8 ham CSV tablosu
│   ├── processed/               # İşlenmiş parquet matrisleri ve EDA özeti
│   └── bank_offers_catalog.json # Kontrollü resmî banka ürün kataloğu
├── models/                      # Eğitilmiş XGBoost pipeline, özellik metası ve metrikler
├── src/                         # EDA, özellik mühendisliği, eğitim, tahmin, SHAP, DiCE, banka modülü
├── database/                    # SQLite şeması ve kullanıcı bazlı izole CRUD katmanı
├── assets/                      # Özgün marka SVG logosu
└── tests/                       # Birim ve uçtan uca entegrasyon testleri
```

## Kurulum ve Çalıştırma

```bash
# 1. Sanal ortamı etkinleştir
source .venv/bin/activate

# 2. Veri keşfi ve özellik mühendisliği (gerekirse yeniden üret)
python -m src.eda
python -m src.feature_engineering

# 3. XGBoost modelini eğit ve değerlendir
python -m src.train

# 4. Testleri çalıştır
pytest -v

# 5. Web uygulamasını başlat
streamlit run app/main.py
```

