<p align="center"><img src="assets/pdf_tools_logo.png" width="80" alt=""></p>

<h1 align="center">Freedit PDF</h1>

<p align="center"><strong>Pisah, gabung, dan kompres PDF secara lokal di Windows 11 x64.</strong><br>
Split, merge, and compress PDFs offline on Windows. No account or document upload required.</p>

<p align="center">
  <a href="https://github.com/Fikriansyah000/freeditPDF/actions/workflows/ci.yml"><img alt="Status pengujian Windows" src="https://github.com/Fikriansyah000/freeditPDF/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  · <a href="LICENSE">Lisensi MIT</a>
  · <a href="docs/panduan-pengguna.md">Panduan</a>
  · <a href="PRIVACY.md">Privasi</a>
  · <a href="SECURITY.md">Keamanan</a>
</p>

> **Installer web sedang disiapkan.** Pantau [halaman unduhan resmi](https://freeditpdf-vercel.vercel.app/) untuk ketersediaannya. Artefak GitHub Actions adalah kandidat pengujian tanpa tanda tangan. Pengembang dapat [menjalankan dari kode sumber](#menjalankan-dari-kode-sumber).

![Pisah PDF dengan pratinjau laporan contoh. Pilihan 1–3 dan 5 menghasilkan satu PDF berisi empat halaman.](deploy/vercel/public/pisah.png)

## Apa yang bisa dilakukan?

| Fitur | Contoh penggunaan |
| --- | --- |
| **Pisah PDF** | Ambil halaman `1-3, 5` ke satu PDF, pisah tiap halaman dengan nama khusus, atau bagi per rentang maupun jumlah halaman. |
| **[Gabung PDF](deploy/vercel/public/gabung.png)** | Sisipkan lampiran dari dokumen lain lalu seret kartu pratinjau ke posisi yang diinginkan. |
| **[Kompres PDF](deploy/vercel/public/kompres.png)** | Pilih kualitas dan resolusi gambar. Bandingkan ukuran sebelum dan sesudah. Dokumen yang sudah optimal mungkin tidak mengecil. |

Tekan **Ctrl+O** untuk memilih dokumen. Hasil disimpan di folder pilihan Anda. Aplikasi menolak nama hasil yang sudah ada agar tidak menimpa berkas.

Buka kunci PDF yang membutuhkan kata sandi terlebih dahulu. Periksa kembali tanda tangan digital, formulir, dan bookmark setelah mengolah dokumen. Lihat [panduan lengkap beserta contoh hasil](docs/panduan-pengguna.md).

## Privasi dan bantuan

Dokumen diproses di komputer Anda. Kunjungan situs dan pemeriksaan pembaruan Windows menggunakan jaringan. Baca [kebijakan privasi](PRIVACY.md) dan [Code signing policy](docs/code-signing.md).

- [Laporkan bug atau usulkan fitur](https://github.com/Fikriansyah000/freeditPDF/issues/new/choose) dengan data contoh. Jangan unggah PDF pribadi.
- [Laporkan masalah keamanan secara privat](SECURITY.md) atau baca langkah saat Windows menampilkan peringatan.

## Menjalankan dari kode sumber

Gunakan Python 3.13 x64 di Windows. Dari salinan repo, jalankan `setup.bat` sekali, lalu buka `run.bat`. Pemasangan dependensi memerlukan internet. Alternatif melalui PowerShell dari folder proyek tersedia di bawah ini.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Pengembangan

[Pemeriksaan Windows](https://github.com/Fikriansyah000/freeditPDF/actions/workflows/ci.yml) mencakup isi dan urutan halaman hasil, antarmuka, penanganan kegagalan, serta simulasi distribusi. [Build kandidat MSIX](https://github.com/Fikriansyah000/freeditPDF/actions/workflows/build-web-msix.yml) berjalan terpisah.

[Hasil verifikasi Windows](docs/verifikasi-windows.md) · [Panduan kontribusi](CONTRIBUTING.md) · [Build dan CLI](docs/pengembangan.md) · [Pedoman perilaku](CODE_OF_CONDUCT.md)

## Lisensi

Kode dan ikon Freedit PDF menggunakan [lisensi MIT](LICENSE). Lihat [komponen dan lisensi pihak ketiga](THIRD_PARTY_NOTICES.md) untuk pustaka dan font di dalam paket Windows.
