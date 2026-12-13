# Hasil verifikasi Windows

Pengujian pada **13 Desember 2026** mencakup [kode sumber 30679df](https://github.com/Fikriansyah000/freeditPDF/tree/30679df9ad9a0da3d9013849e736d6353bf49e68) dari [PR #1](https://github.com/Fikriansyah000/freeditPDF/pull/1). Nomor `1.0.0.0` di bawah merujuk pada kandidat web tanpa tanda tangan.

| Lingkup | Hasil dan bukti |
| --- | --- |
| PR sebelum penggabungan | [Pemeriksaan Windows](https://github.com/Fikriansyah000/freeditPDF/actions/runs/49090086370) lulus pada runner Windows x64. |
| Kode yang masuk ke main | [Windows CI](https://github.com/Fikriansyah000/freeditPDF/actions/runs/49090317517) meluluskan 30 tes Python termasuk alur antarmuka, simulasi distribusi PowerShell, dan 15 skenario di peramban. |
| Paket kandidat | [Build MSIX](https://github.com/Fikriansyah000/freeditPDF/actions/runs/49090317548) menggunakan Python 3.13.5 x64 dan Windows SDK 10.0.26100.0. Pemeriksaan berkas wajib dan lisensi lulus. MakeAppx membuat paket `FreditPDF-unsigned-web-1.0.0.0-x64.msix`. |
| Situs publik | Halaman utama, konfigurasi rilis, skrip, CSS, ikon, gambar pratinjau dan tiga tangkapan layar dapat diakses tanpa login. Unduhan tetap ditutup. |

## Apa yang diuji?

- [Tes operasi PDF](../tests/test_pdf_ops.py) dan [tes desktop](../tests/test_app.py) memeriksa urutan halaman, pemisahan, penamaan, penggabungan, kompresi dan perlindungan saat pengguna menutup jendela di tengah proses.
- [Tes regresi](../tests/test_regression.py) memeriksa nama Unicode, pemisahan saat koneksi Python diblokir, penanganan gagal tulis dan pembersihan keluaran sementara.
- [Tes penyiapan rilis](../tests/test_distribution.ps1) menjalankan skrip pengemasan web pada berkas contoh. Tes memeriksa perpindahan versi, URL pembaruan, hash dan penolakan delapan kondisi bermasalah. Respons pemeriksaan tanda tangan Windows **disimulasikan**.
- [Tes peramban](../tests/test_download.html) menggunakan respons jaringan buatan untuk memeriksa kapan tombol unduh ditampilkan. Skenario mencakup paket hilang, versi berbeda, penerbit berbeda, tipe konten salah dan dua versi valid.

## Batas verifikasi

Hasil ini berlaku untuk commit di atas. Pengujian instalasi pada PC bersih, tanda tangan produksi dan pembaruan nyata melalui App Installer masih menunggu paket produksi yang sesuai. Tautan run dan artefak GitHub mengikuti masa retensi layanan.

Ikuti [panduan kontribusi](../CONTRIBUTING.md) untuk mengulang tes dan [panduan pengembangan](pengembangan.md) untuk membuat kandidat. Daftar hasil terbaru tersedia di [GitHub Actions](https://github.com/Fikriansyah000/freeditPDF/actions).
