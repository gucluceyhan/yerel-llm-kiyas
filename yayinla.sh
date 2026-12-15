#!/bin/zsh
# Her test zincirinden sonra: ozetleri kopyala -> sizinti taramasi -> temizse commit + push.
cd "${0:A:h}" || exit 1
python3 -I yayinla.py || { echo "yayin DURDU (tarama/kopya hatasi)"; exit 2; }
git add -A
git diff --cached --quiet && { echo "degisiklik yok"; exit 0; }
git commit -q -m "${1:-Sonuçlar güncellendi ($(date '+%Y-%m-%d %H:%M'))}" && git push -q && echo "gonderildi"
