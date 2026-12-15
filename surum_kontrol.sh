# 15 Ara (kullanici): testlere baslamadan once Splash surumunu GitHub'daki son surumle karsilastir; eskiyse guncelle.
# Zincir betikleri bunu `source` eder; `log` fonksiyonu tanimli olmali. Kapatmak: SPLASH_SURUM_KONTROL=0
SPLASH_DEPO="${SPLASH_DEPO:-incoai/splash}"
surum_kontrol() {
  [ "${SPLASH_SURUM_KONTROL:-1}" = 1 ] || return 0
  local son kurulu
  son=$(gh release view -R "$SPLASH_DEPO" --json tagName -q .tagName 2>/dev/null)
  kurulu=$(splash --version 2>&1 | tail -1 | awk '{print $NF}')
  if [ -z "$son" ]; then log "SURUM: GitHub'a ulasilamadi, kurulu $kurulu ile devam"; return 0; fi
  if [ "$son" = "$kurulu" ]; then log "SURUM: Splash $kurulu guncel"; return 0; fi
  log "SURUM: Splash $kurulu -> $son guncelleniyor"
  # cleanup kapali: 8000'de calisan eski surumun dosyalari silinmesin
  if HOMEBREW_NO_INSTALL_CLEANUP=1 brew update >/dev/null 2>&1 && HOMEBREW_NO_INSTALL_CLEANUP=1 brew upgrade splash >/dev/null 2>&1; then
    log "SURUM: Splash $(splash --version 2>&1 | tail -1 | awk '{print $NF}') kuruldu"
  else
    log "HATA: SURUM: brew upgrade splash basarisiz, $kurulu ile devam"
  fi
}
surum_kontrol
