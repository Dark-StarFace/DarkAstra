# Roadmap lanjutan — DarkAstra

## Sudah (v0.1.2)

- Backup / Restore zip (`Pengaturan`) — data tidak hilang saat update; pulih setelah install ulang
- Import CSV bank generik (`Laporan → Import CSV bank`)

## Android baca notif otomatis

**Status:** scaffold siap di `android-companion/` (DarkAstra Notif).

Sudah:
1. `NotificationListenerService` + allowlist e-wallet **dan bank mobile** (BRImo, Livin' Mandiri, BCA, BNI, Kalbar, …)
2. Draft lokal di HP + tombol **Salin → paste di DarkAstra PC**
3. Skip OTP murni (tanpa nominal Rp)
4. CI: `.github/workflows/android-companion.yml` → artifact APK

Belum: pairing LAN/QR otomatis ke PC (masih salin manual).  
iOS: tidak setara.

Lihat `android-companion/README.md`.

## Code signing (SmartScreen)

**Status:** belum — butuh sertifikat berbayar (OV/EV Code Signing).

Tanpa signing, Windows SmartScreen sering muncul di Setup pertama. Bukan malware; user: More info → Run anyway.

Kalau sudah punya sertifikat `.pfx`:

```powershell
# Contoh (sesuaikan path & password)
signtool sign /fd SHA256 /f "cert.pfx" /p "PASSWORD" /tr http://timestamp.digicert.com /td SHA256 `
  "release\DarkAstra-Setup-x.y.z.exe"
signtool sign /fd SHA256 /f "cert.pfx" /p "PASSWORD" /tr http://timestamp.digicert.com /td SHA256 `
  "dist\DarkAstra\DarkAstra.exe"
```

Lalu bungkus ulang Portable ZIP dari `dist\DarkAstra\` yang sudah di-sign.  
Integrasikan ke `scripts/build_release.ps1` setelah cert tersedia (env `DARKASTRA_PFX` / `DARKASTRA_PFX_PASSWORD`).

## Urutan saran

1. Pakai Backup rutin (Drive/USB)  
2. Uji Import CSV dari bank yang kamu pakai → koreksi mapping kalau perlu  
3. Sprint Android companion  
4. Beli/pasang code signing saat distribusi lebih luas  
