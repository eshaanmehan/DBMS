from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Admin(Base):
    __tablename__ = "admin"
    admin_id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    email = Column(String(100), nullable=False)

    events = relationship("Event", back_populates="creator")


class Student(Base):
    __tablename__ = "students"
    student_id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    roll_number = Column(String(20), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    branch = Column(String(50), nullable=False)
    year = Column(Integer, nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    registrations = relationship("Registration", back_populates="student")


class Category(Base):
    __tablename__ = "categories"
    category_id = Column(Integer, primary_key=True, index=True)
    category_name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)

    events = relationship("Event", back_populates="category")


class Venue(Base):
    __tablename__ = "venues"
    venue_id = Column(Integer, primary_key=True, index=True)
    venue_name = Column(String(100), nullable=False, unique=True)
    location = Column(String(150), nullable=False)
    capacity = Column(Integer, nullable=False)

    events = relationship("Event", back_populates="venue")


class Event(Base):
    __tablename__ = "events"
    event_id = Column(Integer, primary_key=True, index=True)
    event_name = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.category_id"), nullable=False)
    venue_id = Column(Integer, ForeignKey("venues.venue_id"), nullable=False)
    event_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    max_capacity = Column(Integer, nullable=False)
    status = Column(
        Enum("Upcoming", "Ongoing", "Completed", "Cancelled", name="event_status"),
        default="Upcoming",
        nullable=False,
    )
    organizer = Column(String(120), nullable=True)
    contact_email = Column(String(100), nullable=True)
    event_type = Column(String(50), nullable=True)
    duration = Column(String(80), nullable=True)
    poster_url = Column(String(255), nullable=True)
    created_by = Column(Integer, ForeignKey("admin.admin_id"), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

    category = relationship("Category", back_populates="events")
    venue = relationship("Venue", back_populates="events")
    creator = relationship("Admin", back_populates="events")
    registrations = relationship("Registration", back_populates="event")


class Registration(Base):
    __tablename__ = "registrations"
    __table_args__ = (UniqueConstraint("student_id", "event_id", name="unique_reg"),)

    registration_id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.student_id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.event_id"), nullable=False)
    registered_at = Column(DateTime, server_default=func.now())
    attendance = Column(
        Enum("Present", "Absent", "Not Marked", name="attendance_status"),
        default="Not Marked",
        nullable=False,
    )

    student = relationship("Student", back_populates="registrations")
    event = relationship("Event", back_populates="registrations")
