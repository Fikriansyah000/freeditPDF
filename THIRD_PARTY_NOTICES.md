# Komponen Freedit PDF untuk Windows

Lisensi [MIT](LICENSE) proyek berlaku untuk kode dan ikon Freedit PDF. Setiap komponen pihak ketiga mempertahankan ketentuan dan pemberitahuan hak ciptanya sendiri. Daftar versi ada di [requirements.txt](requirements.txt) dan [requirements-dev.txt](requirements-dev.txt).

| Komponen dalam paket | Lokasi pemberitahuan relatif terhadap `_internal` |
| --- | --- |
| Freedit PDF | `licenses/Freedit-PDF` |
| Python, Tcl/Tk | `licenses/Python`, `_tk_data/license.terms` |
| CustomTkinter, termasuk font bentuk antarmuka dan tema, serta darkdetect | `licenses/customtkinter`, `licenses/darkdetect` |
| Roboto Regular dan Medium 2.137, Copyright 2011 Google Inc. All Rights Reserved. Android Roboto, Christian Robertson, Apache License 2.0 | `licenses/Roboto/LICENSE.APACHE` |
| pypdf dan Pillow | `licenses/pypdf`, `licenses/Pillow` |
| pypdfium2, PDFium dan komponen native bawaannya | `licenses/pypdfium2`, termasuk `BUILD_LICENSES` |
| cryptography, cffi, pycparser, packaging | Folder masing-masing pada `licenses/` |
| Pemuat aplikasi PyInstaller | `licenses/pyinstaller` |

Ikon berbentuk dua lembar dengan huruf F dibuat untuk Freedit PDF. [Sumber vektor](assets/freedit.svg) dan [pembuat ikon Windows](assets/build-icons.ps1) tersedia di repositori. Gambar dokumentasi diambil dari aplikasi dengan data contoh. Tidak ada PDF pengguna yang disertakan.

Sebelum rilis, cocokkan kembali dengan isi paket akhir, termasuk runtime bawaan distribusi Python, pustaka native, dan lisensi baru jika dependensi berubah. Panduan ini membantu pemeriksaan dan tidak menggantikan naskah lisensi yang dibundel.
