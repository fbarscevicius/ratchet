"""Records held by the board. Field meanings are given in docs/api.md and the rule files."""

from dataclasses import dataclass
from datetime import date

from .errors import NotFound


@dataclass(frozen=True)
class Component:
    code: str
    title: str
    kind: str
    max_mark: int
    weighted_max: int


@dataclass(frozen=True)
class Syllabus:
    code: str
    title: str
    level: str
    components: tuple

    def component(self, code):
        for component in self.components:
            if component.code == code:
                return component
        raise NotFound(f"syllabus {self.code} has no component {code!r}")

    @property
    def maximum(self):
        return sum(component.weighted_max for component in self.components)


@dataclass(frozen=True)
class Series:
    code: str
    entry_deadline: date
    late_deadline: date
    first_exam: date
    results_on: date


@dataclass(frozen=True)
class Centre:
    number: str
    name: str


@dataclass(frozen=True)
class Candidate:
    centre_number: str
    number: str
    name: str
    born_on: date
    arrangements: tuple = ()


@dataclass
class Entry:
    id: str
    centre_number: str
    candidate_number: str
    syllabus_code: str
    series_code: str
    entered_on: date
    fee_band: str = "standard"
    status: str = "entered"
    withdrawn_on: date = None


@dataclass
class Mark:
    entry_id: str
    component_code: str
    raw: int = None
    absent: bool = False
    centre_raw: int = None


@dataclass(frozen=True)
class Result:
    entry_id: str
    total: int
    grade: str
    graded_on: date


@dataclass(frozen=True)
class ResultRow:
    candidate_number: str
    name: str
    syllabus_code: str
    total: int
    grade: str


@dataclass(frozen=True)
class Paper:
    ref: str
    day: date
    session: str
    minutes: int


@dataclass(frozen=True)
class Clash:
    day: date
    session: str
    refs: tuple


@dataclass(frozen=True)
class Arrangement:
    code: str
    description: str
    extra_time: int
    separate_room: bool


@dataclass(frozen=True)
class RoomCount:
    room: str
    candidates: int
    invigilators: int


@dataclass(frozen=True)
class InvoiceLine:
    entry_id: str
    code: str
    description: str
    amount_pence: int


@dataclass(frozen=True)
class Invoice:
    number: str
    centre_number: str
    series_code: str
    issued_on: date
    lines: tuple
    total_pence: int


@dataclass(frozen=True)
class GradeCount:
    grade: str
    count: int
    cumulative_tenths: int


@dataclass
class Enquiry:
    id: str
    entry_id: str
    service: str
    component_codes: tuple
    requested_on: date
    fee_pence: int
    old_grade: str
    status: str = "open"
    new_grade: str = None
    fee_waived: bool = False
    completed_on: date = None


@dataclass(frozen=True)
class Moderation:
    centre_number: str
    series_code: str
    syllabus_code: str
    component_code: str
    sample: tuple
    adjustment: int
    moderated_on: date


@dataclass(frozen=True)
class Consideration:
    entry_id: str
    reason_code: str
    percent: int
    granted_on: date


@dataclass(frozen=True)
class CertificateLine:
    syllabus_code: str
    title: str
    level: str
    grade: str


@dataclass
class Certificate:
    number: str
    centre_number: str
    candidate_number: str
    name: str
    series_code: str
    issued_on: date
    lines: tuple
    status: str = "issued"
