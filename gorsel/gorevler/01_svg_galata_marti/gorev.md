# Görev: Galata Kulesi önünde simit taşıyan martı (SVG)

İstanbul'da, Galata Kulesi'nin önünde gagasında bir simit taşıyarak uçan bir martıyı çizen **tek bir SVG** dosyası yaz. Neşeli, renkli, karikatürümsü bir sahne olsun; arka planda Haliç'in suyu görünsün.

## Zorunlu kurallar

- Kök öğe: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600">` (genişlik/yükseklik oranı 800x600).
- Geçerli XML olmalı (tüm etiketler kapanmış, `&` gibi karakterler kaçışlı).
- Dış kaynak YOK: resim, web fontu, harici URL, `<image>` kullanma. Yalnız SVG şekilleri, gradyanlar ve metin.
- Aşağıdaki öğeler bu **id / class adlarıyla** bulunmalı ve görünür olmalı (otomatik kontrol edilir):
  - `<rect id="gokyuzu">` ya da `id="gokyuzu"` olan bir öğe: gökyüzü arka planı
  - `id="deniz"`: Haliç'in suyu
  - `<g id="kule">`: Galata Kulesi'nin gövdesi (taş silindir görünümü)
  - `id="kulah"`: kulenin konik külahı (çatısı) — `kule` grubunun içinde de olabilir
  - kulenin pencereleri: en az **4** öğe, her biri `class="pencere"`
  - `<g id="marti">`: martının tamamı (gövde, kanatlar, gaga, göz)
  - `id="simit"`: martının gagasındaki simit (susamlı halka) — `marti` grubunun içinde de olabilir

## Çıktı biçimi

Yanıtının sonunda SVG dosyasının TAM içeriğini tek bir ```svg kod bloğu içinde ver.
