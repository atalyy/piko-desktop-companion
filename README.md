# Popo — Desktop Companion

Popo, Windows masaüstünde yaşayan sarı bir sanal evcil hayvan. Görev çubuğunun üzerinde dolaşır, imlece bakar, dinlenir ve ilgiye tepki verir. QPainter ile çizilen gövde, uzuvlar ve yüz, Popo’nun referans sayfasındaki yuvarlak formu, kahverengi konturu, gülen gözleri ve pembe dili temel alır. Varsayılan karakter yüksekliği yaklaşık 100 mantıksal pikseldir.

## Kurulum

Windows 10 1809 veya üzeri ya da Windows 11 ve 64 bit Python 3.11–3.14 gerekir. Prototip Python 3.14.11 ve PySide6 Essentials 6.12.1 ile Windows 11’de denendi. Qt’nin Windows 10 ve 11 kapsamı için [Qt for Windows](https://doc.qt.io/qt-6.12/windows.html) sayfasına bak. Bağımlılık kurulumundan sonra uygulama çevrimdışı çalışır.

PowerShell’de, proje klasöründen şu komutları çalıştır.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Konsol penceresi olmadan başlatmak için `Start-Process .\.venv\Scripts\pythonw.exe -ArgumentList main.py` komutunu kullan. Çıkmak için Popo’nun sağ tık menüsünden veya sistem tepsisinden **Çıkış**’ı seç. Tepsi simgesi Windows’un gizli simgeler alanında olabilir.

## Kullanım

| Hareket | Sonuç |
| --- | --- |
| Sol tık | Sev, mutluluğu ve bağlılığı artır |
| Çift tık | İhtiyaçlar, yaş ve deneyim panelini aç |
| Sağ tık | Besle, sev, oyna, temizle, uyut ve diğer seçenekleri aç |
| Sürükle ve bırak | Popo’yu taşı. Yüksekten düşerse yere indiğinde 3 saniye baygın kalır |
| İmleci yaklaştır | Popo’nun bakışını ve merak tepkisini tetikle |
| Tepsi simgesine sol tık | Popo’yu gizle veya göster |

Ayarlar ad, boyut, ses seviyesi, hareket ve konuşma sıklığı, her zaman üstte, tam ekranda gizleme, rahatsız etmeme ve Windows açılışında başlatma seçeneklerini içerir. Otomatik başlangıç varsayılan olarak kapalıdır. **Oyna** kısa bir zıplama etkileşimidir. Beş bakım etkileşiminden sonra gardıropta yaprak toka açılır.

Kayıt dosyaları `%LOCALAPPDATA%\Popo Desktop Companion` dizinindedir. Kayıt sistemi sürüm numaralı JSON ve atomik dosya değişimi kullanır. Ana dosya bozulursa son geçerli yedek okunur. Dosyada evcil hayvan durumu, ayarlar, son aktif zaman ve pencere konumu tutulur. Kapalı geçirilen sürede ihtiyaç kaybı sekiz saatle sınırlıdır. Karakter ölmez.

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

Ölçüm, görünür Popo penceresini boşta tutar ve süreç CPU zamanını geçen süreye oranlar. Sonuç hem tek mantıksal işlemciye göre hem de makine genelinde yazdırılır. Windows testleri saydam ve dolu pikseller için gerçek pencere isabet testi yapar, odak ile tepsi tipi pencere stillerini denetler. Tam ekran testinde gerçek bir Qt tam ekran penceresi kullanılır ve ön plan pencere tanıtıcısı test tarafından verilir.

## Yol haritası

Milestone 1 prototipi masaüstü katmanı, katmanlı çizim, animasyonlar, sürükleme, yerçekimi ve dolaşmayı içerir. Bakım, kayıt, konuşma ve bir gardırop aksesuarı da ilk sürüme dahil. Sonraki adımlar bağlamsal konuşma ve gelişim sistemini genişletmek, mini oyun ve yeni aksesuarlar eklemek, fiziksel çoklu monitör ve Windows 10 doğrulaması yapmak ve EXE paketini hazırlamak.
