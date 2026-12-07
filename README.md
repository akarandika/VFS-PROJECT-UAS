# VFS Simulator (Virtual File System)

VFS Simulator adalah aplikasi simulasi sistem berkas (*Virtual File System*) berbasis Python yang dibuat untuk memenuhi tugas UAS mata kuliah Sistem Berkas.

Aplikasi ini memungkinkan pengguna untuk mengelola file dan folder dalam lingkungan penyimpanan virtual melalui antarmuka grafis (GUI) maupun terminal sederhana.

## ✨ Fitur Utama

- **Manajemen Folder:** Membuat dan menghapus folder.
- **Manajemen File:** Membuat, membuka, mengedit, dan menghapus file.
- **Copy & Paste:** Menyalin dan memindahkan file maupun folder.
- **Rename:** Mengubah nama file dan folder.
- **Pencarian:** Mencari file dan folder berdasarkan nama.
- **Navigasi Direktori:** Berpindah antarfolder menggunakan struktur direktori.
- **Disk Simulation:** Simulasi alokasi dan penggunaan blok penyimpanan.
- **Disk Usage:** Menampilkan kapasitas, blok terpakai, dan blok kosong.
- **Terminal VFS:** Mendukung berbagai perintah pengelolaan sistem berkas.
- **Auto Save:** Menyimpan perubahan data secara otomatis.
- **Import & Export JSON:** Mengimpor dan mengekspor data sistem berkas dalam format JSON.

## 🛠️ Teknologi yang Digunakan

- Python 3
- Tkinter (GUI)
- JSON (Penyimpanan Data)

## 📁 Struktur Project

```text
VFS-PROJECT-UAS/
│
├── vfs_core.py       # Logika utama Virtual File System
├── vfs_gui.py        # Antarmuka grafis aplikasi
├── vfs_data.json     # Penyimpanan data sistem berkas
├── .gitattributes    # Konfigurasi atribut Git
└── README.md         # Dokumentasi project
```

## 🚀 Cara Menjalankan Aplikasi

**1. Clone repository**

```bash
git clone https://github.com/akarandika/VFS-PROJECT-UAS.git
```

**2. Masuk ke direktori project**

```bash
cd VFS-PROJECT-UAS
```

**3. Jalankan aplikasi**

```bash
python vfs_gui.py
```

Pastikan Python 3 sudah terinstal dan Tkinter tersedia di komputer.

## 💻 Perintah Terminal VFS

Aplikasi menyediakan terminal sederhana dengan beberapa perintah berikut:

| Perintah | Fungsi |
|---|---|
| `pwd` | Menampilkan direktori aktif |
| `ls` | Menampilkan isi direktori |
| `cd` | Berpindah direktori |
| `mkdir` | Membuat folder |
| `touch` | Membuat file |
| `cat` | Membaca isi file |
| `write` | Menulis isi file |
| `append` | Menambahkan isi file |
| `rm` | Menghapus file atau folder |
| `mv` | Memindahkan file atau folder |
| `cp` | Menyalin file atau folder |
| `rename` | Mengubah nama file atau folder |
| `find` | Mencari file atau folder |
| `stat` | Menampilkan informasi file |
| `tree` | Menampilkan struktur direktori |
| `df` | Menampilkan penggunaan disk |
| `help` | Menampilkan daftar perintah |

## 📦 Simulasi Penyimpanan

Sistem menggunakan konsep alokasi blok untuk menyimulasikan penyimpanan data.

Konfigurasi awal:
- Total blok: 256 blok
- Ukuran setiap blok: 16 byte
- Total kapasitas virtual: 4096 byte

Informasi penggunaan blok dapat dilihat melalui tampilan indikator disk pada aplikasi atau menggunakan perintah `df` di terminal VFS.

## 💾 Penyimpanan Data

Data sistem berkas disimpan menggunakan format JSON melalui file `vfs_data.json`.

Aplikasi mendukung penyimpanan otomatis, sehingga perubahan data dapat tetap tersedia ketika aplikasi dibuka kembali.

## 🎓 Tujuan Project

Project ini dibuat sebagai media pembelajaran untuk memahami konsep dasar sistem berkas, pengelolaan direktori, operasi file, struktur data, serta mekanisme alokasi ruang penyimpanan menggunakan bahasa pemrograman Python.

---

**Project:** VFS Simulator (Virtual File System)  
**Mata Kuliah:** Sistem Berkas  
**Bahasa Pemrograman:** Python 3  
**Repository:** [VFS-PROJECT-UAS](https://github.com/akarandika/VFS-PROJECT-UAS)
