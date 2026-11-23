"""Days on which a branch is closed."""

from datetime import timedelta


def add_closure(library, branch, day):
    library.store.get_branch(branch)
    library.store.add_closure(branch, day)


def closures(store, branch):
    store.get_branch(branch)
    return store.closures(branch)


def next_open_day(store, branch, day):
    """day when the branch is open on it, else the first later open day."""
    closed = set(closures(store, branch))
    while day in closed:
        day += timedelta(days=1)
    return day
