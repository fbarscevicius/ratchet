"""Moderation of coursework. See docs/moderation.md."""

from . import catalogue, series as series_mod
from .errors import NotFound, ValidationError
from .marks import check_mark
from .models import Moderation
from .money import round_half_even

SAMPLE_SIZES = ((10, None), (30, 10), (60, 15), (None, 20))


def sample_size(population):
    for upper, size in SAMPLE_SIZES:
        if upper is None or population <= upper:
            return population if size is None else size
    raise AssertionError("unreachable")


def _unit(store, centre_number, series_code, syllabus_code, component_code):
    """The component and the population, as (entry, mark) pairs in centre-mark order."""
    store.get_centre(centre_number)
    series_mod.series(series_code)
    syllabus = catalogue.syllabus(syllabus_code)
    try:
        component = syllabus.component(component_code)
    except NotFound:
        raise ValidationError(f"{syllabus_code} has no component {component_code!r}") from None
    if component.kind != "coursework":
        raise ValidationError(f"{syllabus_code}/{component_code} is not coursework")
    population = []
    for entry in store.entries(centre_number=centre_number, series_code=series_code):
        if entry.syllabus_code != syllabus_code or entry.status == "withdrawn":
            continue
        mark = store.get_mark(entry.id, component_code)
        if mark is None:
            raise ValidationError(f"entry {entry.id} has no mark for {component_code}")
        if not mark.absent:
            population.append((entry, mark))
    if not population:
        raise ValidationError("nothing to moderate")
    population.sort(key=lambda pair: (-(pair[1].centre_raw if pair[1].centre_raw is not None else pair[1].raw),
                                      pair[0].candidate_number))
    return component, population


def _sampled(population):
    n = len(population)
    s = sample_size(n)
    if s >= n:
        return list(population)
    return [population[round_half_even(i * (n - 1), s - 1)] for i in range(s)]


def sample(store, centre_number, series_code, syllabus_code, component_code):
    _, population = _unit(store, centre_number, series_code, syllabus_code, component_code)
    return [entry.candidate_number for entry, _ in _sampled(population)]


def record(store, today, centre_number, series_code, syllabus_code, component_code, moderator_marks):
    component, population = _unit(store, centre_number, series_code, syllabus_code, component_code)
    if store.find_moderation(centre_number, series_code, syllabus_code, component_code) is not None:
        raise ValidationError("this coursework has already been moderated")
    for entry, _ in population:
        try:
            store.get_result(entry.id)
        except NotFound:
            continue
        raise ValidationError(f"entry {entry.id} already has a result")
    chosen = _sampled(population)
    if not isinstance(moderator_marks, dict) or set(moderator_marks) != {e.candidate_number for e, _ in chosen}:
        raise ValidationError("moderator marks must cover exactly the sample")
    for raw in moderator_marks.values():
        check_mark(component, raw, False)
    differences = [moderator_marks[entry.candidate_number] - mark.raw for entry, mark in chosen]
    tolerance = round_half_even(component.max_mark * 5, 100)
    if all(abs(d) <= tolerance for d in differences):
        adjustment = 0
    else:
        adjustment = round_half_even(sum(differences), len(differences))
    for entry, mark in population:
        mark.centre_raw = mark.raw
        mark.raw = min(max(mark.raw + adjustment, 0), component.max_mark)
        store.set_mark(mark)
    moderation = Moderation(centre_number, series_code, syllabus_code, component_code,
                            tuple(entry.candidate_number for entry, _ in chosen), adjustment, today)
    return store.add_moderation(moderation)
