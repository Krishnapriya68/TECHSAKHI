# TechSakhi

**Women in Tech — Learning, Mentorship & Community Platform**

TechSakhi is a production-style community management application developed for GDG on Campus, VIT Bhopal University. It connects students with technical learning resources, mentors, workshops, and the GDGC core team in a single workflow.

## Problem statement

Women entering technology often encounter fragmented learning resources, limited access to informed mentors, uncertain campus event information, and little visibility into a community's real support network. These barriers make it harder to discover a practical learning path, find credible guidance, and build sustained confidence.

## Proposed solution

TechSakhi provides a student workspace for onboarding and personalized recommendations, plus a protected core-team desk for community operations. Students can discover resources, bookmark learning content, request mentorship, register for events, and receive status updates. Core team members can manage the full community lifecycle from learner information and mentor availability to event participation and feedback analytics.

## Technology

- React 19, Vite, Tailwind CSS, Lucide React
- Recharts
- Python Flask REST API
- Flask-SQLAlchemy and SQLite
- JWT bearer authentication with role-based authorization
- pytest

## Architecture

- `frontend/` - responsive landing, student, onboarding, and admin interfaces
- `backend/app/models.py` - SQLite persistence models
- `backend/app/__init__.py` - Flask app factory and REST routes
- `backend/app/auth_utils.py` - JWT parsing and role decorators
- `backend/app/insights.py` - dashboard, matching, and analytics queries
- `backend/app/validate.py` - shared form and API validation
- `backend/init_db.py` - database reset and realistic demonstration data

## Quick start

### Backend

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python backend\init_db.py
python backend\run.py
```

API: `http://127.0.0.1:5000/api/health`

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Frontend: `http://127.0.0.1:5173`

## Demo accounts

| Role | Email | Password |
|---|---|---|
| Student | `student@techsakhi.org` | `Student123!` |
| Core team admin | `admin@techsakhi.org` | `Admin123!` |

Use the student account to complete onboarding and submit requests or event registrations. Use the admin account to manage those records.

## Demonstration journey

1. Open the landing page and join as a student.
2. Complete interests, experience, and objective onboarding.
3. Review personalized resources and bookmarks.
4. Find a mentor and submit a request.
5. Register for a workshop.
6. Sign out and enter the admin account.
7. Approve the mentorship request and view/edit event participants.
8. Return to the student account to see the updated status.

## Community implementation plan

- **Community onboarding:** present TechSakhi at GDGC orientations and collect students through interest-based onboarding.
- **Mentor registration drives:** recruit verified alumni, faculty, and industry professionals; review expertise and availability before activation.
- **Beginner-friendly workshops:** schedule recurring labs for web, Python, AI, cloud, cybersecurity, and design.
- **Peer learning groups:** use shared domains and event participation to establish small study pods.
- **Regular feedback collection:** gather optional anonymous session feedback and review trends after each workshop cycle.

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest
```

API route and role protection tests live in `backend/tests/`.

## Future improvements

- Email notifications and calendar invitations
- Azure/Cloud deployment with managed database storage
- OAuth and institutional identity provider integration
- Mentor matching scores and scheduling
- Rich media for learning pathways
- Content moderation and audit logs
- Privacy controls and data retention workflows
