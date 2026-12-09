# Piko — Desktop Companion

Your little desktop buddy.

[![Download for Windows](https://img.shields.io/badge/Download%20for%20Windows-Piko-ffcd62?logo=windows)](https://github.com/atalyy/piko-download/releases/latest/download/Piko-Setup.exe)

Piko, Windows masaüstünde yaşayan sarı bir sanal evcil hayvan. Görev çubuğunun üzerinde dolaşır, imlece bakar, dinlenir ve ilgiye tepki verir. QPainter ile çizilen gövde, uzuvlar ve yüz, Piko’nun referans sayfasındaki yuvarlak formu, kahverengi konturu, gülen gözleri ve pembe dili temel alır. Varsayılan karakter yüksekliği yaklaşık 100 mantıksal pikseldir.

## Windows x64 için indir

Windows 10 1809 veya üzeri ya da Windows 11 gerekir. EXE dosyaları Python’u ve gerekli Qt bileşenlerini içerir.

- [Piko-Setup.exe](https://github.com/atalyy/piko-download/releases/latest/download/Piko-Setup.exe) kullanıcı hesabına kurulur. Başlat menüsü kısayolu ve isteğe bağlı masaüstü kısayolu ekler. Piko’yu Windows’un **Yüklü uygulamalar** bölümünden kaldırabilirsin.
- [Piko-Portable.exe](https://github.com/atalyy/piko-download/releases/latest/download/Piko-Portable.exe) doğrudan çift tıklayarak açılır.
- [SHA256SUMS.txt](https://github.com/atalyy/piko-download/releases/latest/download/SHA256SUMS.txt) indirme dosyalarının doğrulama özetlerini içerir. PowerShell’de `Get-FileHash .\Piko-Setup.exe` çıktısını dosyadaki ilgili satırla karşılaştır.

Bağlantılar depoya erişim yetkisi ister ve ilk kararlı sürüm yayımlandığında çalışır. Her iki seçenek de aynı yerel kayıtları kullanır. İlk paketler Authenticode ile imzalanmamıştır.

## Kaynak koddan çalıştır

Geliştirme için 64 bit Python 3.11–3.14 kullan. Paketler Python 3.14.11 ve PySide6 Essentials 6.12.1 ile üretilir. [Qt for Windows](https://doc.qt.io/qt-6.12/windows.html)

Proje klasöründe PowerShell’den şu komutları çalıştır.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Konsol penceresi olmadan başlatmak için `Start-Process .\.venv\Scripts\pythonw.exe -ArgumentList main.py` komutunu kullan. Çıkmak için Piko’nun sağ tık menüsünden veya sistem tepsisinden **Çıkış**’ı seç. Tepsi simgesi Windows’un gizli simgeler alanında olabilir.

## Kullanım

| Hareket | Sonuç |
| --- | --- |
| Sol tık | Sev, mutluluğu ve bağlılığı artır |
| Çift tık | İhtiyaçlar, yaş ve deneyim panelini aç |
| Sağ tık | Besle, sev, oyna, temizle, uyut ve diğer seçenekleri aç |
| Sürükle ve bırak | Yüksekten düşen Piko 3 saniye baygın kalır. En fazla 15 saniye arayla üç kez düşerse ağlar. Sol tıklayıp onu sakinleştirebilirsin |
| İmleci yaklaştır | Piko’nun bakışını ve merak tepkisini tetikle |
| Tepsi simgesine sol tık | Piko’yu gizle veya göster |

Ayarlar ad, boyut, ses seviyesi, hareket ve konuşma sıklığı, her zaman üstte, tam ekranda gizleme, rahatsız etmeme ve Windows açılışında başlatma seçeneklerini içerir. Otomatik başlangıç varsayılan olarak kapalıdır. **Oyna** kısa bir zıplama etkileşimidir. Beş bakım etkileşiminden sonra gardıropta yaprak toka açılır.

Kayıt dosyaları `%LOCALAPPDATA%\Piko` dizinindedir. İlk açılışta Piko, mevcut kaydı doğrular ve yeni dizine atomik olarak yazar. Eski `%LOCALAPPDATA%\Popo Desktop Companion` dizini yedek olarak yerinde kalır. Geçiş için eski uygulamayı kapat. Kayıt sistemi sürüm numaralı JSON kullanır ve ana dosya bozulursa son geçerli yedeği okur. Dosyada karakterin durumu, ayarları, son aktif zamanı ve pencere konumu tutulur. Kapalı geçirilen sürede ihtiyaç kaybı sekiz saatle sınırlıdır. Karakter ölmez.

## Kod yapısı

- `core/` ihtiyaçlar, evcil hayvan modeli, davranış durum makinesi ve kayıt.
- `rendering/` katmanlı çizim, poz geçişleri ve konuşma baloncuğu.
- `desktop/` Windows pencere ve ekran entegrasyonu, tepsi, ses ve zamanlayıcılar.
- `ui/` bakım menüsü, ayarlar, durum paneli ve gardırop.
- `locales/tr.json` kullanıcı arayüzü metinleri.

## Test ve ölçüm

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tests.measure_idle --seconds 30
```

Ölçüm, görünür Piko penceresini boşta tutar ve süreç CPU zamanını geçen süreye oranlar. Sonuç hem tek mantıksal işlemciye göre hem de makine genelinde yazdırılır. Windows testleri saydam ve dolu pikseller için gerçek pencere isabet testi yapar, odak ile tepsi tipi pencere stillerini denetler. Tam ekran testinde gerçek bir Qt tam ekran penceresi kullanılır ve ön plan pencere tanıtıcısı test tarafından verilir.

## EXE üretimi ve sürümler

Windows x64 üzerinde, Inno Setup 6.7.4 kurulu bir geliştirme ortamında şu komutları çalıştır. [Inno Setup 6.7.4](https://github.com/jrsoftware/issrc/releases/tag/is-6_7_4)

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\packaging\build.ps1 -InnoSetup 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
.\.venv\Scripts\python.exe packaging/smoke_test.py
```

Derleme `build/frozen/Piko/` içinde kurulu uygulamanın dosyalarını ve `dist/` içinde dağıtım için iki EXE ile `SHA256SUMS.txt` oluşturur. Yeni kurulumların varsayılan konumu `%LOCALAPPDATA%\Programs\Piko` dizinidir. Mevcut kurulumlar kendi konumlarında güncellenir. Paket testi, Piko kurulumu olmayan bir Windows kullanıcı hesabında çalışır ve test kurulumunu kaldırır. [Piko sürüm notları](releases/v0.2.0.md)

Windows GitHub Actions iş akışı derleme çıktılarını artifact olarak saklar. `VERSION` ile eşleşen bir kararlı sürüm etiketi gönderildiğinde dosyaları ve sürüm notlarını bir Release taslağına ekler. Yetkili kişi taslağı onaylayıp en son kararlı sürüm olarak yayımladığında indirme düğmesi yeni sürüme yönlenir.

## Yol haritası

İlk sürüm masaüstü katmanı, katmanlı çizim, animasyonlar, sürükleme, yerçekimi, dolaşma, bakım, yerel kayıt ve bir gardırop aksesuarı içerir. Sonraki adımlar bağlamsal konuşma ve gelişim sistemini genişletmek, mini oyun ve yeni aksesuarlar eklemek, fiziksel çoklu monitör ve Windows 10 doğrulaması yapmak.
