"""Splitting an amount of money between parties."""


def split(total_cents, weights):
    """Largest remainder split; ties go to the earlier weight."""
    weights = list(weights)
    if not weights or any(w < 0 for w in weights) or sum(weights) == 0:
        raise ValueError("weights must be non-negative and not all zero")
    if total_cents < 0:
        return [-s for s in split(-total_cents, weights)]
    total_weight = sum(weights)
    shares = [total_cents * w // total_weight for w in weights]
    rems = [total_cents * w % total_weight for w in weights]
    leftover = total_cents - sum(shares)
    order = sorted(range(len(weights)), key=lambda i: (-rems[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return shares
