# Rencana distribusi dan pembaruan Freedit PDF dengan MSIX + App Installer

> **Catatan pengembang.** Tabel peninjauan awal dan hasil Tahap A mencatat build sebelumnya. Untuk teknologi, nama publik, tes dan kendali unduhan terkini, lihat [panduan pengembangan](pengembangan.md).

**13 Desember 2026 · Build internal `1.0.0.0` · Konfigurasi Vercel siap di proyek**

Pengguna hanya menerima tautan HTTPS resmi ke `FreditPDF.appinstaller`. Mereka mengunduh berkas tersebut, membukanya, lalu memilih **Instal**. App Installer mengunduh paket MSIX bertanda tangan dari server. Setelah pemasangan, Windows memeriksa alamat yang sama untuk menemukan rilis baru. Pemrosesan PDF tetap berjalan secara lokal, termasuk saat perangkat sedang offline.

**Ukuran keberhasilan utama** adalah dua komputer uji yang sudah memasang versi A menerima versi B melalui App Installer, tanpa mengunduh ulang installer secara manual. Verifikasi versi terpasang, keutuhan PDF pengguna, dan kemampuan membuka aplikasi saat offline.

## 1. Hasil pemeriksaan proyek

| Temuan | Dampak pada rencana |
| --- | --- |
| [build.bat](../build.bat) menjalankan pengujian dan [Fredit PDF.spec](../Fredit%20PDF.spec) menghasilkan satu EXE Windows x64. EXE yang diperiksa berstatus `NotSigned`. Kolom versi, produk, dan perusahaan masih kosong. | Tambahkan proses pengemasan MSIX dengan satu sumber nomor versi dan pemeriksaan tanda tangan. |
| Pada uji EXE sebelumnya, Tcl/Tk gagal membaca `init.tcl` dari folder sementara bawaan sesi uji. EXE berhasil dibuka setelah folder sementara uji diganti. | Uji keluaran PyInstaller berbentuk folder di dalam MSIX. Sertakan Tcl/Tk dan dependensi aplikasi secara langsung. Verifikasi di komputer bersih dengan pengaturan folder sementara bawaan. |
| [core/utils.py](../core/utils.py) mencari aset melalui `resource_path`. [ui/app_window.py](../ui/app_window.py) memuat ikon dan logo serta membuka folder hasil. [core/pdf_ops.py](../core/pdf_ops.py) menulis hasil sementara di folder tujuan pengguna. | Pertahankan susunan aset. Uji akses baca dan tulis dengan akun standar serta pastikan aplikasi dapat bekerja dengan direktori instalasi hanya-baca. |
| Windows SDK x64 `10.0.26100.0` lokal memuat `MakeAppx.exe`, `SignTool.exe`, dan `MakePri.exe`. Pemeriksaan `Microsoft.DesktopAppInstaller` di sesi ini tidak mengembalikan versi. | Alat pengemasan tersedia. Konfirmasi pemasangan dan versi App Installer pada setiap mesin uji sebelum menguji distribusi. [Panduan App Installer](https://learn.microsoft.com/en-us/windows/msix/app-installer/install-update-app-installer) |

**Peringatan keamanan sebelumnya masih perlu diidentifikasi.** Catat pesan persis dari komputer penerima, versi dan SHA-256 berkas yang terpengaruh. Jika Defender mengarantina berkas, hentikan penyebaran rilis itu, periksa sumber build dan dependensinya, lalu ajukan sampel yang terdeteksi ke Microsoft jika diduga salah deteksi. Tanda tangan memverifikasi penerbit dan integritas paket. SmartScreen masih dapat memperingatkan pengguna atas rilis baru. [Riwayat perlindungan](https://support.microsoft.com/en-us/windows/security/windows-security/protection-history-in-the-windows-security-app) · [Analisis Microsoft](https://www.microsoft.com/en-us/wdsi/filesubmission) · [Reputasi SmartScreen](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)

## 2. Keputusan sebelum implementasi

| Keputusan | Usulan awal | Kapan harus dipastikan |
| --- | --- | --- |
| Perangkat sasaran | Mulai dengan Windows 11 x64 yang masih didukung dan App Installer terkini. Inventarisasi versi Windows penerima lama. Jika Windows 10 diperlukan, pilih skema XML yang sesuai dan masukkan perangkat tersebut ke matriks uji. | Sebelum menetapkan versi minimum manifest. Skema App Installer 2021 memerlukan build 22000 atau lebih baru. [Referensi skema](https://learn.microsoft.com/en-us/uwp/schemas/appinstallerschema/app-installer-file) |
| Identitas aplikasi | Nama tampilan `Freedit PDF`, usulan `Identity.Name` berupa `FreditPDF.Desktop`, `Application.Id` berupa `FreditPDF`, arsitektur `x64`. | Kunci identitas produksi sebelum distribusi pertama. Gunakan identitas dan URL terpisah untuk pengujian internal. |
| Penerbit dan sertifikat | Tetapkan pemilik rilis dan nama penerbit resmi. Untuk distribusi umum, gunakan sertifikat penandatanganan kode yang dipercaya perangkat sasaran. Jika penerbit terdaftar di Indonesia, prioritaskan pengecekan penyedia sertifikat yang menerima jenis identitas dan wilayah tersebut. | Sebelum uji produksi. Daftar wilayah Public Trust Azure Artifact Signing yang diperiksa belum mencakup Indonesia. [Opsi penandatanganan MSIX](https://learn.microsoft.com/en-us/windows/msix/package/signing-package-overview) |
| Hosting | Gunakan domain produksi `https://freeditpdf-vercel.vercel.app` dengan URL installer tetap dan jalur terpisah per versi MSIX. | Verifikasi unduhan installer dan MSIX setelah rilis pertama terbit. |
| Frekuensi | Periksa setiap kali pengguna membuka aplikasi. | Uji kebijakan ini dalam kelompok kecil sebelum rilis luas. |

## 3. Tahapan pengembangan

### Tahap A — Siapkan build desktop

- [x] Buat konfigurasi desktop x64 yang memaketkan Python, Tcl/Tk, CustomTkinter, PyMuPDF, Pillow, ikon, dan logo. [Spesifikasi build desktop](../packaging/msix/Fredit%20PDF%20Desktop.spec)
- [x] Tetapkan versi `1.0.0.0` sebagai sumber versi metadata EXE dan manifest MSIX. Tahap C akan memakai sumber yang sama untuk App Installer. [Nomor versi](../packaging/msix/version.txt)
- [x] Jalankan pengujian inti dan antarmuka. Ke-26 pengujian lulus. Build desktop juga berhasil dibuka dari direktori kerja lain dengan folder sementara bawaan dan tanpa Python di `PATH`.
- [ ] Ulangi pengujian proses PDF dan pembukaan folder hasil dari aplikasi terpasang di PC bersih tanpa Python, dengan akun standar.

**Selesai jika** aplikasi hasil build dapat membuka dokumen, memuat pratinjau dan aset, memproses PDF, serta membuka folder hasil dengan akun standar. [Cara kerja paket PyInstaller](https://github.com/pyinstaller/pyinstaller/blob/v6.22.3/doc/operating-mode.rst)

### Tahap B — Buat dan tandatangani MSIX

- [x] Siapkan manifest desktop Win32 untuk Windows 11 x64 dan aset menu Start. [Templat manifest](../packaging/msix/AppxManifest.xml) · [Manifest desktop Windows](https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-manual-conversion)
- [x] Siapkan skrip yang menjalankan pengujian, memeriksa versi, mengemas folder aplikasi dengan MakeAppx, dan menandatangani paket. [Skrip build MSIX](../packaging/msix/build-msix.ps1)
- [x] Gunakan identitas internal `FreditPDF.Desktop.Test` dan penerbit `CN=Fredit PDF Uji`. Paket internal memakai tanda tangan SHA-256 dari sertifikat self-signed tanpa stempel waktu. Skrip menghasilkan sertifikat publik dan checksum untuk pengujian.
- [x] Verifikasi bahwa penanda tangan cocok dengan sertifikat publik dan hash blok untuk 977 berkas cocok dengan paket. MakeAppx berhasil mengekstrak paket asli dan menolak salinan dengan muatan yang dirusak.
- [ ] Uji instalasi pada perangkat khusus uji, termasuk penolakan paket yang diubah. Windows perlu memercayai sertifikat uji pada perangkat tersebut. [Pemasangan paket uji](https://learn.microsoft.com/en-us/windows/msix/package/sign-msix-package-guide)
- [ ] Untuk produksi, tetapkan penerbit, tanda tangani dengan sertifikat tepercaya dan stempel waktu RFC 3161, lalu verifikasi rantai sertifikat dan uji pergantian sertifikat pada perangkat bersih. Simpan kunci privat di perangkat atau layanan penandatanganan dengan akses terbatas. [Penandatanganan dan verifikasi](https://learn.microsoft.com/en-us/windows/msix/package/sign-msix-package-guide)

**Selesai jika** Windows menerima paket bertanda tangan yang valid dan menolak salinan yang telah dimodifikasi. Instalasi langsung MSIX hanya menguji paket. Uji pembaruan dimulai dari pemasangan melalui `.appinstaller`.

#### Build ulang

Gunakan PowerShell di root proyek dengan dependensi pengembangan yang sudah terpasang di `.venv`. SDK x64 terdeteksi otomatis. Untuk build folder saja, gunakan spesifikasi desktop berikut.

```powershell
$versi = (Get-Content -Raw -LiteralPath 'packaging/msix/version.txt').Trim()
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --workpath 'build/msix/desktop-work' --distpath "dist/desktop/$versi" 'packaging/msix/Fredit PDF Desktop.spec'
```

Untuk membuat MSIX, pilih thumbprint sertifikat penandatanganan kode di `Cert:\CurrentUser\My`. Mode uji menggunakan sertifikat self-signed dengan Subject `CN=Fredit PDF Uji`. Simpan kunci privatnya agar dapat memakai sertifikat yang sama untuk pengujian versi berikutnya.

```powershell
.\packaging\msix\build-msix.ps1 -Test -CertificateThumbprint $thumbprintUji
.\packaging\msix\build-msix.ps1 -CertificateThumbprint $thumbprintProduksi -TimestampUrl $alamatTimestamp
```

Skrip menulis hasil ke `dist/msix/test/<versi>/` atau `dist/msix/release/<versi>/`. Lokasi hasil memuat build folder, MSIX, dan berkas SHA-256. Mode uji juga mengekspor sertifikat publik `Fredit PDF Uji.cer`. Siapkan trust untuk sertifikat ini hanya di mesin uji. Gunakan akses admin pada mesin uji untuk menaruh sertifikat publik di **Local Computer → Trusted People** sebelum membuka MSIX. [Kepercayaan sertifikat uji](https://learn.microsoft.com/en-us/windows/msix/package/sign-msix-package-guide)

### Tahap C — Hosting Vercel dan App Installer

Pengerjaan halaman unduhan dan rilis web dicatat di [Rencana rilis web Freedit PDF](rencana-rilis-web-vercel.md).

| Berkas | Alamat pada domain produksi | Aturan |
| --- | --- | --- |
| Installer yang dibagikan | `https://freeditpdf-vercel.vercel.app/FreditPDF.appinstaller` | Gunakan URL yang sama untuk setiap rilis. Cache memeriksa ulang berkas saat diminta. |
| MSIX versi A | `https://freeditpdf-vercel.vercel.app/releases/1.0.0.0/FreditPDF-x64.msix` | Pertahankan isi berkas setelah dipublikasikan. |
| MSIX versi B | `https://freeditpdf-vercel.vercel.app/releases/1.0.1.0/FreditPDF-x64.msix` | Tempatkan paket di jalur versi baru dan arahkan installer ke sana. |

- [x] Siapkan proyek Vercel statis untuk folder `deploy/vercel`. Konfigurasi memakai `public` sebagai Output Directory, MIME `application/appinstaller` dan `application/msix`, serta aturan cache yang sesuai dengan URL tetap dan URL berversi. [Konfigurasi proyek](../deploy/vercel/vercel.json) · [Konfigurasi Vercel](https://vercel.com/docs/project-configuration/vercel-json)
- [x] Siapkan skrip persiapan rilis yang memakai generator App Installer. Skrip membaca identitas dari paket, mengecek tanda tangan produksi, menempatkan MSIX di folder versinya, dan memperbarui file installer setelah paket siap. [Skrip persiapan rilis](../packaging/msix/prepare-vercel-release.ps1) · [Generator installer](../packaging/msix/new-appinstaller.ps1)
- [x] Atur pemeriksaan saat peluncuran dengan interval 0 jam untuk rilis web dan uji. Windows dapat memasang pembaruan aplikasi desktop di latar belakang. [Pengaturan pembaruan](https://learn.microsoft.com/en-us/uwp/schemas/appinstallerschema/element-s4-onlaunch)
- [x] Tetapkan domain produksi `https://freeditpdf-vercel.vercel.app`. Domain merespons dari Vercel. URL installer dan MSIX versi `1.0.0.0` masih menghasilkan HTTP `404` saat diperiksa.
- [ ] Siapkan paket MSIX bertanda tangan produksi dan deploy berkas rilis dari repo. Periksa MIME, akses publik, hash unduhan, dan respons `206 Partial Content` dari alamat MSIX. [Persyaratan hosting Microsoft](https://learn.microsoft.com/en-us/windows/msix/app-installer/installing-windows10-apps-web)
- [ ] Uji instalasi versi A dan pembaruan ke B melalui URL installer yang sama di Windows bersih. Catat versi terpasang sebelum dan sesudah. Bagikan tautan installer setelah alur ini berhasil.

#### Hubungkan repo dan siapkan rilis

1. Impor repo ke Vercel. Pilih **Root Directory** `deploy/vercel` dan **Framework Preset** **Other**. Gunakan domain produksi tetap milik proyek, dengan unduhan yang dapat diakses tanpa login. [Pengaturan build Vercel](https://vercel.com/docs/builds/configure-a-build) · [Deployment Protection](https://vercel.com/docs/deployment-protection)
2. Dari root repo di Windows, isi `$paketProduksi` dengan jalur paket yang dihasilkan `build-msix.ps1`.

   ```powershell
   $domainProduksi = 'https://freeditpdf-vercel.vercel.app'
   $rilis = .\packaging\msix\prepare-vercel-release.ps1 `
       -PackagePath $paketProduksi -BaseUri $domainProduksi
   $rilis | Format-List
   ```

3. Sertakan `deploy/vercel/public/FreditPDF.appinstaller` dan MSIX berversi yang disiapkan di bawah `deploy/vercel/public/releases/` dalam commit yang sama. Commit dan deploy ke branch produksi setelah berkas diperiksa. Simpan kunci privat penandatanganan di perangkat atau layanan yang ditunjuk pada Tahap B.
4. Uji respons kedua URL langsung dari jaringan pengguna. Perintah pertama harus menampilkan `200 OK` dan `Content-Type: application/appinstaller`. Perintah kedua harus menampilkan `206 Partial Content`, `Content-Range`, dan `Content-Type: application/msix`. Unduh paket penuh dan bandingkan SHA-256-nya dengan nilai `PackageSha256` dari skrip. [Persyaratan hosting Microsoft](https://learn.microsoft.com/en-us/windows/msix/app-installer/installing-windows10-apps-web)

   ```powershell
   curl.exe -fsS -D - -o NUL $rilis.InstallerUrl
   curl.exe -fsS -D - -o NUL -H "Range: bytes=0-1023" $rilis.PackageUrl
   ```

Mode `-Test` menerima paket internal dan menulis ke `build/vercel-test/public` untuk verifikasi lokal. Untuk produksi, pertahankan URL yang sama, naikkan versi, dan siapkan commit baru berisi installer serta MSIX versi baru. Dengan ukuran paket saat ini sekitar 39 MB, periksa batas unggahan jika menyimpan beberapa rilis di satu proyek. [Batas Vercel](https://vercel.com/docs/limits)

### Tahap D — Migrasikan pengguna EXE lama

1. Minta pengguna menyelesaikan pemrosesan PDF dan menutup EXE portabel.
2. Bagikan tautan HTTPS tetap ke `FreditPDF.appinstaller`. Pengguna mengunduh berkas tersebut, membukanya, mencocokkan nama penerbit resmi, lalu memilih **Instal**. [Alur pemasangan Microsoft](https://learn.microsoft.com/en-us/windows/msix/app-installer/app-installer-file-overview)
3. Pengguna membuka Freedit PDF dari menu Start, mencoba satu PDF, dan memastikan hasil dapat dibuka. Setelah berhasil, arahkan pengguna memperbarui pintasan lama agar mengarah ke aplikasi terpasang.
4. Jelaskan bahwa salinan EXE portabel lama tetap berdiri sendiri. Hanya instalasi yang terhubung ke App Installer yang mengikuti alur pembaruan ini. Dokumen sumber dan hasil milik pengguna tetap di folder pilihan mereka.

## 4. Uji penerimaan sebelum dibagikan

Gunakan dua komputer atau mesin virtual bersih dengan akun biasa. Catat versi Windows, App Installer, nama paket, penerbit, versi paket, dan hasil uji. Lakukan uji akhir dengan sertifikat, alamat, dan interval produksi.

| Skenario | Kriteria lulus |
| --- | --- |
| Instalasi pertama dan migrasi | A terpasang melalui tautan resmi pada PC bersih dan pada PC dengan EXE lama. Ikon, nama penerbit, dan entri Start benar. |
| Pembaruan A → B | Setelah interval terpenuhi, B menggantikan A dalam keluarga paket yang sama. Pengguna tidak perlu mengunduh ulang berkas pemasangan. Hanya ada satu entri aplikasi terpasang. |
| Aplikasi sedang digunakan | Pengguna dapat menyelesaikan pemisahan PDF besar ketika B diterbitkan. Hasil lengkap dan versi baru dapat dibuka setelah sesi selesai. |
| Offline atau server bermasalah | Saat offline, server mengembalikan 404, atau unduhan terputus, aplikasi yang sudah terpasang tetap dapat dipakai. Pembaruan berhasil setelah layanan pulih dan pemeriksaan diulang. |
| Paket bermasalah | Paket rusak, penerbit berbeda, atau versi lebih rendah gagal menggantikan versi aktif. Catat kesalahan yang muncul pada perangkat uji. |
| Regresi fungsi dan data | Uji empat mode Pisah PDF, nama kustom, Gabung, Kompres, pratinjau, serta folder dengan spasi dan Unicode. Cocokkan isi hasil dan hash PDF sumber sebelum serta sesudah pembaruan. |
| Pemulihan dan pencopotan | B dapat diperbaiki melalui rilis C. Setelah aplikasi dicopot, dokumen pengguna di luar folder aplikasi masih dapat dibuka. |

## 5. Prosedur rilis dan pemulihan

1. **Siapkan rilis.** Naikkan versi, jalankan pengujian, kemas, tandatangani, dan simpan paket beserta hash, catatan perubahan, serta salinan berkas App Installer. Tolak publikasi jika identitas, versi, atau tanda tangan gagal diverifikasi.
2. **Terbitkan installer dan paket dalam satu deployment Vercel.** Sertakan MSIX pada jalur versi baru serta XML installer yang mengarah ke jalur itu. Unduh hasil dari alamat produksi untuk memeriksa XML, SHA-256 MSIX, dan tanda tangannya.
3. **Pantau kelompok uji.** Uji pembaruan pada perangkat kelompok kecil sebelum membagikan tautan luas. Jika gagal, catat kode kesalahan, waktu kejadian dan versi perangkat. Periksa log `AppxDeployment-Server` di Event Viewer. [Diagnosis App Installer](https://learn.microsoft.com/en-us/windows/msix/app-installer/troubleshoot-appinstaller-issues)
4. **Pulihkan dengan versi lebih tinggi.** Jika B bermasalah, hentikan perluasan distribusi. Gunakan kode stabil A untuk menyiapkan C, misalnya `1.0.2.0`, lalu uji A → C dan B → C. Mengarahkan URL kembali ke A saja tidak menurunkan versi perangkat yang sudah menerima B. Pertahankan kebijakan pembaruan naik versi. [Aturan versi App Installer](https://learn.microsoft.com/en-us/windows/msix/app-installer/update-settings)

**Syarat rilis publik** meliputi penerbit dan domain yang sudah ditetapkan, sertifikat produksi tepercaya, temuan keamanan yang sudah ditinjau, serta bukti instalasi, pembaruan, operasi offline, dan pemulihan pada perangkat uji. Langkah implementasi pertama adalah membuktikan bahwa build berbentuk folder berjalan di Windows bersih dengan akun standar.
