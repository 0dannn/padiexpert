# 🌾 PadiExpert: Sistem Pakar Diagnosa Penyakit Padi

**PadiExpert** adalah aplikasi sistem pakar berbasis web (Full-Stack) yang dirancang untuk membantu para petani mendiagnosa penyakit pada tanaman padi. Sistem ini menggunakan algoritma **Certainty Factor (CF)** untuk menghitung tingkat kepastian penyakit berdasarkan gejala-gejala yang diamati di lapangan.

---

## 🚀 Fitur Utama

1. **Antarmuka Pengguna Modern (UI/UX)**
   - Desain premium dengan skema warna yang menenangkan (hijau zamrud) khas pertanian.
   - Navigasi *Sticky Header* interaktif.
   - Halaman *Home* dengan animasi yang memandu pengguna memulai konsultasi.
2. **Mesin Inferensi Certainty Factor**
   - Menghitung persentase keakuratan diagnosa berdasarkan bobot pakar (CF Pakar) dan bobot masukan pengguna (CF User).
3. **Visual Cerdas (Multi-Level Confidence Image)**
   - **Fitur Unggulan:** Gambar panduan gejala pada halaman diagnosa akan berubah secara *real-time* menyesuaikan tuas (*slider*) tingkat keparahan yang dipilih pengguna (Ringan, Sedang, Parah, dsb).
4. **Panel Admin Lengkap (CRUD)**
   - Manajemen terpisah untuk **Gejala**, **Penyakit**, dan **Aturan (Rules)**.
   - **Pemotong Gambar Bawaan (Image Cropper):** Admin dapat memotong dan memperbesar/memperkecil gambar langsung dari *browser* saat mengunggah foto.
5. **Pencatatan Rekam Medis & Cetak PDF**
   - Hasil diagnosa dapat diunduh sebagai laporan resmi berformat PDF.
   - Fitur **Riwayat** untuk melihat kembali konsultasi yang pernah dilakukan sebelumnya.

---

## 🛠️ Teknologi yang Digunakan

Proyek ini dibangun menggunakan arsitektur *Full-Stack* yang memisahkan antara logika *backend* dan tampilan *frontend*.

### Backend
- **Python 3.x**
- **FastAPI:** *Framework* web berkinerja tinggi untuk membangun API.
- **Uvicorn:** Server ASGI untuk menjalankan FastAPI.
- **Pydantic:** Validasi tipe data.
- **JSON Base:** Penyimpanan basis pengetahuan (aturan, gejala, penyakit) menggunakan file `knowledge_base.json` untuk akses cepat dan portabilitas.

### Frontend
- **React.js (Vite):** *Framework UI* untuk membangun *Single Page Application* yang super cepat.
- **Vanilla CSS:** *Styling* khusus tanpa *framework* berat untuk performa maksimal.
- **react-easy-crop:** Pustaka untuk manipulasi gambar di panel admin.
- **jsPDF & html2canvas:** Ekspor hasil diagnosa ke format PDF.
- **Recharts:** Visualisasi grafik pada panel riwayat.

---

## 📂 Struktur Direktori

```text
📁 Pertanian & Perkebunan
├── 📄 api.py                     # Entry point & routing FastAPI Backend
├── 📄 knowledge_base.json        # Basis data / basis pengetahuan sistem pakar
├── 📄 riwayat.json               # Tempat penyimpanan rekaman konsultasi
├── 📄 requirements.txt           # Daftar library Python yang dibutuhkan
└── 📁 frontend                   # Folder utama React Frontend
    ├── 📄 package.json           # Konfigurasi npm & dependencies frontend
    ├── 📄 index.html             # Template utama HTML
    ├── 📁 public
    │   └── 📁 images             # Tempat penyimpanan otomatis untuk gambar hasil upload
    └── 📁 src
        ├── 📄 main.jsx           # Entry point React
        ├── 📄 App.jsx            # Komponen utama yang berisi semua logika halaman
        └── 📄 index.css          # Semua styling CSS aplikasi
```

---

## ⚙️ Panduan Instalasi & Menjalankan Aplikasi

Aplikasi ini terdiri dari dua bagian yang harus dijalankan secara bersamaan: **Backend** dan **Frontend**.

### 1. Menjalankan Backend (FastAPI)
1. Buka Terminal / *Command Prompt*.
2. Arahkan ke direktori utama proyek (`cd "Pertanian & Perkebunan"`).
3. Instal semua kebutuhan *library* (jika belum):
   ```bash
   pip install -r requirements.txt
   ```
4. Jalankan server backend:
   ```bash
   python api.py
   ```
   *Backend sekarang berjalan di `http://localhost:8000`.*

### 2. Menjalankan Frontend (React)
1. Buka Terminal baru.
2. Arahkan ke direktori frontend (`cd "Pertanian & Perkebunan/frontend"`).
3. Instal semua pustaka NPM (jika baru pertama kali):
   ```bash
   npm install
   ```
4. Jalankan server *development*:
   ```bash
   npm run dev
   ```
5. Akses aplikasi melalui URL lokal yang diberikan oleh Vite (biasanya `http://localhost:5173`).

---

## 📡 Daftar API Endpoints Utama

Seluruh komunikasi antara Frontend dan Backend dilakukan via REST API.

| Endpoint | Method | Fungsi |
| :--- | :---: | :--- |
| `/api/diagnosa` | `POST` | Mengirim data gejala pengguna dan mengembalikan hasil perhitungan Certainty Factor. |
| `/api/gejala` | `GET / POST` | Mengambil semua daftar gejala, atau menambahkan/memperbarui data gejala (termasuk penyimpanan gambar *base64*). |
| `/api/penyakit` | `GET / POST` | Mengambil daftar penyakit, atau menambahkan penyakit baru beserta solusinya. |
| `/api/aturan` | `GET / POST` | Mengelola aturan (*rules*) pakar untuk menghubungkan gejala dengan penyakit. |
| `/api/gejala/{kode}` | `DELETE` | Menghapus data gejala spesifik dari *knowledge base*. |
| `/api/riwayat` | `GET` | Mengambil seluruh log riwayat diagnosa yang pernah dilakukan. |

---

## 🔒 Catatan Keamanan
Saat ini, akses ke Panel Admin dikunci dengan kata sandi *hardcoded* (`admin123`). Untuk tahap produksi (*production*), sangat disarankan untuk mengganti sistem autentikasi ini menggunakan *token* JWT (JSON Web Tokens) dan melakukan validasi autentikasi di sisi *backend*.

---
*Dokumentasi ini di-generate pada tanggal penyelesaian proyek untuk mempermudah serah terima dan pengembangan di masa mendatang.*
