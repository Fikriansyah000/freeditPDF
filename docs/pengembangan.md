# Panduan pengembang Freedit PDF

Ikuti [panduan kontribusi](../CONTRIBUTING.md) untuk membuat lingkungan Python dan menjalankan tes. Antarmuka berada di [ui](../ui), operasi dokumen di [core](../core). pypdf menangani halaman, PDFium melalui pypdfium2 merender pratinjau, dan Pillow mengolah gambar. [Pekerjaan latar](../core/pdf_job.py) menerima salinan parameter dari antarmuka dan mengirim hasil lewat antrean.

## Pisah PDF melalui terminal

Gunakan [Pisah.py](../Pisah.py) dengan daftar nama UTF-8, satu nama unik per halaman. Hilangkan `--names` untuk penamaan otomatis.

```powershell
.\.venv\Scripts\python.exe Pisah.py dokumen.pdf --names nama.txt --output . --folder hasil_rapor
```

## Build Windows

- **EXE pengembangan lokal.** Setelah `setup.bat`, jalankan `build.bat`. Hasil lokal `dist/Fredit PDF.exe` tidak disertakan di repo dan tidak menerima pembaruan App Installer.
- **Kandidat MSIX.** Gunakan Windows SDK x64 dengan MakeAppx. Verifikasi lokal menggunakan SDK 10.0.26100.0. Build mencetak jalur SDK yang dipilih. CI memakai CPython 3.13.5 x64. Jalankan dari salinan baru setelah dependensi pengembangan terpasang.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File packaging/msix/build-msix.ps1 -UnsignedWebPublisher 'CN=Freedit PDF Web Validation'
```

Kandidat tanpa tanda tangan dan checksum berada di `dist/msix/unsigned-web/<versi>/`. Build akan menolak direktori versi yang sudah ada. Gunakan salinan kerja baru untuk mengulang versi yang sama. Jangan membagikan kandidat sebagai installer.

[Nomor versi](../packaging/msix/version.txt) menyatukan metadata produk dan MSIX. Nama teknis berkas serta identitas `FreditPDF.Desktop` dipertahankan untuk kompatibilitas. Jalur Store memakai [identitas tersendiri](../packaging/msix/store-identity.json). Periksa [isi paket](../packaging/msix/check-payload.ps1), [lisensi](../THIRD_PARTY_NOTICES.md) dan log build saat dependensi berubah.

## Identitas visual

Sumber ikon adalah [freedit.svg](../assets/freedit.svg). Render ulang memakai Windows PowerShell dengan `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File assets/build-icons.ps1`. Skrip membaca path SVG dan warna isian solid untuk membuat PNG, ICO, aset MSIX, favicon dan pratinjau sosial. Periksa ikon pada latar terang dan gelap.

## Distribusi web

[Konfigurasi publik](../deploy/vercel/public/web-release.json) sengaja memiliki `enabled` bernilai `false` dan `publisher` kosong selama prarilis. Jangan menaruh kunci, sertifikat atau token di sana. Tetapkan penerbit sesuai identitas produksi yang terverifikasi sebelum menyiapkan MSIX. Buka tombol dengan `enabled` bernilai `true` hanya setelah pengujian rilis dan persetujuan pengelola. Kontrol tombol tidak melindungi URL berkas. Simpan paket uji di luar direktori publik.

Lihat [kebijakan penandatanganan](code-signing.md), [prosedur web](rencana-rilis-web-vercel.md) dan [matriks penerimaan MSIX](rencana-distribusi-msix.md#4-uji-penerimaan-sebelum-dibagikan).

## Riwayat analisis awal

Tabel ini merangkum perbaikan sebelum migrasi mesin PDF dan penyeragaman merek. Untuk perilaku saat ini, gunakan panduan dan tes di atas.

| Temuan | Perbaikan |
| --- | --- |
| Pemisahan khusus memakai `PdfReader` dan `PdfWriter` tanpa impor | Pisah dan gabung memakai operasi teruji di `core/pdf_ops.py` |
| Tombol tinjau gabung memanggil metode yang tidak tersedia | Pratinjau dokumen tersambung ke pengelola pratinjau yang sama |
| Rentang terbalik, nol, atau halaman di luar batas belum ditolak secara konsisten | Parser terpusat memvalidasi format dan jumlah halaman sebelum menulis |
| Hasil dapat menimpa sumber atau file lain | Validasi nama dan tujuan, file sementara, lalu publikasi tanpa menimpa |
| Operasi pemisahan/gabung mengunci antarmuka | Worker memproses PDF dan antrean membawa progres dan hasil ke thread UI |
| Kompresi mengasumsikan RGB dan memproses ulang gambar bersama | Konversi ruang warna, pemeriksaan mask, dan satu pengolahan per xref |
| DPI dihitung dari angka tetap tanpa ukuran gambar di halaman | DPI dihitung dari penempatan gambar dalam satuan PDF (72 poin/inci) |
| Susunan seret bisa bergeser dan hilang ketika tampilan dibuka ulang | Koreksi indeks penyisipan dan pertahankan susunan sampai pilihan sumber berubah |
| Thumbnail seluruh dokumen dibuat bersamaan | Thumbnail dibuat untuk halaman yang terlihat, dengan cache terbatas |
| `Pisah.py` berisi nama dan jalur tetap, serta langsung berjalan saat diimpor | CLI generik dengan argumen dan penjagaan `__main__` |
| Aset bergantung pada direktori aktif terminal | Jalur aset ditentukan dari lokasi proyek atau paket PyInstaller |
| Nama aplikasi dan dependensi belum konsisten | Metadata produk, dependensi versi tetap, launcher, skrip build dan panduan |
