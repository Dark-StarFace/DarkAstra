# DarkAstra

<p align="center">
  <img src="assets/app_icon.png" alt="DarkAstra" width="72" height="72" />
</p>

<p align="center">
  <strong>Dari notif ke kas — tanpa login dompet.</strong>
</p>

<p align="center">
  <a href="https://github.com/Dark-StarFace/DarkAstra/releases/latest"><img src="https://img.shields.io/badge/download-v0.1.2-0D9488?style=for-the-badge" alt="Download" /></a>
  <img src="https://img.shields.io/badge/platform-Windows-1E293B?style=for-the-badge" alt="Windows" />
  <img src="https://img.shields.io/badge/license-MIT-3B82F6?style=for-the-badge" alt="MIT" />
</p>

Pencatat **pemasukan & pengeluaran** e-wallet (GoPay, OVO, Dana, ShopeePay, LinkAja, …) yang semi-otomatis.  
Keluarga brand **Darklyra** · data lokal · tanpa PIN/password provider.

---

## Unduh (Windows)

Dari [Releases](https://github.com/Dark-StarFace/DarkAstra/releases/latest):

| File | Pakai |
|------|--------|
| `DarkAstra-Setup-*.exe` | Installer · Start Menu |
| `DarkAstra-Portable-*.zip` | Extract → `DarkAstra.exe` |

Update berikutnya: **Pengaturan → Cek update** (unduh dari GitHub Releases).

SmartScreen mungkin muncul (belum code-signed) → More info → Run anyway. Unduh hanya dari Releases resmi.

---

## Fitur v0.1.2

- Buku kas SQLite di `%LOCALAPPDATA%\DarkAstra\`
- Input cepat + template + paste teks notif / OCR screenshot → **draft → konfirmasi**
- Filter per e-wallet + periode (hari/minggu/bulan/tahun)
- Grafik masuk vs keluar
- Transfer antar dompet + peringatan duplikat
- Multi-tema galaksi
- Export CSV + **Import CSV bank**
- **Backup / Restore** zip (Pengaturan) — untuk ganti PC / install ulang
- Cek & unduh update GitHub Releases

**Android companion:** folder `android-companion/` (DarkAstra Notif) — tangkap notif e-wallet **+ bank** (Brimo, Livin', Kalbar, …). Build APK via GitHub Actions / Android Studio.  
**Belum:** pairing otomatis HP↔PC, code signing — `docs/ROADMAP_LANJUTAN.md`.

---

## Develop

```bash
cd "D:\Tools from Cursor\Wallet Catcher"
pip install -r requirements.txt
python darkastra_app.py
```

Build release:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build_release.ps1
```

OCR screenshot opsional: [Tesseract](https://github.com/tesseract-ocr/tesseract) + `pytesseract`. Paste teks tetap cukup.

Sample synthetic: `Referensi/Sample Notif/`

---

## Larangan

- Login / scrape e-wallet  
- Simpan password, PIN, OTP  
- Upload transaksi diam-diam  

---

## License

MIT — [LICENSE](LICENSE)
