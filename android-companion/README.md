# DarkAstra Notif (Android Companion)

App kecil di HP untuk **menangkap notifikasi e-wallet & bank mobile** → draft lokal.  
Tidak minta login/PIN bank. Pairing otomatis ke PC menyusul; v0.1: **Salin → paste di DarkAstra Windows**.

## Apa yang ditangkap?

| Jenis | Contoh |
|---|---|
| E-wallet | GoPay/Gojek, OVO, DANA, ShopeePay, LinkAja |
| Bank | **BRImo**, **Livin' Mandiri**, BCA mobile/myBCA, BNI Mobile, Jenius, Jago, SeaBank, OCTO, Blu |
| Daerah | **Bank Kalbar Mobile**, dll. (bisa ditambah package) |

Hanya package di allowlist. OTP murni (tanpa nominal Rp) di-skip.

## Install & tes di HP

1. Install APK (dari GitHub Actions artifact / Release companion, atau build lokal).
2. Buka **DarkAstra Notif** → **Buka pengaturan akses notifikasi** → aktifkan.
3. Lakukan transaksi / tunggu notif bank/e-wallet.
4. Draft muncul di list → **Salin → PC** → paste di DarkAstra Windows (halaman Tambah).

Android 8+ (API 26).

## Build lokal (Android Studio)

1. Install [Android Studio](https://developer.android.com/studio)
2. Open folder `android-companion/`
3. Build → Build APK(s) / Run di HP (USB debugging)

```bash
cd android-companion
./gradlew assembleDebug
# APK: app/build/outputs/apk/debug/app-debug.apk
```

## Privasi

- Data draft hanya di HP (SharedPreferences)
- Tidak upload ke server
- Tidak menyimpan password/OTP bank
