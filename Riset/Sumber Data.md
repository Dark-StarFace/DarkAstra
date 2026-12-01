# Sumber data semi-auto

## Yang tidak kita kejar

- OAuth/API resmi GoPay, OVO, Dana, ShopeePay untuk consumer budget app → umumnya **tidak tersedia** publik.
- Login + scrape → ToS, keamanan, rapuh.

## Sumber yang boleh

### 1. Screenshot notifikasi / bukti (MVP)

- User sudah lihat transaksi di HP → screenshot → ke PC.
- Atau share ke WhatsApp diri sendiri / folder sync.
- Parser regex Indo untuk `Rp\s?[\d\.]+`

### 2. Clipboard teks

- User copy teks notif → paste → parse tanpa OCR (lebih akurat kalau teks murni).

### 3. CSV / mutasi bank (Fase 3)

- Export dari mobile banking / internet banking.
- Mapping kolom beda-beda per bank → butuh profil parser.

### 4. Email bukti (Fase 3–4)

- Forward ke folder / export `.eml`.
- Jangan minta password Gmail di app; pakai file atau IMAP opt-in hati-hati nanti.

### 5. Android Notification Listener (Fase 4)

- App Android kecil dengan izin `BIND_NOTIFICATION_LISTENER_SERVICE`.
- Baca postingan notif dari package e-wallet (allowlist).
- Simpan lokal di HP atau kirim ke PC lewat LAN/QR pairing **tanpa** kasih password e-wallet.
- iOS: praktis tidak bisa setara.

## Akurasi

Selalu **human confirm**. Target MVP: nominal ketemu ≥80% di sample buatan; merchant boleh kasar.
