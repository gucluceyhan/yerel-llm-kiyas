# Görsel kıyas (SVG çizim + ekran görüntüsünden HTML)

Yerel modellerin görsel çıktı kıyası. `zor/zor_kos.py` ile aynı istek düzeni (OpenAI uyumlu `/v1/chat/completions`,
`reasoning_effort` none|high, high'da `thinking_token_budget` 20480, temperature 0.6 / top_p 0.95 / top_k 20).
Tüm betikler `../rapor-venv/bin/python` ile koşar (playwright + Chromium headless, numpy, pillow bu venv'de).

## Görevler (`gorevler/`)
| id | tür | konu |
|---|---|---|
| 01_svg_galata_marti | svg | Galata Kulesi önünde simit taşıyan martı |
| 02_svg_kapadokya_balon | svg | Kapadokya'da gün doğumu ve balonlar |
| 03_svg_cay_tavla | svg | Tavla tahtası ve buharı tüten çay bardağı |
| 04_html_giris_formu | html | Giriş formu kartı |
| 05_html_fiyat_tablosu | html | 3 kolonlu fiyat tablosu |
| 06_html_pano_karti | html | Koyu temalı haftalık üretim pano kartı |

SVG: `gorev.md` + `meta.json` (`beklenen_ogeler`: zorunlu `id` ya da `class` + `en_az`).
HTML: `hedef.html` → `hedef.png` (1280x800; `hedef_uret.py` üretir), görsel istemle birlikte `image_url` (base64 PNG) olarak gider.

## Kullanım
```bash
cd ~/.cache/qwen-kiyas/gorsel
../rapor-venv/bin/python hedef_uret.py                       # hedef.png'leri (yeniden) üret
../rapor-venv/bin/python gorsel_kos.py <port> <etiket> [--n 3] [--efor none,high] [--paralel 2]
../rapor-venv/bin/python gorsel_kos.py <port> <etiket> --puanla   # model çağırmadan yanit.md'lerden yeniden puanla
../rapor-venv/bin/python izgara.py <etiket1> <etiket2> ... [--efor high] [--cikti DIZIN]
../rapor-venv/bin/python dogrula.py                          # puanlayıcı doğrulaması (model yok)
```
Sonuç: `sonuc/<etiket>/<gorev>/<efor>_<i>/{yanit.md, dusunce.md, cevap.svg|cevap.html, render.png, sonuc.json}` + `ozet.json`.
`sonuc.json` olan örnek atlanır (yarıda kalan koşu kaldığı yerden sürer). Izgara: `izgara/<gorev>.png` (1600x900),
her etiketin en yüksek puanlı örneği; html görevlerinde ilk hücre HEDEF.

## Puanlama (`ortak.py`)
Render ağa kapalıdır: `data:`/`about:`/`blob:` dışı her istek engellenir, `engellenen_istekler`'e yazılır.
Blok yoksa puan 0.

**SVG** = 0.15·xml + 0.10·viewbox + 0.45·öğe + 0.30·render
- xml: `ElementTree` ile ayrıştırılıyor ve kök `svg` mi
- viewbox: `0 0 800 600` mı
- öğe: her zorunlu öğe için — id: görünürse 1, var ama getBBox alanı 0 ise 0.5, yoksa 0; class: min(görünür sayısı / en_az, 1). Ortalama.
  Kontrol Chromium DOM'unda yapılır (HTML ayrıştırıcısı hoşgörülü: XML bozuk olsa da öğeler sayılabilir).
- render: 800x600 PNG; gri ton std ≥ `SVG_VARYANS_ESIK` (0.5) + baskın renk sayısı ≥ `SVG_RENK_ESIK` (0.5)

**HTML** = 0.4·ssim + 0.4·kenar + 0.2·renk − konsol cezası
- ssim: gri, `HTML_SSIM_GENISLIK`=128 px genişliğe küçültülmüş, 7x7 pencereli SSIM; yalnız dokulu pencereler
  (`var_a+var_b > SSIM_DOKU_ESIK`) ortalanır — düz zeminler boş sayfayı ödüllendirmesin diye
- kenar: gradyan büyüklüğünün 32 sütunluk ızgarada yoğunluğu, hedefle kosinüs benzerliği (boş sayfa → 0)
- renk: 64 px RGB küçültmede ortalama mutlak fark; `1 - MAE/64`
- ceza: konsol hatası (console.error + pageerror, engellenen istek dahil) başına 0.05, en çok 0.3

Tüm eşik/ağırlıklar env ile ezilebilir: `SVG_AGIRLIK="xml=..,viewbox=..,oge=..,render=.."`, `HTML_AGIRLIK="ssim=..,kenar=..,renk=.."`,
`SVG_VARYANS_ESIK`, `SVG_RENK_ESIK`, `SVG_RENK_PAY`, `HTML_KONSOL_CEZA`, `HTML_KONSOL_CEZA_AZAMI`, `HTML_SSIM_GENISLIK`,
`SSIM_PENCERE`, `SSIM_DOKU_ESIK`, `HTML_KENAR_IZGARA`, `HTML_RENK_GENISLIK`, `HTML_RENK_OLCEK`, `RENDER_ZAMAN_MS`,
`RENDER_BEKLE_MS`, `GORSEL_KOK`; istek: `GORSEL_AZAMI_NONE/HIGH`, `GORSEL_DUSUNCE_BUTCESI`, `GORSEL_TEMPERATURE/TOP_P/TOP_K`,
`GORSEL_ISTEK_ZAMAN_SN`; ızgara: `IZGARA_*`.

## Bilinen sınırlar
- SVG puanı **estetiği ölçmez**: kurallara uyan çirkin çizim tam puan alabilir. Görsel kalite ızgarada gözle değerlendirilir.
- Boş ama geçerli `<svg viewBox="0 0 800 600">` 0.25 alır (xml+viewbox); XML'i bozuk ama içerikli bir çizimden yüksek olabilir.
- `<defs>` içindeki şablona `<use>` ile gönderme yapılan öğeler getBBox ile görünür sayılmayabilir (id şablonda ise).
- HTML benzerliği piksel tabanlıdır: yerleşim kayması ve font farkı SSIM'i hızla düşürür; ilgisiz yerleşimli bir sayfa boş
  sayfaya yakın puan alır (~0.2 açık temalı görevlerde, renk bileşeninden). Puan sıralama içindir, mutlak "doğruluk" değildir.
- Render macOS sistem fontlarıyla yapılır; hedef.png de aynı makinede üretilmeli (başka makinede `hedef_uret.py` yeniden koşulmalı).
- Render'lar tek kilitle sıralı (Playwright sync API thread-güvenli değil); `--paralel` yalnız model isteklerini paralelleştirir.
