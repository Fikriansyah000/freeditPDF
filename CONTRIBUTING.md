# Berkontribusi pada Freedit PDF

Baca [pedoman perilaku](CODE_OF_CONDUCT.md) dan periksa [issue yang sudah ada](https://github.com/Fikriansyah000/freeditPDF/issues). Untuk laporan keamanan, gunakan [jalur privat](SECURITY.md). Gunakan data sintetis, termasuk dalam tangkapan layar dan log.

## Mulai dari salinan baru

Gunakan CPython 3.13 x64 dengan Tcl/Tk di Windows 11. CI memakai Python 3.13.5. Dari root repo di PowerShell, jalankan perintah berikut.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe main.py
```

Tutup aplikasi, lalu jalankan pemeriksaan yang digunakan pada pull request. Tes GUI memerlukan desktop Windows. Tes web menggunakan Chrome atau Edge dengan profil sementara. Tes distribusi bekerja di direktori sementara dan menyimulasikan hasil pemeriksaan tanda tangan. Keduanya tidak memerlukan sertifikat pengembang.

```powershell
$env:FREDIT_GUI_TESTS = '1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File tests/test_distribution.ps1
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File tests/test-website.ps1
```

## Mengajukan perubahan

1. Buat cabang dari `main` terbaru. Jika tidak memiliki akses tulis, gunakan fork. Jaga setiap PR tetap fokus pada satu perubahan yang dapat ditinjau.
2. Tambahkan tes untuk perbaikan bug dan perilaku baru. Periksa hasil PDF, nama keluaran, dan keutuhan sumber. Untuk perubahan tampilan, lampirkan contoh yang tidak memuat data pribadi.
3. Jalankan pemeriksaan di atas dan `git diff --check`. Tinjau daftar berkas. Hindari PDF pengguna, EXE lokal, kunci dan sertifikat.
4. Buka PR ke `main`. Sertakan alasan, pengujian, keterbatasan dan dampak terhadap pengguna. Tunggu **Freedit Windows checks** lulus. Pengelola meninjau kontribusi eksternal, berkas workflow dan skrip pengemasan sebelum menggabungkan perubahan.

## Dependensi dan pengemasan

- Untuk pembaruan dependensi, gunakan lingkungan bersih. Periksa asal wheel, versi, lisensi, dan SHA-256. Kunci dependensi langsung beserta turunannya untuk CPython 3.13 Windows x64. Gunakan `python -m pip hash <berkas.whl>` untuk memeriksa hash kemudian uji pemasangan ulang. Ikuti [panduan pip](https://pip.pypa.io/en/stable/topics/secure-installs/).
- Tinjau PR pembaruan bulanan. Untuk GitHub Actions, cocokkan SHA penuh dengan rilis penyedia. Perubahan hak akses dan penerbit harus dijelaskan secara eksplisit.
- Lihat [panduan build](docs/pengembangan.md), [daftar komponen](THIRD_PARTY_NOTICES.md) dan [kebijakan penandatanganan](docs/code-signing.md). Jangan mengirimkan rahasia atau permintaan tanda tangan dari PR.
