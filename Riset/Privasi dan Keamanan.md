# Privasi dan keamanan — Wallet Catcher

## Aturan wajib

1. **Jangan pernah** minta atau menyimpan password / PIN / OTP e-wallet atau bank.
2. Screenshot & teks transaksi diproses **lokal** di MVP.
3. Cloud OCR (Google Vision, dll.) hanya kalau user centang opt-in + peringatan “gambar dikirim ke pihak ketiga”.
4. Jangan upload telemetry isi transaksi.
5. Export/import eksplisit; tidak ada sync diam-diam.

## Data di disk

- DB + settings di `%LOCALAPPDATA%\DarkAstra\`
- Screenshot asli: default **jangan** disimpan selamanya; opsi “simpan bukti” opt-in.
- Log debug: jangan tulis nominal penuh di log yang mudah dishare (mask sebagian).

## Ancaman yang diingat

- Folder PC di-share / malware → enkripsi DB opsional belakangan (bukan MVP).
- OCR cloud bocor struk → makanya default lokal.
- User paste screenshot berisi data sensitif ke chat AI → edukasi di README: pakai sample synthetic saat debug dengan agent.
