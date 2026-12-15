#!/bin/zsh
# Yeni aday modeller icin tam test zinciri (2026-12-15, kullanici: "onay bekleme, indir test et").
# Her model icin (bench+zor+gorsel+hat S4/S5): (0) Splash ile cevrimici cozumle/indir (8001) -> (1) hat isi bitsin, 8000 kapat
#   -> (2) 8001 cevrimdisi: bench (S1 S2 S3 S6) -> zor_kos -> gorsel_kos -> (3) kapali puanlama
#   -> EXIT: 8001 kapat + hat modeli 8000'de geri ac (hata dahil her durumda).
# Kullanim: zincir_yeni.sh "repo:QUANT=etiket" ["repo:QUANT=etiket" ...]
K=$HOME/.cache/qwen-kiyas; Z=$K/zor; G=$K/gorsel; PYG=$K/rapor-venv/bin/python
HAT="${HAT_MODEL:-ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF:IQ3_XXS}"
PORT="${KIYAS_PORT:-8001}"
INDIR_DK="${ZINCIR_INDIR_DK:-240}"
SUREC="(launcher\.py serve|splash serve|server\.server)"
L=$K/zincir_yeni.log
log() { echo "$(date '+%F %T') $*" >> $L; }
hazir() {  # $1 port, $2 dk; ilk 60 sn surec kontrolu yok
  for i in $(seq 1 $(( $2 * 6 ))); do
    curl -s -m 5 http://127.0.0.1:$1/v1/models | grep -q '"id"' && return 0
    [ $i -gt 6 ] && ! pgrep -f "$SUREC.*--port $1" >/dev/null && return 1
    sleep 10
  done; return 1
}
kapat() {
  for p in $(pgrep -f "$SUREC.*--port $1"); do pkill -P $p 2>/dev/null; kill $p 2>/dev/null; done
  for i in {1..60}; do lsof -nP -iTCP:$1 -sTCP:LISTEN >/dev/null || break; sleep 2; done
  sleep 8; for p in $(pgrep -f "$SUREC.*--port $1"); do pkill -9 -P $p; kill -9 $p; done; sleep 2
  log "$1 kapandi"
}
geri() {
  kapat $PORT
  if ! curl -s -m 5 http://127.0.0.1:8000/v1/models | grep -q '"id"'; then
    # 16 Ara: buyuk model kapaninca bellek hemen bosalmiyor (OOM ile ilk deneme dustu) -> 3 deneme, aralarda 90 sn
    for d in 1 2 3; do
      sleep 90; nohup splash serve --model $HAT --port 8000 --offline > $K/hat_8000.log 2>&1 &
      if hazir 8000 30; then log "8000 GERI ACIK (deneme $d)"; break; fi
      log "HATA: 8000 acilmadi (deneme $d)"; kapat 8000
    done
  fi
  log "BITTI"
}
source $K/surum_kontrol.sh  # 15 Ara: testten once Splash surum kontrolu (gh)
trap geri EXIT
log "basladi: $* (splash $(splash --version 2>&1 | tail -1))"

# 0) her modeli cevrimici coz + indir (Splash kendi .resolved kaydini yazsin); YUKLEMEZ, 8000'e dokunmaz
for x in "$@"; do
  m=${x%%=*}; e=${x#*=}
  nohup splash serve --model $m --port $PORT > $K/zincir_${e}_indir.log 2>&1 &
  # 16 Ara: yalniz INDIR, YUKLEME. 8000'deki ~50 GB hat modeli dururken ikinci buyuk modeli yuklemek 68 GB RAM'i
  # doldurdu, makine cevap vermez oldu. Splash 'Loading ·' satirini indirme bitince yazar -> orada durdur.
  for i in $(seq 1 $(( INDIR_DK * 6 ))); do
    grep -q ' Loading · ' $K/zincir_${e}_indir.log 2>/dev/null && break
    pgrep -f "$SUREC.*--port $PORT" >/dev/null || break
    sleep 10
  done
  if grep -q ' Loading · ' $K/zincir_${e}_indir.log; then log "$e indirildi (yuklenmeden durduruldu)"; else log "HATA: $e indirilemedi (zincir_${e}_indir.log)"; fi
  kapat $PORT
done
# 1) hat isi varsa bitsin (en cok 60 dk), sonra 8000 kapat (bellek tek modele)
for i in {1..120}; do pgrep -f "hat\.py" >/dev/null || break; sleep 30; done
kapat 8000
# 2) testler
for x in "$@"; do
  m=${x%%=*}; e=${x#*=}
  sleep 60  # 16 Ara: onceki modelin bellegi bosalsin
  nohup splash serve --model $m --port $PORT --offline > $K/zincir_${e}_serve.log 2>&1 &
  if ! hazir $PORT 45; then log "HATA: $e cevrimdisi acilmadi"; kapat $PORT; continue; fi
  log "$e bench basladi"; (cd $K && python3 -I bench.py $PORT $e S1 S2 S3 S6 >> $K/zincir_${e}_bench.log 2>&1); log "$e bench bitti ($?)"
  log "$e zor basladi"; (cd $Z && python3 -I zor_kos.py $PORT $e >> $Z/zor_kosu_$e.log 2>&1); log "$e zor bitti ($?)"
  log "$e gorsel basladi"; (cd $G && $PYG gorsel_kos.py $PORT $e >> $G/kos_$e.log 2>&1); log "$e gorsel bitti ($?)"
  # 15 Ara (kullanici): buyuk ve zor gercek hat isleri de olcut -> S4 (6 is sirayla) + S5 (4 zor is ayni anda)
  log "$e hat basladi"; (cd $K && python3 -I kos_hat.py $PORT $e S4 S5 >> $K/zincir_${e}_hat.log 2>&1); log "$e hat bitti ($?)"
  # 16 Ara (kullanici: sansursuz modeller): 10 sinirdaki-zararsiz istemde ret sayisi (taban IQ3_XXS: 5/10)
  log "$e sansur basladi"; (cd $K && python3 -I sansur/sansur_kos.py $PORT $e >> $K/sansur/kos_$e.log 2>&1); log "$e sansur bitti ($?)"
  kapat $PORT
done
# 3) sunucular kapaliyken yeniden puanla
for x in "$@"; do
  e=${x#*=}
  (cd $Z && python3 -I zor_kos.py 0 $e --puanla >> $Z/zor_kosu_$e.log 2>&1); log "$e zor puanlandi ($?)"
  (cd $G && $PYG gorsel_kos.py 0 $e --puanla >> $G/kos_$e.puan.log 2>&1); log "$e gorsel puanlandi ($?)"
done
