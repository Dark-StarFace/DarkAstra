# Rencana App — DarkAstra

## Nama

- **DarkAstra** (nama final)
- Folder workspace sementara: `Wallet Catcher`
- Brand line: keluarga **Darklyra** (Dark + galaksi)
- Alternatif yang ditolak/arsip: NotifKas, DarkVega, DarkNova, DompetCepat, …

## Persona

- User Indo yang sering bayar pakai GoPay / OVO / Dana / ShopeePay / LinkAja / transfer bank.
- Sudah coba Smart Budget → males input manual.
- Mau app lokal dulu (Windows), data di device sendiri.
- Suka UI bertema (bukan cuma gelap/terang polos).
- Spek bisa kentang; OCR jangan bikin laptop nangis.

## Janji produk

1. Tangkap bukti notif (clipboard / screenshot OCR) → draft nominal, arah, merchant, dompet, waktu.
2. User cek → Simpan (1–2 klik).
3. Buku kas: filter dompet + periode; grafik masuk/keluar ikut filter.
4. Input cepat + template berulang.
5. Multi-tema galaksi; update in-app dari GitHub Releases.

## Prinsip

1. **Local-first** — `%LOCALAPPDATA%\DarkAstra\`
2. **Tidak ada login e-wallet**
3. OCR lokal dulu; cloud OCR hanya opt-in
4. Selalu **konfirmasi manusia** sebelum masuk buku kas
5. Bahasa Indonesia UI
6. Offline-safe (termasuk cek update)

## Roadmap

| Fase | Isi | Sukses kalau |
|---|---|---|
| **0** | Dokumen + nama DarkAstra terkunci | Agent paham spek & larangan |
| **1–3 → v1** | Buku kas + input cepat + OCR/clipboard + filter dompet/periode + grafik + multi-tema + export CSV | Lebih cepat dari Smart Budget; grafik & filter jalan |
| **4** | Parser pola Indo + kategori auto + duplikat + transfer antar dompet | Draft lebih akurat |
| **5** | Packaging + GitHub Release + update in-app | Update tanpa unduh manual berulang |
| **6** | Android companion: notification listener | Dekat “auto” tanpa password |
| **7** | Budget, laporan PDF, widget, polish | Nice-to-have |

## Out of scope

- Aggregator open banking berizin resmi
- Investasi / saham / crypto tracker full
- Sharing akun pasangan cloud sync (boleh nanti; bukan v1)
- Dual Link / Game Disk Janitor (project terpisah)

## Hubungan dengan “full auto”

Full auto login provider = **tidak dikerjakan**.  
“Auto” di DarkAstra = menangkap bukti yang sudah muncul (screenshot, notif, email, file), lalu parse + konfirmasi.
