#!/bin/zsh
K=$HOME/.cache/qwen-kiyas; HAT="${HAT_MODEL:-ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF:IQ3_XXS}"
for i in {1..120}; do pgrep -f "hat\.py" >/dev/null || break; sleep 30; done  # hat isi bitsin
SUREC="(launcher\.py serve|splash serve|server\.server)"
log() { echo "$(date '+%F %T') $*" >> $K/guncelle182.log; }
hazir() { for i in $(seq 1 $(( $2 * 6 ))); do curl -s -m 5 http://127.0.0.1:$1/v1/models | grep -q '"id"' && return 0; sleep 10; done; return 1; }
for p in $(pgrep -f "$SUREC.*--port 8000"); do pkill -P $p; kill $p; done; sleep 15
for p in $(pgrep -f "$SUREC.*--port 8000"); do pkill -9 -P $p; kill -9 $p; done
log "8000 kapandi, $(splash --version)"
nohup splash serve --model $HAT --port 8000 --offline > $K/iq3_8000_v182.log 2>&1 &
hazir 8000 30 || { log "HATA: 8000 acilmadi"; exit 1; }
log "8000 acik"
cd $K; python3 -I bench.py 8000 splash182_iq3 S1 S2 S3 S6 >> $K/guncelle182_bench.log 2>&1; log "BITTI bench ($?)"
