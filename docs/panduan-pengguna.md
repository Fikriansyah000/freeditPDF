# Panduan Freedit PDF untuk Windows 11 x64

## Pemasangan dan pembaruan

**Unduhan web masih dalam persiapan.** Selama tombol unduh belum tersedia di [situs resmi](https://freeditpdf-vercel.vercel.app/), tidak ada installer web publik yang dapat kami rekomendasikan. Jangan mengambil EXE dari salinan repo atau artefak pengujian.

| Jika memasang lewat | Saat pemasangan | Cara memperbarui |
| --- | --- | --- |
| Situs resmi, setelah tersedia | Unduh `FreditPDF.appinstaller`, buka dengan App Installer dan cocokkan nama Freedit PDF serta penerbit dengan informasi rilis. Jika sesuai dan dipercaya Windows, pilih **Instal**. | Windows memeriksa alamat pembaruan saat aplikasi dibuka. Pastikan tersedia koneksi internet. Ikuti petunjuk Windows bila ditampilkan. Simpan pekerjaan sebelum menutup aplikasi. |
| Microsoft Store, jika tersedia | Pastikan halaman produk resmi sesuai dengan aplikasi dan penerbit. Gunakan tombol instalasi di Store. | Gunakan pembaruan otomatis atau periksa pembaruan di pustaka Microsoft Store. |

Pilih satu kanal agar tidak memasang dua salinan. EXE portabel lama tidak ikut diperbarui lewat App Installer. Rujuk [panduan App Installer](https://learn.microsoft.com/en-us/windows/msix/app-installer/app-installer-file-overview) dan [petunjuk keamanan](../SECURITY.md) jika muncul peringatan.

**Mengapa ada izin `runFullTrust`?** Freedit PDF adalah aplikasi desktop Windows yang dikemas sebagai MSIX. Aplikasi menjalankan program desktop dengan hak akun pengguna, membaca PDF, merender pratinjau, menulis hasil ke folder pilihan dan membuka folder itu di File Explorer. Izin ini lebih luas daripada pembatasan aplikasi dalam sandbox. Aplikasi tidak meminta hak administrator untuk mengolah PDF.

## Mengolah dokumen

Tekan **Ctrl+O** untuk memilih PDF. Tentukan nama hasil dan folder penyimpanan. Jika nama sudah dipakai, pilih nama baru. Mulailah dengan dokumen contoh dan periksa kembali hasilnya sebelum dibagikan.

| Mode Pisah PDF | Contoh dan hasil |
| --- | --- |
| Ambil halaman terpilih | `3, 1-2, 3` membuat satu PDF dengan urutan 3, 1, 2, 3. |
| Pisah tiap halaman | Satu PDF per halaman dalam folder baru. Aktifkan **Gunakan nama per halaman** untuk memasukkan satu nama unik pada setiap baris. |
| Pisah per rentang | `1-3, 4-6, 9` membuat tiga PDF terpisah. |
| Pisah per jumlah halaman | Menentukan 5 halaman pada dokumen 12 halaman menghasilkan tiga file berisi 5, 5 dan 2 halaman. |

**Gabung PDF.** Tambahkan dua atau lebih PDF. Biarkan kolom halaman kosong untuk mengambil semuanya. Klik **Tinjau** untuk membaca sumber, lalu **Susun halaman** untuk mengatur urutan dengan menyeret kartu. Periksa kembali susunan setelah mengubah pilihan halaman.

![Halaman lampiran disisipkan di posisi kedua dari enam halaman](../deploy/vercel/public/gabung.png)

**Kompres PDF.** Pilih kualitas dan resolusi 72, 100 atau 150 DPI. Resolusi lebih rendah dapat mengurangi ketajaman gambar. Bila versi baru lebih besar, aplikasi mempertahankan ukuran awal dengan menyalin sumber. Pada contoh sintetis berikut, ukuran berubah dari 403,4 KB menjadi 11,7 KB. Hasil setiap dokumen berbeda.

![Hasil kompresi dokumen contoh pada 100 DPI](../deploy/vercel/public/kompres.png)

## Menghapus aplikasi

Selesaikan pemrosesan dan tutup Freedit PDF. Buka **Pengaturan → Aplikasi → Aplikasi terinstal → Freedit PDF → Hapus instalan**. Berkas PDF yang Anda simpan di luar folder aplikasi tetap berada di folder pilihan Anda. Lihat [kebijakan privasi](../PRIVACY.md) untuk informasi penyimpanan.
