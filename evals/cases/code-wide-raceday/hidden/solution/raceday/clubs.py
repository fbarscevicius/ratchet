"""Club membership and withdrawn entries, as docs/shared-rules.md sets out."""


def club_of(store, runner):
    """The stored Club the runner belongs to, or None for an unattached runner (R1)."""
    code = (runner.club or "").strip().upper()
    if not code:
        return None
    for club in store.clubs():
        if club.code == code:
            return club
    return None


def club_code(store, runner):
    """The code to show for the runner's club: the stored code, or '' when unattached (R1)."""
    club = club_of(store, runner)
    return club.code if club else ""


def live_entries(store, race_id):
    """The race's entries, leaving out withdrawn ones (R2)."""
    return [e for e in store.entries(race_id) if e.status != "withdrawn"]
