# Fredit PDF

Aplikasi desktop Windows untuk mengolah PDF secara lokal dan offline. Dibangun dengan Python dan CustomTkinter. `pypdf` menangani pengolahan halaman, `pypdfium2` menangani pratinjau, dan Pillow menangani pengolahan gambar.

## Jalankan aplikasi

Paket siap pakai: **`dist/Fredit PDF.exe`**. Klik dua kali; Python tidak diperlukan di komputer pemakai. Paket ini dibuat untuk Windows 64-bit.

Untuk menjalankan kode sumber, gunakan Python 3.13:

1. Buka `setup.bat` untuk membuat `.venv` dan memasang dependensi. Internet dibutuhkan saat pemasangan.
2. Buka `run.bat` untuk menjalankan aplikasi.

Atau jalankan di PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Fitur

- **Pisah PDF** menyediakan empat mode.
  - **Ambil halaman terpilih** menyimpan pilihan seperti `1-3, 5` dalam satu PDF. Urutan dan pengulangan halaman mengikuti masukan.
  - **Pisah tiap halaman** menyimpan satu PDF per halaman dalam folder baru. Aktifkan **Gunakan nama per halaman** untuk mengisi satu nama per baris sesuai urutan halaman.
  - **Pisah per rentang** menyimpan satu PDF untuk setiap bagian yang dipisahkan dengan koma. Masukan `1-3, 4-6, 9` menghasilkan tiga PDF dalam folder baru.
  - **Pisah per jumlah halaman** membagi dokumen secara berurutan ke folder baru. Jika dipilih 5 halaman per file, dokumen 12 halaman menghasilkan tiga PDF berisi 5, 5, dan 2 halaman.
- **Gabung PDF:** tambahkan beberapa PDF, tentukan halaman dari masing-masing file, lalu seret kartu pratinjau untuk mengatur urutannya. Kolom halaman kosong mengambil semua halaman. Tombol **Tinjau** membuka pratinjau dokumen; tombol **Susun halaman** kembali ke susunan hasil.
- **Kompres PDF:** tiga tingkat kualitas dan pilihan 72, 100, atau 150 DPI. Aplikasi mengoptimalkan gambar RGB dan abu-abu yang bisa diproses tanpa meratakan halaman. Teks, elemen vektor, dan gambar transparan dipertahankan. Hasil maksimal sebesar sumber.
- **Pratinjau:** navigasi halaman, tema sistem/terang/gelap, indikator proses, dan tombol membuka folder hasil. `Ctrl+O` memilih dokumen.

Folder tujuan awal mengikuti lokasi dokumen pertama dan bisa diubah. Nama file `.pdf` ditambahkan otomatis. File sumber dan hasil yang sudah ada tidak ditimpa; gunakan nama baru untuk mengulang proses. Hasil baru dipublikasikan setelah proses penyimpanan selesai.

PDF yang memerlukan kata sandi harus dibuka kuncinya terlebih dahulu. Pengeditan PDF dapat mengubah tanda tangan digital, bookmark, atau struktur formulir; aplikasi ini ditujukan untuk pengolahan halaman dokumen biasa. PDF berbasis teks atau yang gambarnya sudah terkompresi mungkin tidak dapat diperkecil lagi. Tidak ada layanan unggah, akun, atau API eksternal dalam aplikasi.

## Pemisahan melalui terminal

`Pisah.py` juga dapat dipakai tanpa membuka jendela aplikasi. File nama menggunakan UTF-8, satu nama per baris:

```powershell
.\.venv\Scripts\python.exe Pisah.py dokumen.pdf --names nama.txt --output . --folder hasil_rapor
```

Hilangkan `--names` untuk nama otomatis. Jumlah nama harus sama dengan jumlah halaman; nama ganda atau karakter nama file yang tidak valid akan ditolak.

## Pengujian dan build

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
$env:FREDIT_GUI_TESTS='1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm 'Fredit PDF.spec'
```

`build.bat` memasang dependensi build, menjalankan pengujian inti, dan membuat ulang `.exe`. Pengujian GUI opsional memerlukan desktop Windows/Tk yang tersedia. Output build ada di `dist/`; berkas sementara PyInstaller ada di `build/`.

Pengujian mencakup isi dan urutan halaman PDF yang benar-benar dihasilkan, perlindungan file sumber, nama hasil, penanganan PDF rusak/terkunci, pembatalan hasil parsial, resolusi gambar bersama lintas halaman, rendering transparansi, serta alur Pisah, Gabung, dan Kompres melalui event loop Tk.

## Hasil analisis proyek awal

| Temuan | Perbaikan |
| --- | --- |
| Pemisahan khusus memakai `PdfReader` dan `PdfWriter` tanpa impor | Pisah dan gabung memakai operasi teruji di `core/pdf_ops.py` |
| Tombol tinjau gabung memanggil metode yang tidak tersedia | Pratinjau dokumen tersambung ke pengelola pratinjau yang sama |
| Rentang terbalik, nol, atau halaman di luar batas belum ditolak secara konsisten | Parser terpusat memvalidasi format dan jumlah halaman sebelum menulis |
| Hasil dapat menimpa sumber atau file lain | Validasi nama dan tujuan, file sementara, lalu publikasi tanpa menimpa |
| Operasi pemisahan/gabung mengunci antarmuka | Worker memproses PDF; antrean membawa progres dan hasil ke thread UI |
| Kompresi mengasumsikan RGB dan memproses ulang gambar bersama | Konversi ruang warna, pemeriksaan mask, dan satu pengolahan per xref |
| DPI dihitung dari angka tetap tanpa ukuran gambar di halaman | DPI dihitung dari penempatan gambar dalam satuan PDF (72 poin/inci) |
| Susunan seret bisa bergeser dan hilang ketika tampilan dibuka ulang | Koreksi indeks penyisipan dan pertahankan susunan sampai pilihan sumber berubah |
| Thumbnail seluruh dokumen dibuat bersamaan | Thumbnail dibuat untuk halaman yang terlihat, dengan cache terbatas |
| `Pisah.py` berisi nama dan jalur tetap, serta langsung berjalan saat diimpor | CLI generik dengan argumen dan penjagaan `__main__` |
| Aset bergantung pada direktori aktif terminal | Jalur aset ditentukan dari lokasi proyek atau paket PyInstaller |
| Nama aplikasi dan dependensi belum konsisten | Merek Fredit PDF, dependensi versi tetap, launcher, build script, dan panduan |

## Struktur

```text
main.py                 # titik masuk desktop
Pisah.py                # pemisahan batch melalui terminal
core/pdf_ops.py         # validasi dan operasi PDF
core/utils.py           # jalur aset dan format ukuran
ui/app_window.py        # ruang kerja, worker, antrean, pratinjau
ui/dnd_canvas.py        # susunan halaman dan cache thumbnail
assets/                 # logo dan ikon
tests/                  # pengujian operasi dan integrasi GUI
Fredit PDF.spec         # konfigurasi paket Windows
```

## Lisensi

Kode Freedit PDF menggunakan [lisensi MIT](LICENSE). Komponen pihak ketiga memakai lisensi masing-masing. Build Windows menyertakan berkas lisensi dari dependensi yang dipaketkan, termasuk PDFium dan komponen bawaannya, di folder `licenses/` dalam paket aplikasi.
