# Görev: Tavla tahtası yanında buharı tüten ince belli çay bardağı (SVG)

Ahşap bir masanın üzerinde açık duran bir tavla tahtasını ve yanında, tabağının üstünde buharı tüten ince belli bir Türk çay bardağını çizen **tek bir SVG** dosyası yaz. Sahne yukarıdan ya da hafif açılı bakılmış olabilir; sıcak, kahvehane havası versin.

## Zorunlu kurallar

- Kök öğe: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600">` (800x600).
- Geçerli XML olmalı.
- Dış kaynak YOK: resim, web fontu, harici URL, `<image>` kullanma.
- Aşağıdaki öğeler bu **id / class adlarıyla** bulunmalı ve görünür olmalı (otomatik kontrol edilir):
  - `id="masa"`: ahşap masa yüzeyi
  - `<g id="tavla">`: tavla tahtası (çerçeve + iki yarı)
  - tavla haneleri: **24** üçgen hane, her biri `class="hane"` (iki renk dönüşümlü)
  - pullar: en az **10** pul, her biri `class="pul"` (iki renk)
  - zarlar: en az **2** zar, her biri `class="zar"` (noktalarıyla)
  - `<g id="cay-bardagi">`: ince belli çay bardağı
  - `id="cay"`: bardağın içindeki koyu kırmızı-kehribar çay
  - `id="tabak"`: bardağın altındaki küçük tabak
  - `id="buhar"`: bardaktan yükselen buhar (kıvrımlı yollar)

## Çıktı biçimi

Yanıtının sonunda SVG dosyasının TAM içeriğini tek bir ```svg kod bloğu içinde ver.
