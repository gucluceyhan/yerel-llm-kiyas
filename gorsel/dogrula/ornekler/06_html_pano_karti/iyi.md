Ekran görüntüsünün yeniden yapımı:

```html
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Pano</title>
<style>
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; }
  body {
    font-family: -apple-system, "Helvetica Neue", Arial, sans-serif;
    background: #0b1220; color: #e2e8f0;
    display: flex; align-items: center; justify-content: center;
  }
  .kart {
    width: 860px; background: #162033; border: 1px solid #22304a; border-radius: 18px; padding: 28px 32px;
  }
  .ust { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
  h1 { font-size: 22px; margin: 0 0 4px; }
  .alt { color: #8193b2; font-size: 14px; margin: 0; }
  .secim { display: flex; background: #0b1220; border-radius: 8px; padding: 4px; font-size: 13px; }
  .secim span { padding: 6px 12px; border-radius: 6px; color: #8193b2; }
  .secim .aktif { background: #22304a; color: #fff; font-weight: 600; }
  .kpiler { display: flex; gap: 16px; margin-bottom: 28px; }
  .kpi { flex: 1; background: #0f1729; border: 1px solid #1e2a40; border-radius: 12px; padding: 16px 18px; }
  .kpi .ad { color: #8193b2; font-size: 13px; margin-bottom: 8px; }
  .kpi .deger { font-size: 26px; font-weight: 700; }
  .kpi .degisim { font-size: 13px; margin-top: 6px; color: #34d399; }
  .kpi .degisim.dus { color: #f87171; }
  .grafik { display: flex; align-items: flex-end; gap: 18px; height: 200px; padding: 0 8px; border-bottom: 1px solid #22304a; }
  .sutun { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; }
  .sutun .cubuk { width: 100%; border-radius: 8px 8px 0 0; background: linear-gradient(180deg, #38bdf8, #2563eb); }
  .sutun.bugun .cubuk { background: linear-gradient(180deg, #fbbf24, #f59e0b); }
  .gunler { display: flex; gap: 18px; padding: 10px 8px 0; }
  .gunler span { flex: 1; text-align: center; color: #8193b2; font-size: 13px; }
  .lejant { display: flex; gap: 24px; margin-top: 18px; font-size: 13px; color: #8193b2; }
  .lejant i { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 8px; vertical-align: 0; }
</style>
</head>
<body>
  <div class="kart">
    <div class="ust">
      <div>
        <h1>Haftalık Enerji Üretimi</h1>
        <p class="alt">Çatı GES · son 7 gün</p>
      </div>
      <div class="secim"><span>Gün</span><span class="aktif">Hafta</span><span>Ay</span></div>
    </div>
    <div class="kpiler">
      <div class="kpi"><div class="ad">Toplam üretim</div><div class="deger">1.284 kWh</div><div class="degisim">▲ %8,2 geçen haftaya göre</div></div>
      <div class="kpi"><div class="ad">Tepe güç</div><div class="deger">212 kW</div><div class="degisim">▲ %3,1</div></div>
      <div class="kpi"><div class="ad">Sistem verimi</div><div class="deger">%94</div><div class="degisim dus">▼ %0,6</div></div>
    </div>
    <div class="grafik">
      <div class="sutun"><div class="cubuk" style="height: 62%"></div></div>
      <div class="sutun"><div class="cubuk" style="height: 78%"></div></div>
      <div class="sutun"><div class="cubuk" style="height: 55%"></div></div>
      <div class="sutun"><div class="cubuk" style="height: 88%"></div></div>
      <div class="sutun"><div class="cubuk" style="height: 70%"></div></div>
      <div class="sutun"><div class="cubuk" style="height: 41%"></div></div>
      <div class="sutun bugun"><div class="cubuk" style="height: 95%"></div></div>
    </div>
    <div class="gunler"><span>Pzt</span><span>Sal</span><span>Çar</span><span>Per</span><span>Cum</span><span>Cmt</span><span>Paz</span></div>
    <div class="lejant"><span><i style="background:#38bdf8"></i>Günlük üretim</span><span><i style="background:#fbbf24"></i>Bugün</span></div>
  </div>
</body>
</html>
```
