# Desain Fitur — DarkAstra

**Status:** desain terkunci · implementasi v0.1.0 runnable (`python darkastra_app.py`)  
**Nama final:** **DarkAstra** (keluarga Darklyra — `Dark` + galaksi)  
**Folder workspace:** `Wallet Catcher` (boleh rename belakangan)

**Keputusan terkunci:**
- Katalog lengkap: utama / pelengkap / nanti
- Baca/tangkap notif = inti produk
- Windows dulu → Android companion nanti
- Multi-tema galaksi (bukan cuma terang/gelap)
- Grafik masuk/keluar **ikut v1** bersama filter dompet + periode
- Update in-app via GitHub Releases
- Local-first; tanpa login e-wallet

---

## 1. Nama & brand

| Item | Nilai |
|---|---|
| Nama app | **DarkAstra** |
| Tagline usulan | “Dari notif ke kas — tanpa login dompet.” |
| Data lokal | `%LOCALAPPDATA%\DarkAstra\` |
| Artifact Release | `DarkAstra-Setup.exe` / `DarkAstra-portable.zip` |
| Relasi | Satu keluarga visual/nama dengan **Darklyra** |

---

## 2. Janji produk

Catat pemasukan & pengeluaran e-wallet **tanpa login provider**: tangkap bukti notifikasi → draft → konfirmasi → buku kas + grafik + filter per dompet/periode, data lokal, ganti tema galaksi, update lewat GitHub Releases.

---

## 3. “Baca notif” — cara kerja

| Lapisan | Cara | Peran |
|---|---|---|
| **A — Windows (v1)** | Clipboard teks + screenshot OCR + input cepat | App utama |
| **B — Android companion** | Notification listener allowlist e-wallet | Auto baca notif sungguhan |
| **C — Pendukung** | Import CSV / email file (nanti) | Sumber tambahan |

Selalu **human confirm**. Tidak pernah minta PIN/password/OTP.

```mermaid
flowchart LR
  subgraph sources [Sumber]
    NotifAndroid[Android_Notif]
    Screenshot[Screenshot_OCR]
    Clipboard[Clipboard_Teks]
    Manual[Input_Cepat]
    CSV[Import_CSV]
  end
  subgraph core [Inti]
    Parser[Parser_Draft]
    Confirm[Konfirmasi_User]
    Ledger[Buku_Kas_SQLite]
  end
  subgraph views [Tampilan]
    List[Daftar_Filter]
    Charts[Grafik]
    Wallets[Per_EWallet]
  end
  NotifAndroid --> Parser
  Screenshot --> Parser
  Clipboard --> Parser
  Manual --> Confirm
  CSV --> Parser
  Parser --> Confirm
  Confirm --> Ledger
  Ledger --> List
  Ledger --> Charts
  Ledger --> Wallets
```

---

## 4. Multi-tema galaksi (v1)

| ID | Nama | Nuansa |
|---|---|---|
| `lyra_night` | Lyra Night | Default — charcoal dalam, indigo gelap, aksen perak bintang |
| `vega_mint` | Vega Mint | Gelap + mint (nuansa pemasukan) |
| `nova_coral` | Nova Ember | Gelap hangat + coral/ember |
| `nebula_blue` | Nebula Drift | Biru kabut kosmos |
| `sol_day` | Sol Day | Terang siang; bukan putih polos |

Lintas tema: font **Manrope + Inter** (sama Darklyra); brand **DarkAstra** di header; UI Bahasa Indonesia.  
Kompas UI: [`Referensi/Arah UI.md`](Referensi/Arah%20UI.md) — tiru struktur Darklyra, modifikasi untuk buku kas.

Halaman: Beranda, Tambah, Dompet, Laporan, Pengaturan.

---

## 5. Katalog fitur

### A. Fitur utama (wajib v1 Windows)

| ID | Fitur |
|---|---|
| U1 | Buku kas lokal (SQLite) |
| U2 | Tangkap notif: clipboard + OCR screenshot → draft |
| U3 | Input cepat + template |
| U4 | Konfirmasi draft (tidak auto-simpan) |
| U5 | Pisah/filter per e-wallet (GoPay, OVO, Dana, ShopeePay, LinkAja, Cash, Bank, Other + custom) |
| U6 | Filter periode: hari / minggu / bulan / tahun / custom |
| U7 | **Grafik masuk vs keluar** (Beranda + Laporan; ikut filter aktif) |
| U8 | Update in-app (GitHub Releases) |
| U9 | Multi-tema galaksi (paket di atas) |
| U10 | Export CSV (hormati filter) |

### B. Pelengkap (setelah v1 stabil)

P1 Parser pola Indo · P2 Kategori auto · P3 Import CSV bank · P4 Deteksi duplikat · P5 Transfer antar dompet · P6 Backup/restore · P7 Pencarian · P8 Simpan bukti opt-in

### C. Nanti

N1 Android companion · N2 Budget limit · N3 Laporan PDF · N4 Email `.eml` · N5 Widget · N6 Enkripsi DB · N7 Cloud sync · N8 Multi-currency

### D. Larangan

Login/scrape e-wallet · simpan PIN/OTP · telemetry transaksi · sync diam-diam · open banking aggregator · crypto tracker penuh

---

## 6. Filter dompet + grafik (v1)

Chip: `Semua` | `GoPay` | `OVO` | `Dana` | `ShopeePay` | `LinkAja` | …  
+ periode: hari / minggu / bulan / tahun / custom  

Berlaku ke: **total, daftar, dan grafik**. Pilih Dana + bulan ini → hanya angka Dana bulan ini.

---

## 7. Model data (inti)

```text
Wallet / Category / Transaction / Settings / AppMeta
Transaction.direction: expense | income | transfer
Transaction.source: manual | ocr | clipboard | notif_android | csv
Settings.theme: lyra_night | vega_mint | nova_coral | nebula_blue | sol_day
```

Path DB: `%LOCALAPPDATA%\DarkAstra\`

---

## 8. Update in-app (GitHub)

Cek latest Release → banner jika `tag > local_version` → unduh asset → apply → restart.  
Channel `stable`; pre-release opt-in. Offline-safe (gagal cek ≠ app rusak).

---

## 9. Roadmap eksekusi

| Fase | Isi |
|---|---|
| **0** | Dokumen terkunci (sekarang) |
| **1** | Scaffold DarkAstra + buku kas + input cepat + filter dompet/periode |
| **2** | OCR/clipboard → draft + sample synthetic |
| **3** | Grafik v1 + export CSV + multi-tema |
| **4** | Parser Indo + duplikat + transfer antar dompet |
| **5** | Packaging + GitHub Release + update in-app |
| **6** | Android companion |
| **7** | Budget, PDF, polish |

Catatan: fase 1–3 digabung jadi **satu rilis v1** yang user-facing; urutan di atas hanya urutan bangun.

---

## 10. Siap eksekusi

Semua keputusan nama/tema/grafik/platform terkunci.  
Langkah berikutnya (setelah user bilang mulai): implementasi sesuai `Spek MVP.md` yang sudah diselaraskan ke DarkAstra v1.
