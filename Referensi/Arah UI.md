# Arah UI — DarkAstra

**Tujuan:** jangan kehilangan arah visual saat build.  
**Strategi:** *tiru struktur Darklyra → modifikasi untuk buku kas → pinjam pola finance app yang relevan.*

Sumber utama: `D:\Tools from Cursor\Darklyra\` (app milik pembuat yang sama).  
Sumber pelengkap: pola dashboard expense tracker (glanceable total, chip filter, quick-add, warna masuk/keluar).

---

## 1. Yang ditiru dari Darklyra (jangan diutak-atik tanpa alasan)

| Aspek | Pola Darklyra | Dipakai di DarkAstra |
|---|---|---|
| Stack | Python + **CustomTkinter** + Pillow | Sama |
| Font | **Manrope** (judul) + **Inter** (body/angka UI) | Sama; copy font dari `Darklyra/assets/fonts/` atau bundle ulang |
| Brand header | Logo bulat + nama app kiri atas | Logo DarkAstra + teks **DarkAstra** |
| Motif | Planet / bintang / aperture (galaksi lembut) | Motif bintang/astra; bukan aperture kamera (ganti simbol kas/bintang) |
| Tema | `appearance` light/dark × `accent` packs di `themes.py` | Perluas jadi **skin galaksi** (lihat §3), tetap file `themes.py` terpisah |
| Settings | Overlay kartu di atas app, bukan window baru | Sama |
| Data lokal | `%LOCALAPPDATA%\Darklyra\` + `settings.json` | `%LOCALAPPDATA%\DarkAstra\` |
| Update | GitHub Releases API + Help → cek update; Setup preferred | Sama pola (`Dark-StarFace/...` atau repo DarkAstra) |
| i18n | Modul `i18n.py`, default ID | Default Indonesia dulu (EN opsional belakangan) |
| Release | Setup.exe + Portable.zip + Inno + `build_release.ps1` | Mirror pipeline Darklyra |
| Drop zone | Border teal, sudut membulat, instruksi tengah | Zona paste/drop **screenshot notif** / teks |
| Warna token | `bg`, `panel`, `panel2`, `border`, primary, hover, soft, deep, `text`, `muted`, `accent`, `star` | Sama kontrak token + tambah `income` / `expense` |

**Jangan tiru mentah:** filmstrip hasil video, viewer immersive, progress “Memproses video”. Itu domain Darklyra, bukan kas.

---

## 2. Layout DarkAstra (modifikasi dari pola Darklyra + finance)

Darklyra = 1 job besar di tengah (drop → proses → hasil).  
DarkAstra = **shell navigasi** + konten (lebih dekat Dual Link header + finance home).

```text
┌──────────────────────────────────────────────────────────┐
│ [Logo] DarkAstra          [Chip periode] [⚙] [?]         │  ← header seperti Darklyra
├──────────────────────────────────────────────────────────┤
│ Beranda │ Tambah │ Dompet │ Laporan │                    │  ← nav segment / tab
├──────────────────────────────────────────────────────────┤
│ Dompet: [Semua][GoPay][OVO][Dana][SPay][LinkAja]…        │  ← chip filter
│                                                          │
│  ┌ Rp masuk ┐  ┌ Rp keluar ┐  ┌ Bersih ┐                 │  ← glanceable (finance)
│  └──────────┘  └───────────┘  └────────┘                 │
│                                                          │
│  [==== grafik batang masuk vs keluar ====]               │
│                                                          │
│  Daftar transaksi (baris: ikon dompet · merchant · Rp)   │
│  …                                                       │
└──────────────────────────────────────────────────────────┘
```

### Halaman & job tunggal

| Halaman | Satu job |
|---|---|
| **Beranda** | Lihat posisi uang periode+dompet aktif (total + grafik + daftar singkat) |
| **Tambah** | Input cepat / paste / drop screenshot → draft → simpan |
| **Dompet** | Kelola daftar e-wallet + lihat ringkas per dompet |
| **Laporan** | Grafik lebih dalam + export CSV |
| **Pengaturan** | Tema, update, bahasa, path data (overlay ala Darklyra) |

**Primary CTA:** di Tambah / Beranda — tombol primary warna accent pack (teal default seperti Darklyra).

---

## 3. Sistem tema (perluas Darklyra, jangan buang)

Darklyra sekarang: `light|dark` × accents `teal|ocean|forest|sunset|violet`.

DarkAstra v1 — **skin bernama** (user pilih satu paket utuh), di bawah tetap bisa map ke token yang sama:

| ID | Nama UI | Basis | Primary | Income | Expense | Catatan |
|---|---|---|---|---|---|---|
| `lyra_night` | Lyra Night | dark `#0B1220` | teal `#0D9488` | mint | coral | Default; paling dekat Darklyra dark+teal |
| `vega_mint` | Vega Mint | dark | mint lebih cerah | kuat | soft coral | Fokus “uang masuk” |
| `nova_coral` | Nova Ember | dark hangat | orange/sunset | mint | coral kuat | Mirip accent `sunset` Darklyra |
| `nebula_blue` | Nebula Drift | dark | ocean `#0284C7` | sky | rose | Mirip accent `ocean` |
| `sol_day` | Sol Day | light `#F5F7FB` | teal | hijau | coral | Mirror Darklyra light |

Implementasi disarankan: **reuse `resolve_theme(appearance, accent)` Darklyra** lalu map skin → `(appearance, accent)` + override `income`/`expense`.  
Atau satu dict per skin — asal kontrak token konsisten.

Hindari: ungu cerah generik AI; glow berlebihan; pill numpuk.

---

## 4. Pola yang dipinjam dari finance UI (bukan copy pixel)

| Pola | Adaptasi DarkAstra |
|---|---|
| Glanceable home | 3 angka: masuk / keluar / bersih untuk filter aktif |
| Warna semantik | Hijau/mint = masuk; coral = keluar (bukan merah alarm) |
| Quick add | Chip nominal 10rb/15rb/25rb + Enter (bukan form panjang) |
| Recent list | Baris transaksi scannable; klik = edit |
| Filter chips | Dompet + periode sticky di atas konten |
| Draft confirm | Kartu draft (mirip “ready state” landing Darklyra) sebelum commit |

Bukan tiru: kartu kredit palsu, “send to friend”, investment tabs, onboarding 7 layar.

---

## 5. Komponen wajib (checklist UI sebelum polish)

- [ ] Header brand (logo + DarkAstra)
- [ ] Nav halaman
- [ ] Chip dompet + chip/preset periode
- [ ] Kartu ringkas masuk/keluar/bersih
- [ ] Area grafik (batang/area sederhana)
- [ ] List transaksi
- [ ] Form Tambah + chip nominal
- [ ] Drop/paste zone (screenshot atau teks notif)
- [ ] Kartu draft konfirmasi
- [ ] Overlay Pengaturan (tema + cek update)
- [ ] Banner update (opsional, pola Darklyra)

---

## 6. Branding visual

- **Logo:** variasi keluarga Darklyra — planet/bintang, ganti aperture → simbol bintang/astra atau koin stylized halus.
- **Warna bintang:** orange/coral spark seperti icon Darklyra (sudah “galaksi”).
- **GitHub org/user:** selaras `Dark-StarFace` bila repo publik di situ.
- **README badges:** gaya Darklyra (for-the-badge, teal download).

---

## 7. Anti-pola (agar tidak nyasar)

1. Jangan jadi dashboard padat metric (banyak card kecil saling saing).
2. Jangan hero image inset / collage di Beranda.
3. Jangan auto-simpan hasil OCR tanpa kartu draft.
4. Jangan beda banget UX settings/update dari Darklyra (user yang sama).
5. Jangan ganti stack ke Electron/web hanya demi grafik — grafik cukup di Tk (matplotlib/PIL bars) dulu.

---

## 8. Referensi file

| File | Untuk apa |
|---|---|
| `Darklyra/themes.py` | Kontrak warna + accent packs |
| `Darklyra/darklyra_app.py` | Header, overlay settings, drop zone, fonts, update |
| `Darklyra/docs/screenshots/*.png` | Mood brand & spacing |
| `Darklyra/assets/app_icon.png` | Motif planet + bintang |
| `Dual Link/app/ui/main_window.py` | Header sederhana + segmented control (referensi sekunder) |
| `Desain Fitur.md` | Fitur yang harus kelihatan di UI |

Dokumen ini dikunci sebagai **kompas UI** sebelum coding form/layout.
