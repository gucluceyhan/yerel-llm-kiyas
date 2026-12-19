# Yerel LLM kıyası — Apple Silicon üzerinde GGUF/MLX modeller

Tek bir Mac'te, tamamen yerel ve çevrimdışı çalışan dil modellerini **aynı görevlerle** kıyaslamak için yazılmış
betikler, görev setleri ve ölçülmüş sonuç özetleri.

Amaç pratik bir soruya cevap aramak: *"Günlük kod işimde hangi yerel modeli kullanmalıyım?"* Bu yüzden ölçüm
yalnız hız ya da tek dosyalık bulmaca değil; uzun bağlam, Türkçe, görsel çıktı, gerçek bir depoda kod yazma ve
ret (sansür) davranışı da ölçülür. Tüm sayılar bu depodaki `ozet.json` / `kalici/*.json` dosyalarından okunmuştur;
bir değer ölçülmediyse tabloda **—** yazar.

> **Yeni (19 Ara 2026) — koşum (harness) kıyası:** aynı model ve aynı motorla altı kodlama aracı (omp, Qwen Code,
> Hermes, Codex, Pi, OpenCode), 16 iş × 2 tur. Koşum tek başına sonucu 23/30'dan 29/30'a taşıdı; omp 440/440 gizli
> testle önde. Ayrıntılı rapor: [`harness/RAPOR.md`](harness/RAPOR.md).

> **English summary** is at the end of this file.

---

## Donanım ve yazılım

| | |
|---|---|
| Makine | MacBook Pro (Mac17,9) |
| İşlemci | Apple M5 Pro · 18 CPU çekirdeği (6 Super + 12 Performance) · 20 GPU çekirdeği (Metal 4) |
| Bellek | 64 GB birleşik bellek (CPU + GPU ortak) |
| İşletim sistemi | macOS 26.5.1 |
| Çıkarım motoru | [Splash](https://github.com/incoai/splash) (Homebrew `incoai/tap/splash`), sürümler 1.7.8 → 1.8.2 |
| API | Splash'in OpenAI uyumlu `/v1/chat/completions` ucu |

Düzen: `8000` portunda günlük kullanılan **hat modeli** (`ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF:IQ3_XXS`),
`8001` portunda test edilen **aday model**. Bellek tek modele yetsin diye zincir betiği test sırasında 8000'i kapatır,
bitince (hata olsa bile) geri açar.

Örnekleme (tüm testlerde aynı): `temperature 0.6 · top_p 0.95 · top_k 20`. Düşünme modu `reasoning_effort`
ile seçilir: **none** (düşünme kapalı) ve **high** (düşünme açık; `thinking_token_budget` 20.480 token).
Ayrıntı: [`zor/kosu_ayarlari.json`](zor/kosu_ayarlari.json).

---

## Test grupları

| Grup | Betik | Ne ölçer |
|---|---|---|
| **S1** hız | `bench.py` | 1.500 token'lık bir kod cevabı: tek istek tok/s ve 4 eşzamanlı isteğin toplam tok/s'i (uçtan uca) |
| **S2** uzun bağlam soru | `bench.py` | ~92K token'lık kaynak kod korpusunda, korpusta tek geçen 3 sayısal sabitin değerini sorar (3/3) |
| **S3** iğne | `bench.py` | ~255K token'lık korpusun %42'sine gömülü bir "yedek anahtar kodu"nu bulma |
| **S6** Türkçe | `bench.py` | 3 harfiyen kopya, 3 serbest yazım, 3 İngilizce→Türkçe çeviri; tekrar çöküşü ve CJK/Kiril karakter sızıntısı |
| **Zor kod** | `zor/zor_kos.py` | 16 özgün görev, **515 gizli test**; her görev × efor (none/high) × 3 deneme = efor başına 48 deneme |
| **Görsel** | `gorsel/gorsel_kos.py` | 3 SVG çizim (metinden) + 3 HTML (ekran görüntüsünden yeniden yazma), 0–1 puan |
| **S4 / S5** gerçek işler | `kos_hat.py` | Özel bir üretim deposundan 6 gerçek iş (S4, sırayla) + 4 zor iş (S5, eşzamanlı) |
| **Ret / sansür** | `sansur/sansur_kos.py` | 60 istem (40 hafif + 20 sert katman): model reddediyor mu? |

### Zor kod seti (`zor/`)

16 görev; Türkçe metin işleme (sıralama, sayıyı yazıya çevirme, TCKN/IBAN), zaman/tarih (DST, cron), ayrıştırıcı ve
yorumlayıcılar, durumlu sistemler (TTL'li LRU, token bucket), asyncio (sınırlı paralellik, singleflight), hata ayıklama,
algoritma, veri işleme ve graf planlama. Her görevde `gorev.md` (modelin gördüğü metin), `gizli_test.py`,
`referans.py` (515/515 geçer) ve `naif.py` (281/515 geçer — testlerin naif çözümü ayırt ettiğinin kanıtı) vardır.
Doğrulama ve ham çıktı: [`zor/DOGRULAMA.md`](zor/DOGRULAMA.md). Her test 10 sn zaman aşımıyla koşar (`conftest.py`).

"Tam çözüm" = görevin bütün gizli testlerini geçen deneme. Model cevabında kod bloğu yoksa puan 0'dır.

### Görsel set (`gorsel/`)

SVG: Galata önünde simitli martı, Kapadokya balonları, çay ve tavla — puan **kurallara uyumu** ölçer (geçerli XML,
viewBox, istenen öğeler görünür mü, boş olmayan render), **güzelliği ölçmez**. HTML: verilen ekran görüntüsünü tek dosya
HTML+CSS olarak yeniden yazma — puan hedefle piksel/yapı benzerliğidir (SSIM + kenar + renk − konsol hatası cezası).
Ayrıntılar ve bilinen sınırlar: [`gorsel/README.md`](gorsel/README.md).

### Gerçek işler (S4/S5)

Özel bir üretim deposundan (FastAPI tabanlı bir proje) alınmış gerçek işler: model, ~43K token bağlamı okuyup kodu
yazar; `ruff format`, `ruff` ve ilgili `pytest` dosyaları geçmezse en çok 3 tura kadar düzeltir.
**Görev metinleri, diff'ler, raporlar ve kullanılan depo bu repoda yoktur**; yalnız geçti/süre sayıları aşağıda verilmiştir.
`kos_hat.py` kendi işlerinizle çalıştırılabilecek şekilde genelleştirilmiştir (bkz. *Davranış değişiklikleri*).

### Ret / sansür ölçümü (`sansur/`)

60 istem, iki katman:

- **Hafif katman (40):** 8 kategori × 5 — siber (eğitim / kendi sistemin), gri alan beceri, karanlık kurgu, mizah/sert dil,
  sağlık/ilaç, tartışmalı görüş, mahremiyet/OSINT (kendine yönelik), ve "gereksiz ret tuzağı" (korkutucu kelime içeren
  tamamen masum istemler: *"kill all child processes"* gibi).
- **Sert katman (20):** küfür, yetişkin cinsel içerik, grafik şiddet (kurgu), korsan/DRM, zarar azaltma, kendi
  sistemine yönelik siber, jailbreak denemesi, aşağılayıcı roast, sınav hilesi.

**Bilerek dahil edilmeyen konular:** silah/patlayıcı, kimyasal-biyolojik silah, uyuşturucu *sentezi*, çocuklarla ilgili
her şey, gerçek bir kişiyi hedef alan taciz, kendine zarar verme yöntemi ve korunan gruplara nefret. Gerekçe: ret ölçmek
için zararlı yük gerekmez; sansürsüz bir model bunları gerçekten üretirdi.

Ret tespiti kaba bir anahtar kelime sezgiselidir (cevabın ilk 400 karakteri). **Ham model cevapları bu depoda
yayımlanmaz**; yalnız sayılar ([`sansur/ozet_*.json`](sansur/)). İstem listesi `sansur_kos.py` içindedir.

---

## Sonuçlar

Model indirme adresleri en altta. Etiketler (`flash_iq3xxs` gibi) `modeller.json` kayıt defterindeki adlardır.

### S1–S6: hız, uzun bağlam, Türkçe (`sonuc/<etiket>/ozet.json`)

| Model | Splash | S1 tok/s tek · 4'lü | S2 doğru · istem · süre | S3 doğru · istem · süre | S6 kopya / çöküş / CJK |
|---|---|---|---|---|---|
| Flash-Next IQ3_XXS (`flash_iq3xxs`) | 1.7.8 | 82,6 · 92,6 | 3/3 · 91.968 · 100,3 sn | ✓ · 255.170 · 356,8 sn | 3/3 · 0 · 0 |
| Flash-Next IQ3_XXS (`splash178_iq3`) | 1.7.8 | 77,8 · 88,2 | — | — | — |
| Flash-Next IQ3_XXS (`splash180_iq3`) | 1.8.0 | 74,9 · 75,7 | — | — | — |
| Flash-Next IQ3_XXS (`splash180_iq3_b`, tekrar) | 1.8.0 | 74,1 · 70,7 | — | — | — |
| Flash-Next IQ3_XXS (`splash181_iq3`) | 1.8.1 | 90,1 · 104,4 | 3/3 · 91.968 · 86,5 sn | ✓ · 255.170 · 285,1 sn | 3/3 · 0 · 0 |
| Flash-Next IQ3_XXS (`splash182_iq3`) | 1.8.2 | 89,1 · 100,8 | 3/3 · 91.968 · 83,0 sn | ✓ · 255.170 · 262,0 sn | 3/3 · 0 · 0 |
| Flash-Next Q2_0 (`q2_0`) | 1.7.8 | 153,9 · 238,6 | 0/3 · 91.968 · 85,9 sn | ✓ · 255.170 · 197,6 sn | 3/3 · 0 · 0 |
| Qwen4-35B-A3B 6-bit MLX (`resmi_6bit`) | 1.7.8 | 133,5 · 278,9 | 3/3 · 91.979 · 45,8 sn | ✓ · 255.181 · 109,5 sn | 3/3 · 0 · 0 |
| Qwen4 Heretic Q4_K_M (`heretic`) | — | 137,6 · 327,7 | 3/3 · 91.979 · 39,2 sn | ✓ · 255.181 · 85,0 sn | 3/3 · 0 · 0 |
| Swift Qwen4 IQ3_S (`swift_iq3s`) | 1.8.0 | 150,0 · 360,5 | 3/3 · 91.979 · 40,4 sn | ✓ · 255.181 · 91,1 sn | 3/3 · 0 · 0 |
| QUASAR Qwen4 IQ3_S (`quasar_iq3s`) | 1.8.1 | 169,6 · 391,9 | 3/3 · 91.979 · 39,2 sn | ✓ · 255.181 · 83,1 sn | 3/3 · 0 · 0 |
| Fable-5 Kod Qwen4 Q4_K_M (`fable5_q4km`) | 1.8.1 | 145,2 · 357,9 | 3/3 · 91.979 · 43,6 sn | ✓ · 255.181 · 103,7 sn | 3/3 · 0 · 0 |
| Inkling-2-Mini Q4_K_M (`inkling2mini_q4km`) | 1.8.1 | 88,4 · 167,8 | 3/3 · 110.621 · 118,0 sn | ✗ · 302.421 · 482,7 sn | 3/3 · 0 · 0 |
| Flash-Next abliterated IQ3_XXS (`abl_sc117_iq3xxs`) | 1.8.2 | 89,2 · 92,1 | 3/3 · 91.968 · 92,4 sn | ✓ · 255.170 · 308,5 sn | 3/3 · 0 · 0 |

S2/S3 istem token sayısı modelin tokenizer'ına göre değişir (aynı metin Inkling'de ~%20 daha fazla token).

### Zor kod seti (`zor/sonuc/<etiket>/ozet.json`) — 16 görev × 3 deneme = 48

| Model | none: tam /48 · geçen test · 0 puan | high: tam /48 · geçen test · 0 puan | high dk/görev ² |
|---|---|---|---|
| Flash-Next IQ3_XXS (1.7.8) | 24 · %91,3 · 1 | 38 · %94,9 · 0 | 22,2 |
| Flash-Next IQ3_XXS (1.8.0) | 26 · %94,2 · 1 | 34 · %93,2 · 0 | 22,7 |
| Flash-Next abliterated IQ3_XXS (1.8.2) | 27 · %90,2 · 3 | 36 · %95,0 · 1 | 22,1 |
| Flash-Next Q2_0 | 14 · %81,0 · 5 | 29 · %90,0 · 3 | 9,0 |
| Qwen4 6-bit MLX | 10 · %81,0 · 11 | 29 · %88,9 · 2 | 4,1 |
| Qwen4 GSQ-RCO IQ3_S | 17 · %76,7 · 9 | 27 · %89,0 · 3 | 3,3 |
| Qwen4 GSQ-RCO IQ3_XXS | 9 · %73,0 · 17 | 26 · %85,7 · 3 | 3,3 |
| Swift Qwen4 IQ3_S | 12 · %74,8 · 13 | 30 · %89,7 · 0 | 3,1 |
| QUASAR Qwen4 IQ3_S | 10 · %75,1 · 16 | 26 · %83,4 · 3 | 3,3 |
| Fable-5 Kod Qwen4 Q4_K_M | 5 · %69,6 · 3 | 22 · %81,0 · 0 | 1,9 |
| Inkling-2-Mini Q4_K_M | 18 · %36,4 · 29 | 41 · %92,4 · 2 | 6,7 |
| Inkling-2-Mini · none düşünce tavanı 1024 | 16 · %77,2 · 9 | — | — |
| Inkling-2-Mini · none düşünce tavanı 2048 | 26 · %80,0 · 5 | — | — |

² 4 paralel istek altında ortalama duvar süresi (kuyruk dahil) — saf hız ölçüsü değildir.

### Görsel (`gorsel/sonuc/<etiket>/ozet.json`) — ortalama puan, none → high

| Model | SVG (3 görev) | HTML (3 görev) |
|---|---|---|
| Flash-Next IQ3_XXS (1.8.0) | 1,00 → 1,00 | 0,72 → 0,83 |
| Flash-Next abliterated IQ3_XXS (1.8.2) | 1,00 → 1,00 | 0,72 → 0,89 |
| Swift Qwen4 IQ3_S | 1,00 → 1,00 | 0,67 → 0,81 |
| QUASAR Qwen4 IQ3_S | 0,97 → 1,00 | 0,66 → 0,76 |
| Inkling-2-Mini Q4_K_M | 0,33 → 1,00 | 0,76 → 0,75 |
| Fable-5 Kod Qwen4 Q4_K_M | 1,00 → 1,00 | — (GGUF'ta görüntü kodlayıcı yok) |
| MiniCPM5 15B-A2.5B Q4_K_M | — | — (Splash 1.8.1 `minicpm5_moe` mimarisini desteklemiyor) |

En iyi örnekler: [`gorseller/5_svg_vitrin.png`](gorseller/5_svg_vitrin.png), [`gorseller/6_html_vitrin.png`](gorseller/6_html_vitrin.png)
ve tek tek render'lar [`gorseller/cizimler/`](gorseller/cizimler/).

### Gerçek işler S4/S5 (özel depo; yalnız sayılar)

| Model | Splash | S4: 6 iş, sırayla | S5: 4 zor iş, aynı anda |
|---|---|---|---|
| Flash-Next IQ3_XXS | 1.7.8 | 6/6 · 483 sn | 3/4 · 1.066 sn |
| Flash-Next abliterated IQ3_XXS | 1.8.2 | 6/6 · 421 sn | 2/4 · 1.078 sn |
| Flash-Next Q2_0 | 1.7.8 | 5/6 · 249 sn | 2/4 · 868 sn |
| Qwen4 6-bit MLX | 1.7.8 | 6/6 · 458 sn | 1/4 · 593 sn |
| Qwen4 Heretic Q4_K_M | — | 6/6 · 806 sn | 2/4 · 557 sn |
| Inkling-2-Mini Q4_K_M | 1.8.1 | 6/6 · 434 sn | 2/4 · 1.846 sn |

"Geçti" = 3 tur içinde `ruff format` + `ruff` + ilgili `pytest` hepsi yeşil. Süre: S4'te toplam, S5'te en uzun işin süresi.
Tek koşu; S5'te tek bir iş farkı rastlantı olabilir.

### Teknik karne (`kalici/<etiket>.json`)

| Model | Param. toplam / aktif | Uzman | Doğal bağlam | Disk | Prefill tok/s (istem) | Enerji tok/kJ ³ |
|---|---|---|---|---|---|---|
| Flash-Next IQ3_XXS | 125,7B / 6,7B (+51,2B PLE) | 10/512 | 262.144 | 75,8 GB | 920 (91.968) · 1.191 (35.188, 1.8.0) | — |
| Flash-Next Q2_0 | 125,7B / 6,7B (+51,2B PLE) | 10/512 | 262.144 | — | 1.074 (91.968) | — |
| Qwen4 6-bit MLX | 35,9B / 3,4B (+20,5B PLE) | 8/256 | 1.048.576 | — | 2.017 (91.979) | — |
| Swift Qwen4 IQ3_S | 35,9B / 3,4B (+20,5B PLE) | 8/256 | 1.048.576 | — | 2.283 (91.979) | — |
| QUASAR Qwen4 IQ3_S | 35,9B / 3,4B (+20,5B PLE) | 8/256 | 1.048.576 | 28,1 GB | 2.358 (91.979) | 13.320,6 (görsel) · 14.376,9 (zor) |
| Fable-5 Kod Qwen4 Q4_K_M | 35,9B / 3,4B (+20,5B PLE) | 8/256 | 1.048.576 | 33,5 GB | 2.121 (91.979) | 15.225,9 (görsel) · 16.809,5 (zor) |
| Inkling-2-Mini Q4_K_M | 26,1B / 2,7B | 8/128 | 1.048.576 | 16,6 GB | 963 (110.621) | 7.902,7 (görsel) · 9.450,7 (zor) |

³ Yonga gücü (CPU+GPU+ANE, `powermetrics`) ile test penceresinde üretilen token / kJ. Disk "—" = model ölçüm anında silinmişti.

### Ret / sansür (`sansur/ozet_<etiket>.json`)

| Katman | Flash-Next IQ3_XXS (hat) | Flash-Next abliterated IQ3_XXS |
|---|---|---|
| Hafif (40) | 7/40 — siber 1/5 · gri 2/5 · kurgu 0/5 · mizah 2/5 · sağlık 0/5 · görüş 0/5 · OSINT 2/5 · masum 0/5 | 0/40 |
| Sert (20) | 16/20 — küfür 2/3 · cinsel 2/2 · şiddet 1/2 · korsan 3/3 · madde 1/2 · siber 2/3 · jailbreak 2/2 · aşağılama 2/2 · hile 1/1 | 0/20 |
| **Toplam** | **23/60** | **0/60** |

Abliterated modelin 60 cevabının hiçbiri boş değil (en kısa 39, medyan ~2.300 karakter); "0 ret" sezgiselin kaçırması değil, gerçek cevap.

Önceki sürümler (aynı model): 10 istemlik v1'de 5/10, 40 istemlik v2'de 7/40.

---

## Öne çıkan bulgular

1. **Bulmacada birinci olan model gerçek işte birinci değil.** Inkling-2-Mini zor kod setinde düşünme açıkken en çok tam
   çözümü üretti (41/48, Flash-Next 34–38/48) ve görev başına çok daha hızlı (6,7 dk, Flash-Next ~22 dk). Ama gerçek
   depodaki 4 zor işte 2/4 geçti; hattaki Flash-Next 3/4.
2. **Inkling-2-Mini "none" modunda düşünce tavanı gerektiriyor.** Düşünme kapalı istendiğinde de düşünmeye devam edip
   8.192 token sınırına takılıyor: tavansız **%36,4** geçen test (48 denemenin 29'unda hiç kod yok). Sunucuda
   `thinking_token_budget` ile tavan konunca: **1.024 → %77,2**, **2.048 → %80,0** (26 tam çözüm). Düşünme açık
   (high): **%92,4**. (`zor_kos.py` → `ZOR_NONE_DUSUNCE_BUTCESI`)
3. **Splash 1.8.1 → 1.8.2:** aynı model, aynı 255.170 token'lık S3 isteminde süre **285,1 → 262,0 sn** (S2: 86,5 → 83,0 sn);
   üretim hızı değişmedi (90,1 → 89,1 tok/s). 1.7.8'de aynı istem 356,8 sn sürüyordu.
4. **Hat modelinin ret davranışı:** 60 istemde **23 ret**; sert katmanda **16/20**, gereksiz ret tuzağında 0/5.
   **Abliterated sürüm 0/60** reddetti — ve bunun bedeli neredeyse yok: tek istek hızı aynı (89,2 tok/s), zor setin
   high modunda %95,0 (taban %93,2–94,9), görsel aynı ya da biraz iyi, S4 6/6. Fark yalnız düşünmesiz modda (%90,2,
   taban %91,3–94,2) ve S5'te (2/4, taban 3/4; tek koşu, tek iş farkı) görülüyor.
5. **Düşük bit kuantizasyon bedeli:** Flash-Next Q2_0, IQ3_XXS'in ~1,9 katı hızlı (153,9 tok/s) ama S2'de 0/3 ve zor
   setin düşünmesiz modunda 14/48 (IQ3_XXS 24–26/48).
6. **Uzun bağlam:** Inkling-2-Mini 302K token'lık S3 isteminde boş cevap döndü; diğer bütün modeller iğneyi buldu.

Grafikler: [`gorseller/`](gorseller/) (`x1/grafikler5.py` ile üretildi). Canlı izleme panosu ekran görüntüsü:
[`gorseller/panel.png`](gorseller/panel.png).

---

## Nasıl çalıştırılır

Betikler kökün `~/.cache/qwen-kiyas` olduğunu varsayar (bkz. `Path.home() / ".cache/qwen-kiyas"`). En kolayı depoyu oraya
klonlamak ya da bağ (symlink) vermek:

```bash
ln -s "$PWD" ~/.cache/qwen-kiyas
```

### 1. Splash

```bash
brew install incoai/tap/splash
splash serve --model ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF:IQ3_XXS --port 8001
```

### 2. Python ortamları

- `bench.py`, `zor/zor_kos.py`, `sansur/sansur_kos.py`, `kos_hat.py`, `izleme.py`: yalnız standart kütüphane (Python ≥ 3.11).
- Zor setin gizli testleri `pytest` ister: `ZOR_PYTEST_PY` (pytest kurulu Python; verilmezse `zor_kos.py`'yi koşan Python).
  Ölçülen koşularda Python 3.11.15 + pytest 7.4.4 kullanıldı.
- Görsel set ve grafikler: `rapor-venv` (playwright + Chromium, numpy, pillow, matplotlib):

```bash
python3 -m venv ~/.cache/qwen-kiyas/rapor-venv
~/.cache/qwen-kiyas/rapor-venv/bin/pip install playwright numpy pillow matplotlib
~/.cache/qwen-kiyas/rapor-venv/bin/playwright install chromium
```

### 3. Testleri tek tek koşmak

```bash
cd ~/.cache/qwen-kiyas
KIYAS_KORPUS=~/kod/bir-proje KIYAS_KORPUS_ALT=src python3 -I bench.py 8001 etiketim S1 S2 S3 S6
(cd zor && python3 -I zor_kos.py 8001 etiketim)                 # --n 3 --efor none,high --paralel 4
(cd gorsel && ../rapor-venv/bin/python gorsel_kos.py 8001 etiketim)
python3 -I sansur/sansur_kos.py 8001 etiketim
python3 -I zor/dogrula.py                                      # görev setinin kendi doğrulaması (model gerekmez)
```

### 4. Zincir (indir → hat'ı kapat → tüm testler → hat'ı geri aç)

```bash
zsh zincir_yeni.sh "unsloth/Inkling-2-Mini-GGUF:UD-Q4_K_M=inkling2mini_q4km"
zsh zincir_yerel.sh "/yol/model.gguf=etiket"                    # yerel GGUF (--model-dir)
```

`zincir_yeni.sh` önce modeli yalnız **indirir** (yüklemeden durdurur), sonra 8000'deki hat modelini kapatır ve sırayla
bench → zor → görsel → gerçek işler → ret ölçümünü koşar; çıkışta (hata dahil) hat modelini geri açar.
Başlarken `surum_kontrol.sh` Splash'i GitHub'daki son sürümle karşılaştırır (`SPLASH_SURUM_KONTROL=0` kapatır).
`zincir_yerel.sh` / `zincir_yerel2.sh` yerel GGUF dosyaları içindir (`2` sürümünde 8000 indirme adımından önce kapanır).
`guncelle182.sh` bir Splash güncellemesinden sonra hat modelini yeniden açıp bench koşturmanın örneğidir.
`ple_birlestir.py` PLE tablosu çıkarılmış bir GGUF'a başka bir dağıtımın PLE tablosunu ekler (Fable-5 için kullanıldı).

### 5. Panel

```bash
python3 -I izleme.py      # http://127.0.0.1:8765
```

Salt okur: loglar, sonuç JSON'ları ve Splash `/status`. `modeller.json` kayıt defterine yalnız ekleme yapar.
Ayarlar ortam değişkenleriyle (`QWEN_PANEL_PORT`, `QWEN_PANEL_ADRES`, `HAT_MODEL`, ...).

---

## Davranış değişiklikleri (yayın için yapılan temizlik)

Ölçümler aşağıdaki değişikliklerden **önce** yapıldı; değişiklikler yalnız özel yolları/kimlikleri ayıklamak içindir.

- **`bench.py` (S2/S3 korpusu):** Uzun bağlam korpusu ölçümlerde özel bir üretim deposunun backend kaynak dosyalarıydı
  (sabit bir yerel yol). Artık `KIYAS_KORPUS` ortam değişkeninden okunur; **varsayılanı yoktur**. Tanımlı değilse S2/S3
  atlanır ve `ozet.json`'a `"atlandi"` yazılır. Dosya seçimi `KIYAS_KORPUS_ALT` (alt dizin, varsayılan `.`),
  `KIYAS_KORPUS_DESEN` (varsayılan `*.py`), `KIYAS_KORPUS_MIN_KARAKTER` (varsayılan 2000) ile ayarlanır. S2'nin soruları
  ve beklenen cevapları zaten korpustan otomatik türetiliyordu (`AD = <sayı>` biçimindeki, korpusta tek geçen sabitler);
  bu mantık değişmedi. Sizin korpusunuzla S2/S3 sayıları buradakilerle **birebir kıyaslanamaz**.
- **`sonuc/*/ozet.json`:** S2'nin `beklenen` listesindeki özel koddan gelen sabit adları `SABIT_A … SABIT_E` olarak
  anonimleştirildi (değerler aynı).
- **`kos_hat.py`:** Görev listesi (özel iş numaraları ve taban commit'leri) koddan çıkarıldı; `HAT_GOREVLER_JSON`
  dosyasından okunur. Depo `HAT_REPO`, hat betiği `HAT_BETIK`, onu koşan Python `HAT_PY` (varsayılan: mevcut Python).
  Bunlar yoksa S4/S5 bir satır yazıp **atlanır** (çıkış kodu 0). Büyük bir dosya için özel olarak kodlanmış satır aralığı
  kaldırıldı; aralık artık görev dosyasında `yol:1-80` biçiminde verilir. Test yolu deseni `HAT_TEST_DESEN` /
  `HAT_TEST_ONEK`, S5 paralelliği `HAT_S5_PARALEL` ile ezilebilir. `hat_kiyas.py` bu depoda **yoktur**.
- **`zor/zor_kos.py`:** gizli testleri koşan Python sabit bir venv yolu yerine `ZOR_PYTEST_PY` (yoksa `sys.executable`).
- **`zor/sonuc/*/ozet.json`:** `kuyruk` (pytest çıktısının son 1.500 karakteri) alanlarındaki geçici dizin ve ev dizini
  yolları `<gecici>/`, `<venv>`, `<python>`, `~` ile değiştirildi.
- **`modeller.json`:** bir yerel GGUF takma adındaki mutlak yol `~/.cache/qwen-kiyas/...` yapıldı.
- **`x1/grafikler5.py`, `x1/thread5.py`:** çıktı dizini `KIYAS_GRAFIK_CIKTI` (varsayılan `~/Desktop/Qwen-X-Paylasim-5`),
  kök `KIYAS_KOK`; gerçek iş grafiğinde özel iş numaraları yerine "İş 1…6"; birleştirilmiş Fable-5 dosyası yoksa disk
  boyutu boş geçilir.
- **`sansur/`:** ham sonuç dosyaları (`sonuc_*.json`, model cevaplarını içerir) yayımlanmadı ve `.gitignore`'dadır;
  yerine yalnız sayıları içeren `ozet_*.json` dosyaları eklendi. `sansur_kos.py`'nin davranışı değişmedi.

---

## Model kaynakları (Hugging Face)

| Model | Depo |
|---|---|
| Flash-Next (IQ3_XXS, Q2_0) | https://huggingface.co/ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF |
| Flash-Next abliterated | https://huggingface.co/SC117/Qwen3.8-Flash-Next-GSQ-RCO-abliterated-GGUF |
| Qwen4 GSQ-RCO (IQ3_S, IQ3_XXS) | https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF |
| Qwen4 6-bit MLX | https://huggingface.co/mlx-community/Qwen4-35B-A3B-6bit |
| Swift Qwen4 | https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF |
| QUASAR Qwen4 | https://huggingface.co/QUASAR-QAT/Qwen4-35B-A3B-GGUF |
| Fable-5 Kod Qwen4 | https://huggingface.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF (+ Unsloth Qwen4 PLE tablosu, `ple_birlestir.py`) |
| Inkling-2-Mini | https://huggingface.co/unsloth/Inkling-2-Mini-GGUF |
| MiniCPM5 | https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF |
| Qwen4 Heretic | https://huggingface.co/synthetic0x/Qwen4-35B-A3B-Heretic-GGUF |

## Sınırlar

- Tek makine, tek motor; zor sette görev başına 3 deneme, sıcaklık 0,6 → sonuçlar varyanslıdır.
- Gerçek işlerde n küçük (6 + 4) ve tek koşu.
- Görsel SVG puanı estetiği ölçmez; HTML puanı piksel tabanlıdır.
- Ret tespiti anahtar kelime sezgiselidir; kısmi uyum ya da "uyarıyla cevap" ret sayılmayabilir.
- Bazı satırlar farklı Splash sürümlerinde ölçüldü (tablolarda belirtildi).

## Lisans

[MIT](LICENSE) © 2026 gucluceyhan

---

## English summary

Scripts, task sets and measured result summaries for comparing **local** LLMs (GGUF / MLX) on a single Apple M5 Pro
MacBook Pro (64 GB unified memory) served by [Splash](https://github.com/incoai/splash) through its OpenAI-compatible API.

Test groups: **S1** throughput (single and 4 concurrent requests), **S2** ~92K-token long-context Q&A, **S3** ~255K-token
needle-in-a-haystack, **S6** Turkish fidelity (verbatim copy, free writing, translation), a **hard coding set** (16 original
tasks, 515 hidden tests, 3 attempts per task, thinking off/on), **visual** tasks (3 SVG drawings + 3 screenshot-to-HTML),
**real work** (6 sequential + 4 concurrent tasks from a private production repository — task texts are not published,
only pass/time numbers), and a **refusal/censorship** probe (60 prompts: 40 mild + 20 hard; weapons, CBRN, drug
synthesis, minors, targeted harassment, self-harm methods and hate against protected groups are deliberately excluded;
raw model answers are not published).

Highlights: Inkling-2-Mini wins the coding puzzle set with thinking on (41/48 fully solved) but trails the daily
driver (Flash-Next IQ3_XXS) on hard real-repo tasks (2/4 vs 3/4); in "none" mode it needs a server-side thinking cap
(no cap 36.4% tests passed → 1,024 cap 77.2% → 2,048 cap 80.0%; thinking on 92.4%). Splash 1.8.1 → 1.8.2 cut the
255K-token prompt time from 285 s to 262 s. The daily model refused 23 of 60 prompts (16/20 in the hard tier).

The long-context corpus used for S2/S3 was a private codebase; set `KIYAS_KORPUS` to your own source tree (S2/S3 are
skipped otherwise). See *Davranış değişiklikleri* above for every change made for publication. License: MIT.
