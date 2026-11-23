"""Rooms and invigilators for each examination session at a centre."""

from . import access, timetable
from .models import RoomCount

ROOMS = ("hall", "extra", "separate")
EXTRA_TIME_ROOM_FROM = 25
CANDIDATES_PER_INVIGILATOR = {"hall": 30, "extra": 20, "separate": 1}


def room_for(arrangements):
    """The room a candidate with these arrangements sits in."""
    if access.needs_separate_room(arrangements):
        return "separate"
    if access.extra_time(arrangements) >= EXTRA_TIME_ROOM_FROM:
        return "extra"
    return "hall"


def invigilators_for(room, candidates):
    """Invigilators needed for a room holding this many candidates."""
    per = CANDIDATES_PER_INVIGILATOR[room]
    return -(-candidates // per)


def session_candidates(store, centre_number, series_code, day, session):
    """The centre's candidates who sit a paper in the session."""
    found = []
    for candidate in store.candidates(centre_number):
        for paper in timetable.candidate_papers(store, centre_number, candidate.number, series_code):
            if paper.day == day and paper.session == session:
                found.append(candidate)
                break
    return found


def room_plan(store, centre_number, series_code, day, session):
    """One RoomCount per room in use, in the order hall, extra, separate."""
    counts = dict.fromkeys(ROOMS, 0)
    for candidate in session_candidates(store, centre_number, series_code, day, session):
        counts[room_for(candidate.arrangements)] += 1
    return [RoomCount(room, counts[room], invigilators_for(room, counts[room]))
            for room in ROOMS if counts[room]]


def duty(store, centre_number, series_code, day):
    """Invigilators the centre needs over the whole day."""
    return sum(count.invigilators
               for session in timetable.SESSIONS
               for count in room_plan(store, centre_number, series_code, day, session))
