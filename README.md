Campus Event Hub
About Campus Event Hub

Campus Event Hub adalah sistem manajemen event dan seminar kampus berbasis web. Aplikasi ini dibuat untuk Tugas 11 mata kuliah Komputasi Awan dan Terdistribusi (CAK3EAB3, Telkom University). Front-end dan back-end dipisah dan berkomunikasi lewat protokol HTTP (REST/JSON). Fitur utamanya:

Registrasi dan login peserta (nama, NIM, departemen, email kampus).
Katalog event dengan pencarian dan filter kategori/status.
Pendaftaran tiket dengan validasi kuota dan pencegahan pendaftaran ganda.
Tiket digital yang bisa dicetak atau diunduh sebagai PDF lewat dialog cetak browser, serta pembatalan tiket.
Admin back office: kelola event (CRUD), daftar peserta, registrasi dan presensi, validasi tiket lewat kode.
Data disimpan di memori (tanpa database), kuota dijaga dengan Thread Lock agar aman dari race condition.
Teknologi
Back-end: Python dengan FastAPI, dijalankan oleh Uvicorn.
Front-end: HTML, CSS, dan JavaScript (tanpa framework).
Komunikasi: HTTP REST dengan format JSON.
Dokumentasi API otomatis: Swagger di /api/docs.
Menjalankan

Butuh Python 3.10 atau lebih baru.

bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000

Buka http://localhost:8000 untuk aplikasi dan http://localhost:8000/api/docs untuk Swagger. Jika front-end dihosting terpisah, ubah API_BASE di frontend/config.js ke alamat penuh, misalnya http://<IP-EC2>:8000/api.