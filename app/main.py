import os
from datetime import date, time

from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload
from starlette.middleware.sessions import SessionMiddleware

from app.auth import hash_password, verify_password
from app.database import Base, engine, get_db
from app.display_utils import event_display_title, event_status_badge, format_event_time
from app.migrations import ensure_event_extra_columns
from app.models import Admin, Category, Event, Registration, Student, Venue

app = FastAPI(title="Smart Campus Event Management System")
app.add_middleware(SessionMiddleware, secret_key=os.getenv("SESSION_SECRET", "dev-secret"))
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")
templates.env.globals["event_title"] = event_display_title
templates.env.globals["format_event_time"] = format_event_time
templates.env.globals["event_status_badge"] = event_status_badge

Base.metadata.create_all(bind=engine)
ensure_event_extra_columns(engine)


def registration_count(db: Session, event_id: int) -> int:
    return db.query(func.count(Registration.registration_id)).filter(Registration.event_id == event_id).scalar() or 0


def event_rows_for_events(db: Session, events: list[Event]) -> list[dict]:
    rows = []
    for e in events:
        rc = registration_count(db, e.event_id)
        rows.append({"event": e, "registered": rc, "seats_left": max(0, e.max_capacity - rc)})
    return rows


def seed_defaults(db: Session) -> None:
    if not db.query(Admin).first():
        db.add(Admin(username="admin", email="admin@college.edu", password=hash_password("admin123")))
    if not db.query(Category).count():
        db.add_all(
            [
                Category(category_name="Technical", description="Coding and tech events"),
                Category(category_name="Cultural", description="Music, dance, arts"),
                Category(category_name="Sports", description="All sports activities"),
            ]
        )
    if not db.query(Venue).count():
        db.add_all(
            [
                Venue(venue_name="Main Auditorium", location="Block A", capacity=300),
                Venue(venue_name="Seminar Hall", location="Block B", capacity=120),
            ]
        )
    db.commit()


@app.on_event("startup")
def startup() -> None:
    db = next(get_db())
    seed_defaults(db)
    db.close()


def current_student(request: Request, db: Session) -> Student | None:
    sid = request.session.get("student_id")
    return db.get(Student, sid) if sid else None


def current_admin(request: Request, db: Session) -> Admin | None:
    aid = request.session.get("admin_id")
    return db.get(Admin, aid) if aid else None


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/student/register", response_class=HTMLResponse)
def student_register_page(request: Request):
    err = request.query_params.get("err")
    context = {"error": "Email or Roll Number already exists." if err == "duplicate" else None}
    return templates.TemplateResponse(request=request, name="student/register.html", context=context)


@app.post("/student/register")
def student_register(
    full_name: str = Form(...),
    roll_number: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    branch: str = Form(...),
    year: int = Form(...),
    db: Session = Depends(get_db),
):
    new_student = Student(
        full_name=full_name,
        roll_number=roll_number,
        email=email,
        password=hash_password(password),
        branch=branch,
        year=year,
    )
    db.add(new_student)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return RedirectResponse(url="/student/register?err=duplicate", status_code=303)
    return RedirectResponse(url="/student/login?msg=registered", status_code=303)


@app.get("/student/login", response_class=HTMLResponse)
def student_login_page(request: Request):
    err = request.query_params.get("err")
    msg = request.query_params.get("msg")
    context = {
        "error": "Invalid email or password." if err == "1" else None,
        "success": "Registration successful. Please login." if msg == "registered" else None,
    }
    return templates.TemplateResponse(request=request, name="student/login.html", context=context)


@app.post("/student/login")
def student_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    student = db.query(Student).filter(Student.email == email).first()
    if not student or not verify_password(password, student.password):
        return RedirectResponse(url="/student/login?err=1", status_code=303)
    request.session.clear()
    request.session["student_id"] = student.student_id
    return RedirectResponse(url="/student/dashboard", status_code=303)


@app.get("/student/dashboard", response_class=HTMLResponse)
def student_dashboard(request: Request, db: Session = Depends(get_db)):
    student = current_student(request, db)
    if not student:
        return RedirectResponse("/student/login", 303)
    available = db.query(Event).filter(Event.status == "Upcoming", Event.event_date >= date.today()).count()
    my_regs = db.query(Registration).filter(Registration.student_id == student.student_id).count()
    upcoming_registered = (
        db.query(Registration)
        .join(Event)
        .filter(
            Registration.student_id == student.student_id,
            Event.event_date >= date.today(),
            Event.status.in_(["Upcoming", "Ongoing"]),
        )
        .count()
    )
    attended_count = (
        db.query(Registration)
        .filter(Registration.student_id == student.student_id, Registration.attendance == "Present")
        .count()
    )
    upcoming = (
        db.query(Event)
        .options(joinedload(Event.category), joinedload(Event.venue))
        .filter(Event.status == "Upcoming", Event.event_date >= date.today())
        .order_by(Event.event_date.asc())
        .limit(3)
        .all()
    )
    upcoming_rows = event_rows_for_events(db, upcoming)
    recent_regs = (
        db.query(Registration)
        .options(joinedload(Registration.event).joinedload(Event.venue))
        .filter(Registration.student_id == student.student_id)
        .order_by(Registration.registered_at.desc())
        .limit(5)
        .all()
    )
    return templates.TemplateResponse(
        request=request,
        name="student/dashboard.html",
        context={
            "student": student,
            "available": available,
            "my_regs": my_regs,
            "upcoming_registered": upcoming_registered,
            "attended_count": attended_count,
            "upcoming_rows": upcoming_rows,
            "recent_regs": recent_regs,
        },
    )


@app.get("/student/events", response_class=HTMLResponse)
def browse_events(
    request: Request,
    category_id: int | None = None,
    q: str = "",
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    student = current_student(request, db)
    if not student:
        return RedirectResponse("/student/login", 303)
    query = (
        db.query(Event)
        .options(joinedload(Event.category), joinedload(Event.venue))
        .filter(Event.status == "Upcoming")
        .order_by(Event.event_date.asc())
    )
    if category_id:
        query = query.filter(Event.category_id == category_id)
    if q:
        query = query.filter(Event.event_name.ilike(f"%{q}%"))
    if date_from:
        query = query.filter(Event.event_date >= date_from)
    if date_to:
        query = query.filter(Event.event_date <= date_to)
    events = query.all()
    event_rows = event_rows_for_events(db, events)
    categories = db.query(Category).order_by(Category.category_name).all()
    msg = request.query_params.get("msg")
    info_message = None
    error_message = None
    if msg == "duplicate":
        error_message = "You already registered for this event."
    elif msg == "full":
        error_message = "This event is full."
    elif msg == "missing":
        error_message = "Event not found."
    elif msg == "success":
        info_message = "Registration successful."
    return templates.TemplateResponse(
        request=request,
        name="student/browse_events.html",
        context={
            "event_rows": event_rows,
            "categories": categories,
            "selected_cat": category_id,
            "q": q,
            "date_from": date_from,
            "date_to": date_to,
            "info_message": info_message,
            "error_message": error_message,
        },
    )


@app.post("/student/register-event/{event_id}")
def register_event(event_id: int, request: Request, db: Session = Depends(get_db)):
    student = current_student(request, db)
    if not student:
        return RedirectResponse("/student/login", 303)
    event = db.get(Event, event_id)
    if not event:
        return RedirectResponse("/student/events?msg=missing", 303)
    existing = db.query(Registration).filter_by(student_id=student.student_id, event_id=event_id).first()
    if existing:
        return RedirectResponse("/student/events?msg=duplicate", 303)
    count = db.query(func.count(Registration.registration_id)).filter(Registration.event_id == event_id).scalar() or 0
    if count >= event.max_capacity:
        return RedirectResponse("/student/events?msg=full", 303)
    db.add(Registration(student_id=student.student_id, event_id=event_id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return RedirectResponse("/student/events?msg=duplicate", 303)
    return RedirectResponse("/student/my-registrations?msg=success", 303)


@app.get("/student/my-registrations", response_class=HTMLResponse)
def my_registrations(request: Request, db: Session = Depends(get_db)):
    student = current_student(request, db)
    if not student:
        return RedirectResponse("/student/login", 303)
    rows = (
        db.query(Registration)
        .options(joinedload(Registration.event).joinedload(Event.venue))
        .filter(Registration.student_id == student.student_id)
        .order_by(Registration.registered_at.desc())
        .all()
    )
    msg = request.query_params.get("msg")
    info_message = "Registration successful." if msg == "success" else None
    return templates.TemplateResponse(
        request=request, name="student/my_registrations.html", context={"rows": rows, "info_message": info_message}
    )


@app.get("/student/logout")
def student_logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", 303)


@app.get("/admin/login", response_class=HTMLResponse)
def admin_login_page(request: Request):
    err = request.query_params.get("err")
    context = {"error": "Invalid username or password." if err == "1" else None}
    return templates.TemplateResponse(request=request, name="admin/login.html", context=context)


@app.post("/admin/login")
def admin_login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    admin = db.query(Admin).filter(Admin.username == username).first()
    if not admin or not verify_password(password, admin.password):
        return RedirectResponse("/admin/login?err=1", 303)
    request.session.clear()
    request.session["admin_id"] = admin.admin_id
    return RedirectResponse("/admin/dashboard", 303)


@app.get("/admin/dashboard", response_class=HTMLResponse)
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    admin = current_admin(request, db)
    if not admin:
        return RedirectResponse("/admin/login", 303)
    attendance_marked = db.query(Registration).filter(Registration.attendance != "Not Marked").count()
    data = {
        "total_events": db.query(Event).count(),
        "upcoming_events": db.query(Event).filter(Event.status == "Upcoming").count(),
        "total_students": db.query(Student).count(),
        "total_regs": db.query(Registration).count(),
        "attendance_marked": attendance_marked,
    }
    recent_events = (
        db.query(Event)
        .options(joinedload(Event.category), joinedload(Event.venue))
        .order_by(Event.created_at.desc())
        .limit(6)
        .all()
    )
    recent_event_rows = event_rows_for_events(db, recent_events)
    return templates.TemplateResponse(
        request=request,
        name="admin/dashboard.html",
        context={"data": data, "recent_event_rows": recent_event_rows},
    )


@app.get("/admin/events/new", response_class=HTMLResponse)
def add_event_page(request: Request, db: Session = Depends(get_db)):
    if not current_admin(request, db):
        return RedirectResponse("/admin/login", 303)
    categories = db.query(Category).all()
    venues = db.query(Venue).all()
    return templates.TemplateResponse(
        request=request, name="admin/add_event.html", context={"categories": categories, "venues": venues}
    )


@app.post("/admin/events/new")
def add_event(
    request: Request,
    event_name: str = Form(...),
    description: str = Form(...),
    category_id: int = Form(...),
    venue_id: int = Form(...),
    event_date: date = Form(...),
    start_time: time = Form(...),
    end_time: time = Form(...),
    max_capacity: int = Form(...),
    status: str = Form(...),
    organizer: str = Form(""),
    contact_email: str = Form(""),
    event_type: str = Form(""),
    duration: str = Form(""),
    poster_url: str = Form(""),
    db: Session = Depends(get_db),
):
    admin = current_admin(request, db)
    if not admin:
        return RedirectResponse("/admin/login", 303)
    db.add(
        Event(
            event_name=event_name.strip(),
            description=description,
            category_id=category_id,
            venue_id=venue_id,
            event_date=event_date,
            start_time=start_time,
            end_time=end_time,
            max_capacity=max_capacity,
            status=status,
            organizer=organizer.strip() or None,
            contact_email=contact_email.strip() or None,
            event_type=event_type.strip() or None,
            duration=duration.strip() or None,
            poster_url=poster_url.strip() or None,
            created_by=admin.admin_id,
        )
    )
    db.commit()
    return RedirectResponse("/admin/events", 303)


@app.get("/admin/events", response_class=HTMLResponse)
def manage_events(request: Request, db: Session = Depends(get_db)):
    if not current_admin(request, db):
        return RedirectResponse("/admin/login", 303)
    events = (
        db.query(Event).options(joinedload(Event.category), joinedload(Event.venue)).order_by(Event.event_date.desc()).all()
    )
    event_rows = event_rows_for_events(db, events)
    return templates.TemplateResponse(
        request=request, name="admin/manage_events.html", context={"event_rows": event_rows}
    )


@app.post("/admin/events/delete/{event_id}")
def delete_event(event_id: int, request: Request, db: Session = Depends(get_db)):
    if not current_admin(request, db):
        return RedirectResponse("/admin/login", 303)
    db.query(Registration).filter(Registration.event_id == event_id).delete()
    db.query(Event).filter(Event.event_id == event_id).delete()
    db.commit()
    return RedirectResponse("/admin/events", 303)


@app.get("/admin/events/{event_id}/participants", response_class=HTMLResponse)
def participants(event_id: int, request: Request, db: Session = Depends(get_db)):
    if not current_admin(request, db):
        return RedirectResponse("/admin/login", 303)
    event = (
        db.query(Event)
        .options(joinedload(Event.venue), joinedload(Event.category))
        .filter(Event.event_id == event_id)
        .first()
    )
    rows = (
        db.query(Registration)
        .options(joinedload(Registration.student))
        .filter(Registration.event_id == event_id)
        .order_by(Registration.registered_at.asc())
        .all()
    )
    reg_n = registration_count(db, event_id) if event else 0
    return templates.TemplateResponse(
        request=request,
        name="admin/participants.html",
        context={"event": event, "rows": rows, "registered_count": reg_n},
    )


@app.post("/admin/attendance/{registration_id}")
def update_attendance(registration_id: int, attendance: str = Form(...), request: Request = None, db: Session = Depends(get_db)):
    if not current_admin(request, db):
        return RedirectResponse("/admin/login", 303)
    row = db.get(Registration, registration_id)
    if row:
        row.attendance = attendance
        db.commit()
        return RedirectResponse(f"/admin/events/{row.event_id}/participants", 303)
    return RedirectResponse("/admin/events", 303)


@app.get("/admin/venues", response_class=HTMLResponse)
def manage_venues(request: Request, db: Session = Depends(get_db)):
    if not current_admin(request, db):
        return RedirectResponse("/admin/login", 303)
    venues = db.query(Venue).all()
    return templates.TemplateResponse(request=request, name="admin/venues.html", context={"venues": venues})


@app.post("/admin/venues")
def add_venue(
    request: Request,
    venue_name: str = Form(...),
    location: str = Form(...),
    capacity: int = Form(...),
    db: Session = Depends(get_db),
):
    if not current_admin(request, db):
        return RedirectResponse("/admin/login", 303)
    db.add(Venue(venue_name=venue_name, location=location, capacity=capacity))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
    return RedirectResponse("/admin/venues", 303)


@app.get("/admin/reports", response_class=HTMLResponse)
def reports(request: Request, db: Session = Depends(get_db)):
    if not current_admin(request, db):
        return RedirectResponse("/admin/login", 303)
    reg_counts = (
        select(Registration.event_id, func.count(Registration.registration_id).label("cnt"))
        .group_by(Registration.event_id)
        .subquery()
    )
    regs_per_event = (
        db.query(Event, func.coalesce(reg_counts.c.cnt, 0).label("total_registered"))
        .outerjoin(reg_counts, Event.event_id == reg_counts.c.event_id)
        .order_by(Event.event_date.desc())
        .all()
    )
    by_category = (
        db.query(Category.category_name, func.count(Event.event_id).label("total_events"))
        .outerjoin(Event, Category.category_id == Event.category_id)
        .group_by(Category.category_id)
        .all()
    )
    upcoming = db.query(Event).filter(Event.status == "Upcoming").order_by(Event.event_date.asc()).all()
    return templates.TemplateResponse(
        request=request,
        name="admin/reports.html",
        context={"regs_per_event": regs_per_event, "by_category": by_category, "upcoming": upcoming},
    )


@app.get("/admin/logout")
def admin_logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", 303)
