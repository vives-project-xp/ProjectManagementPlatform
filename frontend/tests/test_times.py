"""Dates typed day first (R29)."""

from pmp_frontend.times import iso_date, moment_from


def test_a_date_is_read_day_first():
    assert iso_date("03/12/2026") == "2026-12-03"
    assert iso_date(" 31/01/2027 ") == "2027-01-31"
    assert iso_date("2026-12-03") == "2026-12-03"


def test_a_month_first_or_broken_date_is_refused():
    assert iso_date("12/31/2026") is None
    assert iso_date("") is None
    assert iso_date("3 Dec") is None


def test_a_moment_is_in_belgian_time():
    assert moment_from("03/12/2026", "14:30") == "2026-12-03T14:30:00+01:00"
    assert moment_from("03/12/2026", "") is None
