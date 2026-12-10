"""Shared vocabularies. The API exposes these so the interface cannot drift."""

INTERESTS = [
    "Artificial Intelligence",
    "Machine Learning",
    "Web Development",
    "Python",
    "Data Science",
    "Cybersecurity",
    "Cloud Computing",
    "UI/UX",
    "App Development",
]

EXPERIENCES = ["Beginner", "Intermediate", "Advanced"]

OBJECTIVES = [
    "Learn programming",
    "Build projects",
    "Participate in hackathons",
    "Attend workshops",
    "Find mentorship",
    "Explore career opportunities",
]

EVENT_TYPES = [
    "Workshop",
    "Hands-on session",
    "Hackathon",
    "Community discussion",
    "Mentorship session",
]

EVENT_DOMAINS = INTERESTS + ["Open to all"]

FORMATS = ["Article", "Video", "Course", "Documentation", "Interactive"]

AVAILABILITIES = [
    "Weekday evenings",
    "Weekday afternoons",
    "Weekend mornings",
    "Weekend afternoons",
    "By appointment",
]

MENTORSHIP_CATEGORIES = [
    "Fundamentals",
    "Project guidance",
    "Career guidance",
    "Hackathons",
    "Portfolio review",
]

REQUEST_STATUSES = ["pending", "approved", "rejected", "completed"]

ALLOWED_TRANSITIONS = {
    "pending": {"approved", "rejected"},
    "approved": {"completed", "rejected"},
    "rejected": {"pending"},
    "completed": set(),
}

STATUS_LABELS = {
    "pending": "Waiting for the core team",
    "approved": "Approved — you can contact your mentor",
    "rejected": "Not approved this time",
    "completed": "Completed",
}
