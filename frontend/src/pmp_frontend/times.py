"""Dates and times as people here read them: entered and shown in Belgian time."""

from datetime import datetime
from zoneinfo import ZoneInfo

BRUSSELS = ZoneInfo("Europe/Brussels")


def local(moment: str) -> datetime:
    return datetime.fromisoformat(moment).astimezone(BRUSSELS)


def shown(moment: str) -> str:
    return local(moment).strftime("%d/%m/%Y %H:%M")


def iso_date(text: str) -> str | None:
    """A date typed as dd/mm/yyyy (R29; or yyyy-mm-dd) as yyyy-mm-dd, or None
    if unreadable."""
    text = text.strip()
    for form in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, form).date().isoformat()
        except ValueError:
            continue
    return None


def clock_time(text: str) -> str | None:
    """A 24-hour time typed as hh:mm (R30), or None if unreadable."""
    try:
        return datetime.strptime(text.strip(), "%H:%M").strftime("%H:%M")
    except ValueError:
        return None


def moment_from(date_text: str, time_text: str) -> str | None:
    """The ISO moment for a date (dd/mm/yyyy) and time in Belgian time, or
    None if unreadable."""
    day = iso_date(date_text)
    if day is None:
        return None
    try:
        moment = datetime.fromisoformat(f"{day}T{time_text}")
    except ValueError:
        return None
    return moment.replace(tzinfo=BRUSSELS).isoformat()
