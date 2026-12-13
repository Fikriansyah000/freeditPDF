# Rencana rilis web Freedit PDF

Rilis web ditujukan untuk pengguna Windows 11 x64 yang memasang Freedit PDF dari situs Vercel. Pengguna membuka `FreditPDF.appinstaller` sekali untuk memasang aplikasi. Windows kemudian memeriksa pembaruan ketika aplikasi dibuka. [Panduan Microsoft App Installer](https://learn.microsoft.com/en-us/windows/msix/app-installer/app-installer-file-overview)

## Alamat rilis

| Fungsi | Alamat pada `freeditpdf-vercel.vercel.app` |
| --- | --- |
| Halaman unduhan | `/` |
| Installer dan sumber pembaruan | `/FreditPDF.appinstaller` |
| Paket untuk setiap versi | `/releases/<versi>/FreditPDF-x64.msix` |

Alamat `.appinstaller` tetap sama. Setiap paket mendapat direktori versi sendiri. Saat versi baru terbit, file `.appinstaller` menunjuk ke direktori versi baru. Pertahankan nama paket `FreditPDF.Desktop` dan nilai penerbit produksi pada setiap rilis. [Panduan pembaruan App Installer](https://learn.microsoft.com/en-us/windows/msix/app-installer/app-installer-file-overview#use-an-app-installer-file)

## Urutan pengerjaan

- [x] Buat halaman unduhan statis di `deploy/vercel/public`. Tampilkan status persiapan saat installer belum tersedia. Tampilkan tombol unduh dan versi ketika file installer dan paket rilisnya dapat dijangkau.
- [x] Atur pemeriksaan pembaruan setiap kali aplikasi dibuka melalui `OnLaunch` dengan `HoursBetweenUpdateChecks="0"`. Aturan ini berlaku untuk rilis web. [Pengaturan pemeriksaan saat aplikasi dibuka](https://learn.microsoft.com/en-us/uwp/schemas/appinstallerschema/element-s4-onlaunch)
- [x] Uji halaman dalam keadaan kosong dan dengan simulasi file rilis `1.0.0.0` serta `1.0.1.0`. Jalankan skrip persiapan dengan paket uji ke `build/vercel-test/public` untuk memeriksa identitas, versi, alamat pembaruan, dan hash paket.
- [x] Publikasikan halaman statis dari proyek Vercel dengan **Root Directory** `deploy/vercel`, **Framework Preset** `Other`, dan **Output Directory** `public`. [Pengaturan build Vercel](https://vercel.com/docs/builds/configure-a-build)
- [ ] Siapkan sertifikat *code signing* produksi yang dipercaya Windows dan endpoint stempel waktu RFC 3161 dari penyedia. Gunakan `build-msix.ps1 -CertificateThumbprint <thumbprint> -TimestampUrl <alamat>` untuk jalur penandatanganan dengan sertifikat yang tersedia melalui Windows Certificate Store. Verifikasi tanda tangan paket sebelum menerbitkannya. Kunci privat tetap berada di perangkat penandatanganan atau layanan sertifikat. [Penandatanganan MSIX](https://learn.microsoft.com/en-us/windows/msix/package/sign-msix-package-guide)
- [ ] Jalankan skrip persiapan dengan paket web bertanda tangan dan domain produksi. Terbitkan `.appinstaller` dan MSIX versi baru dalam deployment yang sama. Dari jaringan pengguna, verifikasi respons unduhan, jenis konten, dan dukungan permintaan sebagian untuk MSIX. [Persyaratan hosting](https://learn.microsoft.com/en-us/windows/msix/app-installer/installing-windows10-apps-web)
- [ ] Pada PC Windows 11 x64, pasang melalui `.appinstaller`, terbitkan paket dengan versi lebih tinggi, lalu buka aplikasi dan periksa versi terpasang. Uji **Pisah PDF** dan buka file hasil setelah pembaruan.

## Menyiapkan file produksi

Jalankan dari root repo setelah paket produksi selesai ditandatangani.

```powershell
$domainRilis = 'https://freeditpdf-vercel.vercel.app/'
$paketRilis = 'dist/msix/release/1.0.0.0/FreditPDF-release-1.0.0.0-x64.msix'
.\packaging\msix\prepare-vercel-release.ps1 -PackagePath $paketRilis -BaseUri $domainRilis
```

Untuk pembaruan, naikkan nomor versi di `packaging/msix/version.txt`, bangun dan tanda tangani paket, lalu jalankan perintah persiapan untuk paket tersebut. Skrip menyimpan paket di direktori versi baru dan memperbarui `.appinstaller` di alamat yang sama.

## Hasil verifikasi 13 Desember 2026

- [Halaman Vercel](https://freeditpdf-vercel.vercel.app/) mengembalikan `200 OK` dan menampilkan status **Installer web sedang disiapkan**. Alamat `.appinstaller` dan MSIX produksi mengembalikan `404` sampai kedua file dirilis.
- Simulasi di browser memverifikasi tombol unduh, transisi versi `1.0.0.0` ke `1.0.1.0`, penanganan paket yang belum tersedia, dan penolakan identitas paket uji oleh halaman publik.
- Skrip persiapan menghasilkan `.appinstaller` uji dengan `HoursBetweenUpdateChecks="0"`. SHA-256 paket uji yang disalin cocok dengan paket sumber.
- Penandatanganan produksi, penerbitan paket web, dan uji pemasangan serta pembaruan pada Windows menunggu paket MSIX produksi.
