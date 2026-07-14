# 🕌 Namaz Vakti Widget

Türkiye için Diyanet İşleri Başkanlığı namaz vakitlerini gösteren, masaüstünde her zaman üstte kalan mini widget uygulaması.

## ✨ Özellikler

- **Diyanet Vakitleri:** Namaz vakitleri Diyanet İşleri Başkanlığı'ndan doğrudan çekilir
- **Mini Widget:** Masaüstünde yer kaplamadan, her zaman üstte kalır
- **Geri Sayım:** Bir sonraki namaz vaktine kalan süreyi gösterir
- **Renkli Uyarılar:**
  - 🟢 Yeşil: Vaktin ilk 1/3'ü
  - 🟡 Sarı: Vaktin orta 1/3'ü
  - 🔴 Kırmızı: Vaktin son 1/3'ü
  - 🔴 Yanıp Sönme: Son 10 dakika (kılınmadıysa)
- **"Kıldım" İşaretleme:** Namazı kıldığınızı işaretleyebilirsiniz
- **Otomatik Başlangıç:** Windows başlangıcına otomatik eklenir
- **Konum Seçimi:** İl ve ilçe seçimi ile kolay konum ayarı
- **Sürükle-Bırak:** Widget'ı masaüstünde istediğiniz yere taşıyabilirsiniz
- **Otomatik Güncelleme:** Yeni sürüm çıktığında otomatik bildirim alırsınız

## 📥 İndirme

En son sürümü GitHub Releases sayfasından indirebilirsiniz:

**[🚀 İndir](https://github.com/efecagrisen/namaz-vakti-widget/releases/latest)**

## 🚀 Kurulum

1. **İndir:** GitHub Releases sayfasından `NamazVaktiWidget.exe` dosyasını indirin
2. **Çalıştır:** İndirdiğiniz EXE dosyasına çift tıklayın
3. **Konum Seç:** İlk açılışta il ve ilçenizi seçin
4. **Tamam:** Widget otomatik olarak çalışmaya başlar ve Windows başlangıcına eklenir

## 💻 Geliştiriciler İçin

Python ile geliştirmek isterseniz:

```bash
# Gerekli paketleri yükle
pip install requests

# Uygulamayı çalıştır
python namaz_vakti.py
```

### EXE Oluşturma

```bash
# Build script'i çalıştır
build.bat
```

EXE dosyası `dist/NamazVaktiWidget.exe` olarak oluşturulur.

## 🔄 Güncellemeler

Uygulama otomatik olarak güncelleme kontrolü yapar. Yeni sürüm olduğunda size bildirir.

## 🛠️ Teknik Detaylar

- **Dil:** Python 3
- **GUI:** Tkinter
- **API:** Diyanet İşleri Başkanlığı (abdus.dev API aracılığıyla)
- **Platform:** Windows

## 📝 Lisans

Bu proje açık kaynak kodludur.

## 🤝 Katkıda Bulunma

Katkıda bulunmak isterseniz:
1. Fork yapın
2. Feature branch oluşturun (`git checkout -b feature/AmazingFeature`)
3. Commit yapın (`git commit -m 'Add some AmazingFeature'`)
4. Push yapın (`git push origin feature/AmazingFeature`)
5. Pull Request açın

## 📞 İletişim

Sorun ve önerileriniz için GitHub Issues kullanabilirsiniz.

---

**Diyanet İşleri Başkanlığı namaz vakitlerini kullanır.**
