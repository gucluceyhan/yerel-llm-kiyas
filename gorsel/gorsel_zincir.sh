#!/bin/zsh
# Swift zor kosusu bitince gorsel seti iki modele kostur: Flash-Next (8000, hattaki) -> Swift (8001) -> izgara.
# Sonda 8000'de hat modeli acik kalir. Calistiran: 2026-12-14 gece.
G=$HOME/.cache/qwen-kiyas/gorsel; PY=$HOME/.cache/qwen-kiyas/rapor-venv/bin/python
SWIFT="${SWIFT_MODEL:-ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF:IQ3_S}"; HAT="${HAT_MODEL:-ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF:IQ3_XXS}"
SUREC="(launcher\.py serve|splash serve|server\.server)"
log() { echo "$(date '+%F %T') $*" >> $G/gorsel_zincir.log; }
hazir() { for i in $(seq 1 $(( $2 * 6 ))); do curl -s -m 5 http://127.0.0.1:$1/v1/models | grep -q '"id"' && return 0; sleep 10; done; return 1; }
kapat() { for p in $(pgrep -f "$SUREC.*--port $1"); do pkill -P $p; kill $p; done; sleep 15; for p in $(pgrep -f "$SUREC.*--port $1"); do pkill -9 -P $p; kill -9 $p; done; log "$1 kapandi"; }
geri() { kapat 8001; hazir 8000 1 || { nohup splash serve --model $HAT --port 8000 --offline > $G/hat_8000.log 2>&1 &; hazir 8000 30 && log "8000 GERI ACIK"; }; log "BITTI"; }
trap geri EXIT
cd $G; log "bekliyor (swift zor)"
A=zor_flash; while pgrep -f "${A}_180" >/dev/null; do sleep 60; done
hazir 8000 30 || { log "HATA: 8000 hazir degil"; exit 1; }
log "flash basladi"; $PY gorsel_kos.py 8000 flash_iq3xxs >> $G/kos_flash.log 2>&1; log "flash bitti ($?)"
kapat 8000
nohup splash serve --model $SWIFT --port 8001 --offline > $G/serve_swift.log 2>&1 &
hazir 8001 45 || { log "HATA: swift acilmadi"; exit 1; }
log "swift basladi"; $PY gorsel_kos.py 8001 swift_iq3s >> $G/kos_swift.log 2>&1; log "swift bitti ($?)"
kapat 8001
for e in flash_iq3xxs swift_iq3s; do $PY gorsel_kos.py 0 $e --puanla >> $G/kos_$e.puan.log 2>&1; done
for ef in none high; do $PY izgara.py flash_iq3xxs swift_iq3s --efor $ef >> $G/izgara.log 2>&1; done
log "izgara uretildi"
