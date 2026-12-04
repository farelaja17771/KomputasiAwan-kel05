<p align="center"><a href="https://fastapi.tiangolo.com" target="_blank"><img src="https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png" width="300" alt="FastAPI Logo"></a></p>

<h1 align="center">Campus Event Hub</h1>

<p align="center">
<img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white" alt="FastAPI">
<img src="https://img.shields.io/badge/frontend-HTML%20%7C%20CSS%20%7C%20JS-F7DF1E?logo=javascript&logoColor=black" alt="Frontend">
<img src="https://img.shields.io/badge/komunikasi-HTTP%20REST%20%2F%20JSON-FF5A1F" alt="HTTP REST">
</p>

## Menjalankan

Butuh Python 3.10 atau lebih baru.

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

Buka <http://localhost:8000> untuk aplikasi dan <http://localhost:8000/api/docs> untuk dokumentasi API (Swagger) yang dibuat otomatis oleh FastAPI.
Jika front-end dihosting terpisah, ubah `API_BASE` di `frontend/config.js` ke alamat penuh, misalnya `http://<IP-EC2>:8000/api`.

## Endpoint

| Method | Path | Akses |
|---|---|---|
| POST | /api/auth/register, /api/auth/login | publik |
| GET | /api/events, /api/events/{id} | publik |
| POST, PUT, DELETE | /api/events | admin |
| POST, GET | /api/registrations | login |
| DELETE | /api/registrations/{id} | pemilik atau admin |
| GET | /api/registrations/code/{code} | admin |
| PUT | /api/registrations/{id}/attendance | admin |
| GET | /api/participants | admin |
| GET | /api/stats, /api/health | login / publik |


## Learning FastAPI

FastAPI memiliki [dokumentasi](https://fastapi.tiangolo.com) yang lengkap, termasuk [tutorial](https://fastapi.tiangolo.com/tutorial/) untuk pemula. Validasi data memakai [Pydantic](https://docs.pydantic.dev), dan server dijalankan oleh [Uvicorn](https://www.uvicorn.org).

## Anggota Kelompok 05 (IF-48-02PJJ)

- **Abdul Rosyid Umar** (103042400056)
- **Farel Gusviransyah** (103042400005)
- **Adrian Putra Ramadhan** (103042680012)
- **Muhammad Farhan** (1304221100)
