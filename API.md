# TechSakhi API

Base URL: `http://127.0.0.1:5000/api`

## Authentication

- `POST /auth/register` - create a student account
- `POST /auth/login` - return a JWT bearer token
- `GET /me` - return the current account

Send authenticated requests with `Authorization: Bearer <token>`.

## Student

- `POST /onboarding` - save interests, experience, and objectives
- `GET /student/dashboard` - personalized dashboard
- `GET /resources` - filter and search learning resources
- `POST /resources/:id/bookmark` - toggle a bookmark
- `GET /mentors` - search active mentors
- `POST /mentorship-requests` - submit a mentorship request
- `GET /events` - discover and filter events
- `POST /events/:id/register` - toggle event registration
- `POST /feedback` - submit anonymous or attributed feedback

## Core Team Admin

- `GET /admin/overview`
- `GET /admin/students`
- `GET|POST /admin/mentors`
- `PUT|PATCH /admin/mentors/:id`
- `GET|PATCH /admin/mentorship-requests`
- `GET|POST /admin/events`
- `PUT|PATCH|DELETE /admin/events/:id`
- `PATCH /admin/registrations/:id`
- `GET|POST /admin/resources`
- `PUT|PATCH|DELETE /admin/resources/:id`
- `GET /admin/analytics`
- `GET|PUT /admin/settings`

Admin routes require a JWT belonging to a user with the `admin` role.

## Errors

Errors use JSON: `{ "error": "Human-readable message" }` with HTTP 400, 401, 403, 404, 409, or 500 status codes.
