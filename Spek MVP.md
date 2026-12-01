# Spek v1 — DarkAstra (Windows)

Fokus: **lebih cepat dari input manual**, dengan filter dompet/periode + grafik ikut rilis pertama.

## Tujuan v1

User di Windows bisa:

1. Mencatat transaksi (nominal, masuk/keluar, dompet, kategori, catatan, tanggal).
2. Menambah lewat **clipboard teks** atau **screenshot OCR** → draft → konfirmasi.
3. Filter **per e-wallet** dan **periode** (hari / minggu / bulan / tahun / custom).
4. Melihat **grafik** pemasukan vs pengeluaran (mengikuti filter aktif).
5. Ganti **multi-tema galaksi**.
6. Export CSV.
7. (Ideal di spek packaging) cek **update in-app** dari GitHub Releases — boleh menyusul di akhir fase v1 jika packaging belum siap, tapi tetap target rilis publik pertama.

## Fitur wajib

### 1. Buku kas lokal

- Path: `%LOCALAPPDATA%\DarkAstra\`
- Entity: `amount`, `direction` (expense/income; transfer menyusul pelengkap), `wallet` (GoPay, OVO, Dana, ShopeePay, LinkAja, Cash, Bank, Other), `category`, `merchant`/`note`, `occurred_at`, `source` (`manual` | `ocr` | `clipboard`).
- SQLite.
- Edit & hapus transaksi.

### 2. Form manual cepat

- Chip nominal (10rb, 15rb, 25rb, custom).
- Default dompet terakhir.
- Enter untuk simpan.
- Template berulang minimal (makan, parkir, pulsa).

### 3. Alur tangkap notif (Windows)

1. Paste teks / drag-drop atau Ctrl+V gambar / “Pilih gambar”.
2. Parse teks langsung, atau OCR lokal lalu parse.
3. Heuristik: nominal `Rp`/`IDR`; keyword arah (`dibayar`, `terima`, `refund`, …); merchant kasar; tebak dompet dari kata GoPay/OVO/Dana/dll.
4. Kartu **draft** + field yakin vs ragu.
5. **Simpan** / **Buang** / edit dulu — tidak auto-nyimpan.

### 4. Filter & grafik

- Chip dompet + preset periode di Beranda/Laporan.
- Total masuk, total keluar, saldo bersih periode = hasil filter.
- Grafik: batang/area masuk vs keluar per bucket waktu; donut opsional per kategori atau per dompet (jika filter = Semua).

### 5. UI & tema

- Bahasa Indonesia; brand **DarkAstra** hero di Beranda.
- Halaman: Beranda, Tambah, Dompet, Laporan, Pengaturan.
- Tema v1: `lyra_night` (default), `vega_mint`, `nova_coral`, `nebula_blue`, `sol_day`.
- Stack usulan: Python + CustomTkinter + SQLite + Tesseract atau Windows OCR — pilih dengan alasan di README saat implementasi.

### 6. Export CSV

- Hormati filter aktif; bisa dibuka Excel.

## Non-fitur v1

- Login cloud / sync HP.
- Android notification listener.
- Import PDF/CSV bank penuh.
- Budget limit.
- Transfer antar dompet (pelengkap segera setelah v1).
- Multi-currency.

## Kriteria selesai

- [x] Tambah manual < 5 detik untuk “kopi 15rb GoPay”
- [x] Minimal 3 sample synthetic → draft nominal benar
- [x] Salah OCR tidak auto-nyimpan
- [x] Filter dompet + periode mengubah total, daftar, dan grafik
- [x] Minimal 2 tema bisa diganti dan persist
- [x] Data persist setelah tutup app
- [x] Export CSV kebuka di Excel
- [x] README: install dependency + cara jalanin (+ catatan update GitHub bila sudah di-wire)

## Sample tes

Simpan di `Referensi/Sample Notif/` (synthetic):

- “GoPay: Pembayaran Rp15.000 ke Kopi Kenangan”
- “Dana: Kamu menerima Rp100.000 dari Budi”
- “Transfer keluar Rp250.000”
