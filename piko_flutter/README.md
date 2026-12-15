# Piko Flutter

Bu proje Python/PySide6 sürümünün Flutter uygulamasıdır. Windows x64 derlemesi, ana depodaki Python paketleme akışından bağımsızdır.

## Özellik envanteri

| Python sürümündeki özellik | Flutter uygulaması |
| --- | --- |
| Sarı gövde, kahverengi kontur, ağız, dil, kollar, ayaklar, gölge ve yaprak toka | `CustomPainter` içindeki Bézier yolları ve vektör katmanları. Renk ve oranlar kaynak çizimlerden alındı. |
| Yürüme, koşma, oturma, uyuma, uyanma, nefes, göz kırpma, çiğneme, esneme, merak, mutluluk ve üzüntü | Zaman tabanlı durum makinesi ve poz geçişleri |
| Oyna, sıçrama ve iniş animasyonu | İki kısa sıçrama, göz kırpma ve squash & stretch |
| Sürükle ve bırak, yer çekimi, düşme yüzü, iniş, bayılma, yıldızlar ve gözyaşı | Geçen süreye göre dikey düşüş, 180 mantıksal piksel eşiği, üç saniye bayılma, 15 saniye aralıklı düşüş sayacı |
| Sol tıkla sev, çift tıkla durum, sağ tıkla bakım, tepsi ve çıkış | Windows pencere iletileri, bakım menüsü ve Flutter panelleri |
| Tokluk, mutluluk, enerji, temizlik, sağlık, bağlılık, yaş, DP ve gardırop | Dart modeli, sekiz saatle sınırlı çevrimdışı ihtiyaç değişimi, beş DP ile toka |
| Yakındaki imlece bakış, karşılama, bağlamsal replikler ve Türkçe metinler | Yakınlık denetimi, konuşma zamanlayıcısı ve saydam konuşma penceresi |
| Kısa bakım sesi ve ayarlar | PCM ses, ad, boyut, ses, hareket, konuşma, üstte tutma, sessizlik, tam ekran ve başlangıç |
| Görev çubuğu üzerinde dolaşma, saydam köşeler, fare geçişi, tepsi, DPI ve ekran çalışma alanı | Windows C++ runner, piksel alfa bileşimi ve ekran başına ölçek |
| Sürüm numaralı JSON, yedek kurtarma ve eski Popo kayıtları | Aynı sürüm-1 şeması, güvenli içe aktarma ve ayrı Flutter kayıt dizini |

Hareket sınırları, orijinal pencere koordinatlarına ve monitör çalışma alanına göre korunur. Gelişmiş gövde çarpışmaları, fırlatma, momentum ve elastik sekme Python sürümünde yer almıyordu. Bunlar bu geçişin kapsamı dışındadır. `physics/` ilerideki fizik değişikliklerini pencere veya çizim kodundan bağımsız tutar.

## Windows uygulaması

- `character/` ve `animation/` görünümü ve pozları bir platforma ihtiyaç duymadan üretir. `core/`, `behavior/` ve `physics/` Dart modelleridir.
- Windows hostu, Flutter’ın çizdiği önceden çarpılmış RGBA kareleri bir Win32 layered window üzerinde gösterir. Windows sıfır alfa piksellerinde isabeti alttaki pencereye geçirir. Konuşma balonu ayrı bir fare geçişli penceredir. Karakter penceresinin gösterilmesi etkin pencereyi değiştirmez.
- Ayarlar, durum ve gardırop kullanıcı isteğiyle gösterilen Flutter penceresindedir. Tepsi ve bakım menüleri Win32 üzerinden açılır. Windows fare çift tıklama süresi Dart FFI ile okunur.
- Durgun kareler daha seyrek çizilir. Gizlenince çizim zamanlayıcısı durur. Denetim penceresi ve karakter kareleri birbirinden bağımsızdır.

## Kayıtlar ve kurulum

Flutter, ilk normal açılışta `%LOCALAPPDATA%\Piko` veya eski `%LOCALAPPDATA%\Popo Desktop Companion` kaydını okur. Ana kayıt açılamazsa aynı dizindeki geçerli yedeği dener. İlk kopyanın aslı `%LOCALAPPDATA%\Piko Flutter\python-import.backup.json` dosyasına yazılır. Daha yeni kayıt sürümleri açılışı durdurur. Sonraki Flutter değişiklikleri `%LOCALAPPDATA%\Piko Flutter` altında tutulur. Ayrı Windows kurulum kimliği, hedef dizin ve başlangıç girdisi iki uygulamayı ayrı ayrı çalıştırmaya elverir.

Flutter SDK, Visual Studio’nun C++ masaüstü araçları ve Inno Setup 6 bulunan bir Windows ortamında bu dizinden çalıştırın.

```powershell
flutter doctor -v
flutter pub get
flutter analyze
flutter test
flutter build windows --release
.\packaging\build.ps1 -SkipBuild -InnoSetup 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
```

`build/windows/x64/runner/Release/Piko.exe` derlenmiş uygulamadır. Yanındaki Flutter DLL’si ve `data` diziniyle çalışır. Paketleme betiği gerekli Visual C++ çalışma zamanı DLL’lerini de ekleyerek `dist/Piko-Setup.exe`, `dist/Piko-Portable.zip` ve `dist/SHA256SUMS.txt` üretir. Taşınabilir ZIP’i bir klasöre çıkarıp içindeki `Piko.exe` dosyasını çalıştırın.

Etkileşimli bir Windows oturumunda sürüm duman testi ve isteğe bağlı örnek performans ölçümü yapılabilir.

```powershell
python .\integration_test\windows_smoke.py .\build\windows\x64\runner\Release\Piko.exe --seconds 15 --python-baseline ..\.venv\Scripts\python.exe
```

## Doğrulama ve ölçüm

Flutter 3.50.3 ve Dart 3.14.3 ile statik analiz temiz, yedi Flutter testi geçti. Python referans sürümünün 24 testi de geçti. Windows 11, 120 DPI olan tek monitörlü oturumda saydam pikselin alttaki pencereye isabeti, gövde isabeti, başlangıç odağı, tepsi görünürlüğü, durum paneli, bakım tıklaması ve çıkışta kayıt doğrulandı. Kurulumdan başlatma, kaldırma, ZIP’ten başlatma ve SHA-256 doğrulaması geçti.

Bu makinedeki Visual Studio kurulumu tamamlanmadan `flutter build windows --release` Visual Studio araç zincirini bulamadı. Yerel paketler Flutter’ın Windows x64 release motoru ve Dart AOT çıktısı ile MinGW üzerinden derlenmiş Win32 runner’ı kullanıyor. Inno Setup 6.7.3 paketleri ayrı Flutter kurulum kimliğiyle oluşturdu.

Yaklaşık 15 saniyelik, sessiz ve hareketsiz masaüstü karşılaştırması aşağıdadır. CPU yüzdesi tek mantıksal işlemciye göredir. RAM, örneklenen ortalama çalışma kümesidir. GPU ölçümü yalnızca Piko işleminin Windows tarafından bildirilen motor sayaçlarını kapsar.

| | Flutter AOT | Python/PySide6 kaynak çalıştırması |
| --- | ---: | ---: |
| CPU | %4,94 | %4,23 |
| Ortalama RAM | 117,6 MiB | 59,3 MiB |
| Açılıştan görünür pencereye | 2,98 sn | 1,02 sn |
| Örneklenen en yüksek GPU motor kullanımı | %0 | Sayaç örneği yok |

Aynı makinedeki ayrı ölçümlerde süreç CPU sonucu değişti. Boştaki çizim aralığı 150 ms’den 200 ms’ye çıkarıldı, göz kırpma yakınında kare aralığı kısaltılıyor. Bu örnekler CPU kazancını doğrulamadı. Tam ekran denemesinde Windows test penceresini ön plana almadığı için otomatik gizleme uçtan uca doğrulanamadı. Karma DPI’lı fiziksel çoklu monitör, Windows başlangıcı ve Windows 10 oturumları ayrıca sınanmalıdır.

## Mobil hazırlık

Windows dışındaki yerel giriş noktası ortak karakter ve bakım modelini Flutter içinde gösterir. Android ve iOS runner’ları ve mobil kayıt dizini entegrasyonu sonraki aşamadır. Android’de ekran üstü gösterim `SYSTEM_ALERT_WINDOW` izni, kullanıcının açık seçimi ve ayrı bir `TYPE_APPLICATION_OVERLAY` uygulaması gerektirir. Android’in sürüme ve pencere opaklığına bağlı dokunma kuralları ayrıca doğrulanmalıdır. iOS deneyimi uygulama içindeki evcil hayvana dayanır. [Android pencere API’si](https://developer.android.com/reference/android/view/WindowManager.LayoutParams)
