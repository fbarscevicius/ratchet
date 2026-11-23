"""The examination timetable and candidates' papers."""

from collections import defaultdict
from datetime import date

from . import catalogue
from .errors import NotFound
from .models import Clash, Paper

SESSIONS = {"AM": "09:00", "PM": "13:30"}
LONG_DAY_MINUTES = 240


def _papers(rows):
    return {ref: Paper(ref, day, session, minutes) for ref, day, session, minutes in rows}


TIMETABLES = {
    "2026J": _papers([
        ("2100/01", date(2026, 5, 11), "AM", 105),
        ("3110/01", date(2026, 5, 11), "PM", 120),
        ("2110/01", date(2026, 5, 12), "AM", 90),
        ("3150/01", date(2026, 5, 12), "PM", 120),
        ("2120/01", date(2026, 5, 13), "AM", 105),
        ("3100/01", date(2026, 5, 13), "PM", 135),
        ("2170/01", date(2026, 5, 14), "AM", 45),
        ("2170/02", date(2026, 5, 14), "PM", 60),
        ("3180/01", date(2026, 5, 14), "PM", 120),
        ("3130/01", date(2026, 5, 15), "AM", 120),
        ("2150/01", date(2026, 5, 15), "PM", 120),
        ("2130/01", date(2026, 5, 18), "AM", 105),
        ("3160/01", date(2026, 5, 18), "AM", 135),
        ("3140/01", date(2026, 5, 18), "PM", 120),
        ("2140/01", date(2026, 5, 19), "AM", 105),
        ("3120/01", date(2026, 5, 19), "PM", 120),
        ("2100/02", date(2026, 5, 20), "AM", 105),
        ("3170/01", date(2026, 5, 20), "PM", 150),
        ("2160/01", date(2026, 5, 21), "AM", 120),
        ("3110/02", date(2026, 5, 21), "PM", 120),
        ("2110/02", date(2026, 5, 22), "AM", 90),
        ("3130/02", date(2026, 5, 22), "PM", 120),
        ("2170/03", date(2026, 6, 1), "AM", 75),
        ("3150/02", date(2026, 6, 1), "PM", 120),
        ("3100/02", date(2026, 6, 2), "AM", 135),
        ("3140/02", date(2026, 6, 2), "PM", 120),
        ("3160/02", date(2026, 6, 3), "AM", 135),
        ("3120/02", date(2026, 6, 3), "PM", 120),
        ("2120/03", date(2026, 6, 4), "AM", 60),
        ("2130/03", date(2026, 6, 4), "AM", 60),
        ("2140/03", date(2026, 6, 4), "PM", 60),
        ("3130/03", date(2026, 6, 5), "AM", 150),
        ("3180/02", date(2026, 6, 5), "PM", 120),
        ("3140/03", date(2026, 6, 8), "AM", 150),
        ("3150/03", date(2026, 6, 9), "AM", 150),
        ("2180/01", date(2026, 6, 10), "AM", 180),
    ]),
}


def _clock(text):
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)


def _text(total):
    return f"{total // 60:02d}:{total % 60:02d}"


def _order(paper):
    return (paper.day, list(SESSIONS).index(paper.session), paper.ref)


def paper(series_code, ref):
    """The paper of a component in a series. Raises NotFound."""
    try:
        return TIMETABLES[series_code][ref]
    except KeyError:
        raise NotFound(f"no paper {ref} in series {series_code}") from None


def papers_on(series_code, day):
    """Every paper of the series sat on `day`, morning first, then by reference."""
    papers = [p for p in TIMETABLES.get(series_code, {}).values() if p.day == day]
    return sorted(papers, key=_order)


def starts_at(paper):
    return SESSIONS[paper.session]


def ends_at(paper):
    return _text(_clock(SESSIONS[paper.session]) + paper.minutes)


def candidate_papers(store, centre_number, candidate_number, series_code):
    """The papers a candidate sits in a series, in timetable order."""
    timetable = TIMETABLES.get(series_code, {})
    found = []
    for entry in store.entries(centre_number=centre_number, series_code=series_code,
                               candidate_number=candidate_number):
        if entry.status == "withdrawn":
            continue
        syllabus = catalogue.syllabus(entry.syllabus_code)
        for component in syllabus.components:
            reference = catalogue.ref(syllabus.code, component.code)
            if reference in timetable:
                found.append(timetable[reference])
    return sorted(found, key=_order)


def clashes(store, centre_number, candidate_number, series_code):
    """Sessions in which the candidate has more than one paper."""
    by_session = defaultdict(list)
    for p in candidate_papers(store, centre_number, candidate_number, series_code):
        by_session[(p.day, p.session)].append(p.ref)
    found = [Clash(day, session, tuple(sorted(refs)))
             for (day, session), refs in by_session.items() if len(refs) > 1]
    return sorted(found, key=lambda c: (c.day, list(SESSIONS).index(c.session)))


def daily_minutes(store, centre_number, candidate_number, series_code, day):
    """Minutes of examinations the candidate sits on `day`."""
    return sum(p.minutes for p in candidate_papers(store, centre_number, candidate_number, series_code)
               if p.day == day)


def long_days(store, centre_number, candidate_number, series_code):
    """Days on which the candidate's papers run too long in total."""
    days = sorted({p.day for p in candidate_papers(store, centre_number, candidate_number, series_code)})
    return [day for day in days
            if daily_minutes(store, centre_number, candidate_number, series_code, day) > LONG_DAY_MINUTES]
