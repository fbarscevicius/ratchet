"""The syllabuses the board examines and their components. See docs/syllabuses.md."""

from .errors import NotFound, ValidationError
from .models import Component, Syllabus

LEVELS = ("STD", "ADV")

# Grades of each level, best first. U (ungraded) and X (absent) are not in these lists.
GRADES = {
    "ADV": ("A*", "A", "B", "C", "D", "E"),
    "STD": ("5", "4", "3", "2", "1"),
}

KINDS = ("written", "practical", "coursework")


def _syllabus(code, title, level, *components):
    return Syllabus(code, title, level, tuple(Component(*parts) for parts in components))


_ALL = (
    _syllabus("2100", "English Language", "STD",
              ("01", "Reading", "written", 60, 50),
              ("02", "Writing", "written", 64, 50)),
    _syllabus("2110", "Mathematics", "STD",
              ("01", "Non-calculator", "written", 80, 50),
              ("02", "Calculator", "written", 80, 50)),
    _syllabus("2120", "Biology", "STD",
              ("01", "Theory", "written", 70, 70),
              ("03", "Practical skills", "practical", 36, 30)),
    _syllabus("2130", "Chemistry", "STD",
              ("01", "Theory", "written", 70, 70),
              ("03", "Practical skills", "practical", 36, 30)),
    _syllabus("2140", "Physics", "STD",
              ("01", "Theory", "written", 75, 70),
              ("03", "Practical skills", "practical", 36, 30)),
    _syllabus("2150", "Geography", "STD",
              ("01", "Written paper", "written", 75, 70),
              ("02", "Fieldwork", "coursework", 40, 30)),
    _syllabus("2160", "History", "STD",
              ("01", "Written paper", "written", 80, 70),
              ("02", "Historical investigation", "coursework", 50, 30)),
    _syllabus("2170", "French", "STD",
              ("01", "Listening", "written", 40, 25),
              ("02", "Reading", "written", 50, 25),
              ("03", "Writing", "written", 60, 50)),
    _syllabus("2180", "Art and Design", "STD",
              ("01", "Externally set task", "practical", 80, 40),
              ("02", "Portfolio", "coursework", 120, 60)),
    _syllabus("3100", "English Literature", "ADV",
              ("01", "Poetry and drama", "written", 75, 80),
              ("02", "Prose", "written", 75, 80),
              ("03", "Comparative essay", "coursework", 50, 40)),
    _syllabus("3110", "Mathematics", "ADV",
              ("01", "Pure mathematics", "written", 100, 100),
              ("02", "Applied mathematics", "written", 100, 100)),
    _syllabus("3120", "Further Mathematics", "ADV",
              ("01", "Core", "written", 120, 100),
              ("02", "Options", "written", 120, 100)),
    _syllabus("3130", "Biology", "ADV",
              ("01", "Biological processes", "written", 110, 80),
              ("02", "Diversity of life", "written", 110, 80),
              ("03", "Practical examination", "practical", 60, 40)),
    _syllabus("3140", "Chemistry", "ADV",
              ("01", "Physical and inorganic", "written", 105, 80),
              ("02", "Organic", "written", 105, 80),
              ("03", "Practical examination", "practical", 60, 40)),
    _syllabus("3150", "Physics", "ADV",
              ("01", "Mechanics and fields", "written", 110, 80),
              ("02", "Waves and particles", "written", 100, 80),
              ("03", "Practical examination", "practical", 60, 40)),
    _syllabus("3160", "Economics", "ADV",
              ("01", "Markets", "written", 80, 100),
              ("02", "The national economy", "written", 80, 100)),
    _syllabus("3170", "Computer Science", "ADV",
              ("01", "Theory and algorithms", "written", 140, 140),
              ("02", "Programming project", "coursework", 70, 60)),
    _syllabus("3180", "Psychology", "ADV",
              ("01", "Approaches", "written", 96, 100),
              ("02", "Research methods", "written", 96, 100)),
)

SYLLABUSES = {syllabus.code: syllabus for syllabus in _ALL}


def syllabus(code):
    """The syllabus with this code. Raises NotFound."""
    try:
        return SYLLABUSES[code]
    except KeyError:
        raise NotFound(f"no syllabus {code!r}") from None


def all_syllabuses():
    """Every syllabus, by code."""
    return [SYLLABUSES[code] for code in sorted(SYLLABUSES)]


def component(syllabus_code, component_code):
    """One component of a syllabus. Raises NotFound."""
    return syllabus(syllabus_code).component(component_code)


def grades_for(level):
    """The grades of a level, best first, without U and X."""
    try:
        return GRADES[level]
    except KeyError:
        raise ValidationError(f"unknown level {level!r}") from None


def ref(syllabus_code, component_code):
    """The reference of a component as printed on papers: '3110/01'."""
    return f"{syllabus_code}/{component_code}"


def split_ref(text):
    """'3110/01' -> ('3110', '01')."""
    syllabus_code, slash, component_code = text.partition("/")
    if not slash or not syllabus_code or not component_code:
        raise ValidationError(f"not a component reference: {text!r}")
    return syllabus_code, component_code
