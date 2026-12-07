import os
import hashlib
import hmac
from datetime import date, time, datetime, timedelta
from typing import Optional
from urllib.parse import urlparse

from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Integer, Date, Time, ForeignKey, select, and_
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session, relationship
from starlette.middleware.sessions import SessionMiddleware

APP_SECRET = os.getenv("APP_SECRET", "local-only-change-this-secret")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./dentasys.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://") and "+psycopg" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(30), default="admin")

class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(30), default="")

class Professional(Base):
    __tablename__ = "professionals"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    specialty: Mapped[str] = mapped_column(String(80))

class Appointment(Base):
    __tablename__ = "appointments"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    professional_id: Mapped[int] = mapped_column(ForeignKey("professionals.id"))
    appointment_date: Mapped[date] = mapped_column(Date)
    start_time: Mapped[time] = mapped_column(Time)
    duration: Mapped[int] = mapped_column(Integer, default=30)
    status: Mapped[str] = mapped_column(String(20), default="Programada")
    note: Mapped[str] = mapped_column(String(120), default="")
    patient: Mapped[Patient] = relationship()
    professional: Mapped[Professional] = relationship()

Base.metadata.create_all(engine)

def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310000)
    return salt.hex() + "$" + digest.hex()

def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 310000)
        return hmac.compare_digest(digest.hex(), digest_hex)
    except Exception:
        return False

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def current_user(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Inicia sesión para continuar")
    user = db.get(User, user_id)
    if not user:
        request.session.clear()
        raise HTTPException(status_code=401, detail="Sesión no válida")
    return user

app = FastAPI(title="DentaSys API", version="1.0.0", description="MVP académico de gestión administrativa de citas odontológicas")
app.add_middleware(SessionMiddleware, secret_key=APP_SECRET, session_cookie="dentasys_session", same_site="lax", https_only=os.getenv("RENDER", "") == "true", max_age=60*60*8)
app.mount("/static", StaticFiles(directory="static"), name="static")

class LoginData(BaseModel):
    email: str
    password: str
class PatientIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(default="", max_length=30)
class ProfessionalIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    specialty: str = Field(min_length=2, max_length=80)
class AppointmentIn(BaseModel):
    patient_id: int
    professional_id: int
    appointment_date: date
    start_time: time
    duration: int = Field(default=30, ge=15, le=180)
    status: str = Field(default="Programada", pattern="^(Programada|Confirmada|Atendida|Cancelada)$")
    note: str = Field(default="", max_length=120)

@app.on_event("startup")
def create_initial_admin():
    email = os.getenv("ADMIN_EMAIL")
    password = os.getenv("ADMIN_PASSWORD")
    if email and password:
        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.email == email.lower()))
            if not user:
                db.add(User(email=email.lower(), password_hash=hash_password(password)))
                db.commit()

@app.get("/", response_class=HTMLResponse)
def home():
    with open("static/index.html", encoding="utf-8") as f:
        return f.read()

@app.get("/health")
def health():
    return {"status": "ok", "service": "DentaSys", "time": datetime.utcnow().isoformat()}

@app.post("/api/login")
def login(data: LoginData, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower().strip()))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    request.session.clear()
    request.session["user_id"] = user.id
    return {"email": user.email, "role": user.role}

@app.post("/api/logout")
def logout(request: Request):
    request.session.clear()
    return {"ok": True}

@app.get("/api/me")
def me(user: User = Depends(current_user)):
    return {"email": user.email, "role": user.role}

@app.get("/api/patients")
def list_patients(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return [{"id": p.id, "name": p.name, "phone": p.phone} for p in db.scalars(select(Patient).order_by(Patient.name))]

@app.post("/api/patients", status_code=201)
def add_patient(data: PatientIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = Patient(name=data.name.strip(), phone=data.phone.strip())
    db.add(p); db.commit(); db.refresh(p)
    return {"id": p.id, "name": p.name, "phone": p.phone}

@app.get("/api/professionals")
def list_professionals(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return [{"id": p.id, "name": p.name, "specialty": p.specialty} for p in db.scalars(select(Professional).order_by(Professional.name))]

@app.post("/api/professionals", status_code=201)
def add_professional(data: ProfessionalIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = Professional(name=data.name.strip(), specialty=data.specialty.strip())
    db.add(p); db.commit(); db.refresh(p)
    return {"id": p.id, "name": p.name, "specialty": p.specialty}

def overlaps(db: Session, data: AppointmentIn, exclude_id: Optional[int] = None) -> bool:
    start = datetime.combine(data.appointment_date, data.start_time)
    end = start + timedelta(minutes=data.duration)
    existing = db.scalars(select(Appointment).where(
        Appointment.professional_id == data.professional_id,
        Appointment.appointment_date == data.appointment_date,
        Appointment.status != "Cancelada",
        Appointment.id != (exclude_id or -1)
    )).all()
    for item in existing:
        old_start = datetime.combine(item.appointment_date, item.start_time)
        old_end = old_start + timedelta(minutes=item.duration)
        if start < old_end and old_start < end:
            return True
    return False

def appointment_json(a: Appointment):
    return {"id":a.id,"patient_id":a.patient_id,"patient":a.patient.name,"professional_id":a.professional_id,"professional":a.professional.name,"date":a.appointment_date.isoformat(),"time":a.start_time.strftime("%H:%M"),"duration":a.duration,"status":a.status,"note":a.note}

@app.get("/api/appointments")
def list_appointments(date_filter: Optional[date] = None, db: Session = Depends(get_db), user: User = Depends(current_user)):
    q = select(Appointment).order_by(Appointment.appointment_date, Appointment.start_time)
    if date_filter:
        q = q.where(Appointment.appointment_date == date_filter)
    return [appointment_json(a) for a in db.scalars(q).all()]

@app.post("/api/appointments", status_code=201)
def add_appointment(data: AppointmentIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if not db.get(Patient, data.patient_id) or not db.get(Professional, data.professional_id):
        raise HTTPException(status_code=400, detail="Selecciona un paciente y profesional existentes")
    if overlaps(db, data):
        raise HTTPException(status_code=409, detail="Conflicto: el profesional ya tiene una cita en ese intervalo")
    a = Appointment(patient_id=data.patient_id, professional_id=data.professional_id, appointment_date=data.appointment_date, start_time=data.start_time, duration=data.duration, status=data.status, note=data.note.strip())
    db.add(a); db.commit(); db.refresh(a)
    return appointment_json(a)

@app.put("/api/appointments/{appointment_id}")
def update_appointment(appointment_id: int, data: AppointmentIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    a = db.get(Appointment, appointment_id)
    if not a: raise HTTPException(status_code=404, detail="Cita no encontrada")
    if not db.get(Patient, data.patient_id) or not db.get(Professional, data.professional_id):
        raise HTTPException(status_code=400, detail="Paciente o profesional no válido")
    if overlaps(db, data, appointment_id):
        raise HTTPException(status_code=409, detail="Conflicto: el profesional ya tiene una cita en ese intervalo")
    for key, value in {"patient_id":data.patient_id,"professional_id":data.professional_id,"appointment_date":data.appointment_date,"start_time":data.start_time,"duration":data.duration,"status":data.status,"note":data.note.strip()}.items(): setattr(a,key,value)
    db.commit(); db.refresh(a)
    return appointment_json(a)

@app.patch("/api/appointments/{appointment_id}/cancel")
def cancel_appointment(appointment_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    a = db.get(Appointment, appointment_id)
    if not a: raise HTTPException(status_code=404, detail="Cita no encontrada")
    a.status = "Cancelada"; db.commit()
    return {"ok":True}

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db), user: User = Depends(current_user)):
    today = date.today()
    active = db.scalars(select(Appointment).where(Appointment.status != "Cancelada")).all()
    return {"appointments":len(active),"today":sum(1 for a in active if a.appointment_date == today),"patients":db.query(Patient).count(),"professionals":db.query(Professional).count()}
