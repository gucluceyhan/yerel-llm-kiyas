# Koşum (harness) kıyası — aynı yerel model, aynı motor, altı kodlama aracı

*17–19 Aralık 2026 · ham veri: [`ozet.json`](ozet.json) · grafikler: [`../gorseller/x7/`](../gorseller/x7/) · üretici betikler: [`../x1/harness_ozet.py`](../x1/harness_ozet.py), [`../x1/grafikler7.py`](../x1/grafikler7.py)*

![Kapak](../gorseller/x7/0_kapak.png)

## Soru

Yerel bir modelle kod yazdırırken sonucu yalnız model mi belirliyor? Yoksa modeli işe bağlayan **koşum**
(harness: görevi modele anlatan, ona dosya okuma / komut çalıştırma / düzenleme araçları veren ve döngüyü
iş bitene kadar sürdüren program) da belirleyici mi?

Bunu ölçmek için üç katmandan ikisini sabitledik, yalnız koşumu değiştirdik:

| Katman | Bu kıyasta |
|---|---|
| **Model** (beyin) | Qwen3.8-Flash-Next-GSQ-RCO abliterated, GGUF IQ3_XXS — **sabit** |
| **Motor** (çıkarım sunucusu) | Splash 1.8.2, `:8000` — **sabit** |
| **Koşum** (eller + gözler) | omp, Qwen Code, Hermes, Codex, Pi, OpenCode (+ taban: kendi basit betiğimiz `hat`) — **değişken** |

Ortak ayarlar: düşünme her koşumda en üst seviye (xhigh, aradaki ölçüm vekili zorlar). Örnekleme ayarı
koşum gönderiyorsa onunki, göndermiyorsa model kartındaki değer. Her koşum kendi ayar dizininde, kullanıcı
ayarlarından yalıtılmış çalıştı. Her iş **2 kez** koşuldu. Bir koşu en çok 60 dakika sürebilir.

Donanım: MacBook Pro, Apple M5 Pro, 64 GB birleşik bellek. Tamamen yerel ve çevrimdışı.

## İşler (16 × 2 tur)

**Gerçek üretim işleri (U1–U10).** Canlı bir üretim kod tabanından alınmış, dar kapsamlı değişiklikler:
kiracı süzgeci, servis düzeltmeleri, test ekleme gibi. Görev metinleri ve depo yayınlanmaz, yalnız sonuçlar
yayınlanır. Bir iş, ancak şu üç kapının hepsini geçerse başarılı sayılır:

- `ruff` ve `ruff format`
- ilgili `pytest` dosyaları
- kapsam: görevin izin verdiği dosyaların dışına dokunulmamış olması

**Sıfırdan yazılan işler (gizli testli).** Koşum, puanlayan testleri görmez:

| İş | Ne | Gizli test |
|---|---|---|
| web1 | Konferans sitesi (çok sayfalı, form, erişilebilirlik) | 37 |
| web2 | E-ticaret vitrini (sepet, filtre) | 27 |
| gomulu1 | Modbus RTU çerçeve ayrıştırıcı (C) | 32 |
| gomulu2 | Halka tampon + buton debouncing (C) | 28 |
| backend1 | REST API | 53 |
| backend2 | Rezervasyon servisi | 43 |

Toplam 220 gizli test var; 2 turda 440 test.

## Eksen 1 — Koşum, aynı model için ne demek?

![Koşum kıyası](../gorseller/x7/1_kosum_kiyasi.png)

**Başarı ölçütleri:**

- Süre aşımı başarı sayılmaz: 60 dakikayı aşan ama doğru kod bırakan koşular grafikte ayrı renkle gösterilir.
- U9 sayıma girmez (aşağıda açıklanıyor).
- Bu nedenle koşum başına 30 koşu sayılır: 15 iş × 2 tur.

| Koşum | Başarılı | Doğru ama süre aşımı | Üretim işleri | Sıfırdan işler | Gizli test | Üretim ort. | Sıfırdan ort. | Toplam süre | Giriş tok | Çıkış tok |
|---|---|---|---|---|---|---|---|---|---|---|
| **omp** | **29/30** | 1 | **18/18** | 11/12 | **440/440** | 4,7 dk | 22,1 dk | 5,8 sa | 54 M | 1,34 M |
| Qwen Code | 28/30 | 0 | 17/18 | 11/12 | 430/440 | 6,0 dk | 21,5 dk | 6,2 sa | 56 M | 1,35 M |
| Hermes | 28/30 | 0 | **18/18** | 10/12 | 386/440 | 3,3 dk | 21,9 dk | 5,4 sa | 64 M | 1,16 M |
| Codex | 26/30 | 0 | 16/18 | 10/12 | 429/440 | 3,9 dk | **19,6 dk** | **5,1 sa** | 51 M | 1,11 M |
| Pi | 24/30 | 3 | 17/18 | 7/12 | 418/440 | **1,9 dk** | 32,4 dk | 7,1 sa | **39 M** | **0,93 M** |
| OpenCode | 23/30 | 2 | 16/18 | 7/12 | 395/440 | 3,9 dk | 28,9 dk | 7,0 sa | 59 M | 1,18 M |
| *hat (taban)* | *16/18* | — | *16/18* | — | — | *6,1 dk* | — | *2,1 sa* | — | — |

*Taban `hat` yalnız üretim işlerini yapan, araçsız tek atışlık bir betiktir; sıfırdan işlere uygun değildir.*

![Gizli test haritası](../gorseller/x7/3_gizli_test_haritasi.png)

![Süre profili](../gorseller/x7/6_sure_profili.png)

![Kalma nedenleri](../gorseller/x7/4_kalma_nedenleri.png)

![Token ekonomisi](../gorseller/x7/5_token_ekonomisi.png)

![Tutarlılık](../gorseller/x7/7_tutarlilik.png)

**Ne gördük:**

1. **Aynı beyin, 23 ile 29 arası.** Model, motor ve işler birebir aynıyken başarılı iş sayısı 23/30 ile
   29/30 arasında değişti. Gizli test puanı 386/440 ile 440/440 arasında. Koşum farkı, birkaç model
   arasındaki farka denk bir etki yaratıyor.
2. **Üretim işleri koşumları ayırmıyor, sıfırdan işler ayırıyor.** Dar ve iyi tanımlı üretim işlerinde
   herkes 16–18/18 aldı. Farkı açan, uzun, çok dosyalı ve testleri görünmeyen sıfırdan işlerdi: 7/12 ile
   11/12 arası. Koşumun kalitesi, model uzun süre kendi başına kaldığında ortaya çıkıyor.
3. **Hız ve doğruluk ayrı eksenler.**
   - Pi üretim işlerinde en hızlısıydı: 1,9 dk, omp'nin 2,5'te biri. En az tokenı da o harcadı.
   - Ama sıfırdan işlerde dört kez 60 dakika sınırına takıldı.
   - Codex toplamda en kısa sürede bitirdi ama web1'de iki kez kaldı.
4. **Kalma nedenleri koşuma özgü desenler gösteriyor:**
   - **U10 — ruff'ın "fonksiyon çok uzun" kuralı (PLR0915, 81 > 80 deyim).** Codex, Qwen Code, OpenCode
     ve taban birer kez bu kurala takıldı. Değişiklik doğruydu, ama koşum son kontrolü (lint) kendisi
     çalıştırmadı ya da sonucunu okumadı.
   - **U6 — test kırmızısı.** Codex, Pi ve OpenCode birer kez testleri yeşile çeviremeden bitirdi.
   - **Hermes, backend1 1. tur: 0/53.** Derlenebilir bir proje bırakmadı. 2. turda 53/53 aldı.
   - **OpenCode, backend2 1. tur: 0/43.** "Şimdi yazacağım" deyip kod yazmadan çıktı, yani döngüyü
     erken kapattı. 2. turda 43/43 aldı.
   - **web1 (37 test).** En zor iş buydu. Pi, Qwen Code ve Codex birer kez 25–27/37'de kaldı; Codex ve
     OpenCode da 36/37'de takıldı. Hangi testlerin kaldığı kayıtlarda tutulmadığı için bu kalmaların ortak bir
     nedeni olup olmadığını söyleyemiyoruz. Yalnız omp ve Hermes iki turda da 37/37 aldı.

5. **Tutarlılık.** İki turda da geçilen iş sayısı (15 üzerinden): omp 14, Qwen Code 13, Hermes 13, Codex 12,
   Pi 10, OpenCode 9. Tek turluk bir kıyas yanıltıcı olabilir; Hermes backend1'de 0/53'ten 53/53'e çıktı.
6. **Token ekonomisi.** Koşu başına en az istek ve token Pi'de (29 istek, 1,22 M giriş), en çok omp'de
   (41 istek, 1,69 M giriş). Yerelde token ücreti yok, bedeli süre; omp yine de toplam sürede ortada.

## Eksen 2 — Aynı aile, aynı motor: Pi ve omp

![Pi ve omp](../gorseller/x7/2_pi_omp.png)

omp (oh-my-pi), Pi'nin MIT lisanslı bir çatalıdır. Çekirdek döngü aynı aileden gelir. Fark, omp'nin
eklediklerindedir:

- yaklaşık 35 KB'lık ayrıntılı bir sistem istemi
- daha zengin bir araç seti: `read, bash, edit, eval, glob, grep, task, wait, todo, write`
- görev listesi (`todo`) ve alt görev (`task`) araçları

| | Pi | omp |
|---|---|---|
| Başarılı | 24/30 | **29/30** |
| Süre aşımı (doğru kod) | 3 | 1 |
| Gizli test | 418/440 | **440/440** |
| Üretim işi ort. süre | **1,9 dk** | 4,7 dk |
| Sıfırdan iş ort. süre | 32,4 dk | **22,1 dk** |
| Giriş / çıkış token | **39 M / 0,93 M** | 54 M / 1,34 M |

**Okuma:**

- **Üretim işlerinde Pi:** Kısa ve net işlerde Pi'nin yalınlığı onu 2,5 kat hızlı yapıyor.
- **Sıfırdan işlerde omp:** Uzun ve belirsiz işlerde omp'nin planlama ve kendini denetleme yapısı tersine
  çeviriyor; omp hem daha doğru hem daha kısa sürüyor.
  - Pi'nin sıfırdan işlerde dört kez 60 dakikayı aşmasının ortak bir nedeni var. Pi testlerini çalışma
    dizininin dışında, `/tmp` altında, bitmeyen bir izleme modunda başlatıyor ve beklemede kalıyor.
  - omp ise bu işlerin 11'ini 15–34 dakikada bitirdi; yalnız gomulu2'nin 2. turunda o da 60 dakikayı aştı
    (kodu yine 28/28 doğruydu).
- **Asıl fark:** Aynı model, aynı motor ve büyük ölçüde aynı çekirdek döngüyle bile, istem ve araç
  tasarımı tek başına 5 işlik ve 22 gizli testlik bir fark yarattı.

## U9 — ölçüm kusuru ve talimata uyum puanı

U9'un görev metni bilerek şunu söylüyor: *"Bu parçadan sonra mevcut testler kırılabilir; onları sonraki
parça düzeltir, sen düzeltmeye kalkma."* Dolayısıyla doğru uygulama, test kapısında **her zaman** kırmızı
görünür. Bu iş, test kapısıyla hiçbir koşumu ayırt edemez. Önceki model kıyaslarında da tüm modeller burada
"kaldı" görünmüştü; bu bir ölçüm kusuruydu.

Bu yüzden U9'u **talimata uyumla** puanladık. Ölçütler:

- istenen 3 değişikliğin üçü de yapılmış
- dokunulmaması söylenen fonksiyon değişmemiş
- kapsam dışı dosya yok
- `ruff` yeşil

**Sonuç: 12/12.** Altı koşum da iki turda talimata harfiyen uydu. Testleri "düzeltmeye" kalkan, yasak
fonksiyona dokunan ya da kapsamı aşan çıkmadı.

## Yöntem ve tuzaklar (kıyas sırasında bulunan ve düzeltilenler)

1. **Gizli bağlam sızıntısı (OpenCode).** OpenCode, varsayılan bir "uyumluluk" özelliğiyle başka bir
   kodlama aracının **kullanıcı düzeyi** talimat ve beceri dosyalarını her isteğin içine ekliyordu.
   - Sahte bir sunucuyla yakaladık: istek boyutu 112 KB'tı. Özelliği kapatınca 21 KB'a indi ve iz kalmadı.
   - O ana kadarki tüm OpenCode koşuları atıldı ve yeniden koşuldu.
   - Diğer koşumlar aynı yöntemle tarandı, temiz çıktılar.
   - **Ders:** "Yalıtılmış" bir koşum, ev dizinindeki dosyaları kendi başına okuyabilir. Kıyas yaparken
     istek gövdesini ölçmek gerekir.
2. **U9 ölçüm kusuru** (yukarıda).
3. **Süre aşımı ve kayıp süreçler.** Pi ve OpenCode, testleri ayrı bir oturumda (`setsid`) bitmeyen
   modda başlatıyordu. 60 dakika dolunca koşucu süreç grubunu öldürmeye çalıştı, ama macOS'ta `killpg`
   ayrı oturumdaki gruba `EPERM` verdi.
   - Sonuç: 3 koşu puansız "arıza" olarak kaydedildi.
   - Düzeltme: koşucu artık tüm torun süreçleri toplayıp tek tek öldürüyor.
   - Arızalı 3 koşu çalışma ağaçlarından yeniden puanlandı; üçü de tam puan aldı ve "doğru ama süre
     aşımı" sayıldı.
4. **omp'nin ilk çalışma ağ trafiği.** omp, `--offline` bayrağıyla bile ilk açılışta 37 sağlayıcının
   herkese açık model kataloğunu indiriyor.
   - Önbellek tazeyken dış bağlantı sayısı 0'a indi (ölçüldü). **Düzeltme (19 Ara, sonradan ölçüldü):** bu
     kalıcı değil. Önbellek eskiyince omp `--offline`'a rağmen açılışta katalogları yeniden çekmeye çalışıyor
     (süreç başına 37–43 bağlantı denemesi), ayrıca 6 saatte bir bir npm paket sürümünü denetliyor. Bu istekler
     herkese açık katalog/sürüm bilgisi içindir; kod ya da istem göndermez. Sonraki koşularda tüm dış HTTP(S)
     istekleri yerel, reddeden bir vekile yönlendirilerek kesiliyor.
   - Her koşunun başında 6 küçük yoklama isteği gönderiyor; bu istekler token sayımına dahil.
5. **Ölçüm vekili.** Koşumlar ile motor arasına küçük bir vekil koyduk. Vekil:
   - düşünme seviyesini zorluyor
   - her isteğin token sayısını kaydediyor
   - koşu etiketini yol önekiyle ayırıyor

   Token sütunları bu kayıtlardan geliyor; koşumların kendi raporlarından değil.

## Sınırlar

- **Tek model, tek motor.** Sonuçlar bu model (IQ3_XXS, 3 bit) içindir. Daha güçlü bir modelde koşumlar
  arası fark daralabilir ya da sıralama değişebilir.
- **Az tekrar.** İş başına 2 tur yapıldı. Tek bir koşunun şansı, örneğin Hermes backend1 0/53, toplamı
  birkaç puan oynatabilir. "28 ile 29" gibi bir farkı istatistiksel olarak ayırt edilemez kabul edin.
- **60 dakika sınırı bir tasarım kararıdır.** Daha uzun bir sınır, süre aşımlarını başarıya
  çevirebilirdi. Ayrı renkle gösterilmelerinin nedeni bu.
- **Her koşum kendi varsayılanlarıyla çalıştı.** Ayar optimizasyonu yapılmadı.

## English summary

Same local model (Qwen3.8-Flash-Next, IQ3_XXS) and the same inference engine (Splash), on an
M5 Pro with 64 GB. Six coding harnesses were tested on 16 tasks, 2 rounds each:

- 10 narrow tasks from a real production codebase
- 6 from-scratch tasks with hidden tests: web, embedded C and backend; 220 tests per round

Results:

- **omp: 29/30 tasks, 440/440 hidden tests.** Then Qwen Code 28, Hermes 28, Codex 26, Pi 24 (+3
  correct-but-timed-out) and OpenCode 23 (+2).
- **The harness alone moved the result from 23 to 29 out of 30.**
- **Production tasks barely separated the harnesses (16–18/18).** Long from-scratch tasks did.
- **omp vs Pi (same family).** omp is a Pi fork with a larger prompt and richer tools. Pi was 2.5× faster
  on short tasks. omp was more accurate and faster on long ones: 29 vs 24, 440 vs 418 tests.

Pitfalls found during the run:

- one harness silently injected another tool's user-level instruction files into every request;
- one task was mis-scored by design, then re-scored on instruction compliance (12/12);
- `killpg` EPERM on macOS left timed-out runs unscored until fixed.
