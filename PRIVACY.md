# Privasi di Freedit PDF

Berlaku untuk kode desktop dan situs Freedit PDF yang diperiksa pada 13 Desember 2026. Pengelola proyek adalah [Fikriansyah000](https://github.com/Fikriansyah000).

## Apa yang terjadi pada PDF saya?

Anda memilih file yang ingin diproses dan folder hasilnya. Aplikasi membaca isi PDF untuk menampilkan pratinjau, menyusun halaman dan mengolah gambar langsung di komputer Anda. Dokumen bisa berisi data pribadi. Aplikasi tidak memerlukan akun, tidak menyertakan layanan analitik, dan tidak mengunggah PDF ke server pengelola.

- Pratinjau dan gambar mini disimpan di memori selama digunakan.
- [Proses penyimpanan](core/pdf_ops.py) membuat berkas atau folder sementara berawalan `.fredit-` di folder tujuan. Saat proses selesai atau gagal secara normal, aplikasi membersihkan sisa sementara. Gangguan listrik atau penghentian paksa dapat meninggalkan salinan sementara. Setelah aplikasi ditutup, periksa lokasinya sebelum menghapus sisa tersebut.
- Dokumen sumber dan hasil berada di penyimpanan pilihan Anda. Anda menentukan berapa lama menyimpannya. Mencopot aplikasi tidak menghapus hasil di folder dokumen Anda. Jika Anda memilih folder jaringan atau folder tersinkron, penyedia layanan tersebut dapat menyalin berkas sesuai pengaturannya.
- Kompresi atau pemisahan halaman tidak menjamin penghapusan metadata, anotasi atau informasi lain di dalam PDF. Periksa hasil sebelum membagikan dokumen.

## Kapan koneksi internet digunakan?

**Aplikasi desktop.** Operasi PDF lokal dapat dilakukan secara offline. Pemasangan dari sumber memerlukan unduhan dependensi jika belum tersedia di komputer. Untuk kanal web, Windows App Installer memeriksa pembaruan saat aplikasi dibuka sesuai konfigurasi installer. Versi dari Microsoft Store mengikuti pengaturan Store. Pemeriksaan pembaruan tidak memerlukan isi PDF.

**Situs unduhan.** Saat membuka situs, peramban meminta halaman, aset dan konfigurasi rilis dari Vercel. Jika kanal unduhan aktif, peramban juga memeriksa ketersediaan installer dan paket. Permintaan web dapat menyertakan alamat IP, waktu, URL dan informasi peramban. Situs ini tidak menyediakan unggahan dokumen. Lihat [privasi Vercel](https://vercel.com/legal/privacy-policy) dan [privasi Microsoft](https://privacy.microsoft.com/privacystatement).

**Bantuan.** Pesan kesalahan atau keluaran terminal dapat memuat nama dan lokasi dokumen. Aplikasi tidak mengirim log secara otomatis. Hapus informasi pribadi sebelum membagikan laporan. Issue di GitHub bersifat publik. Untuk masalah keamanan, ikuti [panduan pelaporan privat](SECURITY.md). Data yang Anda kirim ke GitHub mengikuti [kebijakan privasi GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).

Ajukan pertanyaan umum atau permintaan terkait data yang pernah Anda bagikan melalui [dukungan proyek](https://github.com/Fikriansyah000/freeditPDF/issues/new/choose). Cukup sebutkan jenis permintaan tanpa menyertakan data pribadi. Jika perlu berkomunikasi secara pribadi, minta kanal kontak terlebih dahulu.
