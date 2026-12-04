"""Campus Event Hub API - Tugas 11 (Komputasi Awan dan Terdistribusi).
Data di memori (tanpa database), komunikasi HTTP/JSON. Frontend ikut disajikan dari folder ../frontend.
Jalankan: uvicorn main:app --host 0.0.0.0 --port 8000   (Swagger: /api/docs)
"""
import hashlib, secrets, threading
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="Campus Event Hub API", version="2.0.0", docs_url="/api/docs", redoc_url="/api/redoc")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
lock = threading.Lock()  # cegah race condition saat kuota diperebutkan


def _hash(pw, salt): return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100_000).hex()
def _now(): return datetime.now().isoformat(timespec="seconds")


def _user(name, nim, dept, email, pw, role):
    salt = secrets.token_hex(8)
    return {"id": f"USR-{len(DB['users']) + 1:03d}", "name": name, "nim": nim, "department": dept, "email": email,
            "salt": salt, "pw": _hash(pw, salt), "role": role, "registered_at": _now()}


def _ev(i, title, speaker, cat, date, time, loc, total, rem, desc):
    return {"id": f"EVT-{i:03d}", "title": title, "speaker": speaker, "category": cat, "date": date, "time": time,
            "location": loc, "quota_total": total, "quota_remaining": rem, "description": desc}


DB = {"users": {}, "tokens": {}, "registrations": {}, "events": {}}
for e in [
    _ev(1, "Cloud Distributed Systems & Serverless Architecture", "Prof. Adrian Hartanto & AWS Solutions Architect", "Cloud Computing",
        "2026-12-05", "09:00", "Auditorium Rektorat Lt. 3", 50, 8, "Deep-dive komputasi awan terdistribusi, event-driven microservices, Lambda function scaling, dan optimasi arsitektur cloud AWS."),
    _ev(2, "AI Autonomous Agents & Bedrock Orchestration", "Dr. Sarah Lin", "Artificial Intelligence",
        "2026-12-12", "13:30", "Gd. Lab Komputasi Awan Lt. 2", 40, 0, "Eksplorasi ekosistem AI autonomous agent, orkestrasi multi-agent, dan integrasi di AWS Bedrock."),
    _ev(3, "Modern DevSecOps & Cloud Security Hardening", "Dimas Wicaksono, CISA", "Cybersecurity",
        "2026-12-19", "10:00", "Ruang Seminar Gedung C Lt. 1", 60, 35, "Praktik Zero Trust Network, scanning kerentanan container, dan IAM least privilege."),
    _ev(4, "High-Performance REST & GraphQL API Design", "Reza Rahardian", "Software Engineering",
        "2026-12-23", "13:00", "Auditorium Rektorat Lt. 1", 60, 52, "Merancang API tangguh, caching strategy dengan Redis, rate-limiting, dan performa tinggi di cloud."),
]: DB["events"][e["id"]] = e
for u in [_user("Admin Panitia", "-", "-", "admin@campus.ac.id", "admin123", "admin"),
          _user("Budi Pratama", "2406012110001", "Informatika", "budi.pratama@student.ac.id", "budi123", "peserta")]:
    DB["users"][u["email"]] = u


class RegisterIn(BaseModel):
    name: str; nim: str; department: str; email: str; password: str; confirm_password: str
class LoginIn(BaseModel):
    email: str; password: str
class EventIn(BaseModel):
    title: str; speaker: str; category: str; date: str; time: str; location: str; quota_total: int; description: str = ""
class RegIn(BaseModel):
    event_id: str


def current_user(authorization: Optional[str] = Header(None)):
    email = DB["tokens"].get((authorization or "").replace("Bearer ", ""))
    if not email: raise HTTPException(401, "Token tidak valid, silakan login")
    return DB["users"][email]


def admin_only(user=Depends(current_user)):
    if user["role"] != "admin": raise HTTPException(403, "Hanya admin/panitia")
    return user


def pub(u): return {k: u[k] for k in ("id", "name", "nim", "department", "email", "role", "registered_at")}
def status(e): return "FULL" if e["quota_remaining"] <= 0 else ("DARURAT" if e["quota_remaining"] <= 10 else "OPEN")


# ---------- Auth ----------
@app.post("/api/auth/register", status_code=201)
def register(b: RegisterIn):
    email = b.email.strip().lower()
    if not b.name.strip() or "@" not in email: raise HTTPException(422, "Nama dan email kampus wajib valid")
    if not (b.nim.isdigit() and 10 <= len(b.nim) <= 13): raise HTTPException(422, "NIM harus berupa angka (10-13 digit)")
    if not b.department.strip(): raise HTTPException(422, "Departemen wajib dipilih")
    if len(b.password) < 6: raise HTTPException(422, "Kata sandi minimal 6 karakter")
    if b.password != b.confirm_password: raise HTTPException(422, "Konfirmasi kata sandi tidak sama")
    with lock:
        if email in DB["users"]: raise HTTPException(409, "Email sudah terdaftar")
        if any(u["nim"] == b.nim for u in DB["users"].values()): raise HTTPException(409, "NIM sudah terdaftar")
        DB["users"][email] = _user(b.name.strip(), b.nim, b.department.strip(), email, b.password, "peserta")
    return {"message": "Registrasi berhasil"}


@app.post("/api/auth/login")
def login(b: LoginIn):
    u = DB["users"].get(b.email.strip().lower())
    if not u or u["pw"] != _hash(b.password, u["salt"]): raise HTTPException(401, "Email atau kata sandi salah")
    token = secrets.token_hex(24); DB["tokens"][token] = u["email"]
    return {"token": token, "user": pub(u)}


@app.get("/api/auth/me")
def me(user=Depends(current_user)): return pub(user)


# ---------- Events ----------
@app.get("/api/events")
def list_events(q: str = "", category: str = "", status_filter: str = ""):
    out = [dict(e, status=status(e)) for e in DB["events"].values()
           if q.lower() in (e["title"] + e["speaker"] + e["description"]).lower()
           and (not category or e["category"] == category)]
    if status_filter: out = [e for e in out if e["status"] == status_filter]
    return sorted(out, key=lambda e: e["date"])


@app.get("/api/events/{event_id}")
def get_event(event_id: str):
    e = DB["events"].get(event_id)
    if not e: raise HTTPException(404, "Event tidak ditemukan")
    return dict(e, status=status(e))


@app.post("/api/events", status_code=201)
def create_event(b: EventIn, _=Depends(admin_only)):
    if b.quota_total < 1: raise HTTPException(422, "Kuota minimal 1")
    with lock:
        eid = f"EVT-{len(DB['events']) + 1:03d}"
        while eid in DB["events"]: eid = f"EVT-{int(eid[4:]) + 1:03d}"
        DB["events"][eid] = {"id": eid, **b.model_dump(), "quota_remaining": b.quota_total}
    return DB["events"][eid]


@app.put("/api/events/{event_id}")
def update_event(event_id: str, b: EventIn, _=Depends(admin_only)):
    with lock:
        e = DB["events"].get(event_id)
        if not e: raise HTTPException(404, "Event tidak ditemukan")
        used = e["quota_total"] - e["quota_remaining"]
        if b.quota_total < used: raise HTTPException(422, f"Kuota tidak boleh di bawah jumlah pendaftar ({used})")
        e.update(b.model_dump()); e["quota_remaining"] = b.quota_total - used
    return e


@app.delete("/api/events/{event_id}")
def delete_event(event_id: str, _=Depends(admin_only)):
    with lock:
        if event_id not in DB["events"]: raise HTTPException(404, "Event tidak ditemukan")
        if any(r["event_id"] == event_id and r["status"] == "CONFIRMED" for r in DB["registrations"].values()):
            raise HTTPException(409, "Hapus hanya untuk event tanpa registrasi aktif")
        del DB["events"][event_id]
    return {"message": "Event dihapus"}


# ---------- Registrations ----------
@app.post("/api/registrations", status_code=201)
def register_event(b: RegIn, user=Depends(current_user)):
    with lock:
        e = DB["events"].get(b.event_id)
        if not e: raise HTTPException(404, "Event tidak ditemukan")
        if any(r["event_id"] == e["id"] and r["user_email"] == user["email"] and r["status"] == "CONFIRMED" for r in DB["registrations"].values()):
            raise HTTPException(409, "Anda sudah terdaftar di event ini")
        if e["quota_remaining"] <= 0: raise HTTPException(409, "Kuota penuh")
        e["quota_remaining"] -= 1
        rid = f"REG-{len(DB['registrations']) + 1:04d}"
        DB["registrations"][rid] = {"id": rid, "code": secrets.token_hex(3).upper(), "event_id": e["id"], "event_title": e["title"],
                                    "event_date": e["date"], "event_time": e["time"], "event_location": e["location"],
                                    "user_email": user["email"], "user_name": user["name"], "nim": user["nim"],
                                    "status": "CONFIRMED", "attended": False, "created_at": _now()}
    return DB["registrations"][rid]


@app.get("/api/registrations")
def list_registrations(user=Depends(current_user)):
    regs = [r for r in DB["registrations"].values() if user["role"] == "admin" or r["user_email"] == user["email"]]
    return sorted(regs, key=lambda r: r["created_at"] + r["id"], reverse=True)


@app.get("/api/registrations/code/{code}")
def by_code(code: str, _=Depends(admin_only)):
    for r in DB["registrations"].values():
        if r["code"] == code.strip().upper(): return r
    raise HTTPException(404, "Kode tiket tidak ditemukan")


@app.delete("/api/registrations/{reg_id}")
def cancel(reg_id: str, user=Depends(current_user)):
    with lock:
        r = DB["registrations"].get(reg_id)
        if not r or (user["role"] != "admin" and r["user_email"] != user["email"]): raise HTTPException(404, "Registrasi tidak ditemukan")
        if r["status"] == "CANCELLED": raise HTTPException(409, "Sudah dibatalkan")
        r["status"] = "CANCELLED"; DB["events"][r["event_id"]]["quota_remaining"] += 1
    return r


@app.put("/api/registrations/{reg_id}/attendance")
def attendance(reg_id: str, attended: bool = True, _=Depends(admin_only)):
    r = DB["registrations"].get(reg_id)
    if not r: raise HTTPException(404, "Registrasi tidak ditemukan")
    if r["status"] != "CONFIRMED": raise HTTPException(409, "Tiket sudah dibatalkan")
    r["attended"] = attended
    return r


# ---------- Peserta, statistik, health ----------
@app.get("/api/participants")
def participants(_=Depends(admin_only)): return [pub(u) for u in DB["users"].values() if u["role"] == "peserta"]


@app.get("/api/stats")
def stats(user=Depends(current_user)):
    evs = list(DB["events"].values()); regs = [r for r in DB["registrations"].values() if r["status"] == "CONFIRMED"]
    return {"agenda_aktif": len(evs), "kuota_tersisa": sum(e["quota_remaining"] for e in evs),
            "tiket_saya": sum(r["user_email"] == user["email"] for r in regs),
            "total_pendaftar": len(regs), "total_peserta": sum(u["role"] == "peserta" for u in DB["users"].values())}


@app.get("/api/health")
def health(): return {"status": "ok", "time": _now()}


FE = Path(__file__).resolve().parent.parent / "frontend"
if FE.exists(): app.mount("/", StaticFiles(directory=FE, html=True), name="frontend")
