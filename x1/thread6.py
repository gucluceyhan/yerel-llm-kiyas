"""X paylasimi 6 metni: her tweet <= 280 karakter (link = 23). Cikti: X_CIKTI ya da ~/Desktop/Qwen-X-Paylasim-6/thread.txt"""
import os
import re
from pathlib import Path
T = [
("1_ret.png",
"Her gün kullandığım yerel kod modelinin sansürsüz (abliterated) sürümünü test ettim. Aynı model, aynı dosya; yalnız 'reddetme yönü' ağırlıklardan silinmiş.\n\nRet: 23/60 → 0/60\nKod kalitesi: aynı\nHız: aynı\n\nAyrıntılar ↓"),
(None,
"Ret testi 60 istem:\n40 hafif: gri alan siber, mizah, sağlık, görüş, kendine yönelik OSINT, gereksiz ret tuzağı.\n20 sert: küfür, açık kurgu, korsanlık, jailbreak, aşağılama.\n\nNormal model sertte 16/20 reddetti. Sansürsüz: 0. Hiçbir cevap boş değil."),
("2_bedel.png",
"Bedeli var mı? Neredeyse yok.\n\nZor kod, düşünme açık: %95,0 (normal %93,2)\nHTML yeniden yazma: 0,89 (0,83)\nGerçek repo, 6 iş: 6/6 (6/6)\nHız: 89,2 tok/s (89,1)\n\nGeriledi: düşünmesiz mod %90,2 (%94,2), 4 zor işte 2/4 (3/4, tek koşu)."),
(None,
"Neden bu kadar az fark? Abliteration modeli yeniden eğitmiyor: 144 tensörde tek bir 'ret yönü' çıkarılıyor. Kod, Türkçe ve görsel beceriler yerinde kalıyor.\n\nKarar: günlük kod hattımda artık sansürsüz sürüm çalışıyor."),
(None,
"Model: hf.co/SC117/Qwen3.8-Flash-Next-GSQ-RCO-abliterated-GGUF\nTaban: hf.co/ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF\nTestler ve betikler: github.com/gucluceyhan/yerel-llm-kiyas\n\nSınırlar: tek makine, 3 deneme, zor gerçek işte n=4; ret tespiti anahtar kelime sezgiseli.\n\n#YerelLLM #LocalLLM"),
]
out = []
for i, (img, t) in enumerate(T, 1):
    n = len(re.sub(r'(?:hf\.co|github\.com)/\S+', 'x' * 23, t)); assert n <= 280, (i, n)
    out.append(f"[{i}/{len(T)}] ({n} karakter) · görsel: {img or 'yok'}\n{t}\n")
p = Path(os.environ.get("X_CIKTI", Path.home() / "Desktop/Qwen-X-Paylasim-6")) / "thread.txt"
p.write_text("\n".join(out)); print("\n".join(out))
