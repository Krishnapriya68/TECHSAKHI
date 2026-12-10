"""Persistence models for the community desk."""

import json
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def iso(value):
    if not value:
        return None
    return value.isoformat(timespec="minutes")


def as_list(value):
    """JSON columns come back as lists. Tolerate a raw string if SQLite hands one over."""
    if value is None:
        return []
    if isinstance(value, list):
        return list(value)
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            return []
        return list(parsed) if isinstance(parsed, list) else []
    return []


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    profile = db.relationship(
        "StudentProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def is_onboarded(self):
        if self.role != "student":
            return True
        return bool(self.profile and self.profile.onboarded)

    def public_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "onboarded": self.is_onboarded(),
        }


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    interests = db.Column(db.JSON, nullable=False, default=list)
    experience = db.Column(db.String(20), nullable=False, default="")
    objectives = db.Column(db.JSON, nullable=False, default=list)
    onboarded = db.Column(db.Boolean, nullable=False, default=False)

    user = db.relationship("User", back_populates="profile")

    def as_dict(self):
        return {
            "interests": as_list(self.interests),
            "experience": self.experience or "",
            "objectives": as_list(self.objectives),
            "onboarded": bool(self.onboarded),
        }


class Mentor(db.Model):
    __tablename__ = "mentors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    role_title = db.Column(db.String(80), nullable=False)
    bio = db.Column(db.Text, nullable=False)
    contact_email = db.Column(db.String(120), nullable=False)
    expertise = db.Column(db.JSON, nullable=False)
    experience_years = db.Column(db.Integer, nullable=False)
    availability = db.Column(db.String(40), nullable=False)
    categories = db.Column(db.JSON, nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def to_dict(self, open_requests=0, admin=False):
        data = {
            "id": self.id,
            "name": self.name,
            "role_title": self.role_title,
            "bio": self.bio,
            "expertise": as_list(self.expertise),
            "experience_years": self.experience_years,
            "availability": self.availability,
            "categories": as_list(self.categories),
            "active": bool(self.active),
        }
        if admin:
            data["contact_email"] = self.contact_email
            data["open_requests"] = open_requests
        else:
            data["demand"] = "busy" if open_requests >= 3 else "open"
        return data


class MentorshipRequest(db.Model):
    __tablename__ = "mentorship_requests"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    mentor_id = db.Column(db.Integer, db.ForeignKey("mentors.id"), nullable=False, index=True)
    category = db.Column(db.String(40), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")
    internal_notes = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    student = db.relationship("User", foreign_keys=[student_id])
    mentor = db.relationship("Mentor")


class Workshop(db.Model):
    __tablename__ = "workshops"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    event_type = db.Column(db.String(40), nullable=False)
    description = db.Column(db.Text, nullable=False)
    starts_at = db.Column(db.DateTime, nullable=False, index=True)
    venue = db.Column(db.String(120), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    domain = db.Column(db.String(40), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def to_dict(self, seats_taken=0, registered=False, attended=False):
        left = max(self.capacity - seats_taken, 0)
        return {
            "id": self.id,
            "title": self.title,
            "event_type": self.event_type,
            "description": self.description,
            "starts_at": iso(self.starts_at),
            "venue": self.venue,
            "capacity": self.capacity,
            "domain": self.domain,
            "seats_taken": seats_taken,
            "seats_left": left,
            "full": seats_taken >= self.capacity,
            "past": self.starts_at < datetime.now(),
            "registered": registered,
            "attended": bool(attended) if registered else False,
        }


class Registration(db.Model):
    __tablename__ = "registrations"
    __table_args__ = (
        db.UniqueConstraint("workshop_id", "student_id", name="uq_registration"),
    )

    id = db.Column(db.Integer, primary_key=True)
    workshop_id = db.Column(db.Integer, db.ForeignKey("workshops.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    attended = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    workshop = db.relationship("Workshop")
    student = db.relationship("User")


class Resource(db.Model):
    __tablename__ = "resources"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    format = db.Column(db.String(30), nullable=False)
    url = db.Column(db.String(300), nullable=False)
    beginner_friendly = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    def to_dict(self, bookmarked=False):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "difficulty": self.difficulty,
            "format": self.format,
            "url": self.url,
            "beginner_friendly": bool(self.beginner_friendly),
            "bookmarked": bookmarked,
            "created_at": iso(self.created_at),
        }


class Bookmark(db.Model):
    __tablename__ = "bookmarks"
    __table_args__ = (
        db.UniqueConstraint("student_id", "resource_id", name="uq_bookmark"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    resource_id = db.Column(db.Integer, db.ForeignKey("resources.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)


class Feedback(db.Model):
    __tablename__ = "feedback"
    __table_args__ = (
        db.UniqueConstraint("student_id", "target_type", "target_id", name="uq_feedback"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    anonymous = db.Column(db.Boolean, nullable=False, default=True)
    target_type = db.Column(db.String(20), nullable=False)
    target_id = db.Column(db.Integer, nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    student = db.relationship("User")


class Setting(db.Model):
    __tablename__ = "settings"

    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.Text, nullable=False, default="")
