"""Recording marks. See docs/marks.md."""

from . import catalogue
from .errors import NotFound, ValidationError
from .models import Mark


def check_mark(component, raw, absent):
    """Refuse a mark that the rules in docs/marks.md do not allow."""
    if absent:
        if raw is not None:
            raise ValidationError(f"component {component.code}: an absent candidate has no mark")
        return
    if raw is None:
        raise ValidationError(f"component {component.code}: a mark or absent is needed")
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValidationError(f"component {component.code}: a mark is a whole number")
    if raw < 0:
        raise ValidationError(f"component {component.code}: a mark cannot be negative")
    if raw > component.max_mark:
        raise ValidationError(f"component {component.code}: the maximum mark is {component.max_mark}")


def record(store, entry, component_code, raw=None, absent=False):
    if entry.status == "withdrawn":
        raise ValidationError(f"entry {entry.id} is withdrawn")
    if entry.status == "resulted":
        raise ValidationError(f"entry {entry.id} already has a result")
    syllabus = catalogue.syllabus(entry.syllabus_code)
    try:
        component = syllabus.component(component_code)
    except NotFound:
        raise ValidationError(f"{entry.syllabus_code} has no component {component_code!r}") from None
    check_mark(component, raw, bool(absent))
    existing = store.get_mark(entry.id, component_code)
    if existing is not None and existing.centre_raw is not None:
        raise ValidationError(f"entry {entry.id}: the mark of {component_code} has been moderated")
    return store.set_mark(Mark(entry.id, component_code, raw, bool(absent)))


def marks_by_component(store, entry_id):
    return {mark.component_code: mark for mark in store.marks(entry_id)}
