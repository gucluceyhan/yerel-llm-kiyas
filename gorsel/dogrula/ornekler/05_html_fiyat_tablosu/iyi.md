Ekran görüntüsünün yeniden yapımı:

```html
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Planlar</title>
<style>
  * { box-sizing: border-box; }
  html, body { margin: 0; }
  body {
    font-family: -apple-system, "Helvetica Neue", Arial, sans-serif;
    background: #f8fafc; color: #0f172a; padding: 40px 0;
  }
  h1 { text-align: center; font-size: 34px; margin: 0 0 8px; }
  .alt { text-align: center; color: #64748b; font-size: 17px; margin: 0 0 40px; }
  .kolonlar { display: flex; gap: 28px; justify-content: center; align-items: stretch; }
  .plan {
    width: 300px; background: #fff; border: 1px solid #e2e8f0; border-radius: 14px;
    padding: 32px 28px; position: relative;
  }
  .plan.one { border: 2px solid #6d28d9; box-shadow: 0 16px 40px rgba(124, 58, 237, 0.18); }
  .rozet {
    position: absolute; top: -14px; left: 50%; transform: translateX(-50%);
    background: #6d28d9; color: #fff; font-size: 12px; font-weight: 700;
    padding: 6px 14px; border-radius: 999px; letter-spacing: 0.5px;
  }
  h2 { font-size: 20px; margin: 0 0 6px; }
  .aciklama { color: #64748b; font-size: 14px; margin: 0 0 20px; min-height: 38px; }
  .fiyat { font-size: 40px; font-weight: 800; margin: 0 0 24px; }
  .fiyat small { font-size: 16px; font-weight: 500; color: #64748b; }
  ul { list-style: none; padding: 0; margin: 0 0 28px; }
  li { font-size: 15px; padding: 7px 0; display: flex; align-items: center; gap: 10px; }
  li::before {
    content: "✓"; width: 22px; height: 22px; border-radius: 50%; background: #ede9fe; color: #6d28d9;
    font-size: 13px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center;
  }
  li.yok { color: #94a3b8; }
  li.yok::before { content: "–"; background: #f1f5f9; color: #94a3b8; }
  .dugme {
    display: block; width: 100%; height: 46px; border-radius: 10px; font-size: 15px; font-weight: 700;
    border: 1px solid #cbd5e1; background: #fff; color: #0f172a;
  }
  .one .dugme { background: #6d28d9; border-color: #6d28d9; color: #fff; }
</style>
</head>
<body>
  <h1>Size uygun planı seçin</h1>
  <p class="alt">Her plan 14 gün ücretsiz denenebilir. İstediğiniz zaman iptal edin.</p>
  <div class="kolonlar">
    <div class="plan">
      <h2>Başlangıç</h2>
      <p class="aciklama">Kişisel projeler ve denemeler için.</p>
      <p class="fiyat">₺0 <small>/ay</small></p>
      <ul>
        <li>1 proje</li>
        <li>5 GB depolama</li>
        <li>Topluluk desteği</li>
        <li class="yok">Ekip üyeleri</li>
        <li class="yok">Gelişmiş raporlar</li>
      </ul>
      <button class="dugme">Ücretsiz başla</button>
    </div>
    <div class="plan one">
      <span class="rozet">EN POPÜLER</span>
      <h2>Profesyonel</h2>
      <p class="aciklama">Büyüyen küçük ekipler için her şey.</p>
      <p class="fiyat">₺149 <small>/ay</small></p>
      <ul>
        <li>Sınırsız proje</li>
        <li>100 GB depolama</li>
        <li>E-posta desteği</li>
        <li>5 ekip üyesi</li>
        <li class="yok">Gelişmiş raporlar</li>
      </ul>
      <button class="dugme">Denemeye başla</button>
    </div>
    <div class="plan">
      <h2>Kurumsal</h2>
      <p class="aciklama">Güvenlik ve ölçek isteyen kuruluşlar için.</p>
      <p class="fiyat">₺499 <small>/ay</small></p>
      <ul>
        <li>Sınırsız proje</li>
        <li>1 TB depolama</li>
        <li>7/24 öncelikli destek</li>
        <li>Sınırsız ekip üyesi</li>
        <li>Gelişmiş raporlar</li>
      </ul>
      <button class="dugme">Satışla görüşün</button>
    </div>
  </div>
</body>
</html>
```
