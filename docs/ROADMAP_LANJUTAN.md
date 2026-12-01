# Roadmap lanjutan — DarkAstra

## Sudah (v0.1.2)

- Backup / Restore zip (`Pengaturan`) — data tidak hilang saat update; pulih setelah install ulang
- Import CSV bank generik (`Laporan → Import CSV bank`)

## Android baca notif otomatis

**Status:** belum dikode — perlu project Android terpisah.

Rencana aman (tanpa login e-wallet):

1. App companion kecil dengan izin `BIND_NOTIFICATION_LISTENER_SERVICE`
2. Allowlist package: GoPay, OVO, Dana, ShopeePay, LinkAja, …
3. Tangkap teks notif → draft lokal di HP **atau** kirim ke PC lewat LAN/QR pairing
4. PC/HP tetap **human confirm** sebelum masuk buku kas

Stack usulan: Kotlin + minimal UI; protokol sederhana (JSON over TLS lokal / QR token sekali pakai).  
iOS: praktis tidak bisa setara (sistem batasi notification access).

Dokumen spek detail: buat `docs/android_companion.md` saat mulai sprint Android.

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
