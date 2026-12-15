"""X paylasimi 5 metni: her tweet <= 280 karakter. Cikti: $KIYAS_GRAFIK_CIKTI/thread.txt (varsayilan ~/Desktop/Qwen-X-Paylasim-5)"""
import os
import re
from pathlib import Path
T = [
("1_kapak.png",
"Bu gece yerelde 4 yeni model denedim: kod, çizim, HTML, gerçek repo işi.\n\nInkling-2-Mini zor kod bulmacasında birinci: 41/48 tam çözüm, her gün kullandığım Flash-Next 34.\nAma gerçek repo işlerinde geride: zor 4 işte 2/4, Flash-Next 3/4.\n\nBulmaca puanı yetmiyor. Ayrıntılar ↓"),
("2_zor_test.png",
"Zor kod testi: 16 özgün görev, 515 gizli test, 3 deneme.\n\nDüşünme açık, tam çözüm /48:\nInkling-2-Mini 41\nFlash-Next 34\nSwift 30\nQUASAR 26\nFable-5 22\n\nInkling hızlı da: görev başına 6.7 dk, Flash-Next 22.7 dk."),
("3_inkling_duzeltme.png",
"Ama Inkling 'düşünme kapalı'yı dinlemiyor: 48 denemenin 29'unda 8.192 token düşünüp hiç kod yazmadı (%36).\n\nSunucuda düşünce tavanı koyunca:\n1.024 token → %77\n2.048 token → %80, 26 tam çözüm\n\nYine de Flash-Next'in %94'ünün altında."),
("4_gercek_is.png",
"Asıl test: gerçek bir FastAPI projesinden 10 iş. Model kodu yazıyor, ruff + pytest geçmezse 3 tura kadar düzeltiyor.\n\n6 kolay iş: ikisi de 6/6, Inkling biraz hızlı.\n4 zor iş, aynı anda: Flash-Next 3/4 (1.066 sn), Inkling 2/4 (1.846 sn)."),
("5_svg_vitrin.png",
"Biraz da görsel: metinden SVG çizim. Galata önünde simitli martı, Kapadokya balonları, çay ve tavla.\n\n5 model de istenen öğelerin hepsini çizdi (puan 1.00). Farkı süre ve üslup yapıyor: Fable-5 0.4–1.5 dk, Flash-Next ~10 dk.\n\nHangisi daha güzel? Siz söyleyin."),
("6_html_vitrin.png",
"Ekran görüntüsünden HTML+CSS: model görseli okuyup sayfayı yeniden yazıyor.\n\nOrtalama benzerlik (0–1): Flash-Next 0.83, Swift 0.81, QUASAR 0.76, Inkling 0.75.\nSüre: Swift 0.6 dk, Flash-Next 3.8 dk.\n\nFable-5 görüntü girdisi almıyor, o yüzden yok."),
("7_hiz_baglam.png",
"Hız, tek istek / 4 paralel toplam (tok/s):\nQUASAR 170 / 392\nSwift 150 / 360\nFable-5 145 / 358\nInkling 88 / 168\nFlash-Next 75 / 76\n\nUzun bağlam: ~300K token istemde Inkling boş döndü, diğerleri iğneyi buldu."),
("8_karne.png",
"Tüm sayılar tek tabloda: Apple M5 Pro, 64 GB birleşik bellek, tamamen yerel.\n\nMiniCPM5 test edilemedi: motor mimarisini henüz tanımıyor.\nFable-5 GGUF'unda bir tablo eksikti, başka bir dağıtımdan birleştirip çalıştırdım."),
(None,
"Modeller (Hugging Face):\nFlash-Next: hf.co/ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF\nInkling-2-Mini: hf.co/unsloth/Inkling-2-Mini-GGUF\nSwift: hf.co/ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF\nQUASAR: hf.co/QUASAR-QAT/Qwen4-35B-A3B-GGUF\nFable-5: hf.co/banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF"),
(None,
"Sonuç: günlük kod modelim Flash-Next olarak kalıyor.\n\nDers: tek dosyalık bulmaca ≠ büyük bağlamlı gerçek iş. Bundan sonra her aday gerçek repo işleriyle de ölçülüyor.\n\nSınırlar: tek makine, 3 deneme, zor gerçek işte n=4.\n\n#YerelLLM #LocalLLM"),
]
out = []
for i, (img, t) in enumerate(T, 1):
    n = len(re.sub(r'hf\.co/\S+', 'x' * 23, t)); assert n <= 280, (i, n)
    out.append(f"[{i}/{len(T)}] ({n} karakter) · görsel: {img or 'yok'}\n{t}\n")
p = Path(os.environ.get("KIYAS_GRAFIK_CIKTI", str(Path.home() / "Desktop/Qwen-X-Paylasim-5"))) / "thread.txt"
p.write_text("\n".join(out)); print("\n".join(out))
