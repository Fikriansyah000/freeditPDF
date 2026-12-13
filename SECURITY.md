# Keamanan Freedit PDF

## Melaporkan masalah keamanan

Gunakan [Report a vulnerability](https://github.com/Fikriansyah000/freeditPDF/security/advisories/new) di GitHub untuk menghubungi pengelola secara privat. Masuk ke GitHub jika diminta. Jangan memublikasikan detail masalah keamanan di issue, komentar, atau pull request.

Sertakan versi aplikasi atau commit, versi Windows, sumber unduhan dan dampak yang diamati. Gunakan dokumen sintetis jika perlu menunjukkan gejala. Jangan sertakan PDF pribadi, token, kata sandi, kunci privat atau log mentah. Bila formulir privat tidak dapat diakses, [minta kontak privat](https://github.com/Fikriansyah000/freeditPDF/issues/new/choose) tanpa menjelaskan detail masalah.

Pengelola meninjau laporan, mengonfirmasi dampak dan mengoordinasikan perbaikan dengan pelapor melalui kanal privat. Waktu penanganan bergantung pada dampak dan kemampuan mereproduksi masalah. Untuk kendala penggunaan biasa, pilih [laporan bug](https://github.com/Fikriansyah000/freeditPDF/issues/new/choose).

## Versi yang ditangani

Selama prarilis web, perbaikan difokuskan pada kode terbaru di `main`. Kandidat CI, EXE lokal dan paket bertanda tangan uji hanya untuk verifikasi pengembangan. Setelah tersedia rilis stabil, gunakan versi terbaru dari kanal resmi Anda. Laporkan juga masalah lama yang masih terjadi pada versi terbaru.

## Jika Windows memperingatkan Anda

1. Hentikan pemasangan. Biarkan perlindungan Windows tetap aktif. Jangan memasang sertifikat uji atau menambahkan pengecualian untuk melanjutkan.
2. Catat sumber unduhan, versi, pesan persis serta nama deteksi jika ada. Jika file masih tersedia, catat SHA-256. Biarkan file yang dikarantina di tempatnya.
3. Kirim laporan privat setelah menghapus data pribadi. Peringatan reputasi dan deteksi antivirus membutuhkan pemeriksaan yang berbeda. Tanda tangan yang sah tidak menjamin paket bebas masalah.

Pengelola harus menghentikan distribusi paket yang terindikasi bermasalah selama pemeriksaan, menelusuri kode dan build, lalu menguji ulang perbaikannya. Lihat [kebijakan penandatanganan](docs/code-signing.md) dan [panduan Microsoft tentang SmartScreen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation).
