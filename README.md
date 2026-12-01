# DarkAstra

<p align="center">
  <img src="assets/app_icon.png" alt="DarkAstra" width="72" height="72" />
</p>

<p align="center">
  <strong>Dari notif ke kas — tanpa login dompet.</strong>
</p>

<p align="center">
  <a href="https://github.com/Dark-StarFace/DarkAstra/releases/latest"><img src="https://img.shields.io/badge/download-v0.1.1-0D9488?style=for-the-badge" alt="Download" /></a>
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
| `DarkAstra-Setup-0.1.1.exe` | Installer · Start Menu |
| `DarkAstra-Portable-0.1.1.zip` | Extract → `DarkAstra.exe` |

Update berikutnya: **Pengaturan → Cek update** (unduh dari GitHub Releases).

SmartScreen mungkin muncul (belum code-signed) → More info → Run anyway. Unduh hanya dari Releases resmi.

---

## Fitur v0.1.1

- Buku kas SQLite di `%LOCALAPPDATA%\DarkAstra\`
- Input cepat + template + paste teks notif / OCR screenshot → **draft → konfirmasi**
- Filter per e-wallet + periode (hari/minggu/bulan/tahun)
- Grafik masuk vs keluar
- **Transfer antar dompet** (tidak double-count)
- **Peringatan duplikat** sebelum simpan
- Multi-tema galaksi (Lyra Night, Vega Mint, Nova Ember, Nebula Drift, Sol Day)
- Export CSV
- Cek & unduh update GitHub Releases

**Belum:** Android notification listener, import CSV bank, code signing.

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
