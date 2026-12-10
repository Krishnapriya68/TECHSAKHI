"""Form validation shared by every write endpoint."""

import re
from datetime import datetime

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean_text(value, max_len, field, min_len=1):
    if not isinstance(value, str):
        return None, f"{field} must be text."
    text = " ".join(value.split())
    if len(text) < min_len:
        if min_len <= 1:
            return None, f"{field} is required."
        return None, f"{field} must be at least {min_len} characters."
    if len(text) > max_len:
        return None, f"{field} must be {max_len} characters or fewer."
    return text, None


def clean_multiline(value, max_len, field, min_len=1):
    if value is None:
        value = ""
    if not isinstance(value, str):
        return None, f"{field} must be text."
    text = value.replace("\r\n", "\n").strip()
    if len(text) < min_len:
        if min_len <= 1:
            return None, f"{field} is required."
        return None, f"{field} must be at least {min_len} characters."
    if len(text) > max_len:
        return None, f"{field} must be {max_len} characters or fewer."
    return text, None


def parse_name(value):
    if not isinstance(value, str):
        return None, "Name must be text."
    name = " ".join(value.split())
    if len(name) < 2 or len(name) > 80:
        return None, "Name must be 2 to 80 characters."
    if any(char.isdigit() for char in name):
        return None, "Name should not include numbers."
    if not all(char.isalpha() or char in " .'-" for char in name):
        return None, "Use letters, spaces, apostrophes, or hyphens."
    if not name[0].isalpha():
        return None, "Name should start with a letter."
    return name, None


def parse_email(value):
    if not isinstance(value, str):
        return None, "Email must be text."
    email = value.strip().lower()
    if not EMAIL_RE.match(email) or len(email) > 120:
        return None, "Enter a valid email address."
    return email, None


def parse_password(value):
    if not isinstance(value, str) or len(value) < 8 or len(value) > 80:
        return None, "Password must be 8 to 80 characters."
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        return None, "Password must include a letter and a number."
    return value, None


def parse_choice(value, allowed, field):
    if value not in allowed:
        return None, f"Choose a valid {field}."
    return value, None


def parse_choice_list(value, allowed, field, minimum=1):
    if not isinstance(value, list):
        return None, f"{field} must be a list."
    picked = []
    for item in value:
        if not isinstance(item, str) or item not in allowed:
            return None, f'"{item}" is not a valid option for {field}.'
        if item not in picked:
            picked.append(item)
    if len(picked) < minimum:
        return None, f"Choose at least {minimum} in {field}."
    return picked, None


def parse_bool(value, field):
    if not isinstance(value, bool):
        return None, f"{field} must be true or false."
    return value, None


def parse_int(value, field, min_v, max_v):
    if isinstance(value, bool):
        return None, f"{field} must be a number."
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if not isinstance(value, int):
        return None, f"{field} must be a number."
    if value < min_v or value > max_v:
        return None, f"{field} must be between {min_v} and {max_v}."
    return value, None


def parse_datetime(value, field):
    if not isinstance(value, str):
        return None, f"{field} must be a date and time."
    raw = value.strip()
    if len(raw) == 16:
        raw += ":00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None, f"{field} must be a valid date and time."
    if parsed.tzinfo is not None:
        parsed = parsed.replace(tzinfo=None)
    if parsed.year < 2020 or parsed.year > 2035:
        return None, f"{field} must fall between 2020 and 2035."
    return parsed, None


def parse_url(value):
    if not isinstance(value, str):
        return None, "Link must be an https URL."
    url = value.strip()
    if not url.startswith("https://") or any(ch.isspace() for ch in url) or len(url) > 300:
        return None, "Link must be an https URL."
    return url, None
