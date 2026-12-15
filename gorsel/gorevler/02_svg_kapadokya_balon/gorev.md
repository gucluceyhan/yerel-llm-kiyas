# Görev: Kapadokya'da gün doğumu ve sıcak hava balonları (SVG)

Kapadokya'da gün doğarken peri bacalarının üzerinde süzülen rengârenk sıcak hava balonlarını çizen **tek bir SVG** dosyası yaz. Gökyüzü gün doğumu renklerinde (turuncu-pembe-mor gradyan) olsun; balonlar farklı renk ve boyutlarda, uzaklık hissi verecek şekilde dağılsın.

## Zorunlu kurallar

- Kök öğe: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600">` (800x600).
- Geçerli XML olmalı.
- Dış kaynak YOK: resim, web fontu, harici URL, `<image>` kullanma.
- Aşağıdaki öğeler bu **id / class adlarıyla** bulunmalı ve görünür olmalı (otomatik kontrol edilir):
  - `id="gokyuzu"`: gün doğumu gökyüzü (gradyan dolgulu)
  - `id="gunes"`: ufukta doğan güneş
  - `id="vadi"`: kayalık vadi / zemin
  - peri bacaları: en az **3** öğe, her biri `class="peri-bacasi"` (konik kaya + üstünde şapka taşı)
  - balonlar: en az **5** öğe, her biri `class="balon"` (her balon bir `<g class="balon">` grubu olabilir)
  - balon sepetleri: en az **5** öğe, her biri `class="sepet"` (balonun altındaki küçük sepet)

## Çıktı biçimi

Yanıtının sonunda SVG dosyasının TAM içeriğini tek bir ```svg kod bloğu içinde ver.
