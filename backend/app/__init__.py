"""Flask application factory for TechSakhi."""

import os
from datetime import datetime

from flask import Flask, g, jsonify, request
from flask_cors import CORS
from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash

from .auth_utils import admin_required, make_token, signed_in, student_required
from .constants import (
    AVAILABILITIES,
    EVENT_DOMAINS,
    EVENT_TYPES,
    EXPERIENCES,
    FORMATS,
    INTERESTS,
    MENTORSHIP_CATEGORIES,
    OBJECTIVES,
    REQUEST_STATUSES,
    ALLOWED_TRANSITIONS,
)
from .insights import (
    analytics,
    filtered_resources,
    list_mentors,
    list_events,
    open_counts,
    overview,
    public_home,
    request_dict,
    student_dashboard,
    student_rows,
)
from .models import (
    Bookmark,
    Feedback,
    Mentor,
    MentorshipRequest,
    Registration,
    Resource,
    Setting,
    StudentProfile,
    User,
    Workshop,
    db,
)
from .validate import (
    clean_multiline,
    clean_text,
    parse_bool,
    parse_choice,
    parse_choice_list,
    parse_datetime,
    parse_email,
    parse_int,
    parse_name,
    parse_password,
    parse_url,
)


def create_app(test_config=None):
    app = Flask(__name__, static_folder=None)
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY", "techsakhi-development-secret"),
        JWT_SECRET=os.getenv("JWT_SECRET", "techsakhi-development-jwt"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", f"sqlite:///{os.path.join(root, 'techsakhi.db')}"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=False)
    db.init_app(app)

    def bad(message, code=400):
        return jsonify({"error": message}), code

    @app.errorhandler(404)
    def not_found(_error):
        return bad("The requested API resource was not found.", 404)

    @app.errorhandler(500)
    def server_error(_error):
        db.session.rollback()
        return bad("A server error occurred.", 500)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "TechSakhi API"})

    @app.get("/api/vocab")
    def vocab():
        return jsonify({
            "interests": INTERESTS,
            "experiences": EXPERIENCES,
            "objectives": OBJECTIVES,
            "eventTypes": EVENT_TYPES,
            "eventDomains": EVENT_DOMAINS,
            "formats": FORMATS,
            "availabilities": AVAILABILITIES,
            "mentorshipCategories": MENTORSHIP_CATEGORIES,
            "requestStatuses": REQUEST_STATUSES,
        })

    @app.get("/api/home")
    def home():
        return jsonify(public_home())

    @app.post("/api/auth/register")
    def register():
        data = request.get_json(silent=True) or {}
        name, error = parse_name(data.get("name"))
        if error: return bad(error)
        email, error = parse_email(data.get("email"))
        if error: return bad(error)
        password, error = parse_password(data.get("password"))
        if error: return bad(error)
        if db.session.scalar(select(User).where(User.email == email)):
            return bad("An account with this email already exists.", 409)
        user = User(name=name, email=email, password_hash=generate_password_hash(password), role="student")
        db.session.add(user)
        db.session.flush()
        db.session.add(StudentProfile(user_id=user.id, interests=[], objectives=[], onboarded=False))
        db.session.commit()
        return jsonify({"token": make_token(user), "user": user.public_dict()}), 201

    @app.post("/api/auth/login")
    def login():
        data = request.get_json(silent=True) or {}
        email, error = parse_email(data.get("email"))
        if error: return bad(error)
        password = data.get("password")
        if not isinstance(password, str): return bad("Enter your password.")
        user = db.session.scalar(select(User).where(User.email == email))
        if not user or not check_password_hash(user.password_hash, password):
            return bad("Email or password is incorrect.", 401)
        return jsonify({"token": make_token(user), "user": user.public_dict()})

    @app.get("/api/me")
    @signed_in
    def me():
        return jsonify(g.user.public_dict())

    @app.post("/api/onboarding")
    @student_required(completed=False)
    def onboarding():
        data = request.get_json(silent=True) or {}
        interests, error = parse_choice_list(data.get("interests"), INTERESTS, "technical interests")
        if error: return bad(error)
        experience, error = parse_choice(data.get("experience"), EXPERIENCES, "experience level")
        if error: return bad(error)
        objectives, error = parse_choice_list(data.get("objectives"), OBJECTIVES, "learning objectives")
        if error: return bad(error)
        profile = g.user.profile or StudentProfile(user_id=g.user.id)
        profile.interests = interests
        profile.experience = experience
        profile.objectives = objectives
        profile.onboarded = True
        db.session.add(profile)
        db.session.commit()
        return jsonify(student_dashboard(g.user))

    @app.get("/api/student/dashboard")
    @student_required()
    def student_dashboard_route():
        return jsonify(student_dashboard(g.user))

    @app.get("/api/resources")
    @signed_in
    def resources():
        args = request.args
        rows = filtered_resources(
            g.user,
            q=args.get("q", ""),
            category=args.get("category", ""),
            difficulty=args.get("difficulty", ""),
            beginner=args.get("beginner", "").lower() == "true",
            bookmarked=args.get("bookmarked", "").lower() == "true",
        )
        return jsonify(rows)

    @app.post("/api/resources/<int:resource_id>/bookmark")
    @student_required()
    def bookmark_resource(resource_id):
        resource = db.session.get(Resource, resource_id)
        if not resource: return bad("Resource not found.", 404)
        row = db.session.scalar(select(Bookmark).where(Bookmark.student_id == g.user.id, Bookmark.resource_id == resource_id))
        if row:
            db.session.delete(row)
            db.session.commit()
            return jsonify({"bookmarked": False})
        db.session.add(Bookmark(student_id=g.user.id, resource_id=resource_id))
        db.session.commit()
        return jsonify({"bookmarked": True})

    @app.get("/api/mentors")
    @signed_in
    def mentors():
        return jsonify(list_mentors(g.user, q=request.args.get("q", ""), expertise=request.args.get("expertise", ""), availability=request.args.get("availability", ""), include_inactive=request.args.get("include_inactive", "false").lower() == "true"))

    @app.post("/api/mentorship-requests")
    @student_required()
    def mentorship_request():
        data = request.get_json(silent=True) or {}
        mentor_id, error = parse_int(data.get("mentor_id"), "mentor", 1, 100000)
        if error: return bad(error)
        category, error = parse_choice(data.get("category"), MENTORSHIP_CATEGORIES, "mentorship category")
        if error: return bad(error)
        message, error = clean_multiline(data.get("message"), 1200, "Message", 20)
        if error: return bad(error)
        mentor = db.session.get(Mentor, mentor_id)
        if not mentor or not mentor.active: return bad("This mentor is not available.", 404)
        existing = db.session.scalar(select(MentorshipRequest).where(MentorshipRequest.student_id == g.user.id, MentorshipRequest.mentor_id == mentor_id, MentorshipRequest.status.in_(('pending', 'approved'))))
        if existing: return bad("You already have an active request with this mentor.", 409)
        row = MentorshipRequest(student_id=g.user.id, mentor_id=mentor_id, category=category, message=message)
        db.session.add(row)
        db.session.commit()
        return jsonify(request_dict(row)), 201

    @app.get("/api/events")
    @signed_in
    def events():
        args = request.args
        rows = list_events(g.user, event_type=args.get("type", ""), domain=args.get("domain", ""), when=args.get("when", "all"), mine=args.get("mine", "false").lower() == "true")
        return jsonify(rows)

    @app.post("/api/events/<int:event_id>/register")
    @student_required()
    def register_event(event_id):
        workshop = db.session.get(Workshop, event_id)
        if not workshop: return bad("Workshop not found.", 404)
        count = len(db.session.scalars(select(Registration).where(Registration.workshop_id == event_id)).all())
        if workshop.starts_at < datetime.now(): return bad("This workshop has already started.", 409)
        if count >= workshop.capacity: return bad("This workshop is full.", 409)
        existing = db.session.scalar(select(Registration).where(Registration.workshop_id == event_id, Registration.student_id == g.user.id))
        if existing:
            db.session.delete(existing)
            db.session.commit()
            return jsonify({"registered": False})
        db.session.add(Registration(workshop_id=event_id, student_id=g.user.id))
        db.session.commit()
        return jsonify({"registered": True})

    @app.post("/api/feedback")
    @student_required()
    def feedback():
        data = request.get_json(silent=True) or {}
        target_type, error = parse_choice(data.get("target_type"), ["workshop", "mentorship"], "feedback target")
        if error: return bad(error)
        target_id, error = parse_int(data.get("target_id"), "target", 1, 100000)
        if error: return bad(error)
        rating, error = parse_int(data.get("rating"), "Rating", 1, 5)
        if error: return bad(error)
        comment, error = clean_multiline(data.get("comment", ""), 1000, "Comment", 0)
        if error: return bad(error)
        if db.session.scalar(select(Feedback).where(Feedback.student_id == g.user.id, Feedback.target_type == target_type, Feedback.target_id == target_id)):
            return bad("Feedback has already been submitted for this session.", 409)
        anonymous = data.get("anonymous", True)
        if not isinstance(anonymous, bool): return bad("Anonymous must be true or false.")
        row = Feedback(student_id=g.user.id, target_type=target_type, target_id=target_id, rating=rating, comment=comment or "", anonymous=anonymous)
        db.session.add(row)
        db.session.commit()
        return jsonify({"submitted": True}), 201

    # Admin APIs
    @app.get("/api/admin/overview")
    @admin_required
    def admin_overview():
        return jsonify(overview())

    @app.get("/api/admin/students")
    @admin_required
    def admin_students():
        return jsonify(student_rows(request.args.get("q", ""), request.args.get("interest", ""), request.args.get("experience", "")))

    @app.get("/api/admin/mentors")
    @admin_required
    def admin_mentors():
        return jsonify(list_mentors(g.user, include_inactive=True, q=request.args.get("q", "")))

    @app.route("/api/admin/mentors", methods=["POST"])
    @admin_required
    def create_mentor():
        data = request.get_json(silent=True) or {}
        name, error = parse_name(data.get("name"));
        if error: return bad(error)
        title, error = clean_text(data.get("role_title"), 80, "Role title");
        if error: return bad(error)
        bio, error = clean_multiline(data.get("bio"), 800, "Introduction", 20);
        if error: return bad(error)
        email, error = parse_email(data.get("contact_email"));
        if error: return bad(error)
        expertise, error = parse_choice_list(data.get("expertise"), INTERESTS, "technical expertise");
        if error: return bad(error)
        categories, error = parse_choice_list(data.get("categories"), MENTORSHIP_CATEGORIES, "mentorship categories");
        if error: return bad(error)
        availability, error = parse_choice(data.get("availability"), AVAILABILITIES, "availability");
        if error: return bad(error)
        years, error = parse_int(data.get("experience_years"), "Experience", 0, 50);
        if error: return bad(error)
        active = data.get("active", True)
        active, error = parse_bool(active, "Active")
        if error: return bad(error)
        row = Mentor(name=name, role_title=title, bio=bio, contact_email=email, expertise=expertise, experience_years=years, availability=availability, categories=categories, active=active)
        db.session.add(row); db.session.commit()
        return jsonify(row.to_dict(admin=True)), 201

    @app.route("/api/admin/mentors/<int:mentor_id>", methods=["PUT", "PATCH"])
    @admin_required
    def update_mentor(mentor_id):
        row = db.session.get(Mentor, mentor_id)
        if not row: return bad("Mentor not found.", 404)
        data = request.get_json(silent=True) or {}
        for field, converter in (("name", lambda v: parse_name(v)), ("role_title", lambda v: clean_text(v, 80, "Role title")), ("bio", lambda v: clean_multiline(v, 800, "Introduction", 20)), ("contact_email", lambda v: parse_email(v)), ("availability", lambda v: parse_choice(v, AVAILABILITIES, "availability"))):
            if field in data:
                value, error = converter(data[field])
                if error: return bad(error)
                setattr(row, field, value)
        if "expertise" in data:
            value, error = parse_choice_list(data["expertise"], INTERESTS, "technical expertise")
            if error: return bad(error)
            row.expertise = value
        if "categories" in data:
            value, error = parse_choice_list(data["categories"], MENTORSHIP_CATEGORIES, "mentorship categories")
            if error: return bad(error)
            row.categories = value
        if "experience_years" in data:
            value, error = parse_int(data["experience_years"], "Experience", 0, 50)
            if error: return bad(error)
            row.experience_years = value
        if "active" in data:
            value, error = parse_bool(data["active"], "Active")
            if error: return bad(error)
            row.active = value
        db.session.commit()
        return jsonify(row.to_dict(admin=True))

    @app.get("/api/admin/mentorship-requests")
    @admin_required
    def admin_requests():
        status = request.args.get("status", "")
        rows = db.session.scalars(select(MentorshipRequest).order_by(MentorshipRequest.created_at.desc())).all()
        if status: rows = [row for row in rows if row.status == status]
        return jsonify([request_dict(row, admin=True) for row in rows])

    @app.patch("/api/admin/mentorship-requests/<int:request_id>")
    @admin_required
    def update_request(request_id):
        row = db.session.get(MentorshipRequest, request_id)
        if not row: return bad("Mentorship request not found.", 404)
        data = request.get_json(silent=True) or {}
        if "status" in data:
            status = data["status"]
            if status not in REQUEST_STATUSES: return bad("Choose a valid request status.")
            if status not in ALLOWED_TRANSITIONS.get(row.status, set()) and status != row.status:
                return bad("This status change is not allowed.", 409)
            row.status = status
            row.updated_at = datetime.now()
        if "internal_notes" in data:
            notes, error = clean_multiline(data["internal_notes"], 2000, "Internal notes", 0)
            if error: return bad(error)
            row.internal_notes = notes or ""
        db.session.commit()
        return jsonify(request_dict(row, admin=True))

    @app.get("/api/admin/events")
    @admin_required
    def admin_events():
        rows = db.session.scalars(select(Workshop).order_by(Workshop.starts_at)).all()
        return jsonify([workshop_admin(row) for row in rows])

    def workshop_admin(row):
        regs = db.session.scalars(select(Registration).where(Registration.workshop_id == row.id)).all()
        participants = [{"registration_id": reg.id, "student_id": reg.student.id, "name": reg.student.name, "email": reg.student.email, "attended": reg.attended} for reg in regs]
        data = row.to_dict(seats_taken=len(regs))
        data["participants"] = participants
        return data

    @app.route("/api/admin/events", methods=["POST"])
    @admin_required
    def create_event():
        data = request.get_json(silent=True) or {}
        title, error = clean_text(data.get("title"), 140, "Title", 4)
        if error: return bad(error)
        event_type, error = parse_choice(data.get("event_type"), EVENT_TYPES, "event type")
        if error: return bad(error)
        description, error = clean_multiline(data.get("description"), 2000, "Description", 20)
        if error: return bad(error)
        starts_at, error = parse_datetime(data.get("starts_at"), "Start date")
        if error: return bad(error)
        venue, error = clean_text(data.get("venue"), 120, "Venue", 2)
        if error: return bad(error)
        capacity, error = parse_int(data.get("capacity"), "Capacity", 1, 5000)
        if error: return bad(error)
        domain, error = parse_choice(data.get("domain"), EVENT_DOMAINS, "domain")
        if error: return bad(error)
        row = Workshop(title=title, event_type=event_type, description=description, starts_at=starts_at, venue=venue, capacity=capacity, domain=domain)
        db.session.add(row); db.session.commit()
        return jsonify(workshop_admin(row)), 201

    @app.route("/api/admin/events/<int:event_id>", methods=["PUT", "PATCH", "DELETE"])
    @admin_required
    def edit_event(event_id):
        row = db.session.get(Workshop, event_id)
        if not row: return bad("Workshop not found.", 404)
        if request.method == "DELETE":
            db.session.delete(row); db.session.commit()
            return jsonify({"deleted": True})
        data = request.get_json(silent=True) or {}
        if "title" in data:
            value, error = clean_text(data["title"], 140, "Title", 4)
            if error: return bad(error)
            row.title = value
        if "event_type" in data:
            value, error = parse_choice(data["event_type"], EVENT_TYPES, "event type")
            if error: return bad(error)
            row.event_type = value
        if "description" in data:
            value, error = clean_multiline(data["description"], 2000, "Description", 20)
            if error: return bad(error)
            row.description = value
        if "starts_at" in data:
            value, error = parse_datetime(data["starts_at"], "Start date")
            if error: return bad(error)
            row.starts_at = value
        if "venue" in data:
            value, error = clean_text(data["venue"], 120, "Venue", 2)
            if error: return bad(error)
            row.venue = value
        if "capacity" in data:
            value, error = parse_int(data["capacity"], "Capacity", 1, 5000)
            if error: return bad(error)
            row.capacity = value
        if "domain" in data:
            value, error = parse_choice(data["domain"], EVENT_DOMAINS, "domain")
            if error: return bad(error)
            row.domain = value
        db.session.commit()
        return jsonify(workshop_admin(row))

    @app.patch("/api/admin/registrations/<int:registration_id>")
    @admin_required
    def attendance(registration_id):
        row = db.session.get(Registration, registration_id)
        if not row: return bad("Registration not found.", 404)
        data = request.get_json(silent=True) or {}
        attended, error = parse_bool(data.get("attended"), "Attended")
        if error: return bad(error)
        row.attended = attended
        db.session.commit()
        return jsonify({"id": row.id, "attended": row.attended})

    @app.get("/api/admin/resources")
    @admin_required
    def admin_resources():
        rows = db.session.scalars(select(Resource).order_by(Resource.category, Resource.title)).all()
        return jsonify([row.to_dict() for row in rows])

    @app.route("/api/admin/resources", methods=["POST"])
    @admin_required
    def create_resource():
        data = request.get_json(silent=True) or {}
        title, error = clean_text(data.get("title"), 140, "Title", 4)
        if error: return bad(error)
        description, error = clean_multiline(data.get("description"), 1500, "Description", 10)
        if error: return bad(error)
        category, error = parse_choice(data.get("category"), INTERESTS, "category")
        if error: return bad(error)
        difficulty, error = parse_choice(data.get("difficulty"), EXPERIENCES, "difficulty")
        if error: return bad(error)
        format_name, error = parse_choice(data.get("format"), FORMATS, "format")
        if error: return bad(error)
        url, error = parse_url(data.get("url"));
        if error: return bad(error)
        beginner, error = parse_bool(data.get("beginner_friendly", False), "Beginner friendly")
        if error: return bad(error)
        row = Resource(title=title, description=description, category=category, difficulty=difficulty, format=format_name, url=url, beginner_friendly=beginner)
        db.session.add(row); db.session.commit()
        return jsonify(row.to_dict()), 201

    @app.route("/api/admin/resources/<int:resource_id>", methods=["PUT", "PATCH", "DELETE"])
    @admin_required
    def edit_resource(resource_id):
        row = db.session.get(Resource, resource_id)
        if not row: return bad("Resource not found.", 404)
        if request.method == "DELETE":
            db.session.delete(row); db.session.commit()
            return jsonify({"deleted": True})
        data = request.get_json(silent=True) or {}
        fields = {"title": (clean_text, (data.get("title"), 140, "Title", 4))}
        if "title" in data:
            value, error = clean_text(data["title"], 140, "Title", 4)
            if error: return bad(error)
            row.title = value
        if "description" in data:
            value, error = clean_multiline(data["description"], 1500, "Description", 10)
            if error: return bad(error)
            row.description = value
        if "category" in data:
            value, error = parse_choice(data["category"], INTERESTS, "category")
            if error: return bad(error)
            row.category = value
        if "difficulty" in data:
            value, error = parse_choice(data["difficulty"], EXPERIENCES, "difficulty")
            if error: return bad(error)
            row.difficulty = value
        if "format" in data:
            value, error = parse_choice(data["format"], FORMATS, "format")
            if error: return bad(error)
            row.format = value
        if "url" in data:
            value, error = parse_url(data["url"])
            if error: return bad(error)
            row.url = value
        if "beginner_friendly" in data:
            value, error = parse_bool(data["beginner_friendly"], "Beginner friendly")
            if error: return bad(error)
            row.beginner_friendly = value
        db.session.commit()
        return jsonify(row.to_dict())

    @app.get("/api/admin/analytics")
    @admin_required
    def admin_analytics():
        return jsonify(analytics())

    @app.get("/api/admin/settings")
    @admin_required
    def get_settings():
        rows = db.session.scalars(select(Setting)).all()
        return jsonify({row.key: row.value for row in rows})

    @app.put("/api/admin/settings")
    @admin_required
    def update_settings():
        data = request.get_json(silent=True) or {}
        allowed = {"announcement", "community_name", "support_email"}
        for key, value in data.items():
            if key not in allowed: continue
            if not isinstance(value, str): return bad(f"{key} must be text.")
            if len(value) > 300: return bad(f"{key} must be 300 characters or fewer.")
            row = db.session.get(Setting, key) or Setting(key=key)
            row.value = value
            db.session.add(row)
        db.session.commit()
        return jsonify({row.key: row.value for row in db.session.scalars(select(Setting)).all()})

    return app
