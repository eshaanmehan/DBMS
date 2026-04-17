from datetime import date, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models import Event


def run() -> None:
    client = TestClient(app)
    uid = uuid4().hex[:8]
    student_email = f"student_{uid}@mail.com"
    roll = f"ROLL{uid[:5]}"
    venue_name = f"Venue-{uid}"
    event_name = f"Event-{uid}"

    # Home
    r = client.get("/")
    assert r.status_code == 200

    # Admin login
    r = client.post("/admin/login", data={"username": "admin", "password": "admin123"}, follow_redirects=False)
    assert r.status_code in (302, 303)

    # Add venue
    r = client.post(
        "/admin/venues",
        data={"venue_name": venue_name, "location": "Block Z", "capacity": "100"},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)

    # Open add-event page
    r = client.get("/admin/events/new")
    assert r.status_code == 200

    # Add event (this was failing before)
    event_date = (date.today() + timedelta(days=7)).isoformat()
    r = client.post(
        "/admin/events/new",
        data={
            "event_name": event_name,
            "description": "Automated smoke test event",
            "category_id": "1",
            "venue_id": "1",
            "event_date": event_date,
            "start_time": "10:00",
            "end_time": "12:00",
            "max_capacity": "50",
            "status": "Upcoming",
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)

    # Student register/login
    r = client.post(
        "/student/register",
        data={
            "full_name": "Smoke User",
            "roll_number": roll,
            "email": student_email,
            "password": "pass123",
            "branch": "CSE",
            "year": "2",
        },
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)

    r = client.post(
        "/student/login",
        data={"email": student_email, "password": "pass123"},
        follow_redirects=False,
    )
    assert r.status_code in (302, 303)

    # Browse events
    r = client.get("/student/events")
    assert r.status_code == 200

    # Fetch event ID and register
    with SessionLocal() as db:
        e = db.query(Event).filter(Event.event_name == event_name).first()
        assert e is not None
        event_id = e.event_id

    r = client.post(f"/student/register-event/{event_id}", follow_redirects=False)
    assert r.status_code in (302, 303)

    r = client.get("/student/my-registrations")
    assert r.status_code == 200

    # Admin pages
    client.get("/admin/logout")
    client.post("/admin/login", data={"username": "admin", "password": "admin123"})
    assert client.get("/admin/events").status_code == 200
    assert client.get(f"/admin/events/{event_id}/participants").status_code == 200
    assert client.get("/admin/reports").status_code == 200

    print("SMOKE_TEST_PASS")


if __name__ == "__main__":
    run()
