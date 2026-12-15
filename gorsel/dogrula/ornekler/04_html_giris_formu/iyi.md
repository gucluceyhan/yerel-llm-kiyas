Ekran görüntüsünün yeniden yapımı:

```html
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Giriş</title>
<style>
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; }
  body {
    font-family: -apple-system, "Helvetica Neue", Arial, sans-serif;
    background: #eef1f5;
    display: flex; align-items: center; justify-content: center;
    color: #1f2933;
  }
  .kart {
    width: 400px; background: #fff; border-radius: 16px;
    box-shadow: 0 12px 32px rgba(31, 41, 51, 0.12);
    padding: 36px 32px 28px;
  }
  .simge {
    width: 56px; height: 56px; border-radius: 50%; margin: 0 auto 16px;
    background: #1d4ed8; display: flex; align-items: center; justify-content: center;
  }
  .simge span { width: 22px; height: 22px; border: 4px solid #fff; border-radius: 6px; }
  h1 { font-size: 24px; margin: 0 0 6px; text-align: center; }
  .alt { text-align: center; color: #616e7c; font-size: 15px; margin: 0 0 28px; }
  label { display: block; font-size: 14px; font-weight: 600; margin-bottom: 6px; }
  .girdi {
    width: 100%; height: 44px; border: 1px solid #cbd2d9; border-radius: 8px;
    padding: 0 14px; font-size: 15px; color: #9aa5b1; display: flex; align-items: center;
    margin-bottom: 18px;
  }
  .satir { display: flex; justify-content: space-between; align-items: center; font-size: 14px; margin-bottom: 24px; }
  .kutu { display: inline-block; width: 16px; height: 16px; border: 2px solid #1d4ed8; border-radius: 4px; vertical-align: -3px; margin-right: 8px; background: #1d4ed8; }
  a { color: #1d4ed8; text-decoration: none; font-weight: 600; }
  .dugme {
    width: 100%; height: 46px; border: 0; border-radius: 8px; background: #1d4ed8;
    color: #fff; font-size: 16px; font-weight: 600;
  }
  .ayrac { display: flex; align-items: center; gap: 12px; color: #9aa5b1; font-size: 13px; margin: 22px 0; }
  .ayrac::before, .ayrac::after { content: ""; flex: 1; height: 1px; background: #e4e7eb; }
  .alt-not { text-align: center; font-size: 14px; color: #616e7c; margin: 0; }
</style>
</head>
<body>
  <div class="kart">
    <div class="simge"><span></span></div>
    <h1>Hoş geldiniz</h1>
    <p class="alt">Devam etmek için hesabınıza giriş yapın</p>
    <label>E-posta adresi</label>
    <div class="girdi">ornek@alan.com</div>
    <label>Şifre</label>
    <div class="girdi">••••••••</div>
    <div class="satir">
      <span><span class="kutu"></span>Beni hatırla</span>
      <a href="#">Şifremi unuttum</a>
    </div>
    <button class="dugme">Giriş yap</button>
    <div class="ayrac">veya</div>
    <p class="alt-not">Hesabınız yok mu? <a href="#">Kayıt olun</a></p>
  </div>
</body>
</html>
```
