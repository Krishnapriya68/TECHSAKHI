"""Create and seed the TechSakhi SQLite database."""

import os
from datetime import datetime, timedelta

from app import create_app
from app.models import (
    db,
    Feedback,
    Mentor,
    MentorshipRequest,
    Registration,
    Resource,
    Setting,
    StudentProfile,
    User,
    Workshop,
)
from werkzeug.security import generate_password_hash


app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    admin = User(name="Aarav Sharma", email="admin@techsakhi.org", password_hash=generate_password_hash("Admin123!"), role="admin")
    student = User(name="Ananya Singh", email="student@techsakhi.org", password_hash=generate_password_hash("Student123!"), role="student")
    second = User(name="Meera Patel", email="meera@techsakhi.org", password_hash=generate_password_hash("Student123!"), role="student")
    db.session.add_all([admin, student, second])
    db.session.flush()

    db.session.add_all([
        StudentProfile(user_id=student.id, interests=["Web Development", "UI/UX", "Python"], experience="Beginner", objectives=["Learn programming", "Build projects", "Find mentorship"], onboarded=True),
        StudentProfile(user_id=second.id, interests=["Artificial Intelligence", "Machine Learning", "Data Science"], experience="Intermediate", objectives=["Participate in hackathons", "Explore career opportunities"], onboarded=True),
    ])

    mentors = [
        Mentor(name="Riya Mehta", role_title="Software Engineer, Google", bio="Frontend engineer who enjoys making complex products feel clear and welcoming.", contact_email="riya@techsakhi.org", expertise=["Web Development", "UI/UX"], experience_years=6, availability="Weekday evenings", categories=["Project guidance", "Portfolio review"], active=True),
        Mentor(name="Sara Khan", role_title="ML Engineer, Microsoft", bio="Applied AI engineer focused on practical machine learning systems and responsible technology.", contact_email="sara@techsakhi.org", expertise=["Artificial Intelligence", "Machine Learning", "Python"], experience_years=7, availability="Weekend mornings", categories=["Fundamentals", "Project guidance", "Hackathons"], active=True),
        Mentor(name="Nandini Rao", role_title="Cloud Architect, AWS", bio="Cloud architect helping students design dependable, scalable applications.", contact_email="nandini@techsakhi.org", expertise=["Cloud Computing", "Web Development"], experience_years=8, availability="Weekend afternoons", categories=["Career guidance", "Project guidance"], active=True),
        Mentor(name="Isha Verma", role_title="Security Engineer, Deloitte", bio="Cybersecurity practitioner with a passion for security fundamentals and community education.", contact_email="isha@techsakhi.org", expertise=["Cybersecurity", "Python"], experience_years=5, availability="Weekday afternoons", categories=["Fundamentals", "Hackathons"], active=True),
        Mentor(name="Tanya Gupta", role_title="Data Scientist, Flipkart", bio="Data scientist who mentors students through analytics projects and portfolio development.", contact_email="tanya@techsakhi.org", expertise=["Data Science", "Machine Learning", "Python"], experience_years=6, availability="By appointment", categories=["Project guidance", "Portfolio review", "Career guidance"], active=True),
        Mentor(name="Priya Nair", role_title="Android Developer, PhonePe", bio="Mobile developer interested in product thinking, Kotlin, and accessible app experiences.", contact_email="priya@techsakhi.org", expertise=["App Development", "UI/UX"], experience_years=4, availability="Weekend mornings", categories=["Fundamentals", "Project guidance"], active=True),
        Mentor(name="Kavya Joshi", role_title="Design Lead, Razorpay", bio="Product designer mentoring early-career designers in research, systems, and storytelling.", contact_email="kavya@techsakhi.org", expertise=["UI/UX", "App Development"], experience_years=9, availability="Weekday evenings", categories=["Portfolio review", "Career guidance"], active=True),
        Mentor(name="Aditi Bansal", role_title="Platform Engineer, Atlassian", bio="Backend and platform engineer supporting students who want to build dependable services.", contact_email="aditi@techsakhi.org", expertise=["Python", "Web Development", "Cloud Computing"], experience_years=5, availability="Weekday afternoons", categories=["Fundamentals", "Project guidance", "Hackathons"], active=True),
    ]
    db.session.add_all(mentors)

    resources = [
        Resource(title="Python for Everybody", description="A friendly introduction to programming with Python, data, and automation.", category="Python", difficulty="Beginner", format="Course", url="https://www.py4e.com/", beginner_friendly=True),
        Resource(title="freeCodeCamp Responsive Web Design", description="Learn HTML, CSS, accessibility, and responsive layout through hands-on projects.", category="Web Development", difficulty="Beginner", format="Interactive", url="https://www.freecodecamp.org/learn/2022/responsive-web-design/", beginner_friendly=True),
        Resource(title="Fast.ai Practical Deep Learning", description="A practical course for building effective deep learning applications.", category="Artificial Intelligence", difficulty="Intermediate", format="Course", url="https://course.fast.ai/", beginner_friendly=False),
        Resource(title="Google ML Crash Course", description="Concise lessons and exercises covering core machine learning concepts.", category="Machine Learning", difficulty="Beginner", format="Course", url="https://developers.google.com/machine-learning/crash-course", beginner_friendly=True),
        Resource(title="Kaggle Learn Data Visualization", description="Create clear charts and communicate patterns in real datasets.", category="Data Science", difficulty="Beginner", format="Interactive", url="https://www.kaggle.com/learn/data-visualization", beginner_friendly=True),
        Resource(title="TryHackMe Intro to Cyber Security", description="Build core cybersecurity knowledge through guided, practical labs.", category="Cybersecurity", difficulty="Beginner", format="Interactive", url="https://tryhackme.com/module/introduction-to-cyber-security", beginner_friendly=True),
        Resource(title="Microsoft Azure Fundamentals", description="Explore cloud concepts, services, architecture, security, and cost management.", category="Cloud Computing", difficulty="Beginner", format="Documentation", url="https://learn.microsoft.com/azure/", beginner_friendly=True),
        Resource(title="Google UX Design Fundamentals", description="Understand user research, wireframes, usability, and accessible product design.", category="UI/UX", difficulty="Beginner", format="Article", url="https://developers.google.com/design-guidelines", beginner_friendly=True),
        Resource(title="Android Developers Training", description="Official Kotlin and Jetpack Compose training for Android app builders.", category="App Development", difficulty="Intermediate", format="Documentation", url="https://developer.android.com/courses", beginner_friendly=False),
        Resource(title="CS50's Introduction to AI", description="Explore search, optimization, machine learning, and neural networks in practice.", category="Artificial Intelligence", difficulty="Advanced", format="Video", url="https://cs50.harvard.edu/ai/", beginner_friendly=False),
        Resource(title="MDN Web Docs", description="The definitive reference for HTML, CSS, JavaScript, and web platform APIs.", category="Web Development", difficulty="Intermediate", format="Documentation", url="https://developer.mozilla.org/", beginner_friendly=True),
        Resource(title="GitHub Skills", description="Learn Git, GitHub Actions, and collaborative software workflows through exercises.", category="Python", difficulty="Beginner", format="Interactive", url="https://skills.github.com/", beginner_friendly=True),
    ]
    db.session.add_all(resources)

    now = datetime.now()
    workshops = [
        Workshop(title="Build a Career Portfolio with GitHub", event_type="Hands-on session", description="Create a polished project portfolio, write useful READMEs, and explain technical work clearly.", starts_at=now + timedelta(days=4, hours=3), venue="Innovation Lab, C-Block", capacity=80, domain="Web Development"),
        Workshop(title="Python Problem Solving Sprint", event_type="Workshop", description="Practice approachable algorithms and collaborative debugging with mentors.", starts_at=now + timedelta(days=8), venue="Computer Centre, Room 204", capacity=60, domain="Python"),
        Workshop(title="Women in AI Community Circle", event_type="Community discussion", description="A candid conversation about learning AI, choosing projects, and navigating a technical career.", starts_at=now + timedelta(days=12), venue="GDGC Community Studio", capacity=100, domain="Artificial Intelligence"),
        Workshop(title="24 Hour Campus Hackathon", event_type="Hackathon", description="Form a team, validate an idea, prototype rapidly, and present a working solution.", starts_at=now + timedelta(days=20), venue="Main Auditorium", capacity=180, domain="Open to all"),
        Workshop(title="Mentor Match Lab", event_type="Mentorship session", description="Meet mentors, refine your learning goals, and prepare thoughtful questions for guidance.", starts_at=now + timedelta(days=15), venue="Student Collaboration Space", capacity=45, domain="Open to all"),
    ]
    db.session.add_all(workshops)
    db.session.flush()

    db.session.add_all([
        Registration(workshop_id=workshops[0].id, student_id=student.id),
        Registration(workshop_id=workshops[1].id, student_id=student.id),
        Registration(workshop_id=workshops[0].id, student_id=second.id),
        Registration(workshop_id=workshops[2].id, student_id=second.id),
    ])

    db.session.add_all([
        MentorshipRequest(student_id=student.id, mentor_id=mentors[0].id, category="Project guidance", message="I would love help planning my first full-stack project and reviewing my GitHub portfolio.", status="pending"),
        MentorshipRequest(student_id=second.id, mentor_id=mentors[1].id, category="Hackathons", message="I am preparing for my first machine learning hackathon and want advice on team and project planning.", status="approved", internal_notes="Sara accepted; share project calendar in the next community call."),
    ])

    db.session.add_all([
        Feedback(student_id=student.id, anonymous=True, target_type="workshop", target_id=workshops[0].id, rating=5, comment="Clear structure and genuinely useful feedback on the portfolio project."),
        Feedback(student_id=second.id, anonymous=True, target_type="workshop", target_id=workshops[2].id, rating=4, comment="The discussion made AI career paths feel much more approachable."),
    ])

    db.session.add_all([
        Setting(key="announcement", value="Applications are open for the next mentorship cohort. Submit a request through your dashboard."),
        Setting(key="community_name", value="GDGC on Campus · VIT Bhopal"),
        Setting(key="support_email", value="techsakhi@vitbhopal.ac.in"),
    ])
    db.session.commit()

    print("TechSakhi database initialized.")
    print("Student: student@techsakhi.org / Student123!")
    print("Admin: admin@techsakhi.org / Admin123!")


if __name__ == "__main__":
    app.app_context().push()
