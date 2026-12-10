"""Read models for dashboards, matching, and charts.

Counts stay in Python on purpose. A campus community is small enough that a
readable pass beats a clever query, and the charts stay easy to audit.
"""

from datetime import datetime

from sqlalchemy import select

from .constants import EXPERIENCES, STATUS_LABELS
from .models import (
    Bookmark,
    Feedback,
    Mentor,
    MentorshipRequest,
    Registration,
    Resource,
    Setting,
    User,
    Workshop,
    as_list,
    db,
    iso,
)

RANK = {"Beginner": 0, "Intermediate": 1, "Advanced": 2}


def human_join(items):
    items = [item for item in items if item]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f", and {items[-1]}"


def build_summary(profile):
    interests = as_list(profile.interests)
    objectives = as_list(profile.objectives)
    focus = human_join(interests[:3]) or "the community"
    goals = [f"{item[0].lower()}{item[1:]}" for item in objectives[:2] if item]
    goal_text = human_join(goals) or "learn with the community"
    level = (profile.experience or "Beginner").lower()
    article = "an" if level[:1] in "aeiou" else "a"
    return (
        f"You're at {article} {level} level, focused on {focus}. "
        f"Your desk leads with ways to {goal_text}."
    )


def resource_score(resource, interests, experience):
    score = 0
    if resource.category in interests:
        score += 5
    user_rank = RANK.get(experience, 0)
    resource_rank = RANK.get(resource.difficulty, 0)
    if resource_rank <= user_rank:
        score += 3
    elif resource_rank == user_rank + 1:
        score += 1
    if resource.beginner_friendly and experience == "Beginner":
        score += 2
    return score


def bookmarked_ids(user_id):
    rows = db.session.scalars(select(Bookmark.resource_id).where(Bookmark.student_id == user_id))
    return set(rows)


def open_counts():
    rows = db.session.scalars(
        select(MentorshipRequest).where(MentorshipRequest.status.in_(("pending", "approved")))
    ).all()
    counts = {}
    for row in rows:
        counts[row.mentor_id] = counts.get(row.mentor_id, 0) + 1
    return counts


def registration_index():
    grouped = {}
    for row in db.session.scalars(select(Registration)).all():
        grouped.setdefault(row.workshop_id, []).append(row)
    return grouped


def present_workshop(workshop, grouped, user):
    regs = grouped.get(workshop.id, [])
    mine = next((row for row in regs if user and user.role == "student" and row.student_id == user.id), None)
    return workshop.to_dict(
        seats_taken=len(regs),
        registered=mine is not None,
        attended=bool(mine and mine.attended),
    )


def list_events(user, event_type="", domain="", when="all", mine=False):
    grouped = registration_index()
    now = datetime.now()
    selected = []
    for workshop in db.session.scalars(select(Workshop)).all():
        if event_type and workshop.event_type != event_type:
            continue
        if domain and workshop.domain != domain:
            continue
        if when == "upcoming" and workshop.starts_at < now:
            continue
        if when == "past" and workshop.starts_at >= now:
            continue
        payload = present_workshop(workshop, grouped, user)
        if mine and not payload["registered"]:
            continue
        selected.append(payload)
    if when == "past":
        selected.sort(key=lambda item: item["starts_at"], reverse=True)
    elif when == "upcoming":
        selected.sort(key=lambda item: item["starts_at"])
    else:
        upcoming = sorted((item for item in selected if not item["past"]), key=lambda item: item["starts_at"])
        past = sorted((item for item in selected if item["past"]), key=lambda item: item["starts_at"], reverse=True)
        selected = upcoming + past
    return selected


def filtered_resources(user, q="", category="", difficulty="", beginner=False, bookmarked=False):
    saved = bookmarked_ids(user.id) if user.role == "student" else set()
    needle = q.lower()
    selected = []
    for resource in db.session.scalars(select(Resource)).all():
        if category and resource.category != category:
            continue
        if difficulty and resource.difficulty != difficulty:
            continue
        if beginner and not resource.beginner_friendly:
            continue
        if bookmarked and resource.id not in saved:
            continue
        blob = f"{resource.title} {resource.description}".lower()
        if needle and needle not in blob:
            continue
        selected.append(resource)
    profile = user.profile if user.role == "student" else None
    if profile and profile.onboarded:
        interests = as_list(profile.interests)
        experience = profile.experience or "Beginner"
        selected.sort(key=lambda row: (-resource_score(row, interests, experience), row.title))
    else:
        selected.sort(key=lambda row: row.title)
    return [row.to_dict(bookmarked=row.id in saved) for row in selected]


def list_mentors(user, q="", expertise="", availability="", include_inactive=False):
    counts = open_counts()
    admin = user.role == "admin"
    needle = q.lower()
    selected = []
    mentors = db.session.scalars(select(Mentor).order_by(Mentor.name)).all()
    for mentor in mentors:
        if not mentor.active and not (admin and include_inactive):
            continue
        areas = as_list(mentor.expertise)
        if expertise and expertise not in areas:
            continue
        if availability and mentor.availability != availability:
            continue
        blob = f"{mentor.name} {mentor.role_title} {mentor.bio}".lower()
        if needle and needle not in blob:
            continue
        selected.append(mentor.to_dict(open_requests=counts.get(mentor.id, 0), admin=admin))
    if not admin:
        selected.sort(key=lambda item: (item["demand"] == "busy", item["name"]))
    return selected


def recommend_resources(profile, limit=4):
    saved = bookmarked_ids(profile.user_id)
    interests = as_list(profile.interests)
    experience = profile.experience or "Beginner"
    rows = db.session.scalars(select(Resource)).all()
    rows.sort(key=lambda row: (-resource_score(row, interests, experience), row.title))
    return [row.to_dict(bookmarked=row.id in saved) for row in rows[:limit]]


def suggest_mentors(profile, limit=3):
    interests = set(as_list(profile.interests))
    counts = open_counts()
    mentors = db.session.scalars(select(Mentor).where(Mentor.active.is_(True))).all()

    def overlap(mentor):
        return len(interests & set(as_list(mentor.expertise)))

    pool = [mentor for mentor in mentors if overlap(mentor) > 0] or list(mentors)
    pool.sort(key=lambda mentor: (-overlap(mentor), counts.get(mentor.id, 0), mentor.name))
    return [mentor.to_dict(open_requests=counts.get(mentor.id, 0)) for mentor in pool[:limit]]


def suggest_events(user, limit=3):
    interests = set(as_list(user.profile.interests)) if user.profile else set()
    events = list_events(user, when="upcoming")

    def score(event):
        if event["domain"] in interests:
            return 2
        if event["domain"] == "Open to all":
            return 1
        return 0

    events.sort(key=lambda event: (-score(event), event["full"], event["starts_at"]))
    return events[:limit]


def request_dict(row, admin=False):
    mentor = row.mentor
    data = {
        "id": row.id,
        "status": row.status,
        "status_label": STATUS_LABELS.get(row.status, row.status),
        "message": row.message,
        "category": row.category,
        "created_at": iso(row.created_at),
        "updated_at": iso(row.updated_at),
        "mentor": {
            "id": mentor.id,
            "name": mentor.name,
            "role_title": mentor.role_title,
            "expertise": as_list(mentor.expertise),
            "active": bool(mentor.active),
        },
    }
    if admin or row.status in ("approved", "completed"):
        data["contact_email"] = mentor.contact_email
    if admin:
        student = row.student
        profile = student.profile
        data["internal_notes"] = row.internal_notes or ""
        data["student"] = {
            "id": student.id,
            "name": student.name,
            "email": student.email,
            "experience": profile.experience if profile else "",
            "interests": as_list(profile.interests) if profile else [],
            "objectives": as_list(profile.objectives) if profile else [],
            "onboarded": bool(profile and profile.onboarded),
        }
    return data


def announcement_text():
    setting = db.session.get(Setting, "announcement")
    if not setting or not setting.value.strip():
        return ""
    return setting.value.strip()


def student_dashboard(user):
    profile = user.profile
    requests = db.session.scalars(
        select(MentorshipRequest)
        .where(MentorshipRequest.student_id == user.id)
        .order_by(MentorshipRequest.created_at.desc())
    ).all()
    regs = db.session.scalars(select(Registration).where(Registration.student_id == user.id)).all()
    now = datetime.now()
    upcoming = [row for row in regs if row.workshop and row.workshop.starts_at >= now]
    past = [row for row in regs if row.workshop and row.workshop.starts_at < now]
    upcoming.sort(key=lambda row: row.workshop.starts_at)
    past.sort(key=lambda row: row.workshop.starts_at, reverse=True)
    registrations = []
    for row in upcoming + past:
        event = row.workshop
        registrations.append(
            {
                "id": row.id,
                "attended": bool(row.attended),
                "created_at": iso(row.created_at),
                "event": {
                    "id": event.id,
                    "title": event.title,
                    "event_type": event.event_type,
                    "starts_at": iso(event.starts_at),
                    "venue": event.venue,
                    "domain": event.domain,
                    "past": event.starts_at < now,
                },
            }
        )
    feedback_rows = db.session.scalars(select(Feedback).where(Feedback.student_id == user.id)).all()
    return {
        "summary": build_summary(profile),
        "announcement": announcement_text(),
        "profile": profile.as_dict(),
        "recommended_resources": recommend_resources(profile),
        "suggested_mentors": suggest_mentors(profile),
        "upcoming_events": suggest_events(user),
        "requests": [request_dict(row) for row in requests],
        "registrations": registrations,
        "bookmark_count": len(bookmarked_ids(user.id)),
        "feedback_keys": [f"{row.target_type}:{row.target_id}" for row in feedback_rows],
    }


def student_rows(q="", interest="", experience=""):
    needle = q.lower()
    rows = []
    students = db.session.scalars(
        select(User).where(User.role == "student").order_by(User.created_at.desc())
    ).all()
    registrations = db.session.scalars(select(Registration)).all()
    by_student = {}
    for reg in registrations:
        by_student.setdefault(reg.student_id, []).append(reg)
    for student in students:
        profile = student.profile
        interests = as_list(profile.interests) if profile else []
        objectives = as_list(profile.objectives) if profile else []
        level = profile.experience if profile else ""
        onboarded = bool(profile and profile.onboarded)
        if interest and interest not in interests:
            continue
        if experience and level != experience:
            continue
        if needle and needle not in student.name.lower() and needle not in student.email.lower():
            continue
        participation = []
        for reg in by_student.get(student.id, []):
            event = reg.workshop
            if not event:
                continue
            participation.append(
                {
                    "event_id": event.id,
                    "title": event.title,
                    "event_type": event.event_type,
                    "starts_at": iso(event.starts_at),
                    "attended": bool(reg.attended),
                }
            )
        participation.sort(key=lambda item: item["starts_at"], reverse=True)
        rows.append(
            {
                "id": student.id,
                "name": student.name,
                "email": student.email,
                "created_at": iso(student.created_at),
                "onboarded": onboarded,
                "experience": level,
                "interests": interests,
                "objectives": objectives,
                "participation": participation,
            }
        )
    return rows


def month_keys(count=6):
    now = datetime.now()
    keys = []
    year, month = now.year, now.month
    for _ in range(count):
        keys.append((year, month))
        month -= 1
        if month == 0:
            year -= 1
            month = 12
    keys.reverse()
    return keys


def month_label(year, month):
    return datetime(year, month, 1).strftime("%b '%y")


def overview():
    students = db.session.scalars(select(User).where(User.role == "student")).all()
    mentors = db.session.scalars(select(Mentor).where(Mentor.active.is_(True))).all()
    requests = db.session.scalars(select(MentorshipRequest)).all()
    workshops = db.session.scalars(select(Workshop)).all()
    registrations = db.session.scalars(select(Registration)).all()
    bookmarks = db.session.scalars(select(Bookmark)).all()
    feedback = db.session.scalars(select(Feedback)).all()
    now = datetime.now()
    pending = [row for row in requests if row.status == "pending"]
    pending.sort(key=lambda row: row.created_at, reverse=True)
    upcoming = [row for row in workshops if row.starts_at >= now]
    upcoming.sort(key=lambda row: row.starts_at)
    onboarded_ids = {row.id for row in students if row.profile and row.profile.onboarded}
    joined = {row.student_id for row in registrations if row.student_id in onboarded_ids}
    rate = round(100 * len(joined) / len(onboarded_ids), 1) if onboarded_ids else 0
    average = round(sum(row.rating for row in feedback) / len(feedback), 1) if feedback else None
    levels = {name: 0 for name in EXPERIENCES}
    for student in students:
        level = student.profile.experience if student.profile else ""
        if level in levels:
            levels[level] += 1
    buckets = {key: 0 for key in month_keys()}
    for row in registrations:
        key = (row.created_at.year, row.created_at.month)
        if key in buckets:
            buckets[key] += 1
    grouped = registration_index()
    return {
        "learners": len(students),
        "onboarded": len(onboarded_ids),
        "mentors": len(mentors),
        "pending_requests": len(pending),
        "upcoming_workshops": len(upcoming),
        "registrations": len(registrations),
        "bookmark_count": len(bookmarks),
        "feedback_average": average,
        "participation_rate": rate,
        "experience_breakdown": [{"name": name, "value": levels[name]} for name in EXPERIENCES],
        "registration_trend": [
            {"month": month_label(*key), "registrations": buckets[key]} for key in buckets
        ],
        "pending": [request_dict(row, admin=True) for row in pending[:5]],
        "upcoming": [present_workshop(row, grouped, None) for row in upcoming[:4]],
    }


def feedback_title(row):
    if row.target_type == "workshop":
        workshop = db.session.get(Workshop, row.target_id)
        return workshop.title if workshop else "Removed session"
    request_row = db.session.get(MentorshipRequest, row.target_id)
    if request_row and request_row.mentor:
        return f"Mentorship with {request_row.mentor.name}"
    return "Mentorship session"


def feedback_public(row):
    author = "Anonymous"
    if not row.anonymous and row.student:
        author = row.student.name
    return {
        "id": row.id,
        "target_type": row.target_type,
        "target_title": feedback_title(row),
        "rating": row.rating,
        "comment": row.comment,
        "anonymous": bool(row.anonymous),
        "author": author,
        "created_at": iso(row.created_at),
    }


def analytics():
    students = db.session.scalars(select(User).where(User.role == "student")).all()
    registrations = db.session.scalars(select(Registration)).all()
    requests = db.session.scalars(select(MentorshipRequest)).all()
    feedback = db.session.scalars(select(Feedback).order_by(Feedback.created_at.desc())).all()
    bookmarks = db.session.scalars(select(Bookmark)).all()
    resources = db.session.scalars(select(Resource)).all()
    interest_counts = {}
    onboarded_ids = set()
    for student in students:
        profile = student.profile
        if not profile or not profile.onboarded:
            continue
        onboarded_ids.add(student.id)
        for interest in as_list(profile.interests):
            interest_counts[interest] = interest_counts.get(interest, 0) + 1
    interests = [{"name": name, "count": count} for name, count in interest_counts.items()]
    interests.sort(key=lambda item: (-item["count"], item["name"]))
    bookmark_counts = {}
    for row in bookmarks:
        bookmark_counts[row.resource_id] = bookmark_counts.get(row.resource_id, 0) + 1
    engagement = []
    for resource in resources:
        count = bookmark_counts.get(resource.id, 0)
        if count:
            engagement.append(
                {"name": resource.title, "category": resource.category, "bookmarks": count}
            )
    engagement.sort(key=lambda item: (-item["bookmarks"], item["name"]))
    distribution = {star: 0 for star in range(1, 6)}
    for row in feedback:
        if row.rating in distribution:
            distribution[row.rating] += 1
    reg_buckets = {key: 0 for key in month_keys()}
    req_buckets = {key: 0 for key in month_keys()}
    for row in registrations:
        key = (row.created_at.year, row.created_at.month)
        if key in reg_buckets:
            reg_buckets[key] += 1
    for row in requests:
        key = (row.created_at.year, row.created_at.month)
        if key in req_buckets:
            req_buckets[key] += 1
    joined = {row.student_id for row in registrations if row.student_id in onboarded_ids}
    rate = round(100 * len(joined) / len(onboarded_ids), 1) if onboarded_ids else 0
    average = round(sum(row.rating for row in feedback) / len(feedback), 1) if feedback else None
    return {
        "average_rating": average,
        "feedback_count": len(feedback),
        "bookmark_count": len(bookmarks),
        "participation_rate": rate,
        "interest_counts": interests,
        "resource_engagement": engagement[:6],
        "rating_distribution": [
            {"rating": str(star), "count": distribution[star]} for star in range(1, 6)
        ],
        "trend": [
            {
                "month": month_label(*key),
                "registrations": reg_buckets[key],
                "requests": req_buckets[key],
            }
            for key in reg_buckets
        ],
        "feedback": [feedback_public(row) for row in feedback],
    }


def public_home():
    learners = db.session.scalars(select(User).where(User.role == "student")).all()
    mentors = db.session.scalars(select(Mentor).where(Mentor.active.is_(True))).all()
    workshops = len(db.session.scalars(select(Workshop)).all())
    registrations = len(db.session.scalars(select(Registration)).all())
    resources = db.session.scalars(select(Resource)).all()
    picked = []
    seen = set()
    for resource in sorted(resources, key=lambda row: (not row.beginner_friendly, row.title)):
        if resource.category in seen:
            continue
        picked.append(resource.to_dict())
        seen.add(resource.category)
        if len(picked) == 3:
            break
    counts = open_counts()
    ordered = sorted(mentors, key=lambda row: (-row.experience_years, row.name))
    featured = ordered[:3]
    peer = next((row for row in ordered if row.experience_years <= 2 and row not in featured), None)
    if peer:
        featured.append(peer)
    else:
        featured = ordered[:4]
    upcoming = list_events(None, when="upcoming")[:3]
    return {
        "stats": {
            "learners": len(learners),
            "mentors": len(mentors),
            "workshops": workshops,
            "registrations": registrations,
        },
        "resources": picked,
        "mentors": [row.to_dict(open_requests=counts.get(row.id, 0)) for row in featured],
        "workshops": upcoming,
    }
