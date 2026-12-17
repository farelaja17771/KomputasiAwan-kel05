import hashlib
import secrets
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from config import settings
from database import SessionLocal, engine, get_db
from models import Base, Event, Registration, Token, User


def _hash(pw, salt): return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100_000).hex()


def new_user(name, nim, dept, email, pw, role):
    salt = secrets.token_hex(8)
    return User(name=name, nim=nim, department=dept, email=email, salt=salt, pw=_hash(pw, salt), role=role)


SEED_EVENTS = [
    ("Cloud Distributed Systems & Serverless Architecture", "Prof. Adrian Hartanto & AWS Solutions Architect", "Cloud Computing", "2026-12-05", "09:00",
     "Auditorium Rektorat Lt. 3", 50, 8, "Deep-dive komputasi awan terdistribusi, event-driven microservices, Lambda function scaling, dan optimasi arsitektur cloud AWS."),
    ("AI Autonomous Agents & Bedrock Orchestration", "Dr. Sarah Lin", "Artificial Intelligence", "2026-12-12", "13:30",
     "Gd. Lab Komputasi Awan Lt. 2", 40, 0, "Eksplorasi ekosistem AI autonomous agent, orkestrasi multi-agent, dan integrasi di AWS Bedrock."),
    ("Modern DevSecOps & Cloud Security Hardening", "Dimas Wicaksono, CISA", "Cybersecurity", "2026-12-19", "10:00",
     "Ruang Seminar Gedung C Lt. 1", 60, 35, "Praktik Zero Trust Network, scanning kerentanan container, dan IAM least privilege."),
    ("High-Performance REST & GraphQL API Design", "Reza Rahardian", "Software Engineering", "2026-12-23", "13:00",
     "Auditorium Rektorat Lt. 1", 60, 52, "Merancang API tangguh, caching strategy dengan Redis, rate-limiting, dan performa tinggi di cloud."),
]


@asynccontextmanager
async def lifespan(app):
    if settings.AUTO_CREATE_TABLES:
        Base.metadata.create_all(engine)
    with SessionLocal() as db:  # data awal: event contoh + akun admin dari environment
        if db.scalar(select(func.count(Event.id))) == 0:
            for t, sp, cat, d, tm, loc, tot, rem, desc in SEED_EVENTS:
                db.add(Event(title=t, speaker=sp, category=cat, date=d, time=tm, location=loc, quota_total=tot, quota_remaining=rem, description=desc))
        if not db.scalar(select(User).where(User.email == settings.ADMIN_EMAIL)):
            db.add(new_user("Admin Panitia", "-", "-", settings.ADMIN_EMAIL, settings.ADMIN_PASSWORD, "admin"))
        if settings.SEED_DEMO_USER and not db.scalar(select(User).where(User.email == settings.DEMO_EMAIL)):
            db.add(new_user("Budi Pratama", "2406012110001", "Informatika", settings.DEMO_EMAIL, settings.DEMO_PASSWORD, "peserta"))
        db.commit()
    yield


app = FastAPI(title="Campus Event Hub API", version="3.0.0", docs_url="/api/docs", redoc_url="/api/redoc", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


class RegisterIn(BaseModel):
    name: str; nim: str; department: str; email: str; password: str; confirm_password: str
class LoginIn(BaseModel):
    email: str; password: str
class EventIn(BaseModel):
    title: str; speaker: str; category: str; date: str; time: str; location: str; quota_total: int; description: str = ""
class RegIn(BaseModel):
    event_id: str


# ---------- Serializer (bentuk JSON sama seperti versi sebelumnya, id berformat USR-001 / EVT-001 / REG-0001) ----------
def status(e): return "FULL" if e.quota_remaining <= 0 else ("DARURAT" if e.quota_remaining <= 10 else "OPEN")
def iso(d): return d.isoformat(timespec="seconds")


def user_out(u):
    return {"id": f"USR-{u.id:03d}", "name": u.name, "nim": u.nim, "department": u.department, "email": u.email, "role": u.role, "registered_at": iso(u.registered_at)}


def event_out(e):
    return {"id": f"EVT-{e.id:03d}", "title": e.title, "speaker": e.speaker, "category": e.category, "date": e.date, "time": e.time, "location": e.location,
            "quota_total": e.quota_total, "quota_remaining": e.quota_remaining, "description": e.description, "status": status(e)}


def reg_out(r):
    return {"id": f"REG-{r.id:04d}", "code": r.code, "event_id": f"EVT-{r.event_id:03d}", "event_title": r.event.title, "event_date": r.event.date,
            "event_time": r.event.time, "event_location": r.event.location, "user_email": r.user.email, "user_name": r.user.name, "nim": r.user.nim,
            "status": r.status, "attended": r.attended, "created_at": iso(r.created_at)}


def pid(value, label="Data"):
    try: return int(str(value).split("-")[-1])
    except ValueError: raise HTTPException(404, f"{label} tidak ditemukan")


# ---------- Autentikasi ----------
def current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
    t = db.get(Token, (authorization or "").replace("Bearer ", ""))
    if not t: raise HTTPException(401, "Token tidak valid, silakan login")
    return db.get(User, t.user_id)


def admin_only(user=Depends(current_user)):
    if user.role != "admin": raise HTTPException(403, "Hanya admin/panitia")
    return user


@app.post("/api/auth/register", status_code=201)
def register(b: RegisterIn, db: Session = Depends(get_db)):
    email = b.email.strip().lower()
    if not b.name.strip() or "@" not in email: raise HTTPException(422, "Nama dan email kampus wajib valid")
    if not (b.nim.isdigit() and 10 <= len(b.nim) <= 13): raise HTTPException(422, "NIM harus berupa angka (10-13 digit)")
    if not b.department.strip(): raise HTTPException(422, "Departemen wajib dipilih")
    if len(b.password) < 6: raise HTTPException(422, "Kata sandi minimal 6 karakter")
    if b.password != b.confirm_password: raise HTTPException(422, "Konfirmasi kata sandi tidak sama")
    if db.scalar(select(User).where(User.email == email)): raise HTTPException(409, "Email sudah terdaftar")
    if db.scalar(select(User).where(User.nim == b.nim)): raise HTTPException(409, "NIM sudah terdaftar")
    db.add(new_user(b.name.strip(), b.nim, b.department.strip(), email, b.password, "peserta"))
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409, "Email atau NIM sudah terdaftar")
    return {"message": "Registrasi berhasil"}


@app.post("/api/auth/login")
def login(b: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == b.email.strip().lower()))
    if not u or u.pw != _hash(b.password, u.salt): raise HTTPException(401, "Email atau kata sandi salah")
    token = secrets.token_hex(24)
    db.add(Token(token=token, user_id=u.id)); db.commit()
    return {"token": token, "user": user_out(u)}


@app.get("/api/auth/me")
def me(user=Depends(current_user)): return user_out(user)


# ---------- Events ----------
@app.get("/api/events")
def list_events(q: str = "", category: str = "", status_filter: str = "", db: Session = Depends(get_db)):
    stmt = select(Event).order_by(Event.date, Event.id)
    if q: stmt = stmt.where(or_(*[c.ilike(f"%{q}%") for c in (Event.title, Event.speaker, Event.description)]))
    if category: stmt = stmt.where(Event.category == category)
    out = [event_out(e) for e in db.scalars(stmt)]
    return [e for e in out if not status_filter or e["status"] == status_filter]


@app.get("/api/events/{event_id}")
def get_event(event_id: str, db: Session = Depends(get_db)):
    e = db.get(Event, pid(event_id, "Event"))
    if not e: raise HTTPException(404, "Event tidak ditemukan")
    return event_out(e)


@app.post("/api/events", status_code=201)
def create_event(b: EventIn, db: Session = Depends(get_db), _=Depends(admin_only)):
    if b.quota_total < 1: raise HTTPException(422, "Kuota minimal 1")
    e = Event(**b.model_dump(), quota_remaining=b.quota_total)
    db.add(e); db.commit()
    return event_out(e)


@app.put("/api/events/{event_id}")
def update_event(event_id: str, b: EventIn, db: Session = Depends(get_db), _=Depends(admin_only)):
    e = db.scalar(select(Event).where(Event.id == pid(event_id, "Event")).with_for_update())
    if not e: raise HTTPException(404, "Event tidak ditemukan")
    used = e.quota_total - e.quota_remaining
    if b.quota_total < used: raise HTTPException(422, f"Kuota tidak boleh di bawah jumlah pendaftar ({used})")
    for k, v in b.model_dump().items(): setattr(e, k, v)
    e.quota_remaining = b.quota_total - used
    db.commit()
    return event_out(e)


@app.delete("/api/events/{event_id}")
def delete_event(event_id: str, db: Session = Depends(get_db), _=Depends(admin_only)):
    e = db.get(Event, pid(event_id, "Event"))
    if not e: raise HTTPException(404, "Event tidak ditemukan")
    active = db.scalar(select(func.count(Registration.id)).where(Registration.event_id == e.id, Registration.status == "CONFIRMED"))
    if active: raise HTTPException(409, "Hapus hanya untuk event tanpa registrasi aktif")
    for r in db.scalars(select(Registration).where(Registration.event_id == e.id)): db.delete(r)  # sisa tiket yang sudah dibatalkan
    db.delete(e); db.commit()
    return {"message": "Event dihapus"}


# ---------- Registrations ----------
@app.post("/api/registrations", status_code=201)
def register_event(b: RegIn, db: Session = Depends(get_db), user=Depends(current_user)):
    # SELECT ... FOR UPDATE mengunci baris event sampai commit, sehingga kuota aman dari race condition
    e = db.scalar(select(Event).where(Event.id == pid(b.event_id, "Event")).with_for_update())
    if not e: raise HTTPException(404, "Event tidak ditemukan")
    if db.scalar(select(Registration).where(Registration.event_id == e.id, Registration.user_id == user.id, Registration.status == "CONFIRMED")):
        db.rollback(); raise HTTPException(409, "Anda sudah terdaftar di event ini")
    if e.quota_remaining <= 0:
        db.rollback(); raise HTTPException(409, "Kuota penuh")
    e.quota_remaining -= 1
    r = Registration(code=secrets.token_hex(3).upper(), event_id=e.id, user_id=user.id)
    db.add(r); db.commit(); db.refresh(r)
    return reg_out(r)


@app.get("/api/registrations")
def list_registrations(db: Session = Depends(get_db), user=Depends(current_user)):
    stmt = select(Registration).order_by(Registration.created_at.desc(), Registration.id.desc())
    if user.role != "admin": stmt = stmt.where(Registration.user_id == user.id)
    return [reg_out(r) for r in db.scalars(stmt).unique()]


@app.get("/api/registrations/code/{code}")
def by_code(code: str, db: Session = Depends(get_db), _=Depends(admin_only)):
    r = db.scalar(select(Registration).where(Registration.code == code.strip().upper()))
    if not r: raise HTTPException(404, "Kode tiket tidak ditemukan")
    return reg_out(r)


@app.delete("/api/registrations/{reg_id}")
def cancel(reg_id: str, db: Session = Depends(get_db), user=Depends(current_user)):
    r = db.get(Registration, pid(reg_id, "Registrasi"))
    if not r or (user.role != "admin" and r.user_id != user.id): raise HTTPException(404, "Registrasi tidak ditemukan")
    e = db.scalar(select(Event).where(Event.id == r.event_id).with_for_update())
    db.refresh(r)
    if r.status == "CANCELLED":
        db.rollback(); raise HTTPException(409, "Sudah dibatalkan")
    r.status = "CANCELLED"; e.quota_remaining += 1
    db.commit()
    return reg_out(r)


@app.put("/api/registrations/{reg_id}/attendance")
def attendance(reg_id: str, attended: bool = True, db: Session = Depends(get_db), _=Depends(admin_only)):
    r = db.get(Registration, pid(reg_id, "Registrasi"))
    if not r: raise HTTPException(404, "Registrasi tidak ditemukan")
    if r.status != "CONFIRMED": raise HTTPException(409, "Tiket sudah dibatalkan")
    r.attended = attended; db.commit()
    return reg_out(r)


# ---------- Peserta, statistik, health ----------
@app.get("/api/participants")
def participants(db: Session = Depends(get_db), _=Depends(admin_only)):
    return [user_out(u) for u in db.scalars(select(User).where(User.role == "peserta").order_by(User.id))]


@app.get("/api/stats")
def stats(db: Session = Depends(get_db), user=Depends(current_user)):
    confirmed = Registration.status == "CONFIRMED"
    return {"agenda_aktif": db.scalar(select(func.count(Event.id))), "kuota_tersisa": db.scalar(select(func.coalesce(func.sum(Event.quota_remaining), 0))),
            "tiket_saya": db.scalar(select(func.count(Registration.id)).where(confirmed, Registration.user_id == user.id)),
            "total_pendaftar": db.scalar(select(func.count(Registration.id)).where(confirmed)),
            "total_peserta": db.scalar(select(func.count(User.id)).where(User.role == "peserta"))}


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    try: db.execute(text("SELECT 1")); dbs = "ok"
    except Exception: dbs = "error"
    return {"status": "ok" if dbs == "ok" else "degraded", "database": dbs, "time": iso(datetime.now())}


FE = Path(__file__).resolve().parent.parent / "frontend"
if FE.exists(): app.mount("/", StaticFiles(directory=FE, html=True), name="frontend")


if __name__ == "__main__":  # python main.py  (host/port dari environment)
    import uvicorn
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=settings.is_dev)
