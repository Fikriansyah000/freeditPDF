# Code signing policy

**Status per 13 Desember 2026.** Freedit PDF sudah mengajukan permohonan ke SignPath Foundation. Belum ada konfirmasi persetujuan atau identitas penerbit produksi untuk unduhan web. Kandidat GitHub Actions berstatus tanpa tanda tangan. Tombol unduh web tetap ditutup selama persiapan.

## Penanggung jawab

| Peran | Pengelola | Tugas |
| --- | --- | --- |
| Penulis (*author*) | [Fikriansyah000](https://github.com/Fikriansyah000) | Memelihara kode, workflow dan konfigurasi paket. |
| Peninjau (*reviewer*) | [Fikriansyah000](https://github.com/Fikriansyah000) | Meninjau kontribusi eksternal, perubahan dependensi, skrip build dan hasil tes. |
| Penyetuju (*approver*) | [Fikriansyah000](https://github.com/Fikriansyah000) | Mencocokkan sumber, artefak dan hasil verifikasi sebelum menyetujui setiap permintaan tanda tangan secara manual. |

Proyek dikelola satu orang yang merangkap ketiga peran. Pemeriksaan otomatis membantu pengelola menilai perubahan. Untuk penandatanganan melalui Foundation, setiap anggota dengan akses terkait harus menggunakan autentikasi multifaktor di GitHub dan SignPath. Periksa statusnya sebelum mengaktifkan penandatanganan. Jangan menyertakan bukti yang memuat kode pemulihan atau rahasia akun di repo.

## Ketentuan rilis web

1. Gunakan sumber yang sudah ditinjau dan lulus [pemeriksaan Windows](../.github/workflows/ci.yml). Bangun MSIX x64 melalui [workflow kandidat](../.github/workflows/build-web-msix.yml). Jangan menyerahkan paket lokal dari pihak lain untuk ditandatangani.
2. Cocokkan nama produk, commit, ID build, versi, dependensi, lisensi dan penerbit dengan konfigurasi yang disetujui. Verifikasi asal artefak dari workflow yang menghasilkan file tersebut. Kunci privat tidak boleh masuk ke repo.
3. Untuk setiap rilis, pengelola harus memberikan persetujuan manual. Periksa kembali tanda tangan, stempel waktu dan identitas penerbit setelah paket ditandatangani. Hitung SHA-256 dari paket akhir dan publikasikan bersama catatan rilis.
4. Uji pemasangan dan pembaruan sebelum membuka unduhan umum. Pengguna memasang melalui alamat tetap di [situs resmi](https://freeditpdf-vercel.vercel.app/). Jika identitas atau hasil pemeriksaan tidak cocok, hentikan publikasi dan ikuti [prosedur keamanan](../SECURITY.md).

Kanal Microsoft Store menggunakan identitas dan mekanisme distribusi Store. Status pengajuan Store terpisah dari permohonan SignPath. Penerbit resmi untuk distribusi web akan dicantumkan setelah diverifikasi. Atribusi kepada penyedia akan mengikuti [ketentuan SignPath Foundation](https://signpath.org/terms) ketika layanannya digunakan.

## Privacy policy

Pengolahan dokumen dilakukan secara lokal. [Kebijakan privasi](../PRIVACY.md) menjelaskan penyimpanan, koneksi pembaruan Windows dan layanan pihak ketiga.
